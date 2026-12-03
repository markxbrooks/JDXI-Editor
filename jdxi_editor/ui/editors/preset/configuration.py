"""How the application handles each JD-Xi preset type."""

from dataclasses import dataclass
from typing import Any

from jdxi_editor.midi.channel.channel import MidiChannel
from jdxi_editor.ui.editors.preset.type import PresetTitle
from jdxi_editor.ui.preset.tone.lists import JDXiUIPreset


@dataclass(frozen=True)
class PresetConfiguration:
    """Channel, factory catalogue, and instrument image for one preset type."""

    midi_channel: MidiChannel
    preset_list: Any  # digital dict, or analog/drum row list
    instrument_icon_folder: str
    instrument_default_image: str


PRESET_CONFIGURATIONS: dict[PresetTitle, PresetConfiguration] = {
    PresetTitle.DIGITAL_SYNTH1: PresetConfiguration(
        midi_channel=MidiChannel.DIGITAL_SYNTH_1,
        preset_list=JDXiUIPreset.Digital.PROGRAM_CHANGE,
        instrument_icon_folder="digital_synths",
        instrument_default_image="jdxi_vector.png",
    ),
    PresetTitle.DIGITAL_SYNTH2: PresetConfiguration(
        midi_channel=MidiChannel.DIGITAL_SYNTH_2,
        preset_list=JDXiUIPreset.Digital.PROGRAM_CHANGE,
        instrument_icon_folder="digital_synths",
        instrument_default_image="jdxi_vector.png",
    ),
    PresetTitle.DRUMS: PresetConfiguration(
        midi_channel=MidiChannel.DRUM_KIT,
        preset_list=JDXiUIPreset.Drum.PROGRAM_CHANGE,
        instrument_icon_folder="drum_kits",
        instrument_default_image="drums.png",
    ),
    PresetTitle.ANALOG_SYNTH: PresetConfiguration(
        midi_channel=MidiChannel.ANALOG_SYNTH,
        preset_list=JDXiUIPreset.Analog.PROGRAM_CHANGE,
        instrument_icon_folder="analog_synths",
        instrument_default_image="analog.png",
    ),
}


def configuration_for(preset_type: PresetTitle) -> PresetConfiguration:
    """
    The configuration for a preset type or its combo-box text.

    An unknown display string fails in ``PresetTitle``. A title with no entry
    fails with ``KeyError``.
    """
    return PRESET_CONFIGURATIONS[PresetTitle(preset_type)]
