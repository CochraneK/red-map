#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the lightweight project checks used before publishing.

The project intentionally has no package manager setup. This script keeps the
repeatable checks in one place so GitHub Pages data and the table source stay in
sync.
"""
from __future__ import annotations

import contextlib
import csv
from collections import defaultdict
from datetime import date
import importlib.util
import io
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from schema import (
    AUTHORITATIVE_SOURCE_TYPES,
    VALID_CERTAINTIES,
    VALID_DATE_PRECISIONS,
    VALID_EVENT_TYPES,
    VALID_LAYERS,
    VALID_SOURCE_TYPES,
    is_authoritative_source,
    is_enabled,
    normalize_source_type,
)

ROOT = Path(__file__).resolve().parents[1]

GAME_SOURCE_ID = "src_steam_longmarch_1934_1936"
# 经人工考据核验的真实长距离跨越（>300km）白名单：(prev_event_id, next_event_id)
ALLOWED_MARCH_JUMPS = {
    ("r2_19360328_wumeng", "r2_19360425_shigu"),  # 红二、六军团1936年3月28日至4月25日横穿滇中至石鼓（28天392km）
    ("sha_19360415_shenfu_committee", "sha_19360731_west_expansion"),  # 神府特区成立(陕北神木)与西征战果(陇东环县)是两独立事件，按时间相邻非连续行军
}
# 经人工核验的 >180 天相邻节点间隔（2026-05-28会议1.4/1.6：不能一下跳小半年）
ALLOWED_MARCH_TIME_GAPS = {
    ("steam_r2_19350415_0cfa8218", "r2_19351101_hejiesheng_birth"),  # 红二方面军4月转战至11月贺捷生出生，中间节点待补
    ("sha_19360414_liuzhidan_death", "sha_19361022_landingpoint"),   # 刘志丹牺牲至10月落脚点确立，中间节点待补
}
GENERIC_LICENSE_VALUES = {
    "",
    "see file page",
    "see source page",
    "unknown",
    "tbd",
    "todo",
}


def read_csv_rows(relative: str) -> list[dict[str, str]]:
    path = ROOT / relative
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [
            {str(key or "").strip(): str(value or "").strip() for key, value in row.items() if key is not None}
            for row in csv.DictReader(handle)
        ]


def split_refs(value: str) -> list[str]:
    return [part.strip() for part in re.split(r"[;；,，|｜]+", value or "") if part.strip()]


def _enabled(row: dict[str, str]) -> bool:
    return is_enabled(row.get('enabled', ''))


def check_source_type_enum() -> None:
    """sourceType 必须是显式枚举；未知/空白不再默认成 authoritative。"""
    print("[CHECK] sourceType enum")
    bad: list[str] = []
    for row in read_csv_rows("data_edit/sources.csv"):
        sid = row.get("id") or "<unnamed>"
        raw = normalize_source_type(row.get("sourceType", ""))
        if not raw:
            bad.append(f"{sid}(空白)")
        elif raw not in VALID_SOURCE_TYPES:
            bad.append(f"{sid}({raw})")
    if bad:
        raise RuntimeError(
            f"{len(bad)} 条来源的 sourceType 非法或缺失（合法值：{', '.join(sorted(VALID_SOURCE_TYPES))}）："
            + ", ".join(bad[:8])
        )
    print(f"[OK] all sources declare a known sourceType ({len(VALID_SOURCE_TYPES)} allowed values)")


def check_source_provenance_policy() -> None:
    print("[CHECK] candidate-source certainty policy")
    violations: list[str] = []
    game_only = 0
    game_ids = {GAME_SOURCE_ID} | {
        s['id'] for s in read_csv_rows('data_edit/sources.csv')
        if normalize_source_type(s.get('sourceType')) == 'game_text'
    }
    for table, label in CERTAINTY_TABLES:
        for row in read_csv_rows(f'data_edit/{table}'):
            if not _enabled(row):
                continue
            refs = set(split_refs(row.get('sourceIds', '')))
            if refs and refs <= game_ids:
                game_only += 1
                if row.get('certainty', '').strip() != 'low':
                    violations.append(f"{label}:{row.get('id') or row.get('title') or '<unnamed>'}")
    if violations:
        sample = ", ".join(violations[:10])
        raise RuntimeError(
            f"{len(violations)} 个仅由游戏文本来源支持的条目未保持 certainty=low。示例：{sample}"
        )
    print(f"[OK] game-only records keep low certainty across 4 tables: {game_only}")


# certainty=high 的事实声明必须至少有一条 authoritative 来源。
# workflow 类展品描述的是项目自身流程，不是历史事实，按项目约定豁免。
CERTAINTY_TABLES = (
    ("events.csv", "事件"),
    ("persons.csv", "人物"),
    ("exhibits.csv", "展板"),
    ("artifacts.csv", "展品"),
)


def check_non_authoritative_certainty() -> None:
    print("[CHECK] non-authoritative source certainty ceiling")
    src_types: dict[str, str] = {}
    for row in read_csv_rows("data_edit/sources.csv"):
        sid = str(row.get("id", "")).strip()
        if sid:
            src_types[sid] = normalize_source_type(row.get("sourceType", ""))
    violations: list[str] = []
    checked = 0
    for table, label in CERTAINTY_TABLES:
        for row in read_csv_rows(f"data_edit/{table}"):
            if not _enabled(row):
                continue
            if table == "artifacts.csv" and (row.get("artifactType") or "").strip().lower() == "workflow":
                continue
            certainty = row.get('certainty', '').strip()
            if certainty and certainty not in VALID_CERTAINTIES:
                raise RuntimeError(f"{label} {row.get('id')} 的 certainty 无效：{certainty}")
            if certainty != 'high':
                continue
            refs = split_refs(row.get("sourceIds", ""))
            checked += 1
            row_id = row.get("id") or row.get("title") or "<unnamed>"
            if not refs or not any(is_authoritative_source(src_types.get(r, "")) for r in refs):
                violations.append(f"{label}:{row_id}")
    if violations:
        sample = ", ".join(violations[:10])
        raise RuntimeError(
            f"{len(violations)} 个无权威来源支撑的条目错误地标为 certainty=high。示例：{sample}"
        )
    print(f"[OK] all {checked} certainty=high entries across 4 tables have authoritative source support")


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(min(1.0, a)))


def check_event_schema_and_cleanliness() -> None:
    """严格校验 certainty/layer/datePrecision/type 枚举与 locationName 洁净度。"""
    print("[CHECK] event schema enums & locationName cleanliness")
    enum_errors: list[str] = []
    dirty_locs: list[str] = []
    enabled_count = 0
    for row in read_csv_rows("data_edit/events.csv"):
        if not _enabled(row):
            continue
        enabled_count += 1
        eid = row.get("id") or "<unnamed>"
        cert = row.get("certainty", "").strip().lower()
        layer = row.get("layer", "").strip()
        prec = row.get("datePrecision", "").strip().lower()
        etype = row.get("type", "").strip()
        if cert not in VALID_CERTAINTIES:
            enum_errors.append(f"{eid}: certainty={cert!r}")
        if layer not in VALID_LAYERS:
            enum_errors.append(f"{eid}: layer={layer!r}")
        if prec not in VALID_DATE_PRECISIONS:
            enum_errors.append(f"{eid}: datePrecision={prec!r}")
        if etype not in VALID_EVENT_TYPES:
            enum_errors.append(f"{eid}: type={etype!r}")
        loc = row.get("locationName", "").strip()
        if not loc or len(loc) > 24 or any(ch in loc for ch in ('"', "《", "》", "——")):
            dirty_locs.append(f"{eid}: {loc!r}")
    if enum_errors:
        raise RuntimeError(f"事件枚举值违规（{len(enum_errors)}处）：" + "; ".join(enum_errors[:8]))
    if dirty_locs:
        raise RuntimeError(f"locationName 不洁净（{len(dirty_locs)}处）：" + "; ".join(dirty_locs[:8]))
    print(f"[OK] {enabled_count} enabled events pass strict enum & locationName checks")


def check_march_route_jumps(data: dict) -> None:
    """核心长征行军层（layer=march，非敌军）相邻节点跨度 >300km 硬门禁。"""
    print("[CHECK] core march route geographic continuity (>300km gate)")
    enemy_ids = {s["id"] for s in data.get("subjects", []) if s.get("isEnemy")}
    by_force: dict[str, list[dict]] = defaultdict(list)
    for ev in data.get("events", []):
        if ev.get("layer", "march") != "march":
            continue
        if ev.get("forceId") in enemy_ids:
            continue
        by_force[ev["forceId"]].append(ev)

    bad: list[str] = []
    whitelisted = 0
    for fid, evs in sorted(by_force.items()):
        evs.sort(key=lambda e: (e["date"], int(e.get("sequence") or 0), e["id"]))
        for a, b in zip(evs, evs[1:]):
            c1 = a["location"]["coordinates"]
            c2 = b["location"]["coordinates"]
            dist = _haversine_km(float(c1[0]), float(c1[1]), float(c2[0]), float(c2[1]))
            if dist > 300.0:
                if (a["id"], b["id"]) in ALLOWED_MARCH_JUMPS:
                    whitelisted += 1
                    continue
                bad.append(
                    f"{fid} {dist:.0f}km: {a['id']}({a['date']},{a['location']['name']}) -> "
                    f"{b['id']}({b['date']},{b['location']['name']})"
                )
    if bad:
        raise RuntimeError(f"核心行军层存在 {len(bad)} 处未授权 >300km 异常跳点：\n  " + "\n  ".join(bad[:10]))
    print(f"[OK] core march layer has 0 abnormal jumps (>300km); whitelisted genuine spans: {whitelisted}")


def check_march_time_gaps(data: dict) -> None:
    """2026-05-28会议1.4/1.6：行军层相邻节点时间跨度 >180 天需白名单。"""
    print("[CHECK] core march route time-window continuity (>180d gate)")
    enemy_ids = {s["id"] for s in data.get("subjects", []) if s.get("isEnemy")}
    by_force = defaultdict(list)
    for ev in data.get("events", []):
        if ev.get("layer", "march") != "march" or ev.get("forceId") in enemy_ids:
            continue
        by_force[ev["forceId"]].append(ev)
    bad = []
    ok = 0
    for fid, evs in sorted(by_force.items()):
        evs.sort(key=lambda e: (e["date"], int(e.get("sequence") or 0), e["id"]))
        for a, b in zip(evs, evs[1:]):
            try:
                da = date(int(a["date"][:4]), int(a["date"][5:7]), int(a["date"][8:10]))
                db = date(int(b["date"][:4]), int(b["date"][5:7]), int(b["date"][8:10]))
            except (ValueError, IndexError):
                continue
            days = (db - da).days
            if days <= 180:
                continue
            if (a["id"], b["id"]) in ALLOWED_MARCH_TIME_GAPS:
                ok += 1
                continue
            bad.append(f"{fid} {days}d: {a['id']}({a['date']}) -> {b['id']}({b['date']})")
    if bad:
        raise RuntimeError(f"核心行军层存在 {len(bad)} 处未授权 >180 天时间跳点：\n  " + "\n  ".join(bad[:10]))
    print(f"[OK] core march layer has 0 unauthorized >180d gaps; reviewed exceptions: {ok}")


def check_subjects_and_sources_hygiene() -> None:
    """禁止 subjects.csv 残留 type=person 行；禁止 sources.csv 出现重复标题。"""
    print("[CHECK] subjects & sources hygiene")
    legacy_persons = [
        r.get("id") or "<unnamed>"
        for r in read_csv_rows("data_edit/subjects.csv")
        if r.get("type", "").strip().lower() == "person"
    ]
    if legacy_persons:
        raise RuntimeError(f"subjects.csv 残留 {len(legacy_persons)} 行 type=person：{', '.join(legacy_persons[:6])}")

    seen_titles: dict[str, str] = {}
    dups: list[str] = []
    for r in read_csv_rows("data_edit/sources.csv"):
        t = r.get("title", "").strip()
        sid = r.get("id", "").strip()
        if t in seen_titles:
            dups.append(f"{t!r} ({seen_titles[t]} & {sid})")
        elif t:
            seen_titles[t] = sid
    if dups:
        raise RuntimeError(f"sources.csv 存在重复标题：" + "; ".join(dups[:6]))
    print("[OK] subjects has no legacy person rows; sources titles are unique")


def check_visual_asset_provenance() -> None:
    print("[CHECK] visual asset provenance metadata")
    unresolved: list[str] = []
    missing_page: list[str] = []
    external = 0
    for row in read_csv_rows("data_edit/visual_assets.csv"):
        if not _enabled(row):
            continue
        page = row.get("imagePageUrl", "").strip()
        license_value = row.get("license", "").strip()
        credit = row.get("credit", "").strip()
        if not page:
            # Project-authored/local screenshots may intentionally have no external source page.
            if license_value.lower() != "project asset":
                missing_page.append(row.get("id") or "<unnamed>")
            continue
        external += 1
        if not credit or license_value.lower() in GENERIC_LICENSE_VALUES:
            unresolved.append(row.get("id") or "<unnamed>")
    if missing_page:
        sample = ", ".join(missing_page[:8])
        raise RuntimeError(
            f"{len(missing_page)} visual assets have no source page and are not marked project asset. "
            f"Sample: {sample}"
        )
    if unresolved:
        sample = ", ".join(unresolved[:8])
        raise RuntimeError(
            f"{len(unresolved)}/{external} external visual assets have unresolved exact "
            f"credit/license metadata. Sample: {sample}"
        )
    print(f"[OK] exact credit/license metadata present for {external} external visual assets")


def check_gazetteer_integrity() -> None:
    print("[CHECK] historical gazetteer integrity")
    rows = read_csv_rows("data_edit/gazetteer.csv")
    expected = _load_tool('build_gazetteer').build_rows(ROOT / 'data_edit' / 'events.csv')
    if rows != expected:
        raise RuntimeError('gazetteer.csv 与启用事件不一致，请运行 tools/pipeline.py')
    if len(rows) < 100:
        raise RuntimeError(f"gazetteer.csv 记录过少（{len(rows)}）")
    bad = []
    for r in rows:
        try:
            lat = float(r.get("lat", ""))
            lng = float(r.get("lng", ""))
            if not (-90 <= lat <= 90 and -180 <= lng <= 180):
                bad.append(r.get("name", "<unnamed>"))
        except Exception:
            bad.append(r.get("name", "<unnamed>"))
    if bad:
        raise RuntimeError(f"gazetteer.csv 存在非法坐标（{len(bad)}处）：{', '.join(bad[:6])}")
    enabled_places = {
        r.get("locationName", "").strip()
        for r in read_csv_rows("data_edit/events.csv")
        if _enabled(r) and r.get("locationName", "").strip()
    }
    missing_places = sorted(enabled_places - {r.get("name", "") for r in rows})
    if missing_places:
        raise RuntimeError(f"gazetteer.csv 缺少启用事件地点（{len(missing_places)} 处）：{', '.join(missing_places[:6])}")
    disambig = sum(1 for r in rows if r.get("disambiguationNote"))
    print(f"[OK] gazetteer.csv has {len(rows)} canonical places ({disambig} with disambiguation notes)")


def check_source_registry_metadata() -> None:
    print("[CHECK] source registry metadata")
    missing: list[str] = []
    for row in read_csv_rows("data_edit/sources.csv"):
        sid = row.get("id", "") or "<unnamed>"
        absent = [field for field in ("id", "title", "publisher", "url") if not row.get(field, "").strip()]
        if absent:
            missing.append(f"{sid}({','.join(absent)})")
    if missing:
        sample = ", ".join(missing[:8])
        raise RuntimeError(f"来源登记缺少必要元数据：{sample}")
    print("[OK] source registry has id/title/publisher/url metadata")


def check_required_files() -> None:
    print("[CHECK] required project files")
    required = [
        "AGENTS.md",
        "HANDOFF.md",
        "STATUS.md",
        "DECISIONS.md",
        "PROVENANCE_STATUS.md",
        "docs/architecture.md",
        "index.html",
        "explore.html",
        "map.html",
        "index-en.html",
        "museum.html",
        "museum-immersive.html",
        "css/style.css",
        "css/shell.css",
        "css/museum.css",
        "css/scroll.css",
        "css/explore.css",
        "js/shared.js",
        "js/map-state.js",
        "js/app.js",
        "js/shell.js",
        "js/museum.js",
        "js/scroll.js",
        "js/explore.js",
        "admin/index.html", "admin/admin.js", "admin/admin.css",
        "vendor/leaflet.js", "vendor/leaflet.css", "vendor/leaflet.polylineDecorator.min.js",
        "vendor/axe.min.js", "data/memorial_sites.geojson",
        "data_edit/metadata.csv", "data_edit/subjects.csv",
        "data_edit/sources.csv",
        "data_edit/events.csv",
        "data_edit/persons.csv",
        "data_edit/person_events.csv",
        "data_edit/museum_halls.csv",
        "data_edit/exhibits.csv",
        "data_edit/artifacts.csv",
        "data_edit/visual_assets.csv",
        "data_edit/gazetteer.csv",
        "tools/extract_steam_texts.py",
        "tools/extract_unreal_text_assets.py",
        "tools/import_steam_timeline.py",
    ]
    missing = [rel for rel in required if not (ROOT / rel).exists()]
    if missing:
        raise RuntimeError("缺少必要文件：" + ", ".join(missing))
    print("[OK] required files exist")


def run(cmd: list[str]) -> None:
    print(f"[CHECK] {' '.join(cmd)}")
    completed = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    if completed.stdout:
        print(completed.stdout.strip())
    if completed.stderr:
        print(completed.stderr.strip(), file=sys.stderr)
    if completed.returncode:
        raise RuntimeError(f"命令失败：{' '.join(cmd)}")


def check_json() -> dict:
    path = ROOT / "data" / "long_march_events.json"
    print(f"[CHECK] JSON parse: {path.relative_to(ROOT)}")
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in ("subjects", "sources", "events", "persons", "personEvents", "museum"):
        if not isinstance(data.get(key), list):
            if key == "museum" and isinstance(data.get(key), dict):
                continue
            raise RuntimeError(f"{path} 缺少字段或字段类型错误：{key}")
    museum = data.get("museum", {})
    for key in ("halls", "exhibits", "artifacts", "visualAssets"):
        if not isinstance(museum.get(key), list):
            raise RuntimeError(f"{path} 缺少 museum.{key} 数组")
    print(
        "[OK] data counts: "
        f"subjects={len(data['subjects'])}, sources={len(data['sources'])}, events={len(data['events'])}, "
        f"persons={len(data['persons'])}, halls={len(museum['halls'])}, visuals={len(museum['visualAssets'])}"
    )
    return data


def check_generated_json_matches() -> None:
    with tempfile.TemporaryDirectory(prefix="red-map-check-") as tmp:
        out = Path(tmp) / "long_march_events.json"
        run([sys.executable, "tools/build_json_from_tables.py", "--out", str(out)])
        generated = json.loads(out.read_text(encoding="utf-8"))
    current = json.loads((ROOT / "data" / "long_march_events.json").read_text(encoding="utf-8"))
    if generated != current:
        raise RuntimeError("data_edit/*.csv 生成的 JSON 与 data/long_march_events.json 不一致")
    print("[OK] table source reproduces published JSON")


def _load_tool(name: str):
    spec = importlib.util.spec_from_file_location(f"_redmap_{name}", ROOT / "tools" / f"{name}.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载工具模块：{name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_derived_artifacts(data: dict) -> None:
    """references.json / REFERENCES.md / variant_groups.json 必须能由表格重算出来。

    CI 只跑 check_project，不跑 pipeline；这三份派生文件此前可以无限期过期。
    """
    print("[CHECK] derived artifacts freshness (references / bibliography / variants)")
    bcd = _load_tool("build_cited_details")
    rows, _ = bcd.build_rows(
        ROOT / "data_edit" / "sources.csv",
        ROOT / "data_edit" / "events.csv",
        ROOT / "data_edit" / "persons.csv",
    )
    expected_doc = bcd.reference_document(rows)
    expected_refs = expected_doc['references']
    ref_doc = json.loads((ROOT / "data" / "references.json").read_text(encoding="utf-8"))
    if expected_doc != ref_doc:
        raise RuntimeError(
            "data/references.json 与 sources.csv 不一致；请运行 tools/build_cited_details.py"
        )

    brm = _load_tool("build_references_md")
    expected_md = "\n".join(brm.build_lines(ref_doc, len(data.get("events", []))))
    actual_md = (ROOT / "REFERENCES.md").read_text(encoding="utf-8")
    if expected_md != actual_md:
        raise RuntimeError(
            "REFERENCES.md 与 references.json 不一致；请运行 tools/build_references_md.py"
        )

    bvg = _load_tool("build_variant_groups")
    with tempfile.TemporaryDirectory(prefix="red-map-variant-") as tmp:
        out = Path(tmp) / "variant_groups.json"
        with contextlib.redirect_stdout(io.StringIO()):
            bvg.build(src=ROOT / "data" / "long_march_events.json", out_path=out)
        expected_variants = json.loads(out.read_text(encoding="utf-8"))
    actual_variants = json.loads((ROOT / "data" / "variant_groups.json").read_text(encoding="utf-8"))
    if expected_variants != actual_variants:
        raise RuntimeError(
            "data/variant_groups.json 与发布 JSON 不一致；请运行 tools/build_json_from_tables.py"
        )
    print(
        f"[OK] references.json ({len(expected_refs)}), REFERENCES.md, "
        f"variant_groups.json ({len(actual_variants.get('groups', []))}) match the tables"
    )


def check_js_syntax() -> None:
    node = shutil.which("node")
    if not node:
        print("[WARN] 未找到 node，跳过 JS 语法检查")
        return
    for rel in (
        "js/shared.js",
        "js/map-state.js",
        "js/app.js",
        "js/shell.js",
        "js/museum.js",
        "js/scroll.js",
        "js/explore.js",
        "js/immersive.js",  # archived 3D hall, kept for reference; must stay valid JS
        "admin/admin.js",
    ):
        run([node, "--check", rel])


def check_python_syntax() -> None:
    py_files = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "tools").glob("*.py"))
    test_files = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "tests").glob("*.py"))
    run([sys.executable, "-m", "py_compile", *py_files, *test_files])


def check_inline_handlers_removed() -> None:
    print("[CHECK] admin inline event handlers")
    offenders: list[str] = []
    for rel in ("admin/index.html", "admin/admin.js"):
        path = ROOT / rel
        text = path.read_text(encoding="utf-8")
        for pattern in ("onclick=", "window.openEventModal", "window.deleteEvent", "window.openSubjectModal", "window.deleteSubject"):
            if pattern in text:
                offenders.append(f"{rel}: contains {pattern}")
    if offenders:
        raise RuntimeError("\n".join(offenders))
    print("[OK] admin actions use delegated listeners")


def check_review_ledger(data: dict) -> None:
    """核验台账门禁：判定"入库"的候选必须有对应发布事件（闭环审计）。

    注意：台账在 gitignored 的 research_private/ 下，CI 新 checkout 里不存在，
    因此本检查是**本地门禁**，不能当作 CI 的闭环证明。
    """
    print("[CHECK] review ledger integrity (local-only; private ledger is gitignored)")
    ledger = ROOT / "research_private" / "book_candidates" / "review_ledger.csv"
    if not ledger.exists():
        print("[OK] skipped locally/CI: private review ledger not present (local-only check)")
        return
    with open(ledger, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    event_ids = {e["id"] for e in data.get("events", [])}
    bad = [r["candidateId"] for r in rows
           if r.get("decision") == "入库" and r.get("eventId") not in event_ids]
    if bad:
        raise RuntimeError(f"核验台账判定入库但事件不存在：{bad[:10]}")
    print(f"[OK] review ledger has {len(rows)} decisions, all '入库' rows resolve to published events")


def check_translation_placeholders(data: dict) -> None:
    print("[CHECK] English placeholder fields")
    placeholders = [
        event["id"]
        for event in data.get("events", [])
        if "This node marks" in str(event.get("descriptionEn", ""))
    ]
    if placeholders:
        sample = ", ".join(placeholders[:8])
        print(f"[WARN] {len(placeholders)} events still use generated English placeholders. Sample: {sample}")
    else:
        print("[OK] no generated English placeholder descriptions")


def main() -> int:
    try:
        check_required_files()
        data = check_json()
        check_generated_json_matches()
        check_derived_artifacts(data)
        check_python_syntax()
        check_js_syntax()
        check_inline_handlers_removed()
        check_source_registry_metadata()
        check_source_type_enum()
        check_subjects_and_sources_hygiene()
        check_event_schema_and_cleanliness()
        check_march_route_jumps(data)
        check_march_time_gaps(data)
        check_source_provenance_policy()
        check_non_authoritative_certainty()
        check_visual_asset_provenance()
        check_gazetteer_integrity()
        check_review_ledger(data)
        check_translation_placeholders(data)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    print("[OK] project checks completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
