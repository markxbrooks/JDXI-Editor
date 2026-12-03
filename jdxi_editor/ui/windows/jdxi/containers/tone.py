"""
Tone container
"""

from jdxi_editor.ui.windows.jdxi.containers.helper import build_tone_program_button_spec
from picoui.specs.widgets import ButtonSpec


def build_tone_button_specs() -> tuple[ButtonSpec, ButtonSpec]:
    """Build Button specs for upd and down buttons"""
    tone_up_button_spec = build_tone_program_button_spec(label="+",
                                                         tooltip="Tone Up: Navigate to the next preset/tone")
    tone_down_button_spec = build_tone_program_button_spec(label="-",
                                                           tooltip="Tone Down: Navigate to the next preset/tone")
    return tone_down_button_spec, tone_up_button_spec



