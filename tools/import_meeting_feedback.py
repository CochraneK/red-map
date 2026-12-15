#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 2026-05-28 会议反馈补录 A 档权威事件（幂等，按 id 去重）。
用法：python tools/import_meeting_feedback.py [--apply]
默认 dry-run；--apply 才写表。中文文案全部在 JSON 数据文件，脚本本身无中文字符串字面量。
"""
import csv
import json
import sys
from pathlib import Path

from schema import VALID_SOURCE_TYPES, normalize_source_type

BASE = Path(__file__).resolve().parents[1]
EDIT = BASE / "data_edit"
DATA = BASE / "research_private" / "sourced_research" / "37_meeting_feedback_events.json"


def read(name):
    with open(EDIT / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with open(EDIT / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    apply = "--apply" in sys.argv
    d = json.loads(DATA.read_text(encoding="utf-8"))
    defaults = {
        "enabled": "TRUE", "displayDate": "", "datePrecision": "day", "sequence": "",
        "participants": "", "importance": "3", "notes": "", "result": "", "casualties": "",
        "redJoined": "", "redLosses": "", "enemyDefeated": "", "distanceLi": "", "victory": "",
        "poemLine": "", "poemTitle": "", "poemText": "",
        "titleEn": "", "descriptionEn": "", "locationNameEn": "",
    }

    src_rows = read("sources.csv")
    have = {r["id"] for r in src_rows}
    new_sources = [s for s in d["sources"] if s["id"] not in have]
    print("new sources:", len(new_sources), [s["id"] for s in new_sources])
    if apply and new_sources:
        fields = list(src_rows[0].keys())
        for s in new_sources:
            r = {k: "" for k in fields}
            r.update(s)
            source_type = normalize_source_type(r.get("sourceType"))
            if source_type not in VALID_SOURCE_TYPES:
                raise ValueError(f"sources.csv: invalid sourceType for {s.get('id')}")
            r["sourceType"] = source_type
            src_rows.append(r)
        write("sources.csv", src_rows)

    evt_rows = read("events.csv")
    have = {r["id"] for r in evt_rows}
    new_events = [e for e in d["events"] if e["id"] not in have]
    print("new events:", len(new_events), [e["id"] for e in new_events])
    if apply and new_events:
        fields = list(evt_rows[0].keys())
        for e in new_events:
            r = {k: defaults.get(k, "") for k in fields}
            r["enabled"] = "TRUE"
            r["displayDate"] = e["date"]
            r["datePrecision"] = "day"
            r["sequence"] = "9999"
            r.update(e)
            r["layer"] = e.get("layer") or "spark_march"
            r["certainty"] = e.get("certainty") or "low"
            evt_rows.append(r)
        write("events.csv", evt_rows)

    if not apply:
        print("dry-run only; pass --apply to write tables")


if __name__ == "__main__":
    main()
