#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 agent 产出的人物英文化 + 肖像补进表格（幂等，只填空白不覆盖）。

用法：python tools/apply_person_enrichment.py [--apply]
读取：
  research_private/sourced_research/46_person_english.json  {persons:[{id,nameEn?,summaryEn?}]}
  research_private/sourced_research/47_portraits.json        {portraits:[{personId,fileName,pageUrl,directUrl,license,author,title}]}
写入：
  data_edit/persons.csv      的 nameEn / summaryEn（仅空值填）
  data_edit/visual_assets.csv 新增肖像资产行（按 targetId 去重）
"""
import csv
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
EDIT = BASE / "data_edit"
EN = BASE / "research_private" / "sourced_research" / "46_person_english.json"
PORTRAIT = BASE / "research_private" / "sourced_research" / "47_portraits.json"


def read(name):
    with open(EDIT / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with open(EDIT / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)


def main():
    apply = "--apply" in sys.argv
    en = json.loads(EN.read_text(encoding="utf-8")) if EN.exists() else {"persons": []}
    portraits = json.loads(PORTRAIT.read_text(encoding="utf-8")) if PORTRAIT.exists() else {"portraits": []}

    # 人物英文化
    rows = read("persons.csv")
    fields = list(rows[0].keys())
    by_id = {r["id"]: r for r in rows}
    filled_name = filled_summary = 0
    for item in en.get("persons", []):
        r = by_id.get(item["id"])
        if not r:
            continue
        if item.get("nameEn") and not r.get("nameEn"):
            r["nameEn"] = item["nameEn"]; filled_name += 1
        if item.get("summaryEn") and not r.get("summaryEn"):
            r["summaryEn"] = item["summaryEn"]; filled_summary += 1
    print(f"persons: fill nameEn={filled_name}, summaryEn={filled_summary}")
    if apply and (filled_name or filled_summary):
        write("persons.csv", rows)

    # 肖像资产
    va = read("visual_assets.csv")
    vfields = list(va[0].keys())
    have = {(r.get("targetId", ""), r.get("imageUrl", "")) for r in va}
    added = 0
    for p in portraits.get("portraits", []):
        pid = p.get("personId", "")
        url = p.get("directUrl", "")
        if pid not in by_id or not url or (pid, url) in have:
            continue
        r = {k: "" for k in vfields}
        r.update({
            "enabled": "TRUE",
            "id": f"vis_portrait_{pid}",
            "targetType": "person",
            "targetId": pid,
            "title": p.get("title") or by_id[pid].get("name", pid),
            "alt": f"{by_id[pid].get('name', pid)} 肖像",
            "imageUrl": url,
            "imagePageUrl": p.get("pageUrl", ""),
            "credit": f"{p.get('author','')} / Wikimedia Commons".strip(" /"),
            "license": p.get("license", ""),
            "sort": "50",
        })
        va.append(r); have.add((pid, url)); added += 1
    print(f"visual_assets: add portraits={added}")
    if apply and added:
        write("visual_assets.csv", va)

    if not apply:
        print("dry-run; pass --apply")


if __name__ == "__main__":
    main()
