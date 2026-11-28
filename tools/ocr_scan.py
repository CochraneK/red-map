#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ocr_scan.py — 用 RapidOCR 把扫描 PDF 逐页转成带页码锚点的 Markdown（P2）。

合规边界（用户 2026-11-26 授权处理本地已有扫描件）：
  - 只读本地已有 PDF，不下载、不删除原件；
  - 产物落 research_private/（git 忽略），不提交、不发布扫描件原文；
  - 来源标注由调用方提供（--source-note），如实记录版权状态；
  - 只作研究候选，入表需另行权威核验。

用法：
  python tools/ocr_scan.py <pdf> --out research_private/ebooks/ocr/<name>.md \\
      --dpi 150 --source-note "本地扫描件（Anna's Archive 获取），版权状态未核实"
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import fitz  # PyMuPDF
from rapidocr_onnxruntime import RapidOCR

BASE = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--out", required=True)
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--source-note", default="本地扫描件，来源与版权状态未核实")
    ap.add_argument("--max-pages", type=int, default=0, help="0=全部")
    args = ap.parse_args()

    src = Path(args.pdf)
    out = Path(args.out)
    if not src.exists():
        print(f"[ERROR] 文件不存在: {src}", file=sys.stderr)
        return 1
    # 安全：产物必须在 research_private/ 下
    try:
        out.resolve().relative_to((BASE / "research_private").resolve())
    except ValueError:
        print("[ERROR] 输出必须在 research_private/ 下", file=sys.stderr)
        return 1

    engine = RapidOCR()
    doc = fitz.open(src)
    total = len(doc)
    limit = min(total, args.max_pages) if args.max_pages else total
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# OCR 文本：{src.name}",
        "",
        f"> 来源标注：{args.source_note}",
        f"> 页数：{limit} / {total}；DPI={args.dpi}；引擎=RapidOCR(ONNX)",
        "> 仅作研究候选，非发布内容；引用须经权威源核验。",
        "",
    ]
    t0 = time.time()
    ok_pages = 0
    for i in range(limit):
        page = doc[i]
        pix = page.get_pixmap(matrix=fitz.Matrix(args.dpi / 72, args.dpi / 72))
        img_bytes = pix.tobytes("png")
        result, _ = engine(img_bytes)
        text_lines = [item[1] for item in result] if result else []
        lines.append(f"## 第 {i + 1} 页")
        lines.append("")
        lines.extend(text_lines)
        lines.append("")
        if text_lines:
            ok_pages += 1
        if (i + 1) % 10 == 0:
            print(f"[INFO] {i + 1}/{limit} 页，{time.time() - t0:.0f}s", file=sys.stderr)
    doc.close()
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] {limit} 页 → {out}（有文本 {ok_pages} 页，{time.time() - t0:.0f}s）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
