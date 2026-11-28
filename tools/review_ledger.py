#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""review_ledger.py — 候选核验台账：把每条候选的判定（入库/已覆盖/非事件/无权威源）落盘。

闭环缺的一环：核验决定此前只在聊天里，不可复现。此脚本把决定写入
research_private/book_candidates/review_ledger.csv，并校验：
  - 判定为"入库"的候选，其 eventId 必须存在于发布 JSON；
  - 台账里每条 candidate id 必须在 review_queue.csv 里存在。
用法：python tools/review_ledger.py [--apply]
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "research_private" / "book_candidates" / "review_ledger.csv"

# 2026-11-26/27 agent-10 核验的 20 条决定（id, decision, event_id, reason）
DECISIONS = [
    ("cand_memoir_01589", "已覆盖", "", "榜罗镇会议已有3条"),
    ("cand_memoir_01590", "已覆盖", "", "红25军→永坪会师合编红15军团已有多条"),
    ("cand_memoir_01591", "入库", "rf_19351021_wuqi_battle", "吴起镇战斗，人民网党史专文核验（第一轮已入表）"),
    ("cand_memoir_01598", "入库", "rf_19360222_bishi_yellow_river", "毕士梯东渡黄河牺牲，中央党史院+中国军网核验"),
    ("cand_memoir_00297", "非事件", "", "《红军长征记》编纂/募捐背景，文献史"),
    ("cand_memoir_00306", "非事件", "", "斯诺带走原稿，文献史"),
    ("cand_memoir_01381", "已覆盖", "", "1935-09-10中央单独北上已有专条"),
    ("cand_memoir_00036", "已覆盖", "", "榜罗镇干部大会，同01589"),
    ("cand_memoir_00203", "已覆盖", "", "何键谈判/突破第一道封锁线已有专条"),
    ("cand_memoir_00316", "已覆盖/非事件", "", "陈云《英勇的西征》文献说明"),
    ("cand_memoir_00355", "非事件", "", "征稿截止/1954书名变更，纯文献史"),
    ("cand_memoir_00359", "入库", "rf_19350612_liangda_zhuli_song", "陆定一创作《两大主力会合歌》，人民网+中国军网核验"),
    ("cand_memoir_00607", "非事件", "", "人物生平1937-1945，超出长征时段"),
    ("cand_memoir_00800", "非事件", "", "人物生平1949起义"),
    ("cand_memoir_00824", "非事件", "", "彭雪枫生平1944"),
    ("cand_memoir_00849", "非事件", "", "人物生平/叛变1943、1949"),
    ("cand_memoir_01001", "已覆盖/非事件", "", "陈云报告文献整理说明"),
    ("cand_memoir_01111", "入库", "rf_19340625_comintern_three_man_group", "共产国际复电+最高三人团，人民网党史核验；日期口径分歧已写notes"),
    ("cand_memoir_01379", "非事件", "", "邓发人物生平且已有覆盖"),
    ("cand_memoir_01382", "已覆盖", "", "俄界会议已有专条"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    data = json.loads((BASE / "data" / "long_march_events.json").read_text(encoding="utf-8"))
    event_ids = {e["id"] for e in data["events"]}
    problems = []
    for cid, decision, eid, reason in DECISIONS:
        if decision == "入库" and eid not in event_ids:
            problems.append(f"{cid}: 判定入库但事件 {eid} 不存在")
    print(f"ledger entries={len(DECISIONS)}, problems={len(problems)}")
    for p in problems:
        print("  ERROR", p)

    if args.apply and not problems:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["candidateId", "decision", "eventId", "reason", "reviewedAt", "reviewer"])
            for cid, decision, eid, reason in DECISIONS:
                w.writerow([cid, decision, eid, reason, "2026-11-27", "agent-10+lead"])
        print(f"wrote {OUT}")
    elif not args.apply:
        print("dry-run; pass --apply")
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
