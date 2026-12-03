from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QWidget

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.ui.widgets.editor.helper import create_layout_with_items
from jdxi_editor.ui.style.editor_style import panel_rules


def add_tone_container(
        tone_container: QWidget, create_tone_buttons_horizontal_layout, previous_tone, next_tone
):
    """For tone buttons, in ``tone_container``"""
    tone_container.setStyleSheet(panel_rules())

    tone_label = create_tone_program_label(label_text="Tone")

    tone_label_layout = create_layout_with_items(vertical=False, items=[tone_label])

    tone_row, tone_down_button, tone_up_button = create_tone_buttons_horizontal_layout(
        previous_tone, next_tone
    )
    tone_layout = create_layout_with_items(vertical=False, items=[tone_row])

    _tone_container_layout = create_layout_with_items(parent=tone_container,
                                                      vertical=True,
                                                      spacing=3,
                                                      items=[tone_label_layout, tone_layout])
    return tone_down_button, tone_up_button


def create_tone_program_label(label_text: str) -> QLabel:
    tone_label = QLabel(label_text)
    tone_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    tone_label.setStyleSheet(panel_rules())
    return tone_label


def create_tone_buttons_row(previous_tone, next_tone):
    # Create Tone navigation buttons
    tone_down_button = QPushButton("-")
    tone_spacer = QLabel(" ")
    tone_up_button = QPushButton("+")

    # Calculate size for tone buttons
    tone_button_diameter = 25

    # --- Create tone up button
    tone_up_button.setFixedSize(tone_button_diameter, tone_button_diameter)
    tone_up_button.setStyleSheet(JDXi.UI.Style.BUTTON_ROUND_SMALL)
    tone_up_button.setToolTip("Tone Up: Navigate to the next preset/tone")

    # --- Create tone down button
    tone_down_button.setFixedSize(tone_button_diameter, tone_button_diameter)
    tone_down_button.setStyleSheet(JDXi.UI.Style.BUTTON_ROUND_SMALL)
    tone_down_button.setToolTip("Tone Down: Navigate to the previous preset/tone")

    # --- Connect buttons to functions
    tone_down_button.clicked.connect(previous_tone)
    tone_up_button.clicked.connect(next_tone)

    # --- Button layout
    button_layout = create_layout_with_items(
        [tone_down_button, tone_spacer, tone_up_button]
    )
    return button_layout, tone_down_button, tone_up_button
