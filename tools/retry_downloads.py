"""慢速重试失败的公版书下载（429 限流后，间隔 12 秒）。"""
import json, os, time, urllib.request
from pathlib import Path
BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "research_private" / "ebooks" / "workflow" / "downloads"
META = BASE / "research_private" / "ebooks" / "workflow" / "public_books_manifest.json"
for k in ("HTTP_PROXY","HTTPS_PROXY","http_proxy","https_proxy","ALL_PROXY","all_proxy"):
    os.environ.pop(k, None)
os.environ["NO_PROXY"]="*"; os.environ["no_proxy"]="*"
UA={"User-Agent":"RedMapResearch/1.0 (slow retry, public domain books; contact: local)"}

manifest = json.loads(META.read_text(encoding="utf-8"))
failed = [r for r in manifest if not r.get("downloaded")]
print("retry", len(failed), "books")
import re
for i, rec in enumerate(failed):
    safe = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff._-]", "_", rec["title"].replace("File:", ""))[:110]
    target = OUT / safe
    time.sleep(12)
    for attempt in range(2):
        try:
            req = urllib.request.Request(rec["url"], headers=UA)
            with urllib.request.urlopen(req, timeout=400) as r, open(target, "wb") as f:
                while True:
                    c = r.read(131072)
                    if not c: break
                    f.write(c)
            rec["downloaded"] = True
            rec.pop("error", None)
            print(f"[OK] {safe[:55]} ({target.stat().st_size//1024//1024}MB)")
            break
        except Exception as e:
            rec["error"] = str(e)[:150]
            print(f"[FAIL] {rec['title'][:40]}: {str(e)[:70]}")
            time.sleep(20)
META.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
print("done; total downloaded:", sum(1 for r in manifest if r.get("downloaded")))
