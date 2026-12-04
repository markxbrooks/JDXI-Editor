from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QLabel, QVBoxLayout, QWidget

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.core.synth.type import JDXiSynth
from jdxi_editor.ui.windows.jdxi.editor_type import EditorType
from jdxi_editor.ui.windows.jdxi.helpers.button_row import create_button_row
from picoui.helpers.layout import create_layout_with_items
from picoui.specs.widgets import ButtonSpec
from jdxi_editor.ui.style.editor_style import (
    panel_heading_background_ink,
    panel_rules,
)


def create_parts_container(
        parts_container: QWidget,
        on_open_d1,
        on_open_d2,
        on_open_drums,
        on_open_analog,
        on_open_arp,
        on_select_synth,
):
    """Fill ``parts_container`` with the Parts Select buttons"""

    # Fixed rather than the style's: the buttons have to end short of the
    # Program and Tone buttons beside them on every platform

    parts_label = QLabel("Parts Select")
    panel_heading_background_ink(parts_label, JDXi.UI.Style.PARTS_SELECT)
    parts_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

    digital1_row, digital1_button = create_button_row(
        ButtonSpec(label="Digital Synth 1", slot=on_open_d1)
    )
    digital2_row, digital2_button = create_button_row(
        ButtonSpec(label="Digital Synth 2", slot=on_open_d2)
    )
    drums_row, drums_button = create_button_row(
        ButtonSpec(label="Drums", slot=on_open_drums)
    )
    analog_row, analog_button = create_button_row(
        ButtonSpec(label="Analog Synth", slot=on_open_analog)
    )
    arp_row, arp_button = create_button_row(
        ButtonSpec(label="Arpeggiator", slot=on_open_arp)
    )

    # Connect buttons to synth selector
    analog_button.clicked.connect(lambda: on_select_synth(JDXiSynth.ANALOG_SYNTH))
    digital1_button.clicked.connect(lambda: on_select_synth(JDXiSynth.DIGITAL_SYNTH_1))
    digital2_button.clicked.connect(lambda: on_select_synth(JDXiSynth.DIGITAL_SYNTH_2))
    drums_button.clicked.connect(lambda: on_select_synth(JDXiSynth.DRUM_KIT))

    # Button group ensures one active selection
    button_group = QButtonGroup(parts_container)
    for b in [digital1_button, digital2_button, analog_button, drums_button]:
        button_group.addButton(b)
    button_group.setExclusive(True)

    _parts_layout = create_layout_with_items(vertical=True,
                                             parent=parts_container,
                                             margins=(11, 11, 14, 11),
                                             spacing=3,
                                             items=[parts_label,
                                                    digital1_row,
                                                    digital2_row,
                                                    drums_row,
                                                    analog_row,
                                                    arp_row])

    parts_container.setStyleSheet(panel_rules())

    return parts_container, {
        EditorType.DIGITAL_SYNTH_1: digital1_button,
        EditorType.DIGITAL_SYNTH_2: digital2_button,
        EditorType.ANALOG_SYNTH: analog_button,
        EditorType.DRUM_KIT: drums_button,
        EditorType.ARPEGGIATOR: arp_button,
    }
