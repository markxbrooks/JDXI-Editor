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

from jdxi_editor.ui.style.editor_style import (
    PANEL_BASE,
    PANEL_MARKER,
    in_panel_ink,
    panel_ink,
    panel_rules,
)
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


def _last_colour(widget) -> str:
    """The colour a stylesheet ends up with (the last declaration wins)."""
    found = re.findall(r'color:\s*"?([^;"]+)"?;', widget.styleSheet())
    return found[-1].strip().lower() if found else ""


def test_a_legend_that_letters_itself_still_follows_the_skin(restore_skin):
    """
    The legends name their own colour, so the panel's sheet never reached
    them: "Parts Select", "OCTAVE" and the part names stayed red on the Juno.
    """
    from jdxi_editor.core.jdxi import JDXi
    from jdxi_editor.ui.windows.jdxi.helpers.button_row import create_button_row
    from picoui.specs.widgets import ButtonSpec

    set_active_skin(REGISTRY.get("juno106"), remember=False)
    parts = QLabel("Parts Select")
    panel_ink(parts, JDXi.UI.Style.PARTS_SELECT)
    octave = QLabel("OCTAVE")
    panel_ink(octave, JDXi.UI.Style.LABEL)
    row, _button = create_button_row(ButtonSpec(label="Digital Synth 1", slot=None))
    part = row.itemAt(0).widget()

    for label in (parts, octave, part):
        assert _last_colour(label) == "#e6e6e6", f"{label.text()!r} is still red"
        assert label.property(PANEL_BASE), "the style as given was not kept"


def test_the_jdxi_skins_are_left_exactly_as_they_were(restore_skin):
    """
    A skin that letters nothing of its own leaves each legend the colour its
    style names -- the part names are a deeper red than the rest, and that
    distinction has to survive.
    """
    from jdxi_editor.core.jdxi import JDXi
    from jdxi_editor.ui.windows.jdxi.helpers.button_row import create_button_row
    from picoui.specs.widgets import ButtonSpec

    set_active_skin(REGISTRY.get("glossy_black"), remember=False)
    parts = QLabel("Parts Select")
    panel_ink(parts, JDXi.UI.Style.PARTS_SELECT)
    row, _button = create_button_row(ButtonSpec(label="Digital Synth 1", slot=None))

    assert _last_colour(parts) == "#d51e35"
    assert _last_colour(row.itemAt(0).widget()) == "#a71920", "the part red changed"
    assert in_panel_ink(JDXi.UI.Style.LABEL) == JDXi.UI.Style.LABEL


def test_the_analog_part_keeps_its_blue(restore_skin):
    """It marks which part is the analog one; it is meaning, not decoration."""
    from jdxi_editor.ui.windows.jdxi.helpers.button_row import create_button_row
    from picoui.specs.widgets import ButtonSpec

    set_active_skin(REGISTRY.get("juno106"), remember=False)
    row, _button = create_button_row(ButtonSpec(label="Analog Synth", slot=None))
    assert _last_colour(row.itemAt(0).widget()) == "#00a0e9"
