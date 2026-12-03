"""
Program container for instrument UI
"""

from picoui.helpers import create_layout_with_items
from picoui.specs.widgets import ButtonSpec
from picoui.widget.helper import create_button_from_spec


def create_program_buttons_row():
    """create program navigation buttons"""
    program_down_button_spec, program_up_button_spec = build_program_button_specs()

    program_up_button = create_button_from_spec(program_up_button_spec)
    program_down_button = create_button_from_spec(program_down_button_spec)

    # create program layout
    program_layout = create_layout_with_items(vertical=False,
                                              start_stretch=True,
                                              end_stretch=True,
                                              items=[program_down_button, program_up_button])

    return program_layout, program_down_button, program_up_button


def build_program_button_specs() -> tuple[ButtonSpec, ButtonSpec]:
    # create program up button
    from jdxi_editor.ui.windows.jdxi.containers.helper import build_tone_program_button_spec
    program_up_button_spec = build_tone_program_button_spec(label="+",
                                                            tooltip="Program Up: Navigate to the next program")

    # create program down button
    program_down_button_spec = build_tone_program_button_spec(label="-",
                                                              tooltip="Program Down: Navigate to the previous program")
    return program_down_button_spec, program_up_button_spec
