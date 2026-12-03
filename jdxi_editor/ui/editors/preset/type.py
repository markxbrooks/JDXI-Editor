"""
Preset Type Strings
"""
from enum import Enum


class PresetTitle(str, Enum):
    """Presets in string format"""

    DIGITAL_SYNTH1 = "Digital Synth 1"
    DIGITAL_SYNTH2 = "Digital Synth 2"
    DRUMS = "Drums"
    ANALOG_SYNTH = "Analog Synth"
