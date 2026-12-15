#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fetch_public_books.py — 下载/登记明确公版的新对口书目（P1 扩展）。

来源分级：
  - Gutenberg（明确 public_domain）→ 直接下载 txt
  - 维基文库文件页（标注公有领域扫描件）→ 登记 URL + 下载链接，供后续 OCR
  - Internet Archive / 影子图书馆 → 不碰（版权未核实）

用法：python tools/fetch_public_books.py [--apply]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "tools"))
import ebook_workflow as ew  # noqa: E402

# 经 web 调研确认的明确公版/开放许可书目
NEW_BOOKS = [
    {
        "id": "gutenberg_41951",
        "title": "A Tale of Red Pekin",
        "author": "Constancia Serjeant",
        "rights": "public_domain",
        "basis": "Project Gutenberg ebook 41951，明确标注 public domain",
        "sourceUrl": "https://www.gutenberg.org/ebooks/41951",
        "downloadUrl": "https://www.gutenberg.org/cache/epub/41951/pg41951.txt",
        "filename": "a_tale_of_red_pekin.txt",
    },
    {
        "id": "wikisource_lushan_v5",
        "title": "中国工农红军长征在芦山征访资料汇编 第5辑",
        "author": "地方史资料",
        "rights": "public_domain",
        "basis": "维基文库文件页标注：单纯公版原作机械扫描，影像属公有领域",
        "sourceUrl": "https://zh.wikisource.org/wiki/File:SSID-11441798_中國工農紅軍長征在蘆山征訪資料匯編_第5輯.pdf",
        "downloadUrl": "",  # 维基文库需从文件页取直链，登记入口即可
        "filename": "",
    },
    {
        "id": "wikisource_lushan_v6",
        "title": "中国工农红军长征在芦山征访资料汇编 第6辑",
        "author": "地方史资料",
        "rights": "public_domain",
        "basis": "维基文库文件页标注公有领域扫描件",
        "sourceUrl": "https://zh.wikisource.org/wiki/File:SSID-11441799_中國工農紅軍長征在蘆山征訪資料匯編_第6輯.pdf",
        "downloadUrl": "",
        "filename": "",
    },
    {
        "id": "wikisource_zhanyu60",
        "title": "战旗 第60期（含「长征（二）」）",
        "author": "抗战期刊",
        "rights": "public_domain",
        "basis": "维基文库文件页，民国期刊公版扫描",
        "sourceUrl": "https://zh.wikisource.org/wiki/File:NLC404-00J006031-108086_戰旗_年第60期.pdf",
        "downloadUrl": "",
        "filename": "",
    },
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    idx = ew.BookIndex()
    down_dir = ew.DOWNLOADS
    down_dir.mkdir(parents=True, exist_ok=True)

    for b in NEW_BOOKS:
        print(f"\n## {b['title']} [{b['rights']}]")
        print(f"   basis: {b['basis']}")
        book = ew.Book(
            source="gutenberg" if b["id"].startswith("gutenberg") else "wikisource",
            source_id=b["id"],
            title=b["title"],
            author=b["author"],
            rights_status=b["rights"],
            rights_basis=b["basis"],
            source_url=b["sourceUrl"],
            download_url=b["downloadUrl"],
            online_read_url=b["sourceUrl"],
            format="txt" if b["downloadUrl"] else "pdf",
            note="P1 扩展：web 调研确认公版；后续核氏体例",
        )
        if args.apply:
            idx.upsert_candidate(book)
            print("   [索引] 已登记")
            if b["downloadUrl"]:
                target = down_dir / b["filename"]
                if not target.exists():
                    try:
                        txt = ew.fetch_text(b["downloadUrl"], timeout=45)
                        if txt:
                            target.write_text(txt, encoding="utf-8")
                            idx.mark_downloaded(book, target, ew.sha256_file(target))
                            print(f"   [下载] {target.name} ({len(txt)} chars)")
                        else:
                            print("   [WARN] 下载返回空")
                    except Exception as exc:
                        print(f"   [WARN] 下载失败: {exc}", file=sys.stderr)
                else:
                    print(f"   [跳过] 已存在 {target.name}")
            else:
                print("   [入口] 仅登记文件页（维基文库直链需人工确认）")
        else:
            print("   [dry-run]")
    print(f"\n索引统计: {idx.stats()}")


if __name__ == "__main__":
    main()
