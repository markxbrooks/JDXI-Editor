"""A 7-bit MIDI data byte."""

from typing import NewType

MidiValue = NewType("MidiValue", int)

MIDI_VALUE_MIN = 0
MIDI_VALUE_MAX = 127


def midi_value(value: int) -> MidiValue:
    """Create a validated 7-bit MIDI value."""
    if not MIDI_VALUE_MIN <= value <= MIDI_VALUE_MAX:
        raise ValueError(f"MIDI value must be between 0 and 127, got {value}")
    return MidiValue(value)
