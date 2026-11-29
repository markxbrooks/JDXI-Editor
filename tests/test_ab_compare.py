"""A/B compare stores two photos of a tone and recalls each as one Undo step."""

import os
import sys
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from unittest.mock import MagicMock

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QApplication, QCheckBox, QVBoxLayout, QWidget

from jdxi_editor.midi.data.digital.partial import DigitalPartial
from jdxi_editor.ui.editors import ab_compare as ab
from jdxi_editor.ui.editors.ab_compare import install_ab_compare
from jdxi_editor.ui.editors.analog.editor import AnalogSynthEditor
from jdxi_editor.ui.editors.digital.editor import DigitalSynthEditor
from jdxi_editor.ui.editors.digital.partial_tools import PartialLink
from jdxi_editor.ui.editors.history import install_edit_history

_APP = QApplication.instance() or QApplication(sys.argv)


class _Param:
    def __init__(self, name):
        self.name = name


class _Control(QWidget):
    valueChanged = Signal(int)

    def __init__(self, history, value):
        super().__init__()
        self.history = history
        self._value = value
        self.previous = value

    def value(self):
        return self._value

    def setValue(self, value):
        new = int(value)
        if new == self._value:
            return
        old = self.previous
        self._value = new
        if not self.signalsBlocked():
            self.history.record(self, old, new)
            self.valueChanged.emit(new)
        self.previous = new


def _editor(tmp_path, monkeypatch, on=True):
    monkeypatch.setattr(ab, "store_dir", lambda: tmp_path)
    editor = QWidget()
    editor.setLayout(QVBoxLayout())
    install_edit_history(editor)
    editor.preset_type = "DIGITAL_SYNTH_1"
    editor.partial_editors = {}
    for number, cutoff in ((1, 64), (2, 64)):
        controls = {_Param("FILTER_CUTOFF"): _Control(editor.history, cutoff)}
        editor.partial_editors[number] = SimpleNamespace(
            all_controls=lambda found=controls: found
        )
    box = QCheckBox(editor)
    box.setChecked(on)
    editor.partials_panel = SimpleNamespace(
        switches={DigitalPartial(1): SimpleNamespace(enable_check=box)}
    )
    editor.partial_link = PartialLink(editor)
    session = install_ab_compare(editor)
    return editor, session


def _cutoff(editor, partial):
    found = editor.partial_editors[partial].all_controls()
    return next(
        widget for param, widget in found.items() if param.name == "FILTER_CUTOFF"
    )


def test_a_recall_is_one_step_and_undo_puts_the_tone_back(tmp_path, monkeypatch):
    editor, session = _editor(tmp_path, monkeypatch)
    _cutoff(editor, 1).setValue(90)
    assert session.capture("A")
    _cutoff(editor, 1).setValue(20)
    assert session.recall("A")
    assert _cutoff(editor, 1).value() == 90
    assert editor.history.undo()
    assert _cutoff(editor, 1).value() == 20
    assert session.modified


def test_switch_moves_between_the_two_photos(tmp_path, monkeypatch):
    editor, session = _editor(tmp_path, monkeypatch)
    _cutoff(editor, 1).setValue(10)
    session.capture("A")
    _cutoff(editor, 1).setValue(80)
    session.capture("B")
    assert session.switch(confirm_context=lambda _photo: True)
    assert _cutoff(editor, 1).value() == 10
    assert session.switch(confirm_context=lambda _photo: True)
    assert _cutoff(editor, 1).value() == 80


def test_link_does_not_copy_one_partial_onto_the_other(tmp_path, monkeypatch):
    editor, session = _editor(tmp_path, monkeypatch)
    _cutoff(editor, 1).setValue(10)
    _cutoff(editor, 2).setValue(80)
    session.capture("A")
    editor.partial_link.enabled = True
    _cutoff(editor, 1).setValue(40)
    assert _cutoff(editor, 2).value() == 40  # the link copied it
    session.recall("A")
    assert _cutoff(editor, 1).value() == 10
    assert _cutoff(editor, 2).value() == 80


def test_a_program_change_asks_before_the_recall(tmp_path, monkeypatch):
    editor, session = _editor(tmp_path, monkeypatch)
    _cutoff(editor, 1).setValue(90)
    session.capture("A")
    _cutoff(editor, 1).setValue(20)
    session.note_program_change()
    assert session.recall("A", confirm_context=lambda _photo: False) is False
    assert _cutoff(editor, 1).value() == 20
    assert session.recall("A", confirm_context=lambda _photo: True)
    assert _cutoff(editor, 1).value() == 90


def test_photos_come_back_from_disk(tmp_path, monkeypatch):
    editor, session = _editor(tmp_path, monkeypatch)
    _cutoff(editor, 1).setValue(33)
    session.capture("B")
    session.selected = "B"
    again = ab.ABSession(editor, "digital_1")
    assert again.slots["A"] is None
    assert again.slots["B"].values["p1:FILTER_CUTOFF"] == 33
    assert again.slots["B"].epoch is None


def test_the_digital_and_analog_editors_offer_ab(tmp_path, monkeypatch):
    monkeypatch.setattr(ab, "store_dir", lambda: tmp_path)
    helper, presets = MagicMock(), MagicMock()
    for editor in (
        DigitalSynthEditor(midi_helper=helper, preset_helper=presets, synth_number=1),
        AnalogSynthEditor(midi_helper=helper, preset_helper=presets),
    ):
        for name in ("abA", "abB", "abCapture", "abSwitch"):
            assert editor.findChild(QWidget, name) is not None, name
        editor.close()
