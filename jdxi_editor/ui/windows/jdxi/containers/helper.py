from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QWidget

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.ui.widgets.editor.helper import create_layout_with_items
from jdxi_editor.ui.style.editor_style import panel_rules


def create_tone_program_label(label_text: str) -> QLabel:
    tone_label = QLabel(label_text)
    tone_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    tone_label.setStyleSheet(panel_rules())
    return tone_label


def create_tone_program_button(label: str, tip: str, tone_button_diameter: int = 25) -> QPushButton:
    """create tone button"""
    tone_up_button = QPushButton(label)
    tone_up_button.setFixedSize(tone_button_diameter, tone_button_diameter)
    tone_up_button.setStyleSheet(JDXi.UI.Style.BUTTON_ROUND_SMALL)
    tone_up_button.setToolTip(tip)
    return tone_up_button
