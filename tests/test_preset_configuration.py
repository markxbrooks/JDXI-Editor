"""Each preset title maps to one channel and factory catalogue."""

import pytest

from jdxi_editor.midi.channel.channel import MidiChannel
from jdxi_editor.ui.editors.preset.configuration import (
    PRESET_CONFIGURATIONS,
    configuration_for,
)
from jdxi_editor.ui.editors.preset.type import PresetTitle
from jdxi_editor.ui.preset.tone.lists import JDXiUIPreset

EXPECTED = {
    PresetTitle.DIGITAL_SYNTH1: (
        MidiChannel.DIGITAL_SYNTH_1,
        JDXiUIPreset.Digital.PROGRAM_CHANGE,
    ),
    PresetTitle.DIGITAL_SYNTH2: (
        MidiChannel.DIGITAL_SYNTH_2,
        JDXiUIPreset.Digital.PROGRAM_CHANGE,
    ),
    PresetTitle.ANALOG_SYNTH: (
        MidiChannel.ANALOG_SYNTH,
        JDXiUIPreset.Analog.PROGRAM_CHANGE,
    ),
    PresetTitle.DRUMS: (
        MidiChannel.DRUM_KIT,
        JDXiUIPreset.Drum.PROGRAM_CHANGE,
    ),
}


@pytest.mark.parametrize("title", list(EXPECTED))
def test_title_selects_its_channel_and_catalogue(title):
    channel, catalogue = EXPECTED[title]
    config = configuration_for(title)
    assert config.midi_channel == channel
    assert config.preset_list is catalogue
    assert configuration_for(title.value).midi_channel == channel
    assert configuration_for(title.value).preset_list is catalogue


def test_unknown_title_raises():
    with pytest.raises(ValueError):
        configuration_for("Not a synth")


def test_missing_map_entry_raises_key_error():
    saved = PRESET_CONFIGURATIONS.pop(PresetTitle.DRUMS)
    try:
        with pytest.raises(KeyError):
            configuration_for(PresetTitle.DRUMS)
    finally:
        PRESET_CONFIGURATIONS[PresetTitle.DRUMS] = saved
