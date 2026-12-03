"""
Program container for instrument UI
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.ui.style.editor_style import panel_rules
from jdxi_editor.ui.windows.jdxi.containers.helper import create_tone_program_label, create_tone_program_button
from picoui.helpers import create_layout_with_items


def add_tone_program_container(program_container: QWidget, create_program_buttons_row, label_text):
    """add the program buttons to ``program_container``"""

    program_label = create_tone_program_label(label_text)

    program_label_layout = create_layout_with_items(vertical=False, spacing=1, items=[program_label])

    program_row, program_down_button, program_up_button = create_program_buttons_row()
    program_layout = create_layout_with_items(vertical=False, spacing=3, items=[program_row])

    _program_container_layout = create_layout_with_items(vertical=True,
                                                         parent=program_container,
                                                         spacing=4,
                                                         items=[program_label_layout, program_layout])

    return program_down_button, program_up_button


def create_program_buttons_row():
    """create program navigation buttons"""
    # create program up button
    program_up_button = create_tone_program_button(label="+", tip="Program Up: Navigate to the next program")

    # create program down button
    program_down_button = create_tone_program_button(label="-", tip="Program Down: Navigate to the previous program")

    # create program layout
    program_layout = create_layout_with_items(vertical=False,
                                              start_stretch=True,
                                              end_stretch=True,
                                              items=[program_down_button, program_up_button])

    return program_layout, program_down_button, program_up_button
