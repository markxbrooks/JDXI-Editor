"""
Parts Select container for the instrument faceplate.

The panel is built from one mapping keyed by :class:`EditorType`, so adding a
part means adding a spec and a line to ``PARTS_ORDER`` rather than another
row variable, another connection and another dictionary entry.
"""

from collections.abc import Callable, Mapping

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QLabel, QPushButton, QWidget

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.core.synth.type import JDXiSynth
from jdxi_editor.ui.style.editor_style import (
    panel_heading_background_ink,
    panel_rules,
)
from jdxi_editor.ui.windows.jdxi.editor_type import EditorType
from jdxi_editor.ui.windows.jdxi.helpers.button_row import create_button_row
from picoui.helpers.layout import create_layout_with_items
from picoui.specs.widgets import ButtonSpec

#: An open-the-editor callback per part.
PartsOpenCallbacks = Mapping[str, Callable[[], None]]

#: The parts down the panel, in the order the JD-Xi has them.
PARTS_ORDER: tuple[str, ...] = (
    EditorType.DIGITAL_SYNTH_1,
    EditorType.DIGITAL_SYNTH_2,
    EditorType.DRUM_KIT,
    EditorType.ANALOG_SYNTH,
    EditorType.ARPEGGIATOR,
)

#: The parts that are a synth to select. The arpeggiator opens its editor but
#: is not one of the four parts, so it stays out of the exclusive group.
SYNTH_BY_EDITOR_TYPE: dict[str, JDXiSynth] = {
    EditorType.DIGITAL_SYNTH_1: JDXiSynth.DIGITAL_SYNTH_1,
    EditorType.DIGITAL_SYNTH_2: JDXiSynth.DIGITAL_SYNTH_2,
    EditorType.ANALOG_SYNTH: JDXiSynth.ANALOG_SYNTH,
    EditorType.DRUM_KIT: JDXiSynth.DRUM_KIT,
}

#: The name beside each part's button.
PART_LABELS: dict[str, str] = {
    EditorType.DIGITAL_SYNTH_1: "Digital Synth 1",
    EditorType.DIGITAL_SYNTH_2: "Digital Synth 2",
    EditorType.ANALOG_SYNTH: "Analog Synth",
    EditorType.DRUM_KIT: "Drums",
    EditorType.ARPEGGIATOR: "Arpeggiator",
}


def create_parts_container(
    parts_container: QWidget,
    specs: dict[EditorType, ButtonSpec],
    on_select_synth,
) -> tuple[QWidget, dict[EditorType, QPushButton]]:
    """
    Fill ``parts_container`` with the Parts Select buttons.

    :param specs:
    :param parts_container: The host widget from the faceplate form.
    :param on_select_synth: Called with the :class:`JDXiSynth` a part selects.
    :return: (the container, its buttons keyed by :class:`EditorType`)
    """
    parts_label = QLabel("Parts Select")
    panel_heading_background_ink(parts_label, JDXi.UI.Style.PARTS_SELECT)
    parts_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

    # One active selection among the synth parts. Parented to the container,
    # so it goes when the container does.
    button_group = QButtonGroup(parts_container)
    button_group.setExclusive(True)

    rows = {}
    buttons: dict[EditorType, QPushButton] = {}
    for editor_type in PARTS_ORDER:
        rows[editor_type], buttons[editor_type] = create_button_row(specs[editor_type])
        synth = SYNTH_BY_EDITOR_TYPE.get(editor_type)
        if synth is None:
            continue
        # synth=synth binds this part's synth now; a bare closure would read
        # whatever the loop variable held once the loop had finished.
        buttons[editor_type].clicked.connect(
            lambda _checked=False, synth=synth: on_select_synth(synth)
        )
        button_group.addButton(buttons[editor_type])

    # Fixed rather than the style's: the buttons have to end short of the
    # Program and Tone buttons beside them on every platform
    create_layout_with_items(
        vertical=True,
        parent=parts_container,
        margins=(11, 11, 14, 11),
        spacing=3,
        items=[parts_label, *(rows[editor_type] for editor_type in PARTS_ORDER)],
    )

    parts_container.setStyleSheet(panel_rules())

    return parts_container, buttons


def create_parts_button_specs(
    open_callbacks: PartsOpenCallbacks,
) -> dict[str, ButtonSpec]:
    """
    A button spec per part, taking each one's open-the-editor callback.

    :param open_callbacks: The callback for each :class:`EditorType` in
        :data:`PARTS_ORDER`.
    :return: The specs, keyed by :class:`EditorType`.
    """
    return {
        editor_type: ButtonSpec(
            label=PART_LABELS[editor_type],
            slot=open_callbacks[editor_type],
        )
        for editor_type in PARTS_ORDER
    }
