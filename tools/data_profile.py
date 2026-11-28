#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data_profile.py — 发布数据多维画像（可复现分析，不改数据）。

用法：python tools/data_profile.py
输出：research_private/sourced_research/data_profile.md
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
d = json.loads((BASE / "data" / "long_march_events.json").read_text(encoding="utf-8"))
events, persons = d["events"], d["persons"]
subjects = {s["id"]: s for s in d["subjects"]}
visuals = d["museum"].get("visualAssets", [])
variants = json.loads((BASE / "data" / "variant_groups.json").read_text(encoding="utf-8"))

L = [
    "# 红飘带项目数据画像（自动生成）",
    "",
    "> `python tools/data_profile.py` 生成；读发布 JSON，不改数据。",
    "",
    "## 总量",
    "",
    f"- events **{len(events)}** / persons **{len(persons)}** / sources **{len(d['sources'])}** / subjects **{len(d['subjects'])}**",
    f"- gazetteer **{len(d['gazetteer'])}** / visualAssets **{len(visuals)}** / variantGroups **{len(variants.get('groups', []))}**",
    f"- museum: halls {len(d['museum'].get('halls',[]))} / exhibits {len(d['museum'].get('exhibits',[]))} / artifacts {len(d['museum'].get('artifacts',[]))}",
    "",
    "## 分层 × 证据等级",
    "",
    "| 分层 | high | medium | low | 合计 |",
    "|---|---:|---:|---:|---:|",
]
cross = defaultdict(Counter)
for e in events:
    cross[e.get("layer", "march")][e.get("certainty", "low")] += 1
for layer in sorted(cross):
    c = cross[layer]
    L.append(f"| {layer} | {c['high']} | {c['medium']} | {c['low']} | {sum(c.values())} |")

L += ["", "## 主体事件数 × 证据", "", "| 主体 | 合计 | high | medium | low |", "|---|---:|---:|---:|---:|"]
byf = defaultdict(Counter)
for e in events:
    byf[e["forceId"]][e.get("certainty", "low")] += 1
for fid, c in sorted(byf.items(), key=lambda x: -sum(x[1].values())):
    name = subjects.get(fid, {}).get("shortName") or subjects.get(fid, {}).get("name", fid)
    L.append(f"| {name} | {sum(c.values())} | {c['high']} | {c['medium']} | {c['low']} |")

L += ["", "## 年份分布（1934–36 占绝大多数）", ""]
years = Counter(e["date"][:4] for e in events)
for y in sorted(years):
    L.append(f"- {y}: {years[y]}")

L += ["", "## 类型 / 日期精度", "", f"- 类型: {dict(Counter(e.get('type','?') for e in events))}",
      f"- 日期精度: {dict(Counter(e.get('datePrecision','?') for e in events))}", ""]

L += ["## 数据健康度", ""]
used = set()
for e in events:
    used.update(e.get("sourceIds", []))
for p in persons:
    used.update(p.get("sourceIds", []))
all_s = {s["id"] for s in d["sources"]}
links = d.get("personEvents", [])
pe = {l.get("personId") for l in links}
health = [
    ("来源引用率", f"{len(used)}/{len(all_s)} ({len(used)/len(all_s)*100:.0f}%)"),
    ("零引用来源", ", ".join(sorted(all_s - used)) or "无"),
    ("人物关联率", f"{len(pe)}/{len(persons)} ({len(pe)/len(persons)*100:.0f}%)；links={len(links)}"),
    ("人物英文名", f"{sum(1 for p in persons if p.get('nameEn'))}/{len(persons)}"),
    ("人物 summaryEn", f"{sum(1 for p in persons if p.get('summaryEn'))}/{len(persons)}"),
    ("人物 portrait 字段", f"{sum(1 for p in persons if p.get('portrait'))}/{len(persons)}（靠 visualAssets 补图）"),
    ("地名词典", f"{len(d['gazetteer'])} 条，{sum(1 for g in d['gazetteer'] if g.get('disambiguationNote'))} 条消歧注释"),
    ("视觉资产版权", str(dict(Counter(v.get('license','?') for v in visuals)))),
]
for k, v in health:
    L.append(f"- **{k}**: {v}")

out = BASE / "research_private" / "sourced_research" / "data_profile.md"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"data profile: {out}")
