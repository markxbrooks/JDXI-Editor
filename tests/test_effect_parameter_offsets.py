"""
One address, one meaning -- except where the aliases are deliberate.

The Delay and Reverb parameters were renamed during the effects migration,
but the generic placeholders they replaced stayed beside them: five
addresses carried two members each. The parser walks the enum and emits
every member by name, so one byte of a reply became two JSON keys with the
same value, the dispatcher counted the spare one as "skipped" in every
DispatchStats line, and two members at one address declared different
ranges -- which decides 1-byte against 4-byte on the wire, because picomidi
infers the size from max_val alone.

Effect 1 and Effect 2 are the opposite case: a parameter slot means a
different thing for each effect type, so several members share an address on
purpose, and one incoming key updates all of them. That has to stay.
"""

import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.abspath("."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from jdxi_editor.midi.data.parameter.effects.effects import (
    DelayParam,
    Effect1Param,
    Effect2Param,
    ReverbParam,
)


def _by_offset(parameter_class) -> dict:
    """Every member of *parameter_class*, grouped by the address it writes."""
    grouped = defaultdict(list)
    for member in parameter_class:
        grouped[member.address].append(member.name)
    return grouped


@pytest.mark.parametrize("parameter_class", [DelayParam, ReverbParam])
def test_delay_and_reverb_name_each_address_once(parameter_class):
    shared = {
        offset: names
        for offset, names in _by_offset(parameter_class).items()
        if len(names) > 1
    }
    assert (
        not shared
    ), f"{parameter_class.__name__} has two names for one address: {shared}"


#: Effect 1 slot 4 (0x1D) is also named "slot 32": EFX1_PARAM_32 and the
#: Distortion and Fuzz Presence controls bound to it. Slot 32 would be at
#: 0x11 + 4 * 31 = 141, which carries to the two bytes 01 0D, so the address
#: is slot 4's and only the name is wrong. Renaming it changes the keys the
#: parser emits and so the stored patch format, which is §1.2 of
#: doc/effects-from-jdxi-studio.md and wants the hardware checklist with it.
#: strict, so this turns into a failure the moment that lands and the mark
#: can go.
_SLOT_32_IS_REALLY_SLOT_4 = pytest.mark.xfail(
    strict=True,
    reason="EFX1_PARAM_32 at 0x1D is slot 4; see effects-from-jdxi-studio.md §1.2",
)


@pytest.mark.parametrize(
    "parameter_class",
    [pytest.param(Effect1Param, marks=_SLOT_32_IS_REALLY_SLOT_4), Effect2Param],
)
def test_an_effect_slot_may_be_shared_only_by_its_own_types(parameter_class):
    """
    The members sharing an address must all be the same numbered slot: the
    generic ``EFX1_PARAM_2`` and the per-type ``..._DISTORTION_DRIVE``,
    ``..._COMPRESSOR_RATIO`` and so on. Anything else is two parameters
    landing on one byte by accident.
    """
    for offset, names in _by_offset(parameter_class).items():
        if len(names) == 1:
            continue
        # "EFX1_PARAM_2_DISTORTION_DRIVE" -> slot "2". A name with no slot
        # number (EFX1_LEVEL, EFX1_TYPE) stands for itself and may not share.
        slots = {
            name.split("_PARAM_")[1].split("_")[0] if "_PARAM_" in name else name
            for name in names
        }
        assert (
            len(slots) == 1
        ), f"{offset:#04x} is shared by different slots {sorted(slots)}: {sorted(names)}"


def test_a_reply_gives_one_key_per_delay_parameter():
    """The round trip the duplicates showed up in."""
    import importlib.util

    from jdxi_editor.midi.sysex.parser.sysex import JDXiSysExParser

    spec = importlib.util.spec_from_file_location(
        "readback", "tests/test_effects_knob_readback.py"
    )
    readback = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(readback)

    for reply, prefix, expected in (
        (readback._delay_reply(), "DELAY_", "DELAY_TYPE"),
        (readback._reverb_reply(), "REVERB_", "REVERB_TYPE"),
    ):
        parsed = JDXiSysExParser().parse_bytes(reply)
        keys = [key for key in parsed if key.startswith(prefix)]
        assert len(keys) == len(set(keys))
        assert expected in keys
        spare = [
            key for key in keys if key.endswith(("_PARAM_1", "_PARAM_2", "_PARAM_3"))
        ]
        assert not spare, f"the placeholders are back: {spare}"
