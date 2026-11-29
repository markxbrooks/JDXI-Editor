"""
The faceplate's legends: whose colour they take, and that they fit.

The panel used to letter everything in the JD-Xi's red whatever skin was
chosen, because the colour was written into the stylesheet rather than taken
from the skin; and the bank of ten sliders asked for about twice the width
the faceplate gives it, so the names at the right lost their last letter.
"""

import os
import re
import sys
from unittest.mock import Mock

sys.path.insert(0, os.path.abspath("."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QLabel, QSlider, QWidget

_APP = QApplication.instance() or QApplication([])

from jdxi_editor.ui.style.editor_style import PANEL_MARKER, panel_rules
from jdxi_editor.ui.style.rack_skin import REGISTRY, active_skin, set_active_skin
from jdxi_editor.ui.windows.jdxi.containers.sliders import add_slider_container

#: The slot the faceplate gives the slider bank (SliderContainerDimensions)
PANEL_SLOT = 360


def _ink(sheet: str) -> str:
    """The colour the faceplate's labels are lettered in."""
    return re.search(r"QMainWindow[^}]*color:\s*([^;]+);", sheet).group(1).strip()


@pytest.fixture
def restore_skin():
    """Put the chosen skin back: it is global, and other tests read it."""
    before = active_skin()
    yield
    set_active_skin(before, remember=False)


def test_each_skin_letters_the_panel_in_its_own_ink(restore_skin):
    set_active_skin(REGISTRY.get("glossy_black"), remember=False)
    assert _ink(panel_rules()).lower() == "#d51e35", "the JD-Xi lost its red"
    set_active_skin(REGISTRY.get("juno106"), remember=False)
    juno = _ink(panel_rules()).lower()
    assert juno != "#d51e35", "the Juno is still lettered in the JD-Xi's red"
    assert juno == "#e6e6e6"


def test_changing_skin_reletters_a_panel_already_on_screen(restore_skin):
    """The faceplate's sheets are set on the widgets, so they are rebuilt."""
    set_active_skin(REGISTRY.get("glossy_black"), remember=False)
    panel = QWidget()
    QLabel("OCTAVE", panel)
    panel.setStyleSheet(panel_rules())
    assert PANEL_MARKER in panel.styleSheet()

    set_active_skin(REGISTRY.get("juno106"), remember=False)
    assert _ink(panel.styleSheet()).lower() == "#e6e6e6"
    set_active_skin(REGISTRY.get("glossy_black"), remember=False)
    assert _ink(panel.styleSheet()).lower() == "#d51e35"
    panel.deleteLater()


def test_every_slider_name_fits_the_faceplate():
    """ "Reverb" used to read as "Rever": the bank overflowed its slot."""
    host = QWidget()
    host.setFixedSize(PANEL_SLOT, 140)
    add_slider_container(host, Mock())
    host.show()
    QApplication.processEvents()

    shown = [lab for lab in host.findChildren(QLabel) if lab.isVisible() and lab.text()]
    assert len(host.findChildren(QSlider)) == 10
    for lab in shown:
        need = lab.fontMetrics().horizontalAdvance(lab.text())
        right = lab.mapTo(host, lab.rect().topRight()).x()
        assert lab.width() >= need, f"{lab.text()!r} is narrower than its text"
        assert right <= host.width(), f"{lab.text()!r} runs past the faceplate"

    names = {lab.text() for lab in shown}
    assert {"Cutoff", "Reson.", "Reverb", "Delay"} <= names, "a name was dropped"
    host.deleteLater()


def test_a_slider_keeps_its_label_widget():
    """
    ControlChangeSlider replaced the QLabel with the name it was given, so
    the panel's sliders raised AttributeError the moment one was disabled.
    """
    from jdxi_editor.ui.widgets.midi.slider.filter.cutoff import FilterCutoffSlider

    slider = FilterCutoffSlider(Mock(), label="Cutoff")
    assert isinstance(slider.label, QLabel)
    assert slider.label_text == "Cutoff"
    slider.setEnabled(False)  # raised AttributeError on a str
    slider.setEnabled(True)
    slider.deleteLater()
