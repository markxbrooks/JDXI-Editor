"""
The editor keys the main window registers its editors under.

Its own module, and deliberately free of imports: both ``instrument`` and
``panel`` need these names, and panel is imported from instrument's own
import of ``ui``. Defining them here keeps that from being a cycle.
"""


class EditorType:
    """Editor Type"""

    MIDI_PLAYER = "midi_player"
    PROGRAM = "program"
    PRESET = "preset"
    PATTERN = "pattern"
    EFFECTS = "effects"
    ARPEGGIATOR = "arpeggio"
    DRUM_KIT = "drums"
    ANALOG_SYNTH = "analog"
    DIGITAL_SYNTH_2 = "digital2"
    DIGITAL_SYNTH_1 = "digital1"
    VOCAL_FX = "vocal_fx"

    ALL = [
        PROGRAM,
        DIGITAL_SYNTH_1,
        DIGITAL_SYNTH_2,
        ANALOG_SYNTH,
        DRUM_KIT,
        ARPEGGIATOR,
        ARPEGGIATOR,
        EFFECTS,
        VOCAL_FX,
        PATTERN,
        MIDI_PLAYER,
    ]
