"""Unit tests for Preset domain model and load_presets boundary."""

import json
import tempfile
import unittest
from pathlib import Path

from jdxi_editor.core.jdxi import JDXi
from jdxi_editor.midi.bank import Bank
from jdxi_editor.midi.program.address import MidiProgramAddress
from jdxi_editor.ui.preset.catalogue import catalogue_for, load_preset_catalogue
from jdxi_editor.ui.preset.model import (
    Preset,
    PresetAddress,
    ProgramChangeSelection,
    get_preset,
    load_presets,
)
from jdxi_editor.ui.preset.source import PresetSource


def _wire(msb: int, lsb: int, pc: int) -> MidiProgramAddress:
    return MidiProgramAddress(bank=Bank(msb=msb, lsb=lsb), pc=pc)


def _preset(name: str, msb: int, lsb: int, program: int, **kwargs) -> Preset:
    return Preset(
        name=name,
        address=PresetAddress(bank=Bank(msb=msb, lsb=lsb), program=program),
        **kwargs,
    )


class TestPreset(unittest.TestCase):
    def test_midi_address(self) -> None:
        preset = _preset("JP8 Strings1", 95, 64, 0, id="001")
        self.assertEqual(preset.address.midi_address, _wire(95, 64, 0))

    def test_program_out_of_range(self) -> None:
        with self.assertRaises(ValueError):
            PresetAddress(bank=Bank(), program=128)
        with self.assertRaises(ValueError):
            PresetAddress(bank=Bank(), program=-1)


class TestProgramChangeSelection(unittest.TestCase):
    def test_delegates_bank_program_name(self) -> None:
        preset = _preset("Warm", 87, 0, 12)
        selection = ProgramChangeSelection(channel=2, preset=preset)
        self.assertEqual(selection.bank, preset.address.bank)
        self.assertEqual(selection.program, 12)
        self.assertEqual(selection.name, "Warm")

    def test_channel_out_of_range(self) -> None:
        preset = _preset("x", 0, 0, 0)
        with self.assertRaises(ValueError):
            ProgramChangeSelection(channel=16, preset=preset)


class TestLoadPresets(unittest.TestCase):
    def test_digital_first_preset_wire_address(self) -> None:
        presets = load_presets(PresetSource.DIGITAL)
        self.assertGreater(len(presets), 0)
        first = presets[0]
        self.assertEqual(first.name, "JP8 Strings1")
        self.assertEqual(first.source, PresetSource.DIGITAL)
        self.assertEqual(first.address.midi_address, _wire(95, 64, 0))

    def test_digital_preset_131_uses_lsb_65(self) -> None:
        presets = load_presets(PresetSource.DIGITAL)
        # Catalog id 131 → wire Bank(95, 65), program 2
        match = next(p for p in presets if p.id == "131" or p.id.lstrip("0") == "131")
        self.assertEqual(match.address.bank, Bank(msb=95, lsb=65))
        self.assertEqual(match.address.program, 2)
        self.assertEqual(match.preset_number, 131)

    def test_analog_and_drums_load(self) -> None:
        analog = load_presets(PresetSource.ANALOG)
        drums = load_presets(PresetSource.DRUMS)
        self.assertGreater(len(analog), 0)
        self.assertGreater(len(drums), 0)
        self.assertEqual(analog[0].address.midi_address, _wire(94, 64, 0))
        self.assertEqual(drums[0].address.midi_address, _wire(86, 64, 0))
        self.assertTrue(all(isinstance(p, Preset) for p in analog))
        self.assertTrue(all(p.source == PresetSource.DRUMS for p in drums))


class TestGetPreset(unittest.TestCase):
    def test_first_digital_preset_is_wire_program_zero(self) -> None:
        preset = get_preset("001", JDXi.UI.Preset.Digital.PROGRAM_CHANGE)
        self.assertIsNotNone(preset)
        assert preset is not None
        self.assertEqual(preset.address.bank, Bank(msb=95, lsb=64))
        self.assertEqual(preset.address.program, 0)
        self.assertEqual(preset.address.midi_address, _wire(95, 64, 0))

    def test_preset_128_is_wire_program_127(self) -> None:
        preset = get_preset("128", JDXi.UI.Preset.Digital.PROGRAM_CHANGE)
        self.assertIsNotNone(preset)
        assert preset is not None
        self.assertEqual(preset.address.program, 127)
        self.assertEqual(preset.address.bank.lsb, 64)

    def test_preset_131_uses_lsb_65(self) -> None:
        preset = get_preset("131", JDXi.UI.Preset.Digital.PROGRAM_CHANGE)
        self.assertIsNotNone(preset)
        assert preset is not None
        self.assertEqual(preset.address.bank, Bank(msb=95, lsb=65))
        self.assertEqual(preset.address.program, 2)

    def test_unknown_id_returns_none(self) -> None:
        self.assertIsNone(get_preset("999", JDXi.UI.Preset.Digital.PROGRAM_CHANGE))


def _write_catalogue(directory: Path, **changes: object) -> Path:
    document = {
        "schema_version": 1,
        "manufacturer": "Roland",
        "instrument": "JD-Xi",
        "instrument_id": "roland-jdxi",
        "preset_type": "digital",
        "banks": [
            {
                "msb": 95,
                "lsb": 64,
                "presets": [
                    {"id": "001", "name": "One", "category": "Pad", "program": 1},
                    {"id": "002", "name": "Two", "category": "Pad", "program": 2},
                ],
            }
        ],
    }
    document.update(changes)
    path = directory / "broken.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


class TestPresetCatalogue(unittest.TestCase):
    def test_second_digital_bank(self) -> None:
        catalogue = catalogue_for(PresetSource.DIGITAL)
        first = catalogue.get_by_id("001")
        last_of_bank = catalogue.get_by_id("128")
        second_bank = catalogue.get_by_id("131")
        self.assertIsNotNone(first)
        self.assertIsNotNone(last_of_bank)
        self.assertIsNotNone(second_bank)
        assert (
            first is not None and last_of_bank is not None and second_bank is not None
        )
        self.assertEqual(first.address.midi_address, _wire(95, 64, 0))
        self.assertEqual(last_of_bank.address.midi_address, _wire(95, 64, 127))
        self.assertEqual(second_bank.address.midi_address, _wire(95, 65, 2))

    def test_analog_and_drums_banks(self) -> None:
        analog = catalogue_for(PresetSource.ANALOG).get_by_id("001")
        drums = catalogue_for(PresetSource.DRUMS).get_by_id("001")
        self.assertIsNotNone(analog)
        self.assertIsNotNone(drums)
        assert analog is not None and drums is not None
        self.assertEqual(analog.address.midi_address, _wire(94, 64, 0))
        self.assertEqual(drums.address.midi_address, _wire(86, 64, 0))

    def _load(self, **changes: object) -> None:
        with tempfile.TemporaryDirectory() as directory:
            load_preset_catalogue(_write_catalogue(Path(directory), **changes))

    def test_duplicate_id_is_rejected(self) -> None:
        banks = [
            {
                "msb": 95,
                "lsb": 64,
                "presets": [
                    {"id": "001", "name": "One", "category": "Pad", "program": 1},
                    {"id": "001", "name": "Again", "category": "Pad", "program": 2},
                ],
            }
        ]
        with self.assertRaises(ValueError) as raised:
            self._load(banks=banks)
        self.assertIn("duplicate", str(raised.exception))

    def test_program_outside_1_to_128_is_rejected(self) -> None:
        for program in (0, 129):
            banks = [
                {
                    "msb": 95,
                    "lsb": 64,
                    "presets": [
                        {
                            "id": "001",
                            "name": "One",
                            "category": "Pad",
                            "program": program,
                        }
                    ],
                }
            ]
            with self.assertRaises(ValueError) as raised:
                self._load(banks=banks)
            self.assertIn("001", str(raised.exception))

    def test_unknown_schema_version_is_rejected(self) -> None:
        with self.assertRaises(ValueError) as raised:
            self._load(schema_version=2)
        self.assertIn("schema_version", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
