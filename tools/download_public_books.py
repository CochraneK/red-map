#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""精选并批量下载长征相关公版书（Wikimedia Commons，合法公版）。

只下：① 芦山征访资料汇编 SSID-11441796~99 ② 中文红军/长征/苏维埃主题
③ 明确中国革命相关英文原著 ④ 远东法庭日军侵华文档（敌军层）。
排除：家谱/苗圃/小说/地质/无关 Red Star。
"""
import json, os, re, sys, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "research_private" / "ebooks" / "workflow" / "downloads"
META = BASE / "research_private" / "ebooks" / "workflow" / "public_books_manifest.json"
for k in ("HTTP_PROXY","HTTPS_PROXY","http_proxy","https_proxy","ALL_PROXY","all_proxy"):
    os.environ.pop(k, None)
os.environ["NO_PROXY"]="*"; os.environ["no_proxy"]="*"
UA = {"User-Agent": "RedMapResearch/1.0 (public domain Long March books; contact: local)"}

books = json.loads((BASE / "research_private" / "ebooks" / "workflow" / "selected_books.json").read_text(encoding="utf-8"))

# 严格精选规则
INCLUDE = re.compile(r"SSID-11441|SSID-10007168|中国现代史|中国工农红军|红军|长征|苏维埃|"
                     r"Why China Sees Red|Red Star in Samarkand|Shoes and rations for a long march|"
                     r"NDL12921|NDL10270|NDL11920|抗日| beds", re.I)
EXCLUDE = re.compile(r"Genealogy|Smedley family|Matlock Bank|fruit and ornamental|Red Star brand|"
                     r"Red Star trees|Red Star Line|snow storm|Abode Of Snow|Colville family|"
                     r"golden house|thermohaline|Pros. Doc. No. 188[0-5]$", re.I)

selected = [b for b in books if INCLUDE.search(b["title"]) and not EXCLUDE.search(b["title"])]
# 芦山4辑优先，其余按大小
selected.sort(key=lambda b: (0 if "SSID-11441" in b["title"] else 1, -b["size"]))
print(f"selected {len(selected)} books to download")
for b in selected:
    print(f"  {b['size']//1024//1024:>4}MB {b['title'][:80]}")

apply = "--apply" in sys.argv
if not apply:
    print("dry-run; pass --apply")
    sys.exit(0)

OUT.mkdir(parents=True, exist_ok=True)
manifest = []
for i, b in enumerate(selected):
    safe = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff._-]", "_", b["title"].replace("File:", ""))[:110]
    target = OUT / safe
    rec = dict(b)
    rec["localPath"] = str(target.relative_to(BASE))
    rec["sourceNote"] = f"Wikimedia Commons public-domain scan; license={b['license']}; file page via Commons search"
    if target.exists() and target.stat().st_size > 1000:
        rec["downloaded"] = True
        print(f"[SKIP] {safe[:50]}")
        manifest.append(rec)
        continue
    for attempt in range(3):
        try:
            req = urllib.request.Request(b["url"], headers=UA)
            with urllib.request.urlopen(req, timeout=400) as r, open(target, "wb") as f:
                while True:
                    chunk = r.read(131072)
                    if not chunk: break
                    f.write(chunk)
            rec["downloaded"] = True
            print(f"[OK] {safe[:55]} ({target.stat().st_size//1024//1024}MB)")
            break
        except Exception as e:
            rec["downloaded"] = False
            rec["error"] = str(e)[:150]
            print(f"[FAIL#{attempt+1}] {b['title'][:40]}: {str(e)[:80]}", file=sys.stderr)
            time.sleep(3 * (attempt + 1))
            if target.exists():
                target.unlink()
    manifest.append(rec)
    time.sleep(1.5)  # 限速防 429

META.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
ok = sum(1 for m in manifest if m.get("downloaded"))
print(f"\ndone: {ok}/{len(manifest)} downloaded; manifest={META}")
