"""
JD-Xi analog presets.

The tones live in jdxi_editor/data/presets/jdxi/analog.json.
"""

from jdxi_editor.ui.preset.lazyattr import cached_attr
from jdxi_editor.ui.preset.source import PresetSource


def _catalogue():
    from jdxi_editor.ui.preset.catalogue import catalogue_for

    return catalogue_for(PresetSource.ANALOG)


def _rows():
    from jdxi_editor.ui.preset.catalogue import catalogue_rows

    return catalogue_rows(_catalogue())


def _enumerated():
    from jdxi_editor.ui.preset.catalogue import enumerated_names

    return enumerated_names(_catalogue())


class JDXiPresetToneListAnalog:
    """
    JD-Xi analog tones.

    PROGRAM_CHANGE and LIST are the same catalogue rows. ENUMERATED is
    ``001: Name``.
    """

    PROGRAM_CHANGE = cached_attr(_rows)
    LIST = cached_attr(_rows)
    ENUMERATED = cached_attr(_enumerated)
