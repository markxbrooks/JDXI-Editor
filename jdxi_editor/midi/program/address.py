"""JD-Xi program banks A–H and their MIDI wire addresses.

Factory tones use PresetAddress. A program such as A01 is a different address:
MSB 85, with the letter selecting the LSB and the program offset.
"""

from dataclasses import dataclass
from enum import Enum

from jdxi_editor.midi.value import MidiValue, midi_value


class ProgramBank(Enum):
    """One JD-Xi program bank. The member name is the bank letter."""

    A = (64, 0)
    B = (64, 64)
    C = (65, 0)
    D = (65, 64)
    E = (0, 0)
    F = (0, 64)
    G = (1, 0)
    H = (1, 64)

    def __init__(self, lsb: int, program_offset: int) -> None:
        self.lsb = lsb
        self.program_offset = program_offset

    @property
    def label(self) -> str:
        """The bank letter, ``A`` through ``H``."""
        return self.name

    @classmethod
    def from_label(cls, label: str) -> "ProgramBank":
        """The bank for this letter. An unknown letter raises ValueError."""
        try:
            return cls[str(label)]
        except KeyError:
            raise ValueError(f"Unknown bank: {label}") from None


@dataclass(frozen=True)
class MidiProgramAddress:
    """Bank select and Program Change as they go on the wire."""

    msb: MidiValue
    lsb: MidiValue
    pc: MidiValue


@dataclass(frozen=True)
class ProgramAddress:
    """A program's catalogue slot, and the MIDI address that slot selects."""

    MSB = 85

    bank: ProgramBank
    program_number: int  # 1–64 within the bank

    def __post_init__(self) -> None:
        number = self.program_number
        if (
            isinstance(number, bool)
            or not isinstance(number, int)
            or not 1 <= number <= 64
        ):
            raise ValueError(f"Program number must be between 1 and 64, got {number!r}")

    @property
    def midi_address(self) -> MidiProgramAddress:
        """
        The wire address.

        ``pc`` is already 0-based. Callers must not subtract 1 again.
        """
        return MidiProgramAddress(
            msb=midi_value(self.MSB),
            lsb=midi_value(self.bank.lsb),
            pc=midi_value(self.program_number + self.bank.program_offset - 1),
        )
