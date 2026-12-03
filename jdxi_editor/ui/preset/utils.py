"""
Get preset Values

Example:
>>> get_preset_values(preset_index=1)
(95, 64, 0)
"""

from typing import Any, Dict, List, Union

from decologr import Decologr as log

from jdxi_editor.core.jdxi import JDXi


def convert_preset_dict_to_list(
    preset_list: Union[Dict[int, Dict[str, Any]], List[Dict[str, Any]]],
) -> List[Dict[str, Any]]:
    """
    Normalize Digital PROGRAM_CHANGE dict or preset list to list format.

    :param preset_list: Dict keyed by preset id or existing list (Analog/Drum)
    :return: List of preset dicts with id, name, category, msb, lsb, pc
    """
    if isinstance(preset_list, dict):
        return [
            {
                "id": f"{preset_id:03d}",
                "name": preset_data.get("Name", ""),
                "category": preset_data.get("Category", ""),
                "msb": preset_data.get("MSB", 0),
                "lsb": preset_data.get("LSB", 0),
                "pc": preset_data.get("PC", preset_id),
            }
            for preset_id, preset_data in sorted(preset_list.items())
        ]
    return preset_list


def get_preset_values(preset_index: int, preset_list=JDXi.UI.Preset.Digital.LIST):
    """
    Retrieve the wire MSB, LSB, and program for a given preset.

    :param preset_index: int The index of the preset
    :param preset_list: list The list of presets
    :return: tuple The wire bank MSB, bank LSB, and program (0–127)
    """
    # Lazy import to avoid circular dependency
    from jdxi_editor.ui.preset.model import get_preset

    preset = get_preset(preset_index, preset_list)
    if preset is None:
        log.message(f"Could not retrieve preset parameters for program {preset_index}")
        return None, None, None

    wire = preset.address.midi_address
    log.message(f"Retrieved MSB, LSB, PC: {wire.msb}, {wire.lsb}, {wire.pc}")
    return wire.msb, wire.lsb, wire.pc
