"""
Only the JD-Xi's own tone banks reach the instrument.

With "Use SoundFont List" on, the preset list describes the .sf2 FluidSynth
plays: its entries carry GM banks (MSB 0, LSB 0) and a GM program number.
Sent to a JD-Xi those select a bank it does not have, and the instrument
answers with an error -- seen on the wire as:

    Control  Bank Select        0
    Control  Bank Select (fine) 0
    Program  35

where the JD-Xi's own "Picked Bass" (digital preset 159) is 95 / 65 / pc 31.
"""

import os
import sys
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath("."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

_APP = QApplication.instance() or QApplication([])

from jdxi_editor.midi.bank import Bank
from jdxi_editor.midi.program.address import MidiProgramAddress
from jdxi_editor.ui.editors.helpers.preset import preset_to_jdxi_bank_pc
from jdxi_editor.ui.preset.helper import JDXI_TONE_BANK_MSB, JDXiPresetHelper


@pytest.fixture
def helper():
    midi = MagicMock()
    # presets is required; the guard never consults it
    return JDXiPresetHelper(midi_helper=midi, presets=[]), midi


@pytest.mark.parametrize("msb", [95, 95.0, 94, 94.0, "86", 86])
def test_the_jdxi_own_banks_are_sent(helper, msb):
    """Digital (95), analog (94) and drums (86), as floats or strings."""
    preset_helper, midi = helper
    preset_helper.send_program_change(0, msb, 64, 1)
    assert midi.send_program_address.called


@pytest.mark.parametrize("msb", [0, 0.0, "0", 1, 127, None, "", "nonsense"])
def test_banks_the_jdxi_does_not_have_are_refused(helper, msb):
    """A GM bank, or anything unparseable, must not reach the instrument."""
    preset_helper, midi = helper
    preset_helper.send_program_change(0, msb, 0, 36)
    assert not midi.send_program_address.called


def test_picked_bass_still_goes_out_correctly(helper):
    """
    The case from the bug report, with the JD-Xi's own values.

    Digital preset 159 is msb 95, lsb 65, pc 31; presets past 128 move to
    LSB 65 and the wire program is 0-based, so 31 -> 30.
    """
    preset_helper, midi = helper
    preset_helper.send_program_change(0, 95, 65, 31)
    midi.send_program_address.assert_called_once_with(
        0, MidiProgramAddress(bank=Bank(msb=95, lsb=65), pc=30)
    )


@pytest.mark.parametrize("msb", [95, 95.0, "95"])
def test_a_bank_written_as_text_or_a_float_goes_out_as_a_number(helper, msb):
    """Preset rows carry these as floats and strings; only numbers go on the wire."""
    preset_helper, midi = helper
    preset_helper.send_program_change(0, msb, 64, 1)
    midi.send_program_address.assert_called_once_with(
        0, MidiProgramAddress(bank=Bank(msb=95, lsb=64), pc=0)
    )


def test_the_guard_matches_the_preset_data():
    """
    Every bank in the shipped tone lists is one the guard allows.

    If a new tone bank is ever added to the preset data, this fails rather
    than the instrument silently refusing to change tone.
    """
    import json
    from pathlib import Path

    found = set()
    for path in Path("jdxi_editor/data/presets/jdxi").glob("*.json"):
        catalogue = json.loads(path.read_text(encoding="utf-8"))
        found.update(int(bank["msb"]) for bank in catalogue["banks"])
    assert found, "no banks found in the preset data; has it moved?"
    assert found <= set(JDXI_TONE_BANK_MSB), f"unguarded banks: {found - set(JDXI_TONE_BANK_MSB)}"


def test_the_conversion_leaves_a_gm_bank_alone():
    """preset_to_jdxi_bank_pc does not translate a GM bank, which is why the guard is needed."""
    assert preset_to_jdxi_bank_pc(0, 0, 36) == MidiProgramAddress(
        bank=Bank(msb=0, lsb=0), pc=35
    )
