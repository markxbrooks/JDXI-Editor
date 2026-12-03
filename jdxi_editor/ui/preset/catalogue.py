"""
Load a factory preset catalogue from JSON into Preset objects.

JSON stores the catalogue program (1–128 within a bank). The Preset address
holds the Program Change that goes on the wire (0–127).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Union

from jdxi_editor.midi.bank import Bank
from jdxi_editor.ui.preset.model import Preset, address_from_catalog
from jdxi_editor.ui.preset.source import PresetSource

SCHEMA_VERSION = 1

_SOURCE_BY_TYPE = {
    "digital": PresetSource.DIGITAL,
    "analog": PresetSource.ANALOG,
    "drums": PresetSource.DRUMS,
}

_FILE_BY_SOURCE = {
    PresetSource.DIGITAL: "digital.json",
    PresetSource.ANALOG: "analog.json",
    PresetSource.DRUMS: "drums.json",
}


@dataclass(frozen=True)
class PresetCatalogue:
    """One instrument's factory presets, keyed by catalogue id ("001")."""

    instrument_id: str
    preset_type: str
    presets: dict[str, Preset]

    def get_by_id(self, preset_id: Union[str, int]) -> Union[Preset, None]:
        """The preset with this catalogue id, or None."""
        if isinstance(preset_id, int) or (
            isinstance(preset_id, str) and preset_id.isdigit()
        ):
            key = f"{int(preset_id):03d}"
        else:
            key = str(preset_id)
        return self.presets.get(key)


def catalogue_rows(catalogue: PresetCatalogue) -> list[dict]:
    """
    Rows the combo boxes already walk: id, name, category, and the catalogue
    bank and program (program 1–128, not the wire value).
    """
    rows = []
    for preset in catalogue.presets.values():
        rows.append(
            {
                "id": preset.id,
                "name": preset.name,
                "category": preset.category,
                "msb": preset.address.bank.msb,
                "lsb": preset.address.bank.lsb,
                "pc": int(preset.address.program) + 1,
            }
        )
    return rows


def program_change_table(catalogue: PresetCatalogue) -> dict[int, dict]:
    """Digital PROGRAM_CHANGE shape: number -> Name, Category, MSB, LSB, PC."""
    table = {}
    for row in catalogue_rows(catalogue):
        table[int(row["id"])] = {
            "Name": row["name"],
            "Category": row["category"],
            "MSB": row["msb"],
            "LSB": row["lsb"],
            "PC": row["pc"],
        }
    return table


def enumerated_names(catalogue: PresetCatalogue) -> list[str]:
    """``001: JP8 Strings1`` lines, in catalogue order."""
    return [f"{preset.id}: {preset.name}" for preset in catalogue.presets.values()]


def _fail(path: Any, message: str) -> None:
    name = getattr(path, "name", path)
    raise ValueError(f"{name}: {message}")


def _require(data: dict, key: str, path: Any) -> Any:
    if key not in data:
        _fail(path, f"missing {key}")
    return data[key]


def _catalogue_program(value: Any, path: Any, preset_id: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 128:
        _fail(path, f"{preset_id}: catalogue program must be 1–128, got {value!r}")
    return value


def load_preset_catalogue(path: Any) -> PresetCatalogue:
    """
    Load a preset catalogue from JSON.

    :param path: Path or importlib Traversable of the catalogue file
    :return: PresetCatalogue
    :raises ValueError: the file is not schema version 1, or a preset is unusable
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        _fail(path, "catalogue must be a JSON object")
    version = data.get("schema_version")
    if version != SCHEMA_VERSION:
        _fail(path, f"unsupported schema_version {version!r}")

    instrument_id = _require(data, "instrument_id", path)
    preset_type = _require(data, "preset_type", path)
    if not isinstance(instrument_id, str) or not instrument_id:
        _fail(path, "instrument_id must be a non-empty string")
    if not isinstance(preset_type, str) or preset_type not in _SOURCE_BY_TYPE:
        _fail(path, f"unknown preset_type {preset_type!r}")
    source = _SOURCE_BY_TYPE[preset_type]

    banks = _require(data, "banks", path)
    if not isinstance(banks, list) or not banks:
        _fail(path, "banks must be a non-empty list")

    presets: dict[str, Preset] = {}
    for bank_index, bank_data in enumerate(banks):
        if not isinstance(bank_data, dict):
            _fail(path, f"bank {bank_index} must be an object")
        try:
            bank = Bank(
                msb=int(bank_data["msb"]),
                lsb=int(bank_data["lsb"]),
            )
        except (KeyError, TypeError, ValueError) as ex:
            _fail(path, f"bank {bank_index}: {ex}")
        items = bank_data.get("presets")
        if not isinstance(items, list):
            _fail(path, f"bank {bank_index}: presets must be a list")
        for item in items:
            if not isinstance(item, dict):
                _fail(path, "a preset must be an object")
            preset_id = item.get("id")
            if not isinstance(preset_id, str) or not preset_id:
                _fail(path, f"preset id must be a non-empty string, got {preset_id!r}")
            if preset_id in presets:
                _fail(path, f"duplicate catalogue id {preset_id}")
            name = item.get("name")
            if not isinstance(name, str):
                _fail(path, f"{preset_id}: name must be a string")
            program = _catalogue_program(item.get("program"), path, preset_id)
            category = item.get("category", "")
            if not isinstance(category, str):
                _fail(path, f"{preset_id}: category must be a string")
            try:
                address = address_from_catalog(bank.msb, bank.lsb, program)
            except (TypeError, ValueError) as ex:
                _fail(path, f"{preset_id}: {ex}")
            number = int(preset_id) if preset_id.isdigit() else None
            presets[preset_id] = Preset(
                name=name,
                address=address,
                category=category,
                source=source,
                id=preset_id,
                preset_number=number,
            )
    if not presets:
        _fail(path, "catalogue has no presets")
    return PresetCatalogue(
        instrument_id=instrument_id,
        preset_type=preset_type,
        presets=presets,
    )


def catalogue_path(source: PresetSource):
    """The packaged JSON file for a factory catalogue."""
    from importlib.resources import files

    return files("jdxi_editor").joinpath(
        "data", "presets", "jdxi", _FILE_BY_SOURCE[source]
    )


@lru_cache(maxsize=None)
def catalogue_for(source: PresetSource) -> PresetCatalogue:
    """The digital, analog, or drum factory catalogue."""
    return load_preset_catalogue(catalogue_path(source))
