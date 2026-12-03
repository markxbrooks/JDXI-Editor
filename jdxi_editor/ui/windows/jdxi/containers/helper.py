"""
Shared building blocks for the Program and Tone containers.

Both are a centred label above a ``-`` / ``+`` row, so they are built here
from a pair of :class:`ButtonSpec`. This module deliberately imports nothing
from ``program`` or ``tone``: they import it.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QLayout, QPushButton, QWidget

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.ui.style.editor_style import panel_rules
from jdxi_editor.ui.widgets.editor.helper import create_layout_with_items
from picoui.specs.widgets import ButtonSpec
from picoui.widget.helper import create_button_from_spec


def add_tone_program_container(
    program_container: QWidget,
    label_text: str,
    down_button_spec: ButtonSpec,
    up_button_spec: ButtonSpec,
) -> tuple[QPushButton, QPushButton]:
    """
    Add a label and a down/up button row to ``program_container``.

    The buttons returned are the ones placed in the container, so the caller
    can connect them. Building a second pair to return would hand back
    orphans with nothing on screen bound to them.

    :param program_container: The host widget from the faceplate form.
    :param label_text: The caption above the buttons ("Program", "Tone").
    :param down_button_spec: Spec for the ``-`` button.
    :param up_button_spec: Spec for the ``+`` button.
    :return: (down button, up button), both parented to the container.
    """
    program_label = create_tone_program_label(label_text)
    program_label_layout = create_layout_with_items(
        vertical=False, spacing=1, items=[program_label]
    )

    program_row, program_down_button, program_up_button = (
        create_tone_program_buttons_row(down_button_spec, up_button_spec)
    )
    program_layout = create_layout_with_items(
        vertical=False, spacing=3, items=[program_row]
    )

    create_layout_with_items(
        vertical=True,
        parent=program_container,
        spacing=4,
        items=[program_label_layout, program_layout],
    )

    return program_down_button, program_up_button


def create_tone_program_label(label_text: str) -> QLabel:
    """The centred caption above a button row."""
    tone_label = QLabel(label_text)
    tone_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    tone_label.setStyleSheet(panel_rules())
    return tone_label


def build_tone_program_button_spec(label: str, tooltip: str) -> ButtonSpec:
    """A small round faceplate button, as the Program and Tone rows use."""
    return ButtonSpec(
        label=label,
        tooltip=tooltip,
        size=25,
        style=JDXi.UI.Style.BUTTON_ROUND_SMALL,
    )


def create_tone_program_buttons_row(
    down_button_spec: ButtonSpec, up_button_spec: ButtonSpec
) -> tuple[QLayout, QPushButton, QPushButton]:
    """
    The ``-`` spacer ``+`` row, centred between two stretches.

    :return: (the row layout, the down button, the up button)
    """
    up_button = create_button_from_spec(up_button_spec)
    down_button = create_button_from_spec(down_button_spec)
    spacer = QLabel(" ")

    button_layout = create_layout_with_items(
        items=[down_button, spacer, up_button],
        start_stretch=True,
        end_stretch=True,
    )
    return button_layout, down_button, up_button
