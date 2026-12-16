# -*- coding: utf-8 -*-
"""Regression tests for the data-contract rules (no network, no browser).

Run with:
    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import build_cited_details  # noqa: E402
import build_gazetteer  # noqa: E402
import build_json_from_tables as builder  # noqa: E402
import check_project  # noqa: E402
import import_sourced_json  # noqa: E402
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

    def test_malformed_date_with_extra_characters_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            builder.normalize_date("1935-01-05T00:00")

    def test_invalid_source_row_does_not_claim_duplicate_key(self) -> None:
        rows = [
            ["TRUE", "e_bad", "19350115", "f1", "行军", "Same", "", "Place A",
             "27.7", "106.9", "3", "missing_src", "high", "march", "day", "1"],
            ["TRUE", "e_good", "19350115", "f1", "行军", "Same", "", "Place A",
             "27.7", "106.9", "3", "s1", "high", "march", "day", "2"],
        ]
        builder.EDIT_DIR = self.fixture.dir
        self.fixture.sources("authoritative")
        self.fixture.events(rows)
        data, _, errors = builder.build(strict=False)
        self.assertTrue(any("sourceIds" in error for error in errors))
        self.assertFalse(any("重复事件" in error for error in errors))
        self.assertEqual([event["id"] for event in data["events"]], ["e_good"])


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

    def test_enabled_tokens_are_shared_and_fail_closed(self) -> None:
        for value in ("", "TRUE", "是", "启用", "保留", "1"):
            self.assertTrue(schema.is_enabled(value))
        for value in ("FALSE", "0", "否", "禁用", "删除"):
            self.assertFalse(schema.is_enabled(value))
        with self.assertRaises(ValueError):
            schema.is_enabled("TRUEE")

    def test_source_id_lists_are_trimmed_and_deduplicated(self) -> None:
        self.assertEqual(build_cited_details.src_ids_of({"sourceIds": [" s1 ", "s1", ""]}), ["s1"])
        self.assertEqual(build_cited_details.src_ids_of({"sourceIds": "s1; s2；s1, s2"}), ["s1", "s2"])

    def test_gazetteer_ignores_disabled_rows_and_aggregates_enabled(self) -> None:
        with tempfile.TemporaryDirectory(prefix="red-map-gaz-") as tmp:
            path = Path(tmp) / "events.csv"
            write_csv(path, ["enabled", "locationName", "lat", "lng", "forceId"], [
                ["TRUE", "Place A", "27.7", "106.9", "f1"],
                ["TRUE", "Place A", "27.9", "107.1", "f2"],
                ["FALSE", "Place B", "", "", "f1"],
                ["yes", "Place C", "28.0", "107.0", "f1"],
            ])
            rows = build_gazetteer.build_rows(path)
        names = {row["name"] for row in rows}
        self.assertEqual(names, {"Place A", "Place C"})
        place_a = next(row for row in rows if row["name"] == "Place A")
        self.assertEqual(place_a["eventCount"], "2")
        self.assertEqual(place_a["lat"], "27.8000")


class VariantGroupingTests(unittest.TestCase):
    def test_transitive_chain_does_not_group_dissimilar_endpoints(self) -> None:
        import build_variant_groups as variants

        with tempfile.TemporaryDirectory(prefix="red-map-variants-") as tmp:
            src = Path(tmp) / "dataset.json"
            out = Path(tmp) / "variants.json"
            events = [
                {"id": "A", "date": "1935-01-01", "forceId": "f1", "title": "Alpha",
                 "description": "", "location": {"name": "P"}, "type": "行军",
                 "certainty": "high", "sourceIds": ["sA"]},
                {"id": "B", "date": "1935-01-01", "forceId": "f1", "title": "Beta",
                 "description": "", "location": {"name": "P"}, "type": "行军",
                 "certainty": "high", "sourceIds": ["sB"]},
                {"id": "C", "date": "1935-01-01", "forceId": "f1", "title": "Gamma",
                 "description": "", "location": {"name": "P"}, "type": "行军",
                 "certainty": "medium", "sourceIds": ["sC"]},
            ]
            sources = [{"id": sid, "title": f"Source {sid}"} for sid in ("sA", "sB", "sC")]
            src.write_text(json.dumps({"sources": sources, "events": events}, ensure_ascii=False), encoding="utf-8")

            def fake_similarity(a: dict, b: dict) -> float:
                return {("A", "B"): 0.8, ("B", "C"): 0.8}.get(tuple(sorted((a["id"], b["id"]))), 0.1)

            with mock.patch.object(variants, "similarity", side_effect=fake_similarity):
                variants.build(src=src, out_path=out)
            groups = json.loads(out.read_text(encoding="utf-8"))["groups"]
        self.assertEqual(len(groups), 1)
        ids = [v["eventId"] for v in groups[0]["variants"]]
        self.assertEqual(set(ids), {"B", "C"})
        self.assertEqual(len(ids), len(set(ids)))

    @unittest.skipUnless(importlib.util.find_spec("playwright"), "playwright not installed")
    def test_browser_gate_rejects_baseline_update_in_ci(self) -> None:
        import browser_gate

        with self.assertRaises(SystemExit):
            browser_gate.check_update_allowed(True, {"CI": "true"})
        browser_gate.check_update_allowed(True, {})
        browser_gate.check_update_allowed(False, {"CI": "true"})


class ImportSourcedJsonTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="red-map-import-")
        self.dir = Path(self.tmp.name)
        write_csv(self.dir / "sources.csv", ["id", "title", "publisher", "url", "note", "sourceType"], [
            ["old", "Old", "Pub", "", "", "authoritative"],
        ])
        write_csv(self.dir / "persons.csv", ["id", "name", "forceId", "sourceIds"], [
            ["p1", "Old Person", "f1", "old"],
        ])
        write_csv(self.dir / "events.csv", [
            "enabled", "id", "date", "forceId", "type", "title", "description", "locationName",
            "lat", "lng", "importance", "sourceIds", "certainty", "layer", "datePrecision", "sequence",
        ], [
            ["FALSE", "disabled", "19350115", "f1", "行军", "Old", "", "Place A", "27.7", "106.9",
             "3", "old", "low", "march", "day", "1"],
        ])
        write_csv(self.dir / "person_events.csv", ["personId", "eventId", "sourceIds"], [
            ["p1", "disabled", "old"],
        ])

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def payload(self) -> dict:
        return {
            "sources": [{"id": "s1", "title": "Source", "sourceType": "authoritative"}],
            "persons": [{"id": "p2", "name": "Person", "forceId": "f1", "sourceIds": "s1"}],
            "events": [{
                "id": "e2", "date": "19350116", "forceId": "f1", "type": "行军", "title": "New",
                "locationName": "Place A", "lat": "27.7", "lng": "106.9", "sourceIds": "s1",
            }],
            "links": [{"personId": "p2", "eventId": "e2", "sourceIds": "s1"}],
        }

    def test_prepare_does_not_write_and_apply_is_idempotent(self) -> None:
        pending = import_sourced_json.prepare(self.dir, self.payload())
        self.assertEqual(set(pending), {"sources.csv", "persons.csv", "events.csv", "person_events.csv"})
        self.assertFalse(list(self.dir.glob("*.tmp")))
        before = (self.dir / "events.csv").read_bytes()
        self.assertIn(b"disabled", before)
        self.assertNotIn(b"e2", before)

        import_sourced_json.apply_changes(self.dir, pending)
        with (self.dir / "events.csv").open(encoding="utf-8-sig", newline="") as handle:
            events = list(csv.DictReader(handle))
        self.assertEqual([row["id"] for row in events], ["disabled", "e2"])
        self.assertEqual(events[0]["enabled"], "FALSE")
        self.assertEqual(events[1]["enabled"], "TRUE")
        self.assertEqual(events[1]["date"], "19350116")

        self.assertEqual(import_sourced_json.prepare(self.dir, self.payload()), {})

    def test_unknown_column_and_bad_source_type_reject_whole_batch(self) -> None:
        before = (self.dir / "sources.csv").read_bytes()
        bad_column = self.payload()
        bad_column["sources"][0]["unexpected"] = "x"
        with self.assertRaises(ValueError):
            import_sourced_json.prepare(self.dir, bad_column)
        bad_type = self.payload()
        bad_type["sources"][0]["sourceType"] = "rumor"
        with self.assertRaises(ValueError):
            import_sourced_json.prepare(self.dir, bad_type)
        with self.assertRaises(ValueError):
            import_sourced_json.prepare(self.dir, [])
        self.assertEqual((self.dir / "sources.csv").read_bytes(), before)


class CachePolicyTests(unittest.TestCase):
    """v46 decision: project data fetches revalidate with 'no-cache', never 'no-store'."""

    def test_data_fetches_use_revalidation_not_no_store(self) -> None:
        offenders = []
        checked = 0
        for folder in ("js", "admin"):
            for path in sorted((ROOT / folder).glob("*.js")):
                for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    if "fetch(" not in line:
                        continue
                    checked += 1
                    if "no-store" in line or "no-cache" not in line:
                        offenders.append(f"{path.relative_to(ROOT)}:{lineno}: {line.strip()}")
        self.assertGreater(checked, 0)
        self.assertEqual([], offenders)


if __name__ == "__main__":
    unittest.main()
