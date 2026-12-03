"""
JD-Xi digital presets.

The tones live in jdxi_editor/data/presets/jdxi/digital.json.
"""

from jdxi_editor.ui.preset.lazyattr import cached_attr
from jdxi_editor.ui.preset.source import PresetSource


def _catalogue():
    from jdxi_editor.ui.preset.catalogue import catalogue_for

    return catalogue_for(PresetSource.DIGITAL)


def _program_change():
    from jdxi_editor.ui.preset.catalogue import program_change_table

    return program_change_table(_catalogue())


def _rows():
    from jdxi_editor.ui.preset.catalogue import catalogue_rows

    return catalogue_rows(_catalogue())


def _enumerated():
    from jdxi_editor.ui.preset.catalogue import enumerated_names

    return enumerated_names(_catalogue())


class JDXiPresetToneListDigital:
    """
    JD-Xi digital tones.

    PROGRAM_CHANGE keeps the numbered dict the MIDI player indexes by preset
    number. LIST is the row form the combo boxes walk. ENUMERATED is
    ``001: Name``.
    """

    PROGRAM_CHANGE = cached_attr(_program_change)
    LIST = cached_attr(_rows)
    ENUMERATED = cached_attr(_enumerated)
