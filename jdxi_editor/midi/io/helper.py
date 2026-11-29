"""
MIDI Helper Module
==================

This module provides address unified helper class for MIDI communication with the Roland JD-Xi.
It integrates both MIDI input and output functionalities by combining the features of
the MIDIInHandler and MIDIOutHandler classes.

Classes:
    MIDIHelper: A helper class that inherits from both MIDIInHandler and MIDIOutHandler,
                offering address consolidated interface for handling MIDI messages (including
                SysEx messages in JSON format) for the JD-Xi synthesizer.

Dependencies:
    - PySide6.QtCore.Signal for Qt signal support.
    - jdxi_editor.midi.input_handler.MIDIInHandler for handling incoming MIDI messages.
    - jdxi_editor.midi.output_handler.MIDIOutHandler for handling outgoing MIDI messages.

"""

import json
import logging
import threading
import zipfile
from dataclasses import dataclass
from typing import Any, Optional

import mido
from decologr import Decologr as log

from jdxi_editor.midi.data.address.address import (
    JDXiSysExAddress,
    JDXiSysExOffsetTemporaryToneUMB,
)
from jdxi_editor.midi.data.parameter.analog.address import AnalogParam
from jdxi_editor.midi.data.parameter.arpeggio import ArpeggioParam
from jdxi_editor.midi.data.parameter.digital.common import DigitalCommonParam
from jdxi_editor.midi.data.parameter.digital.partial import DigitalPartialParam
from jdxi_editor.midi.data.parameter.drum.common import DrumCommonParam
from jdxi_editor.midi.data.parameter.drum.partial import DrumPartialParam
from jdxi_editor.midi.data.parameter.effects.effects import (
    DelayParam,
    Effect1Param,
    Effect2Param,
    ReverbParam,
)
from jdxi_editor.midi.data.parameter.program.common import ProgramCommonParam
from jdxi_editor.midi.data.parameter.vocal_fx import VocalFXParam
from jdxi_editor.midi.io.input_handler import MidiInHandler
from jdxi_editor.midi.io.output_handler import MidiOutHandler
from jdxi_editor.midi.sysex.composer import JDXiSysExComposer
from jdxi_editor.midi.sysex.patch_bundle import (
    load_section,
    section_param_dt1s,
    section_sysex,
)
from jdxi_editor.midi.sysex.sections import SysExSection
from jdxi_editor.ui.windows.jdxi.helpers.port import find_jdxi_port


def patch_json_tone_name(data: dict) -> str:
    """
    Name stored in a patch JSON section, or "".

    Parsed replies carry TONE_NAME as text; saved patches carry the 12
    character codes TONE_NAME_1..TONE_NAME_12.
    """
    name = data.get(SysExSection.TONE_NAME)
    if isinstance(name, str) and name.strip():
        return name.rstrip()
    codes = [data.get(f"TONE_NAME_{i}") for i in range(1, 13)]
    if not any(isinstance(c, int) for c in codes):
        return ""
    return "".join(chr(c) for c in codes if isinstance(c, int) and 32 <= c < 127).rstrip()


@dataclass
class MidiSelectionExpectation:
    """Expected wire info registered before a combo-driven Load send."""

    expected: Any  # MidiWireInfo; typed lazily to avoid circular imports
    source: str
    selection_value: Any = None


class MidiIOHelper(MidiInHandler, MidiOutHandler):
    """
    MidiIOHelper

    Class to handle midi input/output
    """

    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(MidiIOHelper, cls).__new__(cls, *args, **kwargs)
        return cls._instance

    def __init__(self, parent=None):
        """constructor"""
        # Check if QObject has already been initialized (singleton pattern)
        # QObject sets _parent attribute when initialized
        if hasattr(self, "_parent") or hasattr(self, "initialized"):
            # Already initialized, just update parent if provided
            if parent and hasattr(self, "setParent"):
                self.setParent(parent)
            return

        self._current_out_port = None
        self._current_in_port = None
        self.in_port_name = ""  # Store input port name
        self.out_port_name = ""  # Store output port name

        # Initialize parent classes - this will initialize QObject once through MRO
        # Since both MidiInHandler and MidiOutHandler inherit from MidiIOController (QObject),
        # Python's MRO ensures QObject.__init__ is only called once.
        # If it fails (e.g. no MIDI backend: rtmidi cannot open ALSA/WinMM), QObject
        # is already initialized on the shared instance and a retry would raise
        # "can't initialize QObject twice"; drop the instance so the next call
        # starts from a fresh object.
        try:
            super().__init__(parent)
        except Exception:
            type(self)._instance = None
            raise

        # Set additional attributes
        self.midi_messages = []
        self.current_in = None
        self.current_out = None
        self.soundfont_synth = None
        self.soundfont_sfid = None
        self.soundfont_output = None
        self.soundfont_lock = threading.RLock()
        self.initialized = True
        self._selection_expectation: Optional[MidiSelectionExpectation] = None

    def set_selection_expectation(
        self,
        expected: Any,
        source: str,
        selection_value: Any = None,
    ) -> None:
        """Register expected wire info for the next bank-select + PC send."""
        self._selection_expectation = MidiSelectionExpectation(
            expected=expected,
            source=source,
            selection_value=selection_value,
        )

    def clear_selection_expectation(self) -> None:
        """Clear registered expectation (e.g. when combo selection changes)."""
        self._selection_expectation = None

    def get_selection_expectation(self) -> Optional[MidiSelectionExpectation]:
        """Return the current selection expectation, if any."""
        return self._selection_expectation

    def send_mido_message(self, msg: mido.Message):
        """
        send_mido_message

        :param msg: mido.Message
        :return:
        """
        self.send_raw_message(msg.bytes())

    def send_json_patch_to_instrument(self, json_string: str) -> None:
        """
        Send all parameters from a JSON patch to the instrument as SysEx messages.

        :param json_string: str JSON string containing patch data
        :return: None
        """
        try:
            # Use the JSON parser for consistency
            from jdxi_editor.midi.sysex.parser.json_parser import JDXiJsonSysexParser

            parser = JDXiJsonSysexParser(json_string)
            patch_data = parser.parse()

            if not patch_data:
                log.error("Failed to parse JSON patch data", scope="MidiIOHelper")
                return

            # Skip metadata fields
            metadata_fields = {
                SysExSection.JD_XI_HEADER,
                SysExSection.ADDRESS,
                SysExSection.TEMPORARY_AREA,
                SysExSection.SYNTH_TONE,
            }

            # Parse address from hex string
            address_hex = patch_data.get(SysExSection.ADDRESS, "")
            if not address_hex or len(address_hex) < 8:
                log.warning(f"Invalid ADDRESS in patch data: {address_hex}")
                return

            # Convert hex address to bytes and create RolandSysExAddress
            address_bytes = bytes(
                int(address_hex[i : i + 2], 16) for i in range(0, len(address_hex), 2)
            )
            if len(address_bytes) < 4:
                log.warning(f"Address too short: {address_bytes}")
                return

            address = JDXiSysExAddress(
                msb=address_bytes[0],
                umb=address_bytes[1],
                lmb=address_bytes[2],
                lsb=address_bytes[3],
            )

            # Determine parameter class based on TEMPORARY_AREA and SYNTH_TONE
            temporary_area = patch_data.get(SysExSection.TEMPORARY_AREA, "")
            synth_tone = patch_data.get(SysExSection.SYNTH_TONE, "")

            # Map to parameter class
            param_class = None
            if temporary_area == "TEMPORARY_PROGRAM":
                # Program common parameters and effects
                if synth_tone == "COMMON":
                    param_class = ProgramCommonParam
                elif synth_tone == "CONTROLLER":
                    param_class = ArpeggioParam
                elif synth_tone == "EFFECT_1":
                    param_class = Effect1Param
                elif synth_tone == "EFFECT_2":
                    param_class = Effect2Param
                elif synth_tone == "DELAY":
                    param_class = DelayParam
                elif synth_tone == "REVERB":
                    param_class = ReverbParam
                elif synth_tone == "VOCAL_EFFECT":
                    param_class = VocalFXParam
                else:
                    log.warning(
                        f"Unsupported synth_tone for TEMPORARY_PROGRAM: {synth_tone}"
                    )
                    return
            elif temporary_area == JDXiSysExOffsetTemporaryToneUMB.ANALOG_SYNTH.name:
                param_class = AnalogParam
            elif (
                temporary_area == JDXiSysExOffsetTemporaryToneUMB.DIGITAL_SYNTH_1.name
                or temporary_area
                == JDXiSysExOffsetTemporaryToneUMB.DIGITAL_SYNTH_2.name
            ):
                if synth_tone in [
                    "PARTIAL_1",
                    "PARTIAL_2",
                    "PARTIAL_3",
                    "PARTIAL_1.name",
                    "PARTIAL_2.name",
                    "PARTIAL_3.name",
                ]:
                    param_class = DigitalPartialParam
                else:
                    param_class = DigitalCommonParam
            elif temporary_area == JDXiSysExOffsetTemporaryToneUMB.DRUM_KIT.name:
                # Drum common has lmb=0x00, partials have lmb >= 0x2E
                if address.lmb == 0x00 or synth_tone == "COMMON":
                    param_class = DrumCommonParam
                else:
                    param_class = DrumPartialParam

            if not param_class:
                log.warning(
                    f"Could not determine parameter class for {temporary_area}/{synth_tone}"
                )
                return

            # Create composer
            composer = JDXiSysExComposer()

            # Send each parameter
            sent_count = 0
            skipped_count = 0
            for param_name, param_value in patch_data.items():
                if param_name in metadata_fields:
                    continue

                # Get parameter enum
                param = (
                    param_class.get_by_name(param_name)
                    if hasattr(param_class, "get_by_name")
                    else None
                )
                if not param:
                    skipped_count += 1
                    continue

                # Convert value to int if needed
                try:
                    raw_value = (
                        int(param_value)
                        if not isinstance(param_value, int)
                        else param_value
                    )
                except (ValueError, TypeError):
                    log.warning(f"Invalid value type for {param_name}: {param_value}")
                    skipped_count += 1
                    continue

                # Check if this is a raw MIDI value (> 127) that needs conversion to digital value
                # Parsed SysEx JSON contains raw MIDI values (0-255), but compose_message expects digital values
                value = raw_value

                # Get parameter max value (for 1-byte parameters, this should be <= 127)
                param_max = getattr(param, "max_val", None)
                if param_max is None:
                    # If max_val is not set, try to infer from the parameter definition
                    # Most parameters have max_val, but if not, assume 127 for safety
                    param_max = 127

                # If value is > 127, it's likely a raw MIDI byte that needs handling
                if raw_value > 127:
                    # Try to convert from MIDI to digital value if the parameter supports it
                    if hasattr(param, "convert_from_midi"):
                        try:
                            value = param.convert_from_midi(raw_value)
                            log.message(
                                f"Converted {param_name} from MIDI value {raw_value} to display value {value}",
                                silent=True,
                            )
                        except Exception as conv_ex:
                            log.warning(
                                f"Failed to convert {param_name} from MIDI {raw_value}: {conv_ex}"
                            )
                            # If conversion fails and value is still out of range, skip it
                            if param_max <= 127:
                                log.warning(
                                    f"Skipping {param_name}: MIDI value {raw_value} out of range (max: {param_max})"
                                )
                                skipped_count += 1
                                continue
                            # If param_max > 127, it might be a 4-nibble parameter, so use value as-is
                            value = raw_value
                    elif param_max <= 127:
                        # Parameter doesn't support conversion and max is <= 127, so value > 127 is invalid
                        # In Roland SysEx, 0x80 (128) often means "no change" - skip these
                        log.warning(
                            f"Skipping {param_name}: MIDI value {raw_value} out of range for 1-byte parameter (max: {param_max})",
                            silent=True,
                        )
                        skipped_count += 1
                        continue
                    # If param_max > 127, it's likely a 4-nibble parameter, so value > 127 might be valid
                    # But still check - if it's way too large, skip it
                    if raw_value > 65535:
                        log.warning(
                            f"Skipping {param_name}: MIDI value {raw_value} exceeds 16-bit range"
                        )
                        skipped_count += 1
                        continue
                    # Use value as-is and let compose_message handle it

                # Note: compose_message expects digital values and will convert them to MIDI internally
                # We've now ensured value is a digital value (either it was already one, or we converted it)

                # Final validation: if value is still > 127 and param is 1-byte, skip it
                # This catches cases where conversion didn't work or wasn't available
                get_nibbled_size = getattr(param, "get_nibbled_size", None)
                param_size = get_nibbled_size() if callable(get_nibbled_size) else 1
                if param_size == 1 and value > 127:
                    log.warning(
                        f"Skipping {param_name}: final value {value} still out of range for 1-byte parameter",
                        silent=True,
                    )
                    skipped_count += 1
                    continue

                # Compose and send SysEx message
                try:
                    sysex_message = composer.compose_message(
                        address=address,
                        param=param,
                        value=value,  # Pass digital value as-is
                    )
                    if sysex_message:
                        result = self.send_midi_message(sysex_message)
                        if result:
                            sent_count += 1
                        else:
                            log.warning(f"Failed to send {param_name}")
                            skipped_count += 1
                    else:
                        skipped_count += 1
                except ValueError as ve:
                    # Catch validation errors from compose_message
                    if (
                        "range" in str(ve).lower()
                        or "256" in str(ve)
                        or "out of range" in str(ve).lower()
                    ):
                        # Silently skip out-of-range values - these are expected for invalid parsed data
                        log.warning(f"Skipping {param_name}: {ve}", silent=True)
                    else:
                        log.warning(f"Error composing message for {param_name}: {ve}")
                    skipped_count += 1
                except Exception as ex:
                    log.warning(f"Error sending {param_name}: {ex}")
                    skipped_count += 1

            log.message(
                f"Sent {sent_count} parameters to instrument (skipped {skipped_count})"
            )

        except json.JSONDecodeError as ex:
            log.error(f"Invalid JSON in patch: {ex}", scope="MidiIOHelper")
        except Exception as ex:
            log.error(f"Error sending patch to instrument: {ex}", scope="MidiIOHelper")

    def json_patch_to_sysex_bytes(self, json_string: str) -> list[bytes]:
        """
        Convert a JSON patch to a list of SysEx message bytes (for export to .syx).
        Uses the same param resolution and composition logic as send_json_patch_to_instrument.

        :param json_string: str JSON string containing patch data
        :return: list[bytes] List of SysEx message bytes, one per parameter
        """
        result: list[bytes] = []
        try:
            from jdxi_editor.midi.sysex.parser.json_parser import JDXiJsonSysexParser

            parser = JDXiJsonSysexParser(json_string)
            patch_data = parser.parse()
            if not patch_data:
                return result

            metadata_fields = {
                SysExSection.JD_XI_HEADER,
                SysExSection.ADDRESS,
                SysExSection.TEMPORARY_AREA,
                SysExSection.SYNTH_TONE,
            }
            address_hex = patch_data.get(SysExSection.ADDRESS, "")
            if not address_hex or len(address_hex) < 8:
                return result
            address_bytes = bytes(
                int(address_hex[i : i + 2], 16) for i in range(0, len(address_hex), 2)
            )
            if len(address_bytes) < 4:
                return result
            address = JDXiSysExAddress(
                msb=address_bytes[0],
                umb=address_bytes[1],
                lmb=address_bytes[2],
                lsb=address_bytes[3],
            )
            temporary_area = patch_data.get(SysExSection.TEMPORARY_AREA, "")
            synth_tone = patch_data.get(SysExSection.SYNTH_TONE, "")

            param_class = None
            if temporary_area == "TEMPORARY_PROGRAM":
                if synth_tone == "COMMON":
                    param_class = ProgramCommonParam
                elif synth_tone == "CONTROLLER":
                    param_class = ArpeggioParam
                elif synth_tone == "EFFECT_1":
                    param_class = Effect1Param
                elif synth_tone == "EFFECT_2":
                    param_class = Effect2Param
                elif synth_tone == "DELAY":
                    param_class = DelayParam
                elif synth_tone == "REVERB":
                    param_class = ReverbParam
                elif synth_tone == "VOCAL_EFFECT":
                    param_class = VocalFXParam
            elif temporary_area == JDXiSysExOffsetTemporaryToneUMB.ANALOG_SYNTH.name:
                param_class = AnalogParam
            elif temporary_area in (
                JDXiSysExOffsetTemporaryToneUMB.DIGITAL_SYNTH_1.name,
                JDXiSysExOffsetTemporaryToneUMB.DIGITAL_SYNTH_2.name,
            ):
                param_class = (
                    DigitalPartialParam
                    if synth_tone
                    in [
                        "PARTIAL_1",
                        "PARTIAL_2",
                        "PARTIAL_3",
                        "PARTIAL_1.name",
                        "PARTIAL_2.name",
                        "PARTIAL_3.name",
                    ]
                    else DigitalCommonParam
                )
            elif temporary_area == JDXiSysExOffsetTemporaryToneUMB.DRUM_KIT.name:
                param_class = (
                    DrumCommonParam
                    if (address.lmb == 0x00 or synth_tone == "COMMON")
                    else DrumPartialParam
                )
            if not param_class:
                return result

            composer = JDXiSysExComposer()
            for param_name, param_value in patch_data.items():
                if param_name in metadata_fields:
                    continue
                param = (
                    param_class.get_by_name(param_name)
                    if hasattr(param_class, "get_by_name")
                    else None
                )
                if not param:
                    continue
                try:
                    raw_value = (
                        int(param_value)
                        if not isinstance(param_value, int)
                        else param_value
                    )
                except (ValueError, TypeError):
                    continue
                value = raw_value
                param_max = getattr(param, "max_val", None) or 127
                if raw_value > 127:
                    if hasattr(param, "convert_from_midi"):
                        try:
                            value = param.convert_from_midi(raw_value)
                        except Exception:
                            if param_max <= 127:
                                continue
                            value = raw_value
                    elif param_max <= 127:
                        continue
                    if raw_value > 65535:
                        continue
                get_nibbled_size = getattr(param, "get_nibbled_size", None)
                param_size = get_nibbled_size() if callable(get_nibbled_size) else 1
                if param_size == 1 and value > 127:
                    continue
                try:
                    sysex_message = composer.compose_message(
                        address=address, param=param, value=value
                    )
                    if sysex_message:
                        result.append(sysex_message.to_bytes())
                except (ValueError, TypeError):
                    pass
        except Exception as ex:
            log.warning(f"Error converting JSON patch to SysEx: {ex}")
        return result

    def save_patch_as_syx(self, file_path: str, temp_folder) -> bool:
        """
        Save patch as raw Roland SysEx (.syx) from JSON files in temp folder.
        Reads each JSON file, converts to SysEx bytes, concatenates, and writes.

        :param file_path: str Output .syx file path
        :param temp_folder: Path-like Folder containing JSON patch files (from json_composer.process_editor)
        :return: bool True on success
        """
        try:
            json_files = sorted(temp_folder.glob("*.json"))
            if not json_files:
                log.warning("No JSON files found for .syx export")
                return False
            all_bytes: list[bytes] = []
            for jf in json_files:
                with open(jf, "r", encoding="utf-8") as f:
                    json_str = f.read()
                msg_bytes = self.json_patch_to_sysex_bytes(json_str)
                all_bytes.extend(msg_bytes)
            if not all_bytes:
                log.warning("No SysEx messages produced from JSON patches")
                return False
            with open(file_path, "wb") as f:
                f.write(b"".join(all_bytes))
            log.message(f"Saved {len(all_bytes)} SysEx messages to {file_path}")
            return True
        except Exception as ex:
            log.error(f"Error saving .syx file: {ex}")
            return False

    def load_patch(self, file_path: str):
        """
        Load the patch file and send to the instrument.
        Handles .jsz/.msz (JSON bundles), .json, and .syx (binary SysEx).
        .msz bundles may contain MIDI files (handled by PatchManager).

        :param file_path: str
        :return: None
        """
        if file_path.lower().endswith(".syx"):
            log.message("Loading SysEx file (.syx)", scope="MidiIOHelper")
            self.load_sysx_patch(file_path)
            return

        if file_path.endswith((".jsz", ".msz")):
            log.message(
                f"Loading {'MSZ' if file_path.endswith('.msz') else 'JSZ'} file"
            )
            try:
                with zipfile.ZipFile(file_path, "r") as zip_ref:
                    # Extract and load MIDI files first (if any)
                    midi_files = [f for f in zip_ref.namelist() if f.endswith(".mid")]
                    if midi_files:
                        log.message(
                            f"Found {len(midi_files)} MIDI file(s) in bundle",
                            scope="MidiIOHelper",
                        )
                        # Emit signal for MIDI file loading (will be handled by PatchManager)
                        for midi_file in midi_files:
                            log.message(
                                f"MIDI file in bundle: {midi_file}",
                                scope="MidiIOHelper",
                            )

                    # Load JSON files and send to instrument
                    for json_file in zip_ref.namelist():
                        log.message(f"File in zip: {json_file}", scope="MidiIOHelper")
                        if json_file.endswith(".json"):
                            log.message(
                                f"Loading JSON file: {json_file}", scope="MidiIOHelper"
                            )
                            # Read the JSON file from the zip archive
                            with zip_ref.open(json_file) as json_file_handle:
                                json_string = json_file_handle.read().decode("utf-8")
                                self._load_patch_section(json_string)
            except Exception as ex:
                log.error(
                    f"Error reading or emitting sysex JSON: {ex}", scope="MidiIOHelper"
                )
            return
        try:
            with open(file_path, "r", encoding="utf-8") as file_handle:
                json_string = file_handle.read()
                self._load_patch_section(json_string)
        except Exception as ex:
            log.error(f"Error reading or emitting sysex JSON: {ex}")

    def _load_patch_section(self, json_string: str) -> None:
        """
        Load one section of a patch file: show it in the editors and titles,
        and send it to the instrument.

        A section with SYSEX (saved from the synth's memory) is sent as that
        DT1 and shown as the JD-Xi would report it. An older section, saved
        in display units, is converted to raw MIDI values first.
        """
        try:
            section = json.loads(json_string)
        except (TypeError, ValueError) as ex:
            log.error(f"Invalid patch section: {ex}", scope="MidiIOHelper")
            return
        if not isinstance(section, dict):
            return
        message = section_sysex(section)
        if message is not None:
            try:
                ui_json = json.dumps(self.sysex_parser.parse_bytes(message))
            except Exception:
                ui_json = json_string
            self._emit_patch_json(ui_json, section)
            self.device.request([message])
            return
        section = load_section(section)
        section_json = json.dumps(section)
        self._emit_patch_json(section_json, section)
        for parameter_message in section_param_dt1s(section):
            self.send_raw_message(parameter_message)

    def _emit_patch_json(self, json_string: str, data: dict) -> None:
        """
        Show one loaded section in the editors and titles.

        The editors apply it without writing it back (the section is sent to
        the instrument separately), and a Common section's name updates the
        program / tone titles the same way a reply from the JD-Xi does.

        :param json_string: section JSON for the editors
        :param data: the section as saved (4-byte ADDRESS)
        """
        with self.device.applying_device_data():
            self.midi_sysex_json.emit(json_string)
        address = "".join(str(data.get(SysExSection.ADDRESS, "")).split()).lower()
        # Names live in the Common blocks: 18 00 00 00 and 19 xx 00 00
        if len(address) != 8 or address[4:] != "0000":
            return
        name = patch_json_tone_name(data)
        area = data.get(SysExSection.TEMPORARY_AREA)
        if not name or not area:
            return
        if address.startswith("18") and address[2:4] == "00":
            self._emit_program_name_signal(area, name)
        elif address.startswith("19"):
            self._emit_tone_name_signal(area, name)

    def __str__(self):
        """
        __str__

        :return: str String representation
        """
        return f"{self.__class__.__name__}"

    def __repr__(self):
        return f"{self.__class__.__name__}"

    def load_sysx_patch(self, file_path: str):
        """
        Load the SysEx patch from a file and send to the instrument.
        Supports single messages and concatenated messages (e.g. Perl .syx format).
        Each F0...F7 block is sent as a separate message.

        :param file_path: str File path as a string
        :return: None
        """
        try:
            with open(file_path, "rb") as file:
                sysex_data = file.read()
        except Exception as ex:
            log.error(f"Error {ex} occurred opening file", scope="MidiIOHelper")
            return

        if not sysex_data.startswith(b"\xf0"):
            log.message(
                "Invalid SysEx file format: does not start with F0",
                scope="MidiIOHelper",
            )
            return

        # Split concatenated SysEx messages (each F0...F7)
        messages = []
        pos = 0
        while pos < len(sysex_data):
            if sysex_data[pos : pos + 1] != b"\xf0":
                pos += 1
                continue
            start = pos
            end = sysex_data.find(b"\xf7", pos)
            if end == -1:
                log.message("Invalid SysEx: unmatched F0, no F7", scope="MidiIOHelper")
                break
            end += 1  # include F7
            messages.append(sysex_data[start:end])
            pos = end

        if not messages:
            log.message("No valid SysEx messages in file", scope="MidiIOHelper")
            return

        self.midi_messages.extend(messages)
        sent = 0
        for msg in messages:
            try:
                self.send_raw_message(list(msg))
                sent += 1
            except Exception as ex:
                log.error(f"Error sending SysEx message: {ex}", scope="MidiIOHelper")
        log.message(
            f"Sent {sent} SysEx message(s) from {file_path}", scope="MidiIOHelper"
        )

    def set_midi_ports(self, in_port: str, out_port: str) -> bool:
        """
        Open the ports that were asked for.

        Either name may be empty, and then that direction is simply not
        opened. A SoundFont is an output with no input of its own, and a
        machine may offer no MIDI input at all; refusing the output because
        there was no input to go with it left the MIDI Player, the keyboard
        and every editor sending into a closed port, while a FluidSynth test
        note -- which does not go through MIDI -- was still heard.

        When both were asked for, they still stand or fall together: half a
        connection to a JD-Xi shows as connected and reads as a dead one.

        :param in_port: str, or empty for no input
        :param out_port: str, or empty for no output
        :return: bool True when everything asked for is open
        """
        try:
            if not in_port and not out_port:
                return False
            if in_port and not self.open_input_port(in_port):
                return False
            if out_port and not self.open_output_port(out_port):
                if in_port:
                    self._close_quietly("midi_in")
                return False
            return True

        except Exception as ex:
            log.error(f"Error setting MIDI ports: {str(ex)}", scope="MidiIOHelper")
            self._close_quietly("midi_in")
            self._close_quietly("midi_out")
            return False

    def _close_quietly(self, name: str) -> None:
        """Close the port held in *name* (midi_in / midi_out) if it is open."""
        port = getattr(self, name, None)
        try:
            if port is not None and port.is_port_open():
                port.close_port()
        except Exception as ex:  # closing is a clean-up: log, go on
            log.warning(f"Closing {name}: {ex}", scope="MidiIOHelper")

    def connect_port_names(self, in_port: str, out_port: str) -> bool:
        """
        Attempt to automatically connect to JD-Xi MIDI ports.

        :param in_port: str
        :param out_port: str
        :return: bool True on success, False otherwise
        """
        try:
            # One direction is enough: an output-only destination (a
            # SoundFont) is a valid choice, and so is a machine with no MIDI
            # input. Nothing at all is not.
            if not in_port and not out_port:
                log.message(
                    "JD-Xi MIDI auto-connect failed",
                    level=logging.WARNING,
                    scope="MidiIOHelper",
                )
                log.parameter("MIDI in_port", in_port, scope="MidiIOHelper")
                log.parameter("MIDI out_port", out_port, scope="MidiIOHelper")
                return False
            if not self.set_midi_ports(in_port, out_port):
                log.message(
                    f"JD-Xi MIDI ports did not open: {in_port} / {out_port}",
                    level=logging.WARNING,
                    scope="MidiIOHelper",
                )
                return False
            log.parameter(
                "Successfully connected to JD-Xi MIDI:", in_port, scope="MidiIOHelper"
            )
            log.parameter(
                "Successfully connected to JD-Xi MIDI", out_port, scope="MidiIOHelper"
            )
            self.identify_device()
            return True

        except Exception as ex:
            log.error(
                f"Error auto-connecting to JD-Xi: {str(ex)}", scope="MidiIOHelper"
            )
            return False

    def reconnect_port_names(self, in_port: str, out_port: str) -> bool:
        """
        Reconnect ports

        :param in_port: str
        :param out_port: str
        :return: None
        """
        try:
            self.close_ports()
            # New rtmidi ports every time: one whose device went away (JD-Xi
            # switched off or unplugged) may fail to close or open (Windows:
            # «error closing Windows MM MIDI input port»), or open and
            # receive nothing
            self._replace_port("midi_in")
            self._replace_port("midi_out")
            # connect_port_names opens both ports and checks them; opening
            # them again here reported success whatever had happened
            if not self.connect_port_names(in_port, out_port):
                return False
            if hasattr(self, "midi_callback"):
                self.midi_in.set_callback(self.midi_callback)
            return True
        except Exception as ex:
            log.error(f"Error {ex} occurred reconnecting ports", scope="MidiIOHelper")
            return False

    def auto_connect_jdxi(self) -> bool:
        """
        Attempt to automatically connect to JD-Xi MIDI ports.

        :return: bool True on success, False otherwise
        """
        try:
            # Find JD-Xi ports
            jdxi_in_port = find_jdxi_port(self.get_input_ports())
            jdxi_out_port = find_jdxi_port(self.get_output_ports())
            # Both directions, here. set_midi_ports will open one on its own
            # when that is what was asked for, but finding only half a JD-Xi
            # is not a JD-Xi: its editors are filled by reading the
            # instrument, which needs the input.
            if not jdxi_in_port or not jdxi_out_port:
                return False
            return self.connect_port_names(jdxi_in_port, jdxi_out_port)
        except Exception as ex:
            log.error(
                f"Error auto-connecting to JD-Xi: {str(ex)}", scope="MidiIOHelper"
            )
            return False
