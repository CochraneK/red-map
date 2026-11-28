#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""bulk_download_books.py — 批量下载明确公版书籍（Wikimedia Commons）。

纪律：
  - 只下 LicenseShortName ∈ {Public domain, CC0, CC BY, CC BY-SA} 的 PDF/DjVu；
  - 标题必须命中相关性关键词（长征/红军/China Red Army/Smedley/Strong/Snow 等）；
  - 全部落 research_private/ebooks/workflow/downloads/，带 provenance JSON；
  - 不碰版权不明/借阅/网盘盗版。
用法：python tools/bulk_download_books.py [--apply] [--max N]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "research_private" / "ebooks" / "workflow" / "downloads"
META = BASE / "research_private" / "ebooks" / "workflow" / "bulk_download_manifest.json"
# 本机代理干扰 TLS，清掉
for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
    os.environ.pop(k, None)
os.environ["NO_PROXY"] = "*"; os.environ["no_proxy"] = "*"
UA = {"User-Agent": "RedMapResearch/1.0 (public domain books; contact: local)"}

RELEVANT = [
    r"long march", r"red army", r"chinese soviet", r"china.{0,20}red",
    r"smedley", r"anna louise strong", r"red star", r"长征", r"红军", r"苏维埃",
    r"绥德", r"榆林", r"西北", r"陕甘", r"connan", r"snow",
]
ALLOWED_LICENSE = {"Public domain", "CC0", "CC BY 2.0", "CC BY-SA 3.0", "CC BY-SA 4.0"}


def fetch(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45))


def search_books():
    queries = ["中国工农红军长征 filetype:pdf", "红军长征 filetype:pdf",
               "Long March China filetype:pdf", "China Red Army filetype:djvu",
               "Smedley China filetype:djvu", "Anna Louise Strong filetype:djvu",
               "Red Star Over China", "Chinese Soviet Republic filetype:pdf",
               "绥德州志", "长征 1937"]
    found = {}
    for q in queries:
        p = urllib.parse.urlencode({
            "action": "query", "format": "json", "generator": "search", "gsrsearch": q,
            "gsrnamespace": 6, "gsrlimit": 50, "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
        })
        try:
            d = fetch("https://commons.wikimedia.org/w/api.php?" + p)
        except Exception as e:
            print(f"[WARN] search fail {q}: {e}", file=sys.stderr)
            continue
        for pg in d.get("query", {}).get("pages", {}).values():
            ii = pg.get("imageinfo", [{}])[0]
            if ii.get("mime") not in ("application/pdf", "image/vnd.djvu", "application/vnd.djvu"):
                continue
            lic = ii.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "?")
            title = pg["title"]
            if not any(re.search(k, title, re.I) for k in RELEVANT):
                continue
            if lic not in ALLOWED_LICENSE:
                continue
            found[title] = {
                "title": title, "license": lic, "size": ii.get("size", 0),
                "url": ii.get("url", ""), "query": q,
            }
    return list(found.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--max", type=int, default=30)
    args = ap.parse_args()

    books = search_books()
    books.sort(key=lambda b: -b["size"])
    books = books[:args.max]
    print(f"relevant public-domain books: {len(books)}")
    for b in books:
        print(f"  [{b['license']:<14}] {b['size']//1024//1024:>4}MB {b['title'][:75]}")

    manifest = []
    OUT.mkdir(parents=True, exist_ok=True)
    for b in books:
        safe = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff._-]", "_", b["title"].replace("File:", ""))[:100]
        target = OUT / safe
        rec = dict(b); rec["localPath"] = str(target.relative_to(BASE))
        if args.apply and not target.exists():
            try:
                req = urllib.request.Request(b["url"], headers=UA)
                with urllib.request.urlopen(req, timeout=300) as r, open(target, "wb") as f:
                    while True:
                        chunk = r.read(131072)
                        if not chunk:
                            break
                        f.write(chunk)
                rec["downloaded"] = True
                print(f"[OK] {target.name} ({target.stat().st_size//1024//1024}MB)")
            except Exception as e:
                rec["downloaded"] = False
                rec["error"] = str(e)[:200]
                print(f"[FAIL] {b['title'][:50]}: {e}", file=sys.stderr)
        elif target.exists():
            rec["downloaded"] = True
            print(f"[SKIP] exists {target.name}")
        manifest.append(rec)

    if args.apply:
        META.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"manifest: {META}")
    else:
        print("dry-run; pass --apply")


if __name__ == "__main__":
    main()
