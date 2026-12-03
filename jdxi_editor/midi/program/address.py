"""JD-Xi program banks A–H and their MIDI wire addresses.

Factory tones use PresetAddress. A program such as A01 is a different address:
MSB 85, with the letter selecting the LSB and the program offset.
"""

from dataclasses import dataclass
from enum import Enum

from jdxi_editor.midi.bank import Bank
from jdxi_editor.midi.value import MidiValue, midi_value


def _whole_number(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    return value


@dataclass(frozen=True)
class BankMapping:
    """LSB and catalogue offset for one JD-Xi program bank."""

    lsb: int
    program_offset: int

    def __post_init__(self) -> None:
        lsb = _whole_number(self.lsb, "LSB")
        offset = _whole_number(self.program_offset, "program offset")
        if not 0 <= lsb <= 127:
            raise ValueError(f"LSB must be between 0 and 127, got {lsb}")
        for slot in (1, 64):
            wire = slot + offset - 1
            if not 0 <= wire <= 127:
                raise ValueError(
                    f"program offset {offset} puts slot {slot} outside a MIDI byte"
                )


class ProgramBank(Enum):
    """One JD-Xi program bank. The member name is the bank letter."""

    A = BankMapping(lsb=64, program_offset=0)
    B = BankMapping(lsb=64, program_offset=64)
    C = BankMapping(lsb=65, program_offset=0)
    D = BankMapping(lsb=65, program_offset=64)
    E = BankMapping(lsb=0, program_offset=0)
    F = BankMapping(lsb=0, program_offset=64)
    G = BankMapping(lsb=1, program_offset=0)
    H = BankMapping(lsb=1, program_offset=64)

    @property
    def lsb(self) -> int:
        return self.value.lsb

    @property
    def program_offset(self) -> int:
        return self.value.program_offset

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
    """
    Bank select and Program Change as they go on the wire.

    The bank carries CC#0 and CC#32 and validates them; ``msb`` and ``lsb``
    read through to it, so callers may keep using all three names.
    """

    bank: Bank
    pc: MidiValue

    def __post_init__(self) -> None:
        object.__setattr__(self, "pc", midi_value(int(self.pc)))

    @property
    def msb(self) -> int:
        """The bank select MSB, sent as CC#0."""
        return self.bank.msb

    @property
    def lsb(self) -> int:
        """The bank select LSB, sent as CC#32."""
        return self.bank.lsb

    def __str__(self) -> str:
        """Return a human-readable wire address."""
        return f"{self.bank} - {self.pc}"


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
    def pc(self) -> int:
        """The 0-based Program Change. Callers must not subtract 1 again."""
        return self.program_number + self.bank.program_offset - 1

    @property
    def midi_address(self) -> MidiProgramAddress:
        """
        The wire address.

        ``pc`` is already 0-based. Callers must not subtract 1 again.
        """
        return MidiProgramAddress(
            bank=Bank(msb=self.MSB, lsb=self.bank.lsb),
            pc=midi_value(self.pc),
        )
