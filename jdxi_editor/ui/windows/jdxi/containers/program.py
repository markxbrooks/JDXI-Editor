"""
Program container for instrument UI
"""

from PySide6.QtWidgets import QLayout, QPushButton

from jdxi_editor.ui.windows.jdxi.containers.helper import (
    build_tone_program_button_spec,
    create_tone_program_buttons_row,
)
from picoui.specs.widgets import ButtonSpec


def build_program_button_specs() -> tuple[ButtonSpec, ButtonSpec]:
    """Specs for the program down and up buttons, in that order."""
    program_up_button_spec = build_tone_program_button_spec(
        label="+", tooltip="Program Up: Navigate to the next program"
    )
    program_down_button_spec = build_tone_program_button_spec(
        label="-", tooltip="Program Down: Navigate to the previous program"
    )
    return program_down_button_spec, program_up_button_spec


def create_program_buttons_row() -> tuple[QLayout, QPushButton, QPushButton]:
    """
    The program navigation row, built from the program specs.

    :return: (the row layout, the down button, the up button)
    """
    return create_tone_program_buttons_row(*build_program_button_specs())
