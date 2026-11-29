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
    PANEL_HEADING_BASE,
    PANEL_MARKER,
    in_panel_heading_background_ink,
    in_panel_ink,
    panel_heading_background_ink,
    panel_ink,
    panel_rules,
)
from jdxi_editor.ui.style.rack_skin import REGISTRY, active_skin, set_active_skin
from jdxi_editor.ui.windows.jdxi.containers.sliders import add_slider_container

#: The slot the faceplate gives the slider bank (SliderContainerDimensions)
PANEL_SLOT = 360


#: Widgets built by the tests, kept alive: a label in an unparented layout is
#: collected the moment the call returns, and Qt then raises on it.
_KEEP = []


def _label_of(row_and_button) -> QLabel:
    """The label of a button row, with the row given an owner first."""
    row, _button = row_and_button
    owner = QWidget()
    owner.setLayout(row)
    _KEEP.append(owner)
    return next(
        owner.layout().itemAt(i).widget()
        for i in range(owner.layout().count())
        if isinstance(owner.layout().itemAt(i).widget(), QLabel)
    )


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
    """
    The text colour a stylesheet ends up with (the last declaration wins).

    The lookbehind keeps ``background-color`` out of it: a heading declares
    both, and the background comes last.
    """
    found = re.findall(r'(?<![-\w])color:\s*"?([^;"]+)"?;', widget.styleSheet())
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
    part = _label_of(create_button_row(ButtonSpec(label="Digital Synth 1", slot=None)))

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
    part = _label_of(create_button_row(ButtonSpec(label="Digital Synth 1", slot=None)))

    assert _last_colour(parts) == "#d51e35"
    assert _last_colour(part) == "#a71920", "the part red changed"
    assert in_panel_ink(JDXi.UI.Style.LABEL) == JDXi.UI.Style.LABEL


def test_the_analog_part_keeps_its_blue(restore_skin):
    """It marks which part is the analog one; it is meaning, not decoration."""
    from jdxi_editor.ui.windows.jdxi.helpers.button_row import create_button_row
    from picoui.specs.widgets import ButtonSpec

    set_active_skin(REGISTRY.get("juno106"), remember=False)
    assert (
        _last_colour(
            _label_of(create_button_row(ButtonSpec(label="Analog Synth", slot=None)))
        )
        == "#00a0e9"
    )


def _background(widget) -> str:
    """The background a stylesheet ends up with."""
    found = re.search(
        r"background-color:\s*([^;]+);", (widget.styleSheet() or "").replace("\n", " ")
    )
    return found.group(1).strip().lower() if found else ""


def _faceplate_labels():
    """The slider bank and the octave/arpeggio grid, as the panel builds them."""
    from unittest.mock import Mock

    from jdxi_editor.ui.windows.jdxi.containers.arpeggiator import (
        add_octave_and_arp_buttons,
    )
    from jdxi_editor.ui.windows.jdxi.containers.sliders import add_slider_container

    bank = QWidget()
    bank.setFixedSize(PANEL_SLOT, 140)
    add_slider_container(bank, Mock())
    arp = QWidget()
    add_octave_and_arp_buttons(arp, lambda _n: None)
    _KEEP.extend((bank, arp))  # the labels die with them
    found = {l.text(): l for l in bank.findChildren(QLabel) if l.text()}
    found.update({l.text(): l for l in arp.findChildren(QLabel) if l.text()})
    return found


def test_a_section_name_sits_on_the_junos_red_bar(restore_skin):
    """The 106 names each section in white reversed out of the red bar."""
    set_active_skin(REGISTRY.get("juno106"), remember=False)
    labels = _faceplate_labels()

    for name in ("Effects", "OCTAVE", "ARPEGGIO"):
        heading = labels[name]
        assert _background(heading) == "#d4202a", f"{name!r} has no bar"
        assert _last_colour(heading) == "#e6e6e6", f"{name!r} is not reversed out"


def test_the_bar_is_the_junos_own_red(restore_skin):
    """Sampled from the machine, and the same red as the rule along the top."""
    juno = REGISTRY.get("juno106")
    assert juno.panel_heading_background == juno.red_bar


def test_only_the_section_names_take_a_bar(restore_skin):
    """A control's own legend is printed on the panel, not on the bar."""
    set_active_skin(REGISTRY.get("juno106"), remember=False)
    labels = _faceplate_labels()

    for name in ("Down", "Up", "Key Hold", "Cutoff", "Reson.", "Reverb"):
        assert _background(labels[name]) == "", f"{name!r} should not be on a bar"


def test_a_skin_without_a_bar_is_left_alone(restore_skin):
    """The JD-Xi prints its headings straight on the panel, as it always did."""
    set_active_skin(REGISTRY.get("glossy_black"), remember=False)
    labels = _faceplate_labels()

    for name in ("Effects", "OCTAVE", "Down", "Cutoff"):
        assert _background(labels[name]) == "", f"{name!r} gained a bar"
    from jdxi_editor.core.jdxi import JDXi

    assert in_panel_heading_background_ink(JDXi.UI.Style.LABEL) == JDXi.UI.Style.LABEL


def test_a_heading_follows_a_change_of_skin(restore_skin):
    """The bar is put on and taken off again as the skin changes."""
    from jdxi_editor.core.jdxi import JDXi

    set_active_skin(REGISTRY.get("juno106"), remember=False)
    heading = QLabel("OCTAVE")
    panel_heading_background_ink(heading, JDXi.UI.Style.LABEL)
    assert heading.property(PANEL_HEADING_BASE) == JDXi.UI.Style.LABEL
    assert _background(heading) == "#d4202a"

    set_active_skin(REGISTRY.get("glossy_black"), remember=False)
    assert _background(heading) == "", "the bar outlived the Juno"
    set_active_skin(REGISTRY.get("juno106"), remember=False)
    assert _background(heading) == "#d4202a"
    heading.deleteLater()


def _effects_labels():
    """Vocoder and Effects, as the faceplate builds them."""
    from jdxi_editor.ui.windows.jdxi.containers.effects import add_effects_container

    fx = QWidget()
    add_effects_container(fx, lambda: None, lambda: None)
    _KEEP.append(fx)
    return {l.text(): l for l in fx.findChildren(QLabel) if l.text()}


def test_vocoder_and_effects_sit_on_the_junos_blue_bar(restore_skin):
    """
    The 106's blue bar carries BANK and PATCH NUMBER -- the part of the panel
    that is not the synth's parameters, which is where these two sit here.
    """
    set_active_skin(REGISTRY.get("juno106"), remember=False)
    labels = _effects_labels()

    for name in ("Vocoder", "Effects"):
        assert (
            _background(labels[name]) == "#2f6fbe"
        ), f"{name!r} is not on the blue bar"
        assert _last_colour(labels[name]) == "#e6e6e6", f"{name!r} is not reversed out"


def test_the_blue_bar_is_the_junos_own(restore_skin):
    juno = REGISTRY.get("juno106")
    assert juno.panel_heading_background_alt == juno.blue_bar
    assert juno.panel_heading_background_alt != juno.panel_heading_background


def test_the_two_bars_are_kept_apart(restore_skin):
    """
    There are two labels reading "Effects": the button that opens the editor,
    and the name of the slider section. They belong on different bars.
    """
    set_active_skin(REGISTRY.get("juno106"), remember=False)
    button = _effects_labels()["Effects"]
    section = _faceplate_labels()["Effects"]

    assert _background(button) == "#2f6fbe"
    assert _background(section) == "#d4202a"


def test_the_parts_keep_the_first_bar_rule(restore_skin):
    """A part is not a section: it is lettered, not barred."""
    set_active_skin(REGISTRY.get("juno106"), remember=False)
    from picoui.specs.widgets import ButtonSpec

    from jdxi_editor.ui.windows.jdxi.helpers.button_row import create_button_row

    part = _label_of(create_button_row(ButtonSpec(label="Drums", slot=None)))
    assert _background(part) == "", "a part should not be on a bar"
    assert _last_colour(part) == "#e6e6e6"


def test_a_skin_without_bars_leaves_vocoder_alone(restore_skin):
    set_active_skin(REGISTRY.get("glossy_black"), remember=False)
    labels = _effects_labels()

    for name in ("Vocoder", "Effects"):
        assert _background(labels[name]) == "", f"{name!r} gained a bar"
    assert _last_colour(labels["Vocoder"]) == "#a71920"


def test_a_blue_heading_follows_a_change_of_skin(restore_skin):
    from jdxi_editor.core.jdxi import JDXi

    set_active_skin(REGISTRY.get("juno106"), remember=False)
    heading = QLabel("Vocoder")
    panel_heading_background_ink(heading, JDXi.UI.Style.LABEL_SYNTH_PART, alt=True)
    assert _background(heading) == "#2f6fbe"

    set_active_skin(REGISTRY.get("glossy_black"), remember=False)
    assert _background(heading) == "", "the bar outlived the Juno"
    set_active_skin(REGISTRY.get("juno106"), remember=False)
    assert _background(heading) == "#2f6fbe", "it came back on the wrong bar"
    heading.deleteLater()
