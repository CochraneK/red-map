# Agent Handoff

## Current mission

Keep the public museum/map reproducible from structured sources while reducing historical-source, copyright, and asset-provenance ambiguity.

## Current architecture

- `data_edit/*.csv` — editable canonical records.
- `tools/build_json_from_tables.py` — deterministic compiler.
- `data/long_march_events.json` — generated publication dataset.
- map/museum/admin pages — static browser consumers.
- `research_private/` — ignored local research material.
- Steam/Unreal extraction tools — candidate-material pipeline, not publication truth.

## Current gates

1. Table → JSON reproduction must be exact.
2. Every referenced source id must resolve.
3. A public item backed only by extracted game text must remain low-certainty until independently sourced.
4. Raw third-party game extraction must stay outside Git.
5. External visual assets require provenance review; a generic “see file page” value is unresolved, not a verified license.
6. Coordinates and interpretive route layers remain visualization approximations unless separately validated.

## Immediate next actions

- Gradually replace game-only low-certainty entries with independently sourced evidence or keep them clearly marked as candidates.
- Replace generic visual-asset license placeholders with exact per-file license/attribution records.
- Extend `tools/browser_gate.py` probes when a UI behavior changes; it already covers 5-page load, axe, visual baselines, map interactions, mobile and admin CSV round-trip.
- Read data counts from `python tools/check_project.py` instead of copying manual snapshots into docs.

## 2026-11-22 update — feedback structural pass

- Read `docs/FEEDBACK_ACTION_PLAN.md` first: structured checklist extracted from the 2026-05-28 meeting transcript (`docs/feedback_meeting_20260528.txt`). Several items are marked `[已解决]` because the canonical repo had already cleaned severe route cross-contamination; the remaining actionable structural items were applied.
- Added 5 skeleton subjects (红西路军/琼崖纵队/东北抗联/东江纵队/日军) with `group` field — **no events attached**, explicitly pending authoritative sourcing. Do not treat them as verified history.
- Historical-detail items (西路军/琼崖/抗联 event timelines, 英烈牺牲细节, 新长征 图文素材, 烈士陵园地图) are intentionally left as `[需史料]` / `[决策]` — they require authoritative sources, not invention.
- `research_private/` now holds the consolidated reverse-engineering artifacts (pak tools, unpacked assets, legacy datasets, martyrs reference); it stays Git-ignored.

## 2026-11-22 sourced-research pass (v10)

- Authorized factual research is in `research_private/sourced_research/*.md` (Git-ignored; full source URLs + ⚠️ doubtful items). Published tables only carry source-backed, non-doubtful items via `tools/import_sourced_research.py`.
- `docs/GAME_CONTENT_AUDIT.md` answers "is all game content in?": No — 5,905 extracted strings / 1,028 timeline candidates vs 246 imported events (all low-certainty). Decide whether to expand import (as low-certainty clues) or keep the curated 246.
- **Doubtful items deliberately NOT imported**: 熊炳林 (no such person in authoritative sources), 陈荣香/陈文香 断肠 story ( unverifiable, likely 陈树湘 confusion), 冯白驹/王文明/曾生 exact birth-death years (left blank), 八女投江 exact year.
- Memorial layer is data-autonomous: `data/memorial_sites.geojson` (16 sites, GCJ-02) + `#memorial-toggle` on map.html; no API key needed. Some coordinates are POI/估算 — marked in each feature's `precision` field; re-verify before public display.
- 新长征 quote provenance corrected: main quote from 2016-10-21 长征胜利80周年讲话; the "一代人有一代人的长征" line is from 2019-04-30 五四讲话 — do not conflate.

## 2026-11-22 evidence model + explore UI (v11)

- Default UI is museum-first: `index.html` redirects to `museum.html`; start scripts open the museum. `explore.html` is an optional, non-default thematic entry (person/force/place/event) kept in the repo. `museum.html?person=<id>` deep-links to a person.
- To add material from books/subtitles: run the extract_* tools → review candidates in `research_private/` → only then import source-backed items with certainty <= medium. Non-authoritative sources are blocked from `certainty=high` by check_project.py.
- Scanned PDFs (local 绥德州志 etc.) need OCR first; no OCR engine is bundled. Install one (PaddleOCR/Tesseract) or use an external OCR tool, then feed the text/TXT to extract_book_candidates.py.
- Method note: "science-based enrichment" = measure coverage first (主体×时间×证据等级), prefer upgrading low→high over adding more low, deepen person-event links, then broaden. See conversation / STATUS for the four-dimension framework.

## 2026-11-22 data densification (v12/v13)

- Data now: 444 events / 94 persons / 420 person-event links / 63 high-certainty. Zero person orphans. Extended routes (西路军/琼崖/抗联/东江) each 13-15 nodes.
- Reproducible tools: `link_zero_person_events.py`, `add_key_persons.py`, `import_extended_events.py` (reads JSON in `research_private/sourced_research/`). All idempotent.
- **Biggest remaining debt**: 246 `low` (game-text) events. The 58 with importance>=4 are the best upgrade candidates; many duplicate authoritative events already in the data, so dedupe first.
- Note on tooling pitfall: hardcoding Chinese text with embedded ASCII quotes in Python source caused repeated syntax errors; final pipeline puts all Chinese copy in a JSON data file and keeps the Python script quote-free. Follow this pattern for future imports.

## 2026-11-22 low→high upgrade pass

- `tools/upgrade_game_clues.py` upgrades game-derived events with authoritative sources: reads a result JSON (in `research_private/sourced_research/upgrade_results_batch*.json`), REPLACES game source with authoritative (required — gate forbids game-text source at high certainty), disables duplicates + cleans their links, annotates keep-low. Idempotent.
- Result: high 63→79, game low 246→223. 16 events upgraded (全部中国共产党新闻网/人民网核实), 7 disabled (3 dup + 4 extraction errors).
- **Game-text extraction has systematic location splicing errors** (e.g. "在贵州遵义一带到达莫斯科", "在四川松潘毛儿盖占领西宁") — 4 such errors were disabled; they had polluted 8 person-event links. Always cross-check game-derived locationName against description before trusting.
- Still 223 game-text low events — biggest remaining credibility debt. Prioritize by importance=4, but dedupe against existing authoritative events first (many are alternate phrasings of the same event).

## 2026-11-22 multi-source capture + literature extraction

- **ASR/subtitle toolchain** ready but low-yield at current quality: `tools/asr_to_srt.py` (faster-whisper-base from `C:/Users/cunyi/.workbuddy/skills/whisper-openai-shim/models`, run with `envs/default` python), `tools/correct_asr_terms.py` (domain term fix). B站 has no CC subtitles → must ASR; base model too inaccurate for military proper nouns; small model download blocked; film subtitle sites need Turnstile. Full findings: `research_private/sourced_research/06_多源采集实验报告.md`. All media artifacts stay git-ignored under `research_private/media_capture/`.
- **Preferred enrichment method**: WebFetch structured extraction from authoritative党史 pages (事件-时间-地点-人物 五要素, mark 原文未注明, no invention) → `research_private/sourced_research/*.md` → verify with agent → import JSON via `import_extended_events.py`. This yields far higher quality than ASR subtitles.
- Literature gaps filled (07_文献抽取补录.json): +3 events (南方游击战争/扎西张闻天负总责/苟坝三人小组), +3 persons (项英/陈毅/瞿秋白), +9 links. Corrected 程子华政委 in r25_19350918_yongping_meeting.
- `import_extended_events.py` now accepts an optional JSON path argument (defaults to 04_extended_events.json).

## 2026-11-26 更名（v35）

展示名为**红飘带项目（Red Ribbon Project）**。仓库路径 `red-map`、页面文件名、数据 ID、来源 ID、深链与 Pages 地址均保留；文档与前台自指文案已改。新增条目时沿用既有 ID 命名规则，不要按展示名改 ID。

事件详情中的 poem 卡（9 条）、result / casualties 行与中文日期格式曾在上游历史中被误删，v35 已恢复并有 `browser_gate.py` 断言；不要再次以「紧凑卡片」为由移除，除非同时移除数据层。

路线颜色为红色系（v37 FINAL，用户裁定「听他的」按飞书会议口径，v36 多色方案作废）；`subjects.csv::color` 是唯一色源，敌军线必须读取 force.color，不得硬编码。新增事件可用 `tools/import_meeting_feedback.py` 模式（JSON 数据 + 幂等脚本）。行军层新增 >180 天时间窗硬门禁，白名单需人工核验理由。

## 2026-11-26 UI 发布闭环（v34）

- 读 `css/shell.css` 与 `js/shell.js` 再改任何页面：它们是全站 token、导航、焦点、动效与嵌入模式的单一来源，最后加载 / 最先初始化。
- `css/style.css` 已重写为 296 行、零 `!important`、零 v6→v22 补丁层；新增页面样式优先用 `--ds-*` token，不要恢复地层。
- 公开页面不得再放 `admin/index.html` 链接；后台仍可直接访问 `/admin/index.html`，其导入默认 `certainty=low`。
- 地图 iframe 用 `map.html?embed=1`；`?embed=1` 会隐藏共享导航与详情入口，避免博物馆套博物馆。
- 发布前除 `python tools/pipeline.py` 外必须跑 `python tools/browser_gate.py`（CI 已接）；基线在 `tests/baselines/`，设计变更用 `--update` 重拍。
- Leaflet 1.9.4 已本地化到 `vendor/`（本地文件，无 SRI）；`js/immersive.js` / `css/immersive.css` / `vendor/three.module.js` 是已下线的 3D 实验归档，当前页面不引用，不要删除，也不要让新功能依赖它们。
- `index-en.html` 现在只是落到 `map.html?lang=en` 的薄入口；英文页面的 markup 只在 `map.html` 维护一份，禁止再复制一份 HTML。
- `data/long_march_events.json`、`data/variant_groups.json`、`data/references.json`、`REFERENCES.md` 都是生成物；`check_project.py` 会验证四者可复现，手改会被 CI 打回。

## Validation

```bash
python tools/pipeline.py
python tools/browser_gate.py
```

## 2026-11-24 update — P0 + P1 refactor complete (v31)

- **Single build command**: always run `python tools/pipeline.py` (runs `build_cited_details.py` → `build_json_from_tables.py` + `build_variant_groups.py` → `build_references_md.py` → `check_project.py`). Legacy one-off scripts are archived in `tools/archive/`.
- **Strict schema gates** in `tools/check_project.py`:
  - `events.csv` requires valid `layer` (`march`/`spark_march`/`theme_stat`/`historiography`), `datePrecision` (`day`/`month`/`range`/`approx`), `certainty` (`high`/`medium`/`low`), canonical 8 `type` values (`战斗`/`行军`/`决策`/`渡险`/`会师`/`牺牲`/`民生`/`史料`), clean `locationName` (<=24 chars, no quotes/essay titles), and 0 unwhitelisted >300km jumps in `layer=march`.
  - `certainty=high` requires at least one `sourceType=authoritative` source; `subjects.csv` forbids `type=person`; `sources.csv` requires unique titles.
- **Frontend state**: `map.html` defaults to `scopeMode=core` (1934–36) + `evidenceMode=verified` (287 verified core march nodes) and exposes provenance/variants/person-track highlights; `museum.html` paginates catalog (36/page), supports live person search, and turns Viewpoint 7 into a searchable Reference Center with reverse event lookup; `explore.js` 15/15 person IDs and deep links fixed.
- **Next milestone (P2 in `ROADMAP.md`)**: verify/clean the remaining 210 `low` game-text clues, mine remaining ~90 essays of《红军长征记》to zero out 31 orphan authors, resolve 34 external visual-asset licenses, and build `data_edit/gazetteer.csv`.

## 2026-11-24 update — P2 credit cleanup + source depth closed (v32)

- **P2 全部四项子任务完成并达成硬验收标准**：`low` 210 → **40（7.6%）**，`high+medium` **92.4%**；零关联人物 **31 → 0**；未清债外部图片 **34 → 0**；新增 `data_edit/gazetteer.csv`（**365 个规范地名**，53 条同名消歧注释）。
- **裁决方法论（可复用）**：
  - 权威核验只认**逐字命中本地权威全文**——`research_private/ebooks/changzhengji_people/`（曲爱国/张从田《长征记》29 章，人民网党史频道）与 `research_private/ebooks/hongjun_changzhengji/`（1937《红军长征记》135 篇 + 附录《长征大事记》）。
  - **匹配器必须带数字边界**：`(?<!\d){m}月{day}日` + 年份约束 + 关键词共现，否则 `1月25日` 会误命中 `11月25日`、`1935年6月25日` 会误命中 `1934年6月25日`。这一坑已写进 `research_private/p2_analyze_all.py`。
  - Steam 抽取的三类系统性格局错误需成批识别：**主语倒置**（敌军会议/敌军反扑误套红军，如「中央红军召开了敌薛岳部师以上将领参加的军事会议」）、**跨部队克隆**（同一天同一事件被同时记到红一/红二/红四方面军）、**地点串台**（如「若尔盖草地」「贵州遵义」硬贴到实际在云南/陕西的事件）。
  - 处置必须是**可审计四分类**：`UPGRADE_HIGH` / `UPGRADE_MEDIUM` / `DISABLE_DUP` / `DISABLE_BROKEN`，外加诚实保留 `low`；每条禁用都要在 `notes` 写明理由与归并目标，人物关联要么重映射要么禁用，**不允许悬空**。
- **新增工具**：
  - `tools/build_gazetteer.py` → `data_edit/gazetteer.csv`（`pipeline.py` 第 2 步自动重建）。
  - `tools/archive/p2_adjudicate_low_events.py`、`p2_second_pass_low_cleanup.py`、`p2_harvest_hongjun_and_link_authors.py`、`p2_resolve_visual_licenses.py`（均幂等，可重放审计）。
  - `tools/build_cited_details.py` 新增《长征记》章目与《红星照耀中国》篇次识别模式 → `src_changzhengji_people` 的 `citedDetail` 从空变为 23 处章目定位。
- **门禁升级**：`check_project.py` 的视觉资产版权检查由 WARN 改为**硬失败**（未清债即阻断）；新增 `check_gazetteer_integrity`（≥100 条规范地名且坐标合法）。
- **验收方式**：`python tools/pipeline.py`（五步全绿）+ Edge 无头浏览器冒烟测试（`research_private/p2_smoke_test.py`：6 页 + 4 条深链 0 运行时错误，含 `window.marchMap` 双模式切换往返断言）。注意离线冒烟测试需为 Leaflet 提供 stub（`L.control.zoom` / `L.Symbol.arrowHead` / `L.point` 是三个必填桩）。
- **下一步（P3）**：OCR 批处理管线补全陕北地方志；敌军节点与烈士陵园坐标精校；`gazetteer.csv` 接入前端地名检索与同名异地说提示；剩余 40 条 `low`（多为 1933–1935 陕甘根据地建设史与红七军团闽赣转战）定点核实。


## 2026-12-06 update — audit remediation (v46)

- **Gate shape changed**: `tools/schema.py` is now the single source of enums. `sourceType` is fail-closed (blank/unknown never becomes `authoritative`), `enabled` typos are errors, duplicate events are errors, auto ids use the normalized date. `certainty=high` is enforced across events/persons/exhibits/artifacts (workflow notes exempt).
- **CI now guards derivatives**: `check_project.py` regenerates and byte-compares `data/references.json`, `REFERENCES.md`, `data/variant_groups.json`. If you edit `sources.csv`, run `python tools/pipeline.py` before committing.
- **English page is single-source**: `index-en.html` only redirects to `map.html?lang=en`. Never re-copy the map markup; `browser_gate.py` asserts the force-collapse and memorial nodes on the EN rendering.
- **Admin is preview-only**: canonical output is `data_edit`-compatible `events.csv` / `subjects.csv`. Do not replace `data/long_march_events.json` with the JSON export.
- **Caching**: data fetches use `cache:'no-cache'` (ETag revalidation). Keep it; a `?v=timestamp` + `no-store` pair re-downloads the 1.2MB dataset on every page.
- **Added tests**: `python -m unittest discover -s tests -v` (8 rules); CI runs it after `check_project.py`.
- **Validation**: `check_project.py` green; unittest 8/8; `browser_gate.py --no-lighthouse` OK on 5 pages.

Do not rely on chat history as project state; update Git before handing off.

## 2026-12-15 update — full audit remediation (v47)

- **Canonical table safety**: `admin.js` exports now merge by ID onto the original `data_edit` CSV, preserving disabled rows, extra columns, and quoted/multiline cells. Deleting an event writes `enabled=FALSE`; deleted subjects are omitted. Export aborts if the original table cannot be fetched or its headers/IDs do not match the preview. The preview JSON is comparison-only.
- **Shared enabled/certainty semantics**: use `schema.is_enabled` (and `TRUE_VALUES`/`FALSE_VALUES`) instead of ad-hoc string checks. Unknown `enabled` tokens fail closed. `game_text`-only records in events/persons/exhibits/artifacts must stay `low`; `high` requires at least one `authoritative` source.
- **Derived counts changed**: `src_ids_of` now trims and splits on `;；,，|｜`; `usageCount` changed for 25 sources (event/person citation total 772 → 841) with no event/person/coordinate/certainty changes. `references.json` `accessedDate` is the latest source access date, not build date. Always run `python tools/pipeline.py` after touching `data_edit`.
- **Importer contract**: `tools/import_sourced_json.py <json> [--apply]` supports `sources`, `persons`, `events`, `links`; validates every table before writing; rejects unknown columns and invalid `sourceType`; preserves existing rows and is idempotent by key.
- **Gate changes**: `browser_gate.py` now fails hard on missing Leaflet/Pillow/baseline or load-mask timeout, compares nav/panels/timeline on map screenshots, and round-trips admin exports against the real CSV. Local runs without `npx`/Lighthouse skip only the perf budget with a warning; CI covers it.
- **Tests**: `python -m unittest discover -s tests -v` now runs 15 rules tests (enabled tokens, date parsing, duplicate-key ordering, source-id normalization, gazetteer enabled filtering, importer dry-run/apply idempotency and rejection). `python tools/pipeline.py` and `browser_gate.py` are green as of this entry.
- **Deferred**: `build_variant_groups.py` transitive grouping was flagged in review but left unchanged to avoid altering published variant groups without a data-snapshot decision. Legacy `tools/archive/` scripts and vendored libraries were not functionally audited this round; historical facts and source priority were not changed.

## 2026-12-16 update — v48 cleanup of deferred items

- **Variant groups**: `build_variant_groups.py` now searches all same-date/force groups instead of only the last one and enforces pairwise similarity ≥0.30 inside each group. On regeneration 14/15 groups are byte-identical; only the 1935-06-12 达维会师 group drops the cross-event `陆定一创作《两大主力会合歌》` variant (3→2 variants). The event remains published; no event/source/certainty/coordinate changed.
- **Map validation**: `js/app.js::prepareData` now throws with details instead of silently filtering invalid or duplicate events (unknown `forceId`, missing fields, duplicate id/dedup key).
- **Gate**: `browser_gate.py --update` is rejected when `CI` is set; `check_gazetteer_integrity` explicitly requires every enabled event `locationName` to exist in `gazetteer.csv`.
- **Tests/validation**: `unittest` is now 17/17; `python tools/pipeline.py` and `browser_gate.py` (5 pages) are green. Local Lighthouse remains unavailable because `npx` invocation is blocked by the machine's security policy; do not bypass it. CI still runs the Lighthouse step.
- **Data boundary**: remaining 40 `low` clues, enemy/memorial coordinate precision, and OCR/local gazetteer sourcing require new source material and were intentionally not fabricated.

## 2026-12-16 update — map chrome labels i18n + EN label gate (v49)

- Map-page control labels are single-sourced from `UI.zh` / `UI.en` in `js/app.js`: `data-i18n` for text, `data-i18n-aria` for `aria-label`; `applyLanguage()` also refreshes the `#force-panel-collapse` title and `#memorial-toggle` text (`dataset.state='missing'` when memorial data fails). Add UI keys instead of hardcoding labels in handlers or static HTML.
- `browser_gate.py` EN rendering now fails when `[data-i18n-aria]` labels, `#memorial-toggle`, the two mobile toggles or the collapse title contain CJK. Shared site nav and the motion-toggle shell control remain Chinese by v34/v44 decision.
- No data/source/coordinate/certainty changes; pipeline, 17 unit tests and browser gate (5 pages) are green.

## 2026-12-16 update — museum card nesting fix + gate probe (v50)

- `js/museum.js`: `bindCatalogCards()` and `renderMartyrWall()` no longer let a whole-card click/keydown hijack nested controls (the "复制引用" button and portrait/lightbox images). Card-body click and Enter/Space on the focused card still call `jumpToPerson`.
- `tools/browser_gate.py` adds a museum interaction probe: it counts `#persons` `scrollIntoView` calls to prove copy-citation (mouse + Enter), portrait lightbox clicks are not hijacked, and a card-body click still jumps.
- No data/source/coordinate/certainty/baseline changes; pipeline, 17 unit tests and browser gate (5 pages) are green. Known leftover: `js/museum.js::loadVariantGroups` still fetches with `cache:'no-store'` while v46 decided `no-cache`.

## 2026-12-16 update — single cache policy for data fetches (v51)

- `js/museum.js::loadVariantGroups` switched from `cache:'no-store'` to `cache:'no-cache'`, closing the last v46 cache-policy holdout in project browser scripts (`js/*.js`, `admin/admin.js` all revalidate via ETag/304 now).
- `tests/test_rules.py::CachePolicyTests` statically asserts every `fetch(` line in `js/` and `admin/` carries `no-cache` and never `no-store`; unit tests 17→18.
- No data/source/coordinate/certainty/baseline changes; `pipeline.py`, 18 unit tests and `browser_gate.py` (5 pages) are green. `PROVENANCE_STATUS.md` unchanged. Still latent (not reachable with current data): `renderEmptyState()` does not clear the special-effects circle/banner — candidate for a future small fix.

## 2026-12-16 update — empty filter state clears special effects (v52)

- `js/app.js::renderEmptyState()` now calls `updateSpecialEffects(null)` so an empty filter result removes the effect circle, meeting flag and narrative banner left by the previous event (previously only routes/markers/labels/stats/panel were cleared).
- `tools/browser_gate.py` adds an empty-state probe: after selecting a 会师 event (verifies circle/flag/banner appear), it calls `renderEmptyState()` and asserts all three are cleared. Failed on old code (circle=1, flag=1, bannerHidden=false), passes after the fix.
- No data/source/coordinate/certainty/baseline changes; `python tools/pipeline.py`, unit tests (18/18) and `browser_gate.py --no-lighthouse` (5 pages) are green. `PROVENANCE_STATUS.md` unchanged. Empty filter remains unreachable via UI with current data; probe tests the contract directly.

## 2026-12-16 update — marker tooltips follow language switches (v53)

- `js/app.js::reconcileMarkers()` now recomputes the marker title on every render and, for existing markers, updates `options.title`/`alt` and writes `title` onto the (possibly reused) div icon element after `setIcon()`. Previously Leaflet never re-applied the title, so toggling `#lang-toggle` left every marker title/accessible name in the previous language (441/441 CJK after switching to EN; now 267, matching a fresh `?lang=en` load — the rest lack `titleEn` in the data).
- `tools/browser_gate.py` adds a language-toggle probe on the map interaction page: zh marker title prefix → click `#lang-toggle` → `titleEn` prefix and no old Chinese prefix → toggle back → Chinese prefix restored. Failed before the fix (`afterEn: {zh: true, en: false}`).
- No data/source/coordinate/certainty/baseline changes; `pipeline.py`, 18 unit tests and `browser_gate.py --no-lighthouse` (5 pages) are green. `PROVENANCE_STATUS.md` unchanged. Remaining CJK marker titles are events missing `titleEn` (data translation gap).

## 2026-12-16 update — core-scope predicate is single-sourced (v54)

- `js/app.js` now defines `isInCoreScope(event)` (`layer === 'march'` or `spark_march` for `red_west_route` / `spark_qiongya` / `spark_dongbei` / `spark_dongjiang`). `eventPassesFilters()`, `applyQueryState()`, `applyHashEvent()`, `focusPlace()` and `updateFilterSummary()`'s hidden-clue count all use it. Previously the deep-link/place-jump paths relaxed `scope=core` to `all` for any non-`march` layer, so `#event=` / `?event=` links to the 55 core-spark events (e.g. `ev_qy_192707`) opened the map in 全域星火 (510 nodes) instead of the default core view (441), and Back from a timeline step to such an event did the same while the URL still said `scope=core`.
- `tools/browser_gate.py` adds a deep-link scope probe: a high-certainty core-spark event via `#event=` and `?event=` must stay `scope=core`, `evidence=verified`, visible; an out-of-core `spark_march` event must still relax to `scope=all`. Failed before the fix (both reported `scope: all`).
- No data/source/coordinate/certainty/baseline changes; `pipeline.py`, 18 unit tests and `browser_gate.py --no-lighthouse` (5 pages) are green. `PROVENANCE_STATUS.md` unchanged. Known leftover (separate): Back to a query-less URL (`map.html`) returns early in `applyQueryState()` so the view keeps the previous event even though the URL is clean.

## 2026-12-16 update — query-less URL restores the default map view (v55)

- `js/app.js::applyQueryState()` no longer returns early for a URL without `event/scope/evidence/force`. That URL is the initial history entry after the first `pushState` (e.g. pressing prev/next right after opening `map.html`); pressing Back must restore the default view: `scope=core`, `evidence=verified`, all forces, latest visible event. When the URL also has `#event=`/`#place=`, defaults are reset first and `applyHashEvent()` re-applies the hash target (so out-of-core deep links still relax to `scope=all`).
- `tools/browser_gate.py` adds a probe: bare `map.html` → record default title/scope/evidence/force count → `#prev-btn` (pushes `?event=`) → `go_back()` → assert clean URL and all defaults restored. Failed on old code (panel title stayed on the previous event), passes now.
- No data/source/coordinate/certainty/baseline changes; `pipeline.py`, 18 unit tests and `browser_gate.py --no-lighthouse` (5 pages) are green. `PROVENANCE_STATUS.md` unchanged. Remaining work still needs sources: 40 `low` clues, enemy/memorial coordinate precision, OCR gazetteers; missing `titleEn`/`descriptionEn` is a translation data gap.

## 2026-12-20 update — shared frontend helpers and map-state rules (v56)

- `js/shared.js` now owns the escaping/text/safe-URL/number helpers previously copied across `js/app.js`, `js/museum.js`, `js/explore.js` and `admin/admin.js`; those page scripts load it as `window.RedMap`. `js/museum.js::imageFigure()` now runs `imagePageUrl` through `safeHref()` before putting it in an `href`.
- `js/map-state.js` now owns `isInCoreScope()`, `eventPassesFilters()` and `relaxFiltersForEvent()` as `window.RedMapState`. `js/app.js` uses the shared core-scope/filter predicates and one relaxation helper for `?event=`/popstate, `#event=` and place-search jumps; the three duplicated relaxation blocks are gone.
- Script wiring: `map.html` loads `shell → shared → map-state → app`; `museum.html` loads `shell → shared → museum`; `explore.html` loads `shell → shared → explore`; `admin/index.html` loads `../js/shared.js → admin.js`. `museum-immersive.html` remains static (shell → scroll) and does not load them.
- Gate/tests: `tools/check_project.py` requires both new JS files and syntax-checks them; `tests/test_frontend_modules.py` adds 5 Node-vm/wiring tests (23 total). `python tools/pipeline.py`, the 23 unit tests and `python tools/browser_gate.py --no-lighthouse` (5 pages) are green.
- No data/source/coordinate/certainty/baseline changes; `PROVENANCE_STATUS.md` unchanged.

## 2026-12-20 update — URL state is a full snapshot; route history probe (v57)

- `js/app.js`: every map history entry is now a complete snapshot. `applyQueryState()` restores `scope`, `evidence` and `force` wholesale from the URL (comma-separated multi-force list, `force=none` = none selected, absent = all), resets to the latest visible event when no `event` is given, then applies `#event=`/`#place=`. `syncUrlState()` lost its 220 ms debounce timer and `urlHistoryMode`: timeline steps use `pushState`; force toggles, select/clear-all, slider release, language toggle, place jumps and marker clicks use `replaceState` immediately. Slider drags render without writing history; automatic playback never writes URLs; written URLs drop the `#event`/`#place` anchor. `setMapLanguage()` is shared by the language button and `popstate`; `popstate` restores `?lang=` and stops playback. Place jumps and marker clicks now write the URL.
- `tools/browser_gate.py`: `wait_map_ready()` waits for `window.marchMap.sortedEvents().length > 0 && urlSyncReady`; new `check_force_history()` covers single-route deep link, prev, clear-all (`force=none`), multi-route, back/forward, language back/forward, reload, keyboard `ArrowLeft`, select-all, and `#place=` deep link + place search + reload.
- No data/source/coordinate/certainty/baseline changes; `PROVENANCE_STATUS.md` unchanged. `pipeline.py`, 23 unit tests and `browser_gate.py --no-lighthouse` (5 pages) are green.
