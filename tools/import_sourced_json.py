#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""import_sourced_json.py — 通用 sourced_research JSON → 表格幂等导入。

用法：python tools/import_sourced_json.py <json> [--apply]
JSON 可含 sources / persons / links / events 四个数组；键可选，缺省留空。
按 id 去重，重复跳过；中文文案全在 JSON，脚本无中文字符串字面量。
不修改发布 JSON：之后必须跑 python tools/pipeline.py。
"""
import csv
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
EDIT = BASE / "data_edit"
DATA = Path(sys.argv[1])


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
    for k in ("sources", "persons", "links", "events"):
        d.setdefault(k, [])

    if d["sources"]:
        rows = read("sources.csv")
        have = {r["id"] for r in rows}
        fields = list(rows[0].keys())
        n = 0
        for item in d["sources"]:
            if item["id"] in have:
                continue
            r = {k: "" for k in fields}
            r.update(item)
            rows.append(r)
            have.add(item["id"])
            n += 1
        print("sources:", n)
        if apply and n:
            write("sources.csv", rows)

    if d["events"]:
        rows = read("events.csv")
        have = {r["id"] for r in rows}
        fields = list(rows[0].keys())
        defaults = {k: "" for k in fields}
        defaults.update(enabled="TRUE", datePrecision="day", sequence="9999",
                        layer="march", type="行军", importance="3", certainty="medium")
        n = 0
        for item in d["events"]:
            if item["id"] in have:
                continue
            r = dict(defaults)
            r.update(item)
            r["displayDate"] = r.get("displayDate") or r.get("date", "")
            rows.append(r)
            have.add(item["id"])
            n += 1
        print("events:", n)
        if apply and n:
            write("events.csv", rows)

    if not apply:
        print("dry-run; pass --apply")


if __name__ == "__main__":
    main()
