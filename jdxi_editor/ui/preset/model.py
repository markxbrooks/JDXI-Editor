"""
Preset domain model: named sounds with MIDI wire addresses.

Catalog dictionaries are converted to Preset at the load_presets boundary;
callers work with immutable Preset / ProgramChangeSelection objects only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Union

from jdxi_editor.midi.bank import Bank
from jdxi_editor.midi.program.address import MidiProgramAddress
from jdxi_editor.midi.value import MidiValue, midi_value
from jdxi_editor.ui.preset.source import PresetSource


def _catalogue(source: PresetSource):
    from jdxi_editor.ui.preset.catalogue import catalogue_for

    return catalogue_for(source)


PRESET_SOURCES: Dict[PresetSource, Callable[[], object]] = {
    PresetSource.DIGITAL: lambda: _catalogue(PresetSource.DIGITAL),
    PresetSource.ANALOG: lambda: _catalogue(PresetSource.ANALOG),
    PresetSource.DRUMS: lambda: _catalogue(PresetSource.DRUMS),
}


@dataclass(frozen=True)
class PresetAddress:
    """MIDI address identifying a synthesizer preset."""

    bank: Bank
    program: MidiValue  # wire Program Change, 0–127

    def __post_init__(self) -> None:
        object.__setattr__(self, "program", midi_value(int(self.program)))

    def __repr__(self):
        """return a developer friendly form"""
        return f"{self.bank} - {self.program}"

    def __str__(self) -> str:
        """Return a human-readable preset description."""
        return f"{self.bank} - {self.program}"

    @property
    def midi_address(self) -> MidiProgramAddress:
        """The wire address: bank select (CC#0 / CC#32) plus the Program Change."""
        return MidiProgramAddress(bank=self.bank, pc=self.program)


@dataclass(frozen=True)
class Preset:
    """A synthesizer preset and its MIDI wire address."""

    name: str
    address: PresetAddress
    category: str = ""
    source: Optional[PresetSource] = None
    id: str = ""  # catalog display id ("001", "131")
    preset_number: Optional[int] = None  # 1-based catalogue slot

    def __repr__(self):
        """return a developer friendly form"""
        return f"{self.name} - {self.address} {self.category} - {self.source} - {self.preset_number}"

    def __str__(self) -> str:
        """Return a human-readable preset description."""
        if self.id:
            return f"{self.id} - {self.name}"
        return self.name


@dataclass(frozen=True)
class ProgramChangeSelection:
    """A preset selected for transmission on a MIDI channel."""

    channel: int
    preset: Preset

    def __post_init__(self) -> None:
        if not 0 <= self.channel <= 15:
            raise ValueError("Channel must be between 0 and 15")

    @property
    def bank(self) -> Bank:
        return self.preset.address.bank

    @property
    def program(self) -> int:
        return self.preset.address.program

    @property
    def name(self) -> str:
        return self.preset.name


def address_from_catalog(msb: int, lsb: int, pc: int) -> PresetAddress:
    """
    Build the wire address for one catalog row.

    ``pc`` is the preset list's program field (1-based within the bank,
    and 128 for the last tone of the first digital bank). The address
    program is the Program Change that goes on the wire, 0–127.
    """
    from jdxi_editor.ui.editors.helpers.preset import preset_to_jdxi_bank_pc

    bank_msb, bank_lsb, midi_pc = preset_to_jdxi_bank_pc(int(msb), int(lsb), int(pc))
    return PresetAddress(
        bank=Bank(msb=bank_msb, lsb=bank_lsb), program=midi_value(midi_pc)
    )


def preset_from_row(row: dict, source: Optional[PresetSource] = None) -> Preset:
    """Build a catalogue Preset from one normalized preset row."""
    catalog_id = str(row.get("id", ""))
    raw_pc = int(row["pc"])
    if catalog_id.isdigit():
        preset_number: Optional[int] = int(catalog_id)
    else:
        preset_number = raw_pc
    return Preset(
        name=str(row.get("name", "")),
        address=address_from_catalog(int(row["msb"]), int(row["lsb"]), raw_pc),
        category=str(row.get("category", "")),
        source=source,
        id=catalog_id,
        preset_number=preset_number,
    )


def _factory_catalogue(preset_list: Any):
    """The JSON catalogue when *preset_list* is one of the factory tables."""
    from jdxi_editor.ui.preset.catalogue import catalogue_for
    from jdxi_editor.ui.preset.tone.analog.list import JDXiPresetToneListAnalog
    from jdxi_editor.ui.preset.tone.digital.list import JDXiPresetToneListDigital
    from jdxi_editor.ui.preset.tone.drum.list import JDXiPresetToneListDrum

    factory = (
        (JDXiPresetToneListDigital, PresetSource.DIGITAL, ("PROGRAM_CHANGE", "LIST")),
        (JDXiPresetToneListAnalog, PresetSource.ANALOG, ("PROGRAM_CHANGE", "LIST")),
        (JDXiPresetToneListDrum, PresetSource.DRUMS, ("PROGRAM_CHANGE",)),
    )
    for tone_list, source, names in factory:
        for name in names:
            if preset_list is getattr(tone_list, name):
                return catalogue_for(source)
    return None


def get_preset(
    program_number: Union[str, int],
    preset_list: Any,
) -> Optional[Preset]:
    """
    Retrieve one preset, with its wire address, from a preset list.

    A factory table is read from its JSON catalogue. Any other list is still
    looked up row by row.

    :param program_number: Catalog id, ``"001"`` or ``1``
    :param preset_list: Digital/Analog/Drum list, PROGRAM_CHANGE table, or catalogue rows
    :return: The preset, or None when MSB, LSB, or PC is missing
    """
    catalogue = _factory_catalogue(preset_list)
    if catalogue is not None:
        return catalogue.get_by_id(program_number)

    from jdxi_editor.ui.editors.helpers.preset import get_preset_parameter_value

    msb = get_preset_parameter_value("msb", program_number, preset_list)
    lsb = get_preset_parameter_value("lsb", program_number, preset_list)
    pc = get_preset_parameter_value("pc", program_number, preset_list)
    if None in (msb, lsb, pc):
        return None
    name = get_preset_parameter_value("name", program_number, preset_list) or ""
    category = get_preset_parameter_value("category", program_number, preset_list) or ""
    catalog_id = get_preset_parameter_value("id", program_number, preset_list)
    catalog_id = "" if catalog_id is None else str(catalog_id)
    if catalog_id.isdigit():
        preset_number: Optional[int] = int(catalog_id)
    else:
        preset_number = int(pc)
    try:
        address = address_from_catalog(msb, lsb, pc)
    except (TypeError, ValueError):
        return None
    return Preset(
        name=str(name),
        address=address,
        category=str(category),
        source=None,
        id=catalog_id,
        preset_number=preset_number,
    )


def load_presets(source: PresetSource) -> List[Preset]:
    """
    The factory presets for ``source``, with wire addresses.

    The names and banks come from the JSON catalogue.
    """
    return list(_catalogue(source).presets.values())
