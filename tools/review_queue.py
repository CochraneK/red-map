#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""review_queue.py — 从候选池挑出值得人工/agent 核验的高价值小批次（P4）。

规则（可解释、可复现，不做史实判断）：
  1. 必须有日期提示（无日期的泛泛段落不进队列）。
  2. 排除作者小传/目录/来源行（含"1900-19xx"生卒、"作者简介"、"来源:"等）。
  3. 日期落在 coverage 报告的空格主体×时间桶 → 加权重排（优先补空）。
  4. 具体事件锚点（战斗/会师/会议/牺牲/渡河等）优先于泛泛的"长征/红军"。
  5. 输出 review_queue.csv + preview.md，reviewStatus=pending，绝不入正式表。

用法：
  python tools/review_queue.py --candidates research_private/book_candidates/hongjun_v2/book_candidates.csv \\
      --out research_private/book_candidates/hongjun_v2/review_queue.csv --limit 80 [--apply]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]

# 作者小传/非史实噪音特征
# 编者注/文献史/人物生平特征：不是行军事件候选，降权
NON_EVENT_MARKERS = ["指19", "本文根据", "本文记述", "编者", "注释", "原件收藏", "整理而成",
                     "征稿", "化名", "简介", " translation", "《党的文献》", "《党史资料》"]
BIO_MARKERS = ["作者简介", "简介：", "简介:", "（19", "(19", "1900-", "1906-", "1910-", "1914-",
               "生于", "逝世", "来源:", "来源：", "资源:", "章节编号", "http"]
SPECIFIC_ANCHORS = {"战斗", "战役", "会师", "会议", "牺牲", "渡河", "渡江", "起义", "围剿",
                    "游击", "根据地", "烈士", "反'围剿'", "肃反", "扩红"}

# coverage 空格（来自 coverage_report.md 主体×时间桶，2026-11-26 round1；只作优先级提示）
# 格式: (主体名片段, 时间桶) —— 这里用来源名无法判定主体，先用时间桶全局优先级
PRIORITY_BUCKETS = ["1935Q3", "1935Q4", "1936Q1", "1936Q2", "1936Q3", "1936Q4"]


def bucket_of_year(text: str) -> str | None:
    """从日期提示里提取 19xx年[MM月]，失败返回 None（绝不抛异常）。"""
    m = re.search(r"(19[0-4]\d)年(?:\s*(\d{1,2})月)?", text)
    if not m:
        return None
    y = int(m.group(1))
    if not (1934 <= y <= 1936):
        return None
    q = (int(m.group(2)) - 1) // 3 + 1 if m.group(2) else 1
    return f"{y}Q{q}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=80)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    src = Path(args.candidates)
    rows = list(csv.DictReader(open(src, encoding="utf-8-sig")))
    print(f"input candidates: {len(rows)}")

    # 读发布事件标题，降权「已被覆盖」的候选（避免把文献史重复内容排到队首）
    data = json.loads((BASE / "data" / "long_march_events.json").read_text(encoding="utf-8"))
    event_titles = [e.get("title", "") for e in data.get("events", [])]
    event_descs = [e.get("description", "") for e in data.get("events", [])]
    event_text = " ".join(event_titles) + " " + " ".join(event_descs)

    queue = []
    for r in rows:
        dates = [d for d in r.get("dateHints", "").split(";") if d]
        if not dates:
            continue
        snippet = r.get("snippet", "")
        if any(m in snippet for m in BIO_MARKERS):
            continue
        anchor = r.get("anchor", "")
        # 覆盖范围检查：从候选里取 2 个不同的 8 字中文窗口，在已发布标题+描述里找，命中则降权
        clean = re.sub(r"[^\u4e00-\u9fa5]", "", snippet)
        probes = [clean[i:i+8] for i in (0, min(len(clean)//2, 40)) if len(clean[i:i+8]) == 8]
        clean_events = re.sub(r"[^\u4e00-\u9fa5]", "", event_text)
        already = any(p in clean_events for p in probes)
        score = 0
        buckets = {b for d in dates if (b := bucket_of_year(d))}
        if buckets & set(PRIORITY_BUCKETS):
            score += 3
        if any(re.search(r"19[0-4]\d年\d{1,2}月", d) for d in dates):
            score += 2
        if anchor in SPECIFIC_ANCHORS:
            score += 2
        if len(snippet) >= 60:
            score += 1
        if already:
            score -= 2
        if any(m in snippet for m in NON_EVENT_MARKERS):
            score -= 3
        item = dict(r)
        item["priorityScore"] = str(score)
        item["coverageHint"] = "likely_covered" if already else "new_or_unclear"
        item["reviewStatus"] = "pending"
        queue.append(item)

    queue.sort(key=lambda r: (-int(r["priorityScore"]), r["id"]))
    queue = queue[:args.limit]
    print(f"review queue: {len(queue)} (scored from dated candidates)")

    if args.apply:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        if not queue:
            out.write_text("", encoding="utf-8")
            out.with_suffix(".preview.md").write_text(
                "# 待核候选优先队列（非史实）\n\n> 0 条候选满足入队条件。\n", encoding="utf-8")
            print(f"wrote empty {out}")
            return
        if queue:
            with open(out, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(queue[0].keys()))
                w.writeheader(); w.writerows(queue)
            preview = out.with_suffix(".preview.md")
            preview.write_text(
                "# 待核候选优先队列（非史实）\n\n"
                f"> {len(queue)} 条，从 {len(rows)} 条候选按 coverage 空格/日期精度/具体锚点排序。\n"
                "> 核验后经幂等脚本入表，保留 sourceId/certainty/篇目定位。\n\n"
                + "\n".join(
                    f"- **{r['id']}** score={r['priorityScore']} p{r['page']} "
                    f"{r['dateHints']} 锚点「{r['anchor']}」：{r['snippet'][:160]}"
                    for r in queue[:60]
                ) + "\n", encoding="utf-8")
            print(f"wrote {out} and {preview}")
    else:
        print("dry-run; pass --apply to write")


if __name__ == "__main__":
    main()
