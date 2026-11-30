"""
Every effect control must be in the registry incoming SysEx is applied to.

Each effect type has its own page of controls, and a slot means a different
thing for each type, so several parameters share one address. They were
declared with the same description as well, and two members of an enum whose
values are equal become one member: the Phaser's Rate, Note and Depth were
folded into the Flanger's, and Ring Mod and Slicer were both built from the
bare EFX2_PARAM_n. The registry is keyed by the parameter, so the page built
last owned the key and the other page's controls were in no registry at all
-- they never took a value from the instrument and were left out of a saved
patch.
"""

import os
import sys
from unittest.mock import Mock

sys.path.insert(0, os.path.abspath("."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

_APP = QApplication.instance() or QApplication([])

from jdxi_editor.midi.data.parameter.effects.effects import Effect1Param, Effect2Param
from jdxi_editor.ui.editors.effects.common import EffectsCommonEditor
from jdxi_editor.ui.widgets.slider import Slider


@pytest.fixture
def editor():
    helper = Mock()
    helper.midi_sysex_json = Mock()
    built = EffectsCommonEditor(midi_helper=helper, preset_helper=Mock())
    yield built
    built.close()


@pytest.mark.parametrize("stack_name", ["efx1_stack", "efx2_stack"])
def test_no_effect_control_is_left_out_of_the_registry(editor, stack_name):
    registered = {id(widget) for widget in editor.controls.values()}
    sliders = getattr(editor, stack_name).findChildren(Slider)
    assert sliders, f"{stack_name} built no sliders"
    orphans = [
        getattr(slider, "label_text", "?")
        for slider in sliders
        if id(slider) not in registered
    ]
    assert not orphans, f"{stack_name} controls take no value from the JD-Xi: {orphans}"


def test_each_type_keeps_its_own_parameter():
    """
    Equal values make one enum member. A parameter that means something
    different for another type needs a description of its own, or the two
    collapse and one type's page stops working.
    """
    pairs = [
        (Effect2Param.EFX2_PARAM_2_FLANGER_RATE, Effect2Param.EFX2_PARAM_2_PHASER_RATE),
        (Effect2Param.EFX2_PARAM_3_FLANGER_NOTE, Effect2Param.EFX2_PARAM_3_PHASER_NOTE),
        (
            Effect2Param.EFX2_PARAM_4_FLANGER_DEPTH,
            Effect2Param.EFX2_PARAM_4_PHASER_DEPTH,
        ),
        (
            Effect1Param.EFX1_PARAM_32_DISTORTION_PRESENCE,
            Effect1Param.EFX1_PARAM_32_FUZZ_PRESENCE,
        ),
    ]
    for one, other in pairs:
        assert one is not other, f"{one.name} and {other.name} are one member"
        assert one.address == other.address, "they do share the address, by design"


def test_the_phaser_writes_to_a_real_address():
    """
    Its level was bound to a slot-32 member at 0x0D. Slot 32 is at
    0x11 + 4 * 31 = 141, which carries to the two bytes 01 0D, so 0x0D on
    its own is not a parameter at all and the control did nothing.
    """
    assert Effect2Param.EFX2_PARAM_7_PHASER_LEVEL.address == 0x29
    assert Effect2Param.EFX2_PARAM_6_PHASER_MANUAL.address == 0x25
    assert not hasattr(Effect2Param, "EFX2_PARAM_32_PHASER_EFFECT_LEVEL")


def test_the_lists_are_as_long_as_the_values_they_offer():
    """A note is one of 22, a slicer pattern one of 16 -- not one of 128."""
    from jdxi_editor.ui.editors.effects.data import EffectsData

    notes = len(EffectsData.flanger_notes) - 1
    for param in (
        Effect2Param.EFX2_PARAM_3_FLANGER_NOTE,
        Effect2Param.EFX2_PARAM_3_PHASER_NOTE,
        Effect2Param.EFX2_PARAM_2_SLICER_RATE,
    ):
        assert param.display_max == notes, f"{param.name} offers the wrong range"
    assert Effect2Param.EFX2_PARAM_1_SLICER_TIMING_PATTERN.display_max == 15
    assert Effect2Param.EFX2_PARAM_3_RING_MOD_BALANCE.display_max == 100
