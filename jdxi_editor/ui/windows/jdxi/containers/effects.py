"""
Effects buttons
"""

from PySide6.QtWidgets import QVBoxLayout, QWidget

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.ui.windows.jdxi.helpers.button_row import create_button_row
from picoui.specs.widgets import ButtonSpec
from jdxi_editor.ui.style.editor_style import panel_rules


def add_effects_container(fx_container: QWidget, open_vocal_fx, open_effects):
    """Effects buttons in the top row, in ``fx_container``"""
    fx_layout = QVBoxLayout(fx_container)
    vocal_effects_row, vocal_effects_button = create_button_row(
        ButtonSpec(label="Vocoder", slot=open_vocal_fx),
        vertical=True,
        heading=True,
    )
    effects_row, effects_button = create_button_row(
        ButtonSpec(label="Effects", slot=open_effects),
        vertical=True,
        spacing=10,
        heading=True,
    )
    vocal_effects_row.setSpacing(3)
    fx_layout.setSpacing(6)
    fx_layout.addLayout(vocal_effects_row)
    fx_layout.addLayout(effects_row)
    fx_container.setStyleSheet(panel_rules())
    return vocal_effects_button, effects_button
