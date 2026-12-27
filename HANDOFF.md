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

- Fix the Lighthouse performance budget on the museum page (perf 0.37 vs ≥0.75, LCP 10.4s vs ≤4s) — the only red gate; see `STATUS.md` and `docs/history/`.
- Open a branch + PR so the new CI workflow (v57 gates) runs on Linux before merging to `main`; GitHub Pages currently serves v33 (524 events) from `9553789`.
- Gradually replace game-only low-certainty entries with independently sourced evidence (40 `low` clues remain) or keep them clearly marked as candidates.
- Replace generic visual-asset license placeholders with exact per-file license/attribution records.
- Extend `tools/browser_gate.py` probes when a UI behavior changes; it already covers 5-page load, axe, visual baselines, map interactions, URL history, mobile and admin CSV round-trip.
- Read data counts from `python tools/check_project.py` instead of copying manual snapshots into docs.

## Validation

```bash
python tools/pipeline.py
python tools/browser_gate.py
```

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

## 2026-12-28 update — museum halls render near the viewport; Lighthouse budget green (v58)

- `js/museum.js`: `initMuseum()` renders only the first screen eagerly (hero, metrics, hall nav, route exhibit) and calls `renderSectionWhenNear(id, render)` for `curatorial-map` / `catalog` / `martyrs` / `persons` / `costs` / `turning_points` / `places` / `archive` / `method` / `memorial`: an IntersectionObserver (`rootMargin: '60% 0px'`) renders the hall once, when its section approaches the viewport. `initDeferredMap()` sets the `#route` iframe `src` from `data-src` the same way. `bindImageFallbacks()` is a single delegated `error` listener guarded by `bindImageFallbacks.bound` so lazily rendered images still get the fallback class.
- `css/museum.css`: `content-visibility: auto; contain-intrinsic-size: auto 720px` on the below-the-fold sections (route, curatorial-map, catalog … memorial). `#new-longmarch` stays visible and puts `content-visibility` on `.new-longmarch-panel` instead — axe reads contrast of skipped content against the page background and would report false failures under the dark gradient. `.loading` is a small bottom pill. `--museum-hero-image` is `docs/readme-home.webp` (89 KB WebP from the 345 KB PNG); `data_edit/visual_assets.csv` points at the same file.
- `museum.html`: `#catalog-tabs` has `role="group"`; `#curatorial-map` gained an id; the route iframe uses `data-src="map.html?embed=1"`.
- `tools/browser_gate.py`: the local gate server gzips `.html/.css/.js/.json/.svg/.txt/.md/.geojson` (as GitHub Pages does); the museum interaction probes scroll to `#catalog` / `#martyrs` and wait for the lazy hall before clicking. `check_force_history()` unchanged.
- Gate on this machine: Lighthouse perf 0.81–0.93 (≥0.75), acc 0.96 (≥0.90), LCP 3.1–3.2 s (≤4 s), CLS 0; axe, visual diff, URL history and mobile green. No data/source/coordinate/certainty changes beyond the hero image file reference; `PROVENANCE_STATUS.md` unchanged.

## 2026-12-28 update — v58 merged and live; Linux visual baselines (PR #2)

- PR #2 (v34–v58) merged into `main` by rebase; Pages deployed v58: online `data/long_march_events.json` has 550 events (was 524), `museum.html` carries `#curatorial-map`.
- Cloud Quality run green on the PR head and on `main`: check_project, 23 unit tests, research coverage, browser gate with `Lighthouse: perf=0.94 acc=0.96 LCP=3.0s CLS=0.000`.
- `tools/browser_gate.py`: `BASELINE_SUFFIX = "-linux" if sys.platform.startswith("linux") else ""` — baseline files are per platform (`<name>.png` local Windows/Edge, `<name>-linux.png` CI).
- `.github/workflows/baselines.yml`: `workflow_dispatch` or the `baselines` label on a PR; runs `python tools/browser_gate.py --update --no-lighthouse` with `CI: ""` on ubuntu-latest and uploads `tests/baselines/*.png` as artifact `baselines-linux`; commit the `*-linux.png` files. The first cloud gate failure was only `explore: 视觉回归差异 4.91% > 0.5%` (Windows font vs Noto Sans CJK); the tolerance was not raised.

## 2026-12-28 update — 入口收敛：explore 并进首页（v59）

- `museum.html`：导航去掉「从这里进入」；在 `#route` 之前新增 `#enter` 展厅——四组链接清单（从一个人开始 / 从一支队伍开始 / 从一个地点开始 / 从一件事开始），由 `js/museum.js::renderEnterHall()` 渲染（`renderSectionWhenNear('enter', …)`，`#enter` 加入 `content-visibility: auto` 列表）：人物 8 个、部队 12 支全部、地点 8 个、事件 6 个。链接沿用旧 explore 的深链：人物 → `museum.html?person=<id>#persons`，部队 → `museum.html?force=<id>#catalog`，地点 → `map.html#place=<name>`，事件 → `map.html#event=<id>`；人物/地点组尾有「全部 N 个人物 →」「全部地点 →」。
- 锚点与懒渲染：`.hall-section` 加 `scroll-margin-top: calc(var(--ds-nav-h, 46px) + 10px)`（锚点不再落到吸顶导航下面）；v58 的懒渲染会改变上方展厅高度、把锚点目标推偏，`js/museum.js` 新增 `alignHashTarget()` / `noteHashNavigation()`：初始化带 hash 或 hashchange 后 1.5 秒内，每个展厅渲染完把 hash 目标重新对齐一次。手机（≤720px）上 `#enter` 每组只显示前 6 条（CSS `:nth-child(n+7)`）。
- `explore.html` 改为跳转页（`museum.html#enter`，照 `index.html` 的写法）；`js/explore.js`、`css/explore.css`、`tests/baselines/explore.png`、`tests/baselines/explore-linux.png` 删除；`tools/check_project.py`、`tests/test_frontend_modules.py`、`tools/browser_gate.py`（PAGES 4 页，结束行改成 `len(PAGES)`）同步去掉 explore；`css/shell.css` 去掉 `.ex-card-*` / `.ex-footer` 规则；README、`docs/architecture.md` 更新。
- 远端清理：删除已合并的 `origin/chore/ai-native-provenance-gates`（PR #1 已合并）；仓库 description 补为「红飘带项目 · 长征数字博物馆：静态数字历史与数字策展原型（550 条史实事件、150 位人物，数据表 → JSON 生成）」。

## 2026-12-28 update — 3 条游戏线索补独立党史源（v60）

- `data_edit/sources.csv` 新增 3 条 `authoritative`：`src_gsds_sgb_tw_1933`（甘肃党史网〈1933年3月8日，中共陕甘边区特委、陕甘边区特委军事委员会成立〉）、`src_yinchuan_ds_sgb_2017`（银川党史网〈陕甘边区革命委员会在照金的重建及其历史地位〉）、`src_cac_hongjun_hunan_2016`（中央网信办转《湖南日报》〈红军长征在湖南大事纪实〉）。
- 3 条 `certainty=low` 事件升级为 `high`（`data_edit/events.csv`，sourceIds 改为上述独立源，notes 记「由原游戏文本线索升级」）：`steam_sg_19330301_0f21f603` 定为 1933-03-08「中共陕甘边区特委在照金成立」（金理科、习仲勋）；`steam_sg_19330405_a46bd176`「陕甘边区工农兵代表大会召开，陕甘边区革命委员会在照金重建」（薛家寨，周冬至、习仲勋）；`steam_r2_19340811_ce75b747` 校正为「红六军团抵达湖南桂东寨前圩」（原线索误作「红二、红六军团」；红二军团当时在湘西，两军 10 月 24 日才在木黄会师）。
- 计数：sources 135→138、high 288→291、game-only low 72→69；`STATUS.md` 同步。`pipeline.py`、`check_project.py`、23 个单元测试全过。

## Older update entries

- `docs/history/HANDOFF-v30-v54.md` — 2026-11-22 to 2026-12-16 update notes (v30–v54).
