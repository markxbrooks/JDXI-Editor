from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QWidget, QLayout

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.ui.widgets.editor.helper import create_layout_with_items
from jdxi_editor.ui.style.editor_style import panel_rules
from jdxi_editor.ui.windows.jdxi.containers.program import create_program_buttons_row
from picoui.specs.widgets import ButtonSpec
from picoui.widget.helper import create_button_from_spec


def add_tone_program_container(program_container: QWidget,
                               label_text: str,
                               down_button_spec: ButtonSpec,
                               up_button_spec: ButtonSpec):
    """add the program buttons to ``program_container``"""

    program_label = create_tone_program_label(label_text)

    program_label_layout = create_layout_with_items(vertical=False, spacing=1, items=[program_label])

    program_row, program_down_button, program_up_button = create_program_buttons_row()
    program_layout = create_layout_with_items(vertical=False, spacing=3, items=[program_row])

    _program_container_layout = create_layout_with_items(vertical=True,
                                                         parent=program_container,
                                                         spacing=4,
                                                         items=[program_label_layout, program_layout])

    program_row, program_down_button, program_up_button = create_tone_program_buttons_row(down_button_spec,
                                                                                 up_button_spec)

    return program_down_button, program_up_button


def create_tone_program_label(label_text: str) -> QLabel:
    tone_label = QLabel(label_text)
    tone_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    tone_label.setStyleSheet(panel_rules())
    return tone_label


def build_tone_program_button_spec(label: str, tooltip: str) -> ButtonSpec:
    return ButtonSpec(label=label, tooltip=tooltip, size=25,
                      style=JDXi.UI.Style.BUTTON_ROUND_SMALL)


def create_tone_program_buttons_row(down_button_spec, up_button_spec) -> tuple[QLayout, QPushButton, QPushButton]:
    """create_tone_program_buttons_row"""
    # Create navigation buttons
    up_button = create_button_from_spec(up_button_spec)
    down_button = create_button_from_spec(down_button_spec)

    # --- Button layout
    button_layout = create_layout_with_items(items=[down_button, up_button],
                                             start_stretch=True,
                                             end_stretch=True)
    return button_layout, down_button, up_button