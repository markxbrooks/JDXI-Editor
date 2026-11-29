from typing import Union, Callable, Any

from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.ui.style.editor_style import panel_ink
from jdxi_editor.ui.widgets.label_click import make_label_clickable
from picoui.helpers.layout import create_layout_with_items
from picoui.specs.widgets import ButtonSpec

# Fallback tooltips when not using ButtonSpec
_TOOLTIP_MAP = {
    "Digital Synth 1": "Digital Synth 1: Open the Digital Synth 1 editor",
    "Digital Synth 2": "Digital Synth 2: Open the Digital Synth 2 editor",
    "Drums": "Drums: Open the Drums editor",
    "Analog Synth": "Analog Synth: Open the Analog Synth editor",
    "Arpeggiator": "Arpeggiator: Open the Arpeggiator editor",
    "Vocoder": "Vocoder: Open the Vocal Effects editor",
    "Effects": "Effects: Open the Effects editor",
}


def create_button_row(
    text_or_spec: Union[str, ButtonSpec],
    slot=None,
    vertical=False,
    spacing=10,
):
    """Create address row with label and circular button.

    Accepts either (text, slot) for backward compatibility or a ButtonSpec.
    When a ButtonSpec is passed, slot is ignored; use spec.slot.
    """
    if isinstance(text_or_spec, ButtonSpec):
        spec = text_or_spec
        text = spec.label or ""
        slot = spec.slot
        tooltip = spec.tooltip or _TOOLTIP_MAP.get(text, f"{text}: Click to open")
    else:
        text = text_or_spec
        tooltip = _TOOLTIP_MAP.get(text, f"{text}: Click to open")

    if not vertical:
        vertical = False
    else:
        vertical = True
    label = create_part_label(text)
    row = create_layout_with_items(vertical=vertical, spacing=spacing, items=[label])

    # Add spacer to push button to right
    row.addStretch()

    button = create_part_round_button(slot, tooltip)

    row.addWidget(button)
    # Clicking the part name works like clicking its button
    make_label_clickable(label, button)
    return row, button


def create_part_label(text: str) -> QLabel:
    """Add label for part with color based on text"""
    label = QLabel(text)
    if text == "Analog Synth":
        label.setStyleSheet(JDXi.UI.Style.LABEL_ANALOG_SYNTH_PART)
    else:
        panel_ink(label, JDXi.UI.Style.LABEL_SYNTH_PART)
    return label


def create_part_round_button(slot: Callable[[...], Any] | Any, tooltip: str) -> QPushButton:
    """Create round button per part"""
    button = QPushButton()
    button.setFixedSize(30, 30)
    button.setCheckable(True)
    if slot is not None:
        button.clicked.connect(slot)

    from jdxi_editor.ui.style.factory import active_round_button_style

    button.setStyleSheet(active_round_button_style())
    button.setToolTip(tooltip)
    return button
