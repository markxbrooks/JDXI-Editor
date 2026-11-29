"""Digital partial tools: link, copy, paste, swap, randomize, and the PCM browser.

Each action is one Undo step. A partial that is off is not linked. The
oscillator's identity is not linked. A little randomization leaves the
waveform alone; much may change it.
"""

import os
import sys
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from unittest.mock import MagicMock

from PySide6.QtCore import QSettings, Signal
from PySide6.QtWidgets import QApplication, QCheckBox, QVBoxLayout, QWidget

from jdxi_editor.midi.data.digital.partial import DigitalPartial
from jdxi_editor.ui.editors.digital.editor import DigitalSynthEditor
from jdxi_editor.ui.editors.digital.partial_tools import (
    PartialLink,
    copy,
    paste,
    randomize,
    swap,
)
from jdxi_editor.ui.editors.digital.wave_browser import (
    FAMILIES,
    WaveBrowser,
    family_of,
    matches,
)
from jdxi_editor.ui.editors.history import install_edit_history

_APP = QApplication.instance() or QApplication(sys.argv)


class _Param:
    def __init__(self, name, lo=0, hi=127):
        self.name = name
        self._lo, self._hi = lo, hi

    def get_display_value(self):
        return self._lo, self._hi


class _Control(QWidget):
    valueChanged = Signal(int)

    def __init__(self, history, value, lo=0, hi=127):
        super().__init__()
        self.history = history
        self._value = value
        self.previous = value
        self.lo, self.hi = lo, hi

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


def _tone(on=None):
    """Three partials with a cutoff, a level and a waveform."""
    editor = QWidget()
    editor.setLayout(QVBoxLayout())
    install_edit_history(editor)
    editor.synth_number = 1
    editor.partial_editors = {}
    names = (
        ("FILTER_CUTOFF", 0, 127, 64),
        ("AMP_LEVEL", 0, 127, 100),
        ("OSC_WAVEFORM", 0, 7, 0),
    )
    for number in (1, 2, 3):
        controls = {}
        for name, lo, hi, value in names:
            param = _Param(name, lo, hi)
            controls[param] = _Control(editor.history, value, lo, hi)
        editor.partial_editors[number] = SimpleNamespace(
            all_controls=lambda found=controls: found, partial_number=number
        )
    switches = {}
    for number, enabled in (on or {}).items():
        box = QCheckBox()
        box.setChecked(enabled)
        switches[DigitalPartial(number)] = SimpleNamespace(enable_check=box)
    editor.partials_panel = SimpleNamespace(switches=switches)
    editor.partial_link = PartialLink(editor)
    return editor


def test_the_families_cover_every_wave_once():
    seen = []
    for numbers in FAMILIES.values():
        seen.extend(numbers)
    assert sorted(seen) == list(range(1, 161))
    assert family_of(1) == "Synth & Lead"
    assert family_of(82) == "Synth & Lead"
    assert family_of(160) == "Ethnic"
    assert matches(1, "calc saw")
    assert matches(12, "1")
    assert not matches(12, "999")


def test_copy_paste_and_swap_are_one_step_each():
    editor = _tone()
    first = editor.partial_editors[1].all_controls()
    cutoff = next(
        widget for param, widget in first.items() if param.name == "FILTER_CUTOFF"
    )
    cutoff.setValue(90)
    copy(editor, 1, "FILTER")
    cutoff.setValue(20)
    assert paste(editor, 2) >= 1
    other = editor.partial_editors[2].all_controls()
    pasted = next(widget for param, widget in other.items() if param.name == "FILTER_CUTOFF")
    assert pasted.value() == 90
    assert editor.history.undo()
    assert pasted.value() == 64  # the paste, and only the paste, comes back
    assert cutoff.value() == 20

    swap(editor, 1, 2, "FILTER")
    assert cutoff.value() == 64 and pasted.value() == 20
    assert editor.history.undo()
    assert cutoff.value() == 20 and pasted.value() == 64


def test_link_follows_the_partials_that_are_on_and_not_the_waveform():
    editor = _tone(on={3: False})
    editor.partial_link.enabled = True

    def control(partial, name):
        found = editor.partial_editors[partial].all_controls()
        return next(widget for param, widget in found.items() if param.name == name)

    control(1, "FILTER_CUTOFF").setValue(80)
    assert control(2, "FILTER_CUTOFF").value() == 80
    assert control(3, "FILTER_CUTOFF").value() == 64  # partial 3 is off
    assert editor.history.undo()
    assert control(1, "FILTER_CUTOFF").value() == 64
    assert control(2, "FILTER_CUTOFF").value() == 64

    control(1, "OSC_WAVEFORM").setValue(4)
    assert control(2, "OSC_WAVEFORM").value() == 0


def test_randomize_is_one_step_and_a_little_leaves_the_waveform():
    editor = _tone()

    def waveform(partial):
        found = editor.partial_editors[partial].all_controls()
        return next(
            widget for param, widget in found.items() if param.name == "OSC_WAVEFORM"
        )

    class _High:
        def randint(self, lo, hi):
            return hi

        def uniform(self, _low, high):
            return high

    before = waveform(1).value()
    changed = randomize(editor, "partial", "little", partial=1, rng=_High())
    assert changed > 0
    assert waveform(1).value() == before
    assert editor.history.undo()
    levels = editor.partial_editors[1].all_controls()
    level = next(
        widget for param, widget in levels.items() if param.name == "AMP_LEVEL"
    )
    assert level.value() == 100

    randomize(editor, "section", "much", partial=1, section="OSC", rng=_High())
    assert waveform(1).value() != before
    assert editor.history.undo()
    assert waveform(1).value() == before


def test_ok_on_the_wave_browser_is_one_step_and_cancel_puts_it_back(tmp_path):
    editor = QWidget()
    install_edit_history(editor)
    wave = _Control(editor.history, 1)
    settings = QSettings(str(tmp_path / "pcm.ini"), QSettings.Format.IniFormat)
    browser = WaveBrowser(wave, history=editor.history, settings=settings)
    browser.waves.setCurrentRow(4)
    chosen = browser.current_number()
    assert chosen not in (None, 1)
    browser.accept()
    assert wave.value() == chosen
    assert editor.history.undo()
    assert wave.value() == 1

    browser = WaveBrowser(wave, history=editor.history, settings=settings)
    browser.waves.setCurrentRow(6)
    browser.reject()
    assert wave.value() == 1
    assert not editor.history.can_undo()
    browser.close()


def test_the_digital_editor_offers_the_partial_tools():
    editor = DigitalSynthEditor(
        midi_helper=MagicMock(), preset_helper=MagicMock(), synth_number=1
    )
    assert editor.partial_link is not None
    for name in (
        "partialSection",
        "swapPartial",
        "linkPartials",
        "randomizeTone",
        "browsePcm",
    ):
        assert editor.findChild(QWidget, name) is not None, name
    editor.close()
