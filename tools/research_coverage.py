#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""research_coverage.py — 史料覆盖度看板（P4，闭环的仪表盘）。

读发布数据 + candidate 产物，输出主体 × 时间 × 证据等级的覆盖矩阵与缺口排序。
不修改任何表格或发布数据；所有产物落 research_private/（git 忽略）。

用法：
  python tools/research_coverage.py                 # 打印摘要 + 写报告
  python tools/research_coverage.py --fail-on-empty # 硬门禁：核心行军层某格全空则失败
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data" / "long_march_events.json"
OUT = BASE / "research_private" / "sourced_research" / "coverage_report.md"

# 核心长征时间桶（1934-10 ~ 1936-12），按季度
BUCKETS = [
    ("1934Q4", "1934-10-01", "1934-12-31"),
    ("1935Q1", "1935-01-01", "1935-03-31"),
    ("1935Q2", "1935-04-01", "1935-06-30"),
    ("1935Q3", "1935-07-01", "1935-09-30"),
    ("1935Q4", "1935-10-01", "1935-12-31"),
    ("1936Q1", "1936-01-01", "1936-03-31"),
    ("1936Q2", "1936-04-01", "1936-06-30"),
    ("1936Q3", "1936-07-01", "1936-09-30"),
    ("1936Q4", "1936-10-01", "1936-12-31"),
]
CERTAINTIES = ["high", "medium", "low"]


def bucket_of(date: str) -> str | None:
    for name, lo, hi in BUCKETS:
        if lo <= date <= hi:
            return name
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fail-on-empty", action="store_true")
    args = ap.parse_args()

    d = json.loads(DATA.read_text(encoding="utf-8"))
    subjects = {s["id"]: s for s in d.get("subjects", [])}
    forces = [(fid, s.get("shortName") or s.get("name", fid))
              for fid, s in subjects.items() if s.get("type") == "force"]

    events = [e for e in d.get("events", []) if e.get("enabled", True)
              and e.get("layer") in ("march", "spark_march")]
    grid: dict[tuple[str, str], Counter] = defaultdict(Counter)
    out_of_range = 0
    for e in events:
        b = bucket_of(e.get("date", ""))
        if not b:
            out_of_range += 1
            continue
        grid[(e["forceId"], b)][e.get("certainty", "low")] += 1

    lines = [
        "# 史料覆盖度报告（自动生成）",
        "",
        "> 由 `python tools/research_coverage.py` 生成。读发布 JSON，不改数据。",
        "> 覆盖度 = 主体 × 时间桶 × 证据等级的事件条目数；空格表示缺少可核验叙事，不等于史实不存在。",
        "",
        f"发布数据：events={len(d.get('events', []))}, persons={len(d.get('persons', []))}; "
        f"纳入覆盖矩阵的行军/星火事件={len(events)}（范围外 {out_of_range} 条）。",
        "",
        "## 主体 × 时间 × 证据等级",
        "",
        "| 主体 | " + " | ".join(name for name, _, _ in BUCKETS) + " |",
        "|---|" + "---|" * len(BUCKETS),
    ]
    empty_cells = []
    for fid, label in forces:
        row = []
        for name, _, _ in BUCKETS:
            c = grid.get((fid, name), Counter())
            total = sum(c.values())
            hi, med, low = c["high"], c["medium"], c["low"]
            row.append(f"**{total}** (H{hi}/M{med}/L{low})" if total else "—")
            if total == 0 and not subjects[fid].get("isEnemy"):
                empty_cells.append((fid, label, name))
        lines.append(f"| {label} | " + " | ".join(row) + " |")

    lines += ["", "## 缺口排序（非敌军主体，核心时间桶内空格）", ""]
    if empty_cells:
        lines.append("| 主体 | 时间桶 | 建议动作 |")
        lines.append("|---|---|---|")
        for fid, label, name in empty_cells[:40]:
            lines.append(f"| {label} | {name} | 检索该军该时段权威史料；无可信源则保持空白并标注 |")
    else:
        lines.append("核心矩阵无空格（不代表史料完备，仅表示每格至少有一条事件）。")

    lines += [
        "",
        "## 证据等级总量",
        "",
    ]
    total = Counter(e.get("certainty", "low") for e in events)
    for k in CERTAINTIES:
        lines.append(f"- {k}: {total[k]}")

    # 待核候选：P3 抽取器的产物，不算史实，只作 backlog 指标
    cand_root = BASE / "research_private" / "book_candidates"
    lines += ["", "## 待核候选（P3 抽取器，非史实）", ""]
    if cand_root.exists():
        import csv
        batches = []
        for csvf in sorted(cand_root.rglob("book_candidates.csv")):
            # 已归档的旧批次（_superseded_）不计入活跃 backlog
            if any("_superseded_" in part for part in csvf.parts):
                continue
            try:
                with open(csvf, encoding="utf-8-sig", newline="") as fh:
                    n = sum(1 for _ in csv.DictReader(fh))
                batches.append((csvf.parent.name, n))
            except Exception:
                continue
        for name, n in batches:
            lines.append(f"- {name}: {n} 条候选（reviewStatus=pending）")
        if not batches:
            lines.append("- 暂无候选批次")
        # 优先核验队列 + 审核台账
        queues = sorted(cand_root.rglob("review_queue.csv"))
        for q in queues:
            if any("_superseded_" in part for part in q.parts):
                continue
            try:
                with open(q, encoding="utf-8-sig", newline="") as fh:
                    n = sum(1 for _ in csv.DictReader(fh))
                lines.append(f"- **{q.parent.name}/review_queue.csv**: {n} 条优先待核（已按 coverage 空格排序）")
            except Exception:
                continue
        ledger = cand_root / "review_ledger.csv"
        if ledger.exists():
            with open(ledger, encoding="utf-8-sig", newline="") as fh:
                entries = list(csv.DictReader(fh))
            from collections import Counter as _C
            by_decision = _C(e["decision"] for e in entries)
            lines.append(f"- **review_ledger.csv**: {len(entries)} 条已核判定（"
                         + "、".join(f"{k} {v}" for k, v in sorted(by_decision.items())) + "）")
            pending = max(0, sum(n for _, n in batches) - len(entries))
            lines.append(f"- 尚未核验的候选约 {pending} 条（含非优先批次）")
    else:
        lines.append("- 暂无候选批次")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"coverage report: {OUT}")
    print(f"events in matrix: {len(events)}, empty cells: {len(empty_cells)}")
    if args.fail_on_empty and empty_cells:
        raise SystemExit(f"coverage gate: {len(empty_cells)} empty cells in core matrix")


if __name__ == "__main__":
    main()
