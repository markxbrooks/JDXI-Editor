"""JD-Xi program banks A–H map to MSB 85 and a 0-based Program Change."""

import pytest

from jdxi_editor.midi.program.address import ProgramAddress, ProgramBank
from jdxi_editor.ui.editors.helpers.program import calculate_midi_values

# letter, catalogue slot, (msb, lsb, wire program)
BANKS = [
    ("A", 1, (85, 64, 0)),
    ("B", 1, (85, 64, 64)),
    ("C", 1, (85, 65, 0)),
    ("D", 64, (85, 65, 127)),
    ("E", 1, (85, 0, 0)),
    ("F", 1, (85, 0, 64)),
    ("G", 1, (85, 1, 0)),
    ("H", 64, (85, 1, 127)),
]


@pytest.mark.parametrize("letter,number,expected", BANKS)
def test_bank_wire_address(letter, number, expected):
    address = ProgramAddress(bank=ProgramBank.from_label(letter), program_number=number)
    wire = address.midi_address
    assert (wire.msb, wire.lsb, wire.pc) == expected
    assert calculate_midi_values(letter, number) == expected


def test_first_program_wrapper_matches_the_address():
    assert calculate_midi_values("A", 1) == (85, 64, 0)


def test_unknown_letter_raises():
    with pytest.raises(ValueError):
        ProgramBank.from_label("Z")
    with pytest.raises(ValueError):
        calculate_midi_values("Z", 1)


@pytest.mark.parametrize("number", [0, 65, True])
def test_program_number_out_of_range_raises(number):
    with pytest.raises(ValueError):
        ProgramAddress(bank=ProgramBank.A, program_number=number)
