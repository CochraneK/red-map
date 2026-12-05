# -*- coding: utf-8 -*-
"""Regression tests for the data-contract rules (no network, no browser).

Run with:
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build_json_from_tables as builder  # noqa: E402
import check_project  # noqa: E402
import schema  # noqa: E402


def write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


class TableFixture:
    """Minimal canonical tables that satisfy the strict builder."""

    def __init__(self, source_type: str = "authoritative") -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="red-map-test-")
        self.dir = Path(self.tmp.name)
        write_csv(self.dir / "metadata.csv", ["key", "value"], [
            ["title", "Fixture"],
            ["timeRange.start", "19341010"],
            ["timeRange.end", "19361022"],
        ])
        write_csv(self.dir / "subjects.csv", [
            "id", "type", "name", "shortName", "color", "leader", "sort", "description",
        ], [["f1", "force", "Fixture Force", "FF", "#cc0000", "", "1", "test"]])

    def sources(self, source_type: str) -> None:
        write_csv(self.dir / "sources.csv", [
            "id", "title", "publisher", "url", "note", "sourceType",
        ], [["s1", "Fixture Source", "Fixture Press", "https://example.org/s1", "", source_type]])

    def events(self, rows: list[list[str]]) -> None:
        write_csv(self.dir / "events.csv", [
            "enabled", "id", "date", "forceId", "type", "title", "description",
            "locationName", "lat", "lng", "importance", "sourceIds", "certainty",
            "layer", "datePrecision", "sequence",
        ], rows)

    def close(self) -> None:
        self.tmp.cleanup()


class BuilderRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.original_edit_dir = builder.EDIT_DIR
        self.fixture = TableFixture()

    def tearDown(self) -> None:
        builder.EDIT_DIR = self.original_edit_dir
        self.fixture.close()

    def build(self, source_type: str = "authoritative", rows: list[list[str]] | None = None):
        builder.EDIT_DIR = self.fixture.dir
        self.fixture.sources(source_type)
        self.fixture.events(rows or [[
            "TRUE", "e1", "19350115", "f1", "行军", "One", "", "Place A",
            "27.7", "106.9", "3", "s1", "high", "march", "day", "1",
        ]])
        return builder.build(strict=True)

    def test_blank_enabled_is_enabled_and_explicit_false_is_not(self) -> None:
        self.assertTrue(builder.is_enabled(""))
        self.assertTrue(builder.is_enabled("TRUE"))
        self.assertFalse(builder.is_enabled("FALSE"))

    def test_unknown_enabled_token_fails_closed(self) -> None:
        with self.assertRaises(ValueError):
            builder.is_enabled("FASLE")

    def test_date_normalisation_and_make_id_stability(self) -> None:
        self.assertEqual(builder.normalize_date("1935-1-5"), "1935-01-05")
        self.assertEqual(builder.normalize_date("19350105"), "1935-01-05")
        row = {"forceId": "f1", "sequence": "7", "date": "1935-1-5"}
        self.assertEqual(
            builder.make_id(row, 2, builder.normalize_date(row["date"])),
            "evt_19350105_f1_7",
        )

    def test_unknown_source_type_is_rejected(self) -> None:
        with self.assertRaises(Exception) as ctx:
            self.build(source_type="offical")
        self.assertIn("sourceType", str(ctx.exception))

    def test_duplicate_event_is_rejected_not_skipped(self) -> None:
        rows = [
            ["TRUE", "e1", "19350115", "f1", "行军", "Same", "", "Place A",
             "27.7", "106.9", "3", "s1", "high", "march", "day", "1"],
            ["TRUE", "e2", "19350115", "f1", "行军", "Same", "", "Place A",
             "27.7", "106.9", "3", "s1", "high", "march", "day", "2"],
        ]
        with self.assertRaises(Exception) as ctx:
            self.build(rows=rows)
        self.assertIn("重复事件", str(ctx.exception))

    def test_published_json_keeps_source_type(self) -> None:
        data, _, errors = self.build()
        self.assertEqual(errors, [])
        self.assertEqual(data["sources"][0]["sourceType"], "authoritative")


class SchemaAndGateTests(unittest.TestCase):
    def test_source_enum_is_explicit(self) -> None:
        self.assertTrue(schema.is_authoritative_source("authoritative"))
        self.assertFalse(schema.is_authoritative_source("public_narrative"))
        self.assertFalse(schema.is_authoritative_source(""))
        self.assertEqual(schema.normalize_source_type("  Game_Text "), "game_text")

    def test_haversine_sanity(self) -> None:
        # Beijing -> Shanghai is about 1067 km.
        km = check_project._haversine_km(39.9042, 116.4074, 31.2304, 121.4737)
        self.assertAlmostEqual(km, 1067, delta=25)


if __name__ == "__main__":
    unittest.main()
