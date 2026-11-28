#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""book_pipeline.py — 把书单 manifest 接入 ebook_workflow 的检索/登记（P1）。

只做「检索 + 登记 + 状态报告」；明确绿区才下载，黄区只留在线入口，红区不碰。
复用 tools/ebook_workflow.py 的 BookIndex / cmd_search，不重复造索引。

用法：
  python tools/book_pipeline.py status          # 只报告 manifest vs 索引状态（离线）
  python tools/book_pipeline.py register        # 检索未获取绿区书目并登记候选（联网，失败优雅降级）
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
import ebook_workflow as ew  # noqa: E402

MANIFEST = BASE / "research_private" / "sourced_research" / "38_book_pipeline_manifest.json"
OUT = BASE / "research_private" / "ebooks" / "workflow" / "book_pipeline_report.md"


def load_manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["status", "register"])
    ap.add_argument("--limit", type=int, default=5)
    args = ap.parse_args()
    m = load_manifest()
    idx = ew.BookIndex()

    green = m["green"]
    to_search = [b for b in green if b["status"] == "to_search"]
    print(f"manifest: green={len(green)} yellow={len(m['yellow'])} red={len(m['red'])}; to_search={len(to_search)}")

    registered = 0
    if args.cmd == "register":
        for b in to_search:
            names = [n.strip() for n in b["source"].split(",") if n.strip()]
            print(f"\n## {b['title']} ({b['author']}) sources={names}")
            try:
                ew.cmd_search(b["query"], names, args.limit, register=True)
                registered += 1
            except Exception as exc:
                print(f"[WARN] {b['title']} 检索失败: {exc}", file=sys.stderr)

    lines = [
        "# 书籍流水线状态报告",
        "",
        "> 由 `python tools/book_pipeline.py` 生成；版权红线：绿区可下载、黄区仅在线抽取、红区不下载。",
        "",
        "## 绿区（公版/官方公开）",
        "",
        "| 书目 | 状态 | 本地产物/入口 |",
        "|---|---|---|",
    ]
    for b in green:
        target = b.get("local") or b.get("url") or "待检索"
        lines.append(f"| {b['title']} | {b['status']} | {target} |")
    lines += ["", "## 黄区（官方连载，只抽事实不下载整本）", ""]
    for b in m["yellow"]:
        lines.append(f"- {b['title']} [{b['status']}] {b.get('url','')}")
    lines += ["", "## 红区（只登记，不下载）", ""]
    for b in m["red"]:
        lines.append(f"- {b['title']} — {b.get('reason','')}")
    lines += ["", f"本轮 register 调用={registered} Green zone searches (offline-safe).", ""]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nreport: {OUT}")


if __name__ == "__main__":
    main()
