"""
A freshly chosen effect type has to be audible.

Choosing a type tells the JD-Xi which effect to use and nothing else: it
loads no settings of its own, so on a program whose effect was never set
every parameter of the new type reads 0 -- balance fully dry, depth and
level nothing -- and the effect makes no sound at all. The user hears no
change and concludes the editor is broken.

Only the controls that still read 0 are given a value, only when the user
chose the type, and the whole burst is one Undo step.
"""

import os
import sys
from unittest.mock import Mock

sys.path.insert(0, os.path.abspath("."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

_APP = QApplication.instance() or QApplication([])

from jdxi_editor.midi.data.parameter.effects.effects import Effect2Param
from jdxi_editor.ui.editors.effects.common import EffectsCommonEditor
from jdxi_editor.ui.editors.effects.data import EffectsData


def _editor(sent: list) -> EffectsCommonEditor:
    helper = Mock()
    helper.midi_sysex_json = Mock()
    helper.send_midi_message = Mock(side_effect=lambda m: sent.append(m) or True)
    return EffectsCommonEditor(midi_helper=helper, preset_helper=Mock())


@pytest.fixture
def sent():
    return []


@pytest.fixture
def editor(sent):
    built = _editor(sent)
    yield built
    built.close()


def test_opening_the_editor_sends_nothing(sent):
    """Building it sets each stack to its page; that is not a user's choice."""
    built = _editor(sent)
    try:
        assert sent == [], f"{len(sent)} messages sent just by opening the editor"
    finally:
        built.close()


def test_a_type_the_jdxi_reports_sends_nothing(editor, sent):
    """Otherwise the editor writes over the sound the instrument just described."""
    sent.clear()
    editor.update_efx1_labels(3, quiet=True)
    editor.update_efx2_labels(6, quiet=True)
    assert sent == [], "a reported type was echoed back to the JD-Xi"


def test_choosing_a_type_makes_it_audible(editor, sent):
    sent.clear()
    given = editor._start_effect_type("EFX2", 1)  # Flanger
    assert given == len(EffectsData.type_starting_values[("EFX2", 1)])
    assert len(sent) == given, "the starting values did not reach the JD-Xi"


def test_a_type_already_dialled_in_is_left_alone(editor, sent):
    """Only a control still reading 0 is given a value."""
    editor._start_effect_type("EFX2", 1)
    sent.clear()
    again = editor._start_effect_type("EFX2", 1)
    assert again == 0
    assert sent == [], "the user's own settings were overwritten"


def test_thru_is_given_nothing(editor, sent):
    sent.clear()
    assert editor._start_effect_type("EFX1", 0) == 0
    assert sent == []


def test_the_burst_is_one_undo_step(editor):
    """Picking "Flanger" should not take four presses of Undo to take back."""
    before = len(editor.history._undo)
    given = editor._start_effect_type("EFX2", 1)
    steps = editor.history._undo
    assert len(steps) == before + 1, "the starting values are separate Undo steps"
    assert len(steps[-1].changes) == given


def test_a_control_moved_by_hand_is_recorded(editor):
    """
    The Effects editor overrode _on_parameter_changed and left out the
    recording the base does, so nothing here was an Undo step at all.
    """
    before = len(editor.history._undo)
    editor.controls[Effect2Param.EFX2_PARAM_8_FLANGER_LEVEL].setValue(33)
    assert len(editor.history._undo) == before + 1
    assert editor.history.can_undo()


@pytest.mark.parametrize("key", sorted(EffectsData.type_starting_values))
def test_every_starting_value_names_a_control_of_that_type(editor, key):
    """A typo here is silent: the value is simply never applied."""
    block, effect_type = key
    builder = (
        editor._build_effect1_layout_spec_for_type
        if block == "EFX1"
        else editor._build_effect2_layout_spec_for_type
    )
    spec = builder(effect_type)
    labels = {
        group.label
        for group in list(spec.sliders or []) + list(spec.switches or [])
        if getattr(group, "label", None)
    }
    unknown = set(EffectsData.type_starting_values[key]) - labels
    assert not unknown, f"{block} type {effect_type} has no control called {unknown}"
