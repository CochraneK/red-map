# Decisions

## Canonical data

`data_edit/*.csv` is the editable canonical layer. `data/long_march_events.json` is generated and must reproduce exactly from the tables.

## Candidate material boundary

Extracted third-party game text is research input only. Raw extraction stays in `research_private/`. Rewritten public entries may use it as a clue source, but game-only support remains low-certainty until independent evidence is attached.

## Asset provenance

A source page is not the same thing as a verified license. External visual assets require per-file provenance, author/credit and redistribution terms. Unresolved entries remain a publication/IP debt rather than being silently treated as cleared.

**Resolution (2026-11-24, v32)**: external asset rows are cleared only when the license string and the attribution string are both fetched from the upstream file page metadata (Wikimedia Commons `extmetadata`), never copied by hand and never left as `see file page`. The check is a hard gate. `imagePageUrl` stays mandatory as the authoritative provenance record.

## Low-certainty adjudication

Game-derived clues are adjudicated in exactly four auditable classes — `UPGRADE_HIGH`, `UPGRADE_MEDIUM`, `DISABLE_DUP`, `DISABLE_BROKEN` — plus an explicit decision to keep a clue at `low` when no independent evidence exists yet. Every disabled row records its reason and its merge target in `notes`; every person link attached to a disabled row is either remapped to the canonical event or disabled. No dangling links are acceptable.

**Date matching requires numeric boundaries.** A substring match on `M月D日` without a `(?<!\d)` guard will match `11月25日` when looking for `1月25日`, and a match on `1935年6月25日` will match `1934年6月25日`. Year constraints and keyword co-occurrence are part of the same rule.

**Certainty promotion requires verbatim verification in a local authoritative corpus.** The authoritative corpora used are `research_private/ebooks/changzhengji_people/` (曲爱国/张从田《长征记》, 29 chapters) and `research_private/ebooks/hongjun_changzhengji/` (1937《红军长征记》, 135 essays plus the《长征大事记》appendix). Matching a summary, a title resemblance, or a plausible date is not sufficient.

## Place-name layer

`data_edit/gazetteer.csv` is the canonical place-name layer and is regenerated on every pipeline run. Homonym disambiguation is explicit: "两河口", "安定", "俄界", "大河滩" and similar names carry a note naming which modern county the historical site belongs to. The gazetteer is a data layer, not a claim of exact historical coordinates.

## Historical/content boundary

Repository-maintenance automation may validate references, schemas, certainty labels and provenance fields. It must not silently adjudicate contested historical interpretations or replace human source review.

## Route colors

**Decision (2026-11-26, v37, FINAL)**: user ruled "听他的" = follow the 2026-05-28 Feishu meeting; route colors reverted to the red-dominant palette. v36's multi-color decision is void. `data_edit/subjects.csv::color` is the single color source: 红一方面军 `#d3212c` (flag red), other main forces in lighter/deeper reds/orange/red-purple, KMT black `#1a1a1a`, Japan dark grey `#2b2b2b`. `js/app.js::getRouteOptions()` MUST read `force.color`; never hard-code enemy colors (v37 fixed a `#777` hard-code bug). Colors are interpretive, not historical claims.

## Coordinates and visual narration

Map coordinates, route interpolation and pursuit/blockade layers are visualization devices unless exact precision is separately sourced.

## Agent continuity

Git is canonical. AGENTS/HANDOFF/STATUS/DECISIONS summarize state but do not override the data tables or evidence fields.

## Source typing is fail-closed

`tools/schema.py` owns the enums shared by the builder and the gate. `sourceType`
must be an explicit known value; blank or misspelled values never default to
`authoritative`. Only `sourceType=authoritative` can support `certainty=high`,
for events, persons, exhibits and artifacts alike (workflow notes are exempt
because they describe the project's own process, not a historical claim).
`enabled` is also fail-closed: unknown tokens are an error, not "true".

## Generated artifacts vs hand edits

`data/long_march_events.json`, `data/variant_groups.json`,
`data/references.json` and `REFERENCES.md` are generated. `check_project.py`
verifies all four can be reproduced from `data_edit/*.csv`; CI runs only the
check, so a stale derivative now fails instead of drifting quietly.
`admin/index.html` is a preview/editor: its canonical output is
`data_edit`-compatible `events.csv` / `subjects.csv`, never a JSON replacement.

## One English map source

`index-en.html` is a thin entry that redirects to `map.html?lang=en`.
The English map markup lives once, in `map.html`; duplicating a second page
silently lost the force-panel collapse and the memorial-sites layer, so the
browser gate now asserts both nodes exist on the EN rendering.

## Network freshness

Publication data is fetched with `cache: 'no-cache'` (ETag revalidation) rather
than a `?v=timestamp` + `no-store` pair. This keeps content fresh without
re-downloading the 1.2 MB dataset on every visit; baked query strings return
only if a specific deployment truly needs cache busting.

## Identity

Repository-facing identity is **CochraneK**.

## Admin exports are lossless merges (v47)

The browser editor never rewrites `data_edit/*.csv` from the published JSON alone. Exports fetch the original CSV and merge changed cells by ID, keeping disabled events, extra columns, and multiline/quoted values. Deleting an event sets `enabled=FALSE`; deleting a subject omits the subject row (events referencing it must be reviewed). If the original table is unreadable or inconsistent with the loaded preview, export stops with an error. Preview JSON remains comparison-only.

## Enabled and certainty rules are shared (v47)

`tools/schema.py` owns `is_enabled` and the accepted true/false tokens. Builders, gates, gazetteer and citation tools must use it; unknown `enabled` values are errors. `game_text`-only records in events/persons/exhibits/artifacts must be `low`; `certainty=high` requires an `authoritative` source. Citation IDs split on `;；,，|｜` and trim whitespace, so `usageCount` reflects all cited IDs (v47 changed 25 counts, total 772 → 841, with no event/certainty changes). `data/references.json` stores the latest source access date, not the build date.

## Gate strictness (v47)

`browser_gate.py` treats missing Leaflet/Pillow/baselines and load-mask timeouts as failures; map screenshot masks cover only the map body so navigation/panels/timeline are compared. The admin round-trip check runs against the real `data_edit` CSV. Lighthouse is optional locally when `npx` is unavailable (warning only), but CI installs and runs it.

## Variant groups require complete linkage (v48)

A variant group means "same event, different sources/certainties". `build_variant_groups.py` must not merge by transitive chaining or only look at the last group. Every pair of variants in a group must have similarity ≥0.30; if an existing group violates this, remove the variant whose removal preserves the most certainty kinds rather than re-clustering unrelated groups. v48 changed only one group (1935-06-12 达维会师): the song-creation event is no longer presented as a variant of the meeting; the event itself remains published. Do not change published variant groups without reviewing the generated diff.

## No silent map drops / no CI baseline overwrite (v48)

`prepareData` in `js/app.js` must fail loudly with details when published events contain missing fields, unknown `forceId`, or duplicate IDs/keys; silently filtering would falsify counts. `browser_gate.py --update` is forbidden when `CI` is set; baseline refreshes are a reviewed local action.

## Map-page UI labels are single-sourced (v49)

Map-page control text and `aria-label`s (filters, timeline/playback, place search, memorial toggle, mobile toggles, force-panel collapse title) come from `UI.zh` / `UI.en` via `data-i18n`, `data-i18n-aria` and `applyLanguage()`. Do not hardcode Chinese labels in JS handlers or set labels only in static HTML. The shared site navigation and the shell motion toggle stay Chinese by prior decision; event `titleEn` / address gaps are data issues, not UI strings.

## Clickable cards must not swallow nested controls (v50)

A card that is clickable as a whole (museum person catalog cards `[data-catalog-person]`, martyr-wall portrait cards `[data-person-jump]`) must ignore events that originate from a nested interactive element (`button`, `a`, the lightbox image `[data-lightbox-src]`). Click handlers return early for those origins and keydown handlers act only when `event.target === card`, so the nested control keeps its own mouse/keyboard behaviour while the card body still calls `jumpToPerson`. `browser_gate.py` asserts both directions with a museum interaction probe.

## Single cache policy for project data fetches (v51)

Every `fetch()` of project data in `js/*.js` and `admin/admin.js` uses `cache: 'no-cache'` (ETag/Last-Modified revalidation); `no-store` is not an allowed alternative. `js/museum.js::loadVariantGroups` was the last `no-store` holdout and was aligned in v51; `tests/test_rules.py::CachePolicyTests` scans all browser scripts statically so a new `no-store` or un-cached data fetch fails the suite.

## Empty filter state clears special effects (v52)

When the active filter set is empty, `js/app.js::renderEmptyState()` must clear every visual layer tied to the previously selected event, including calling `updateSpecialEffects(null)` so the effect circle, meeting flag and narrative banner do not linger. `browser_gate.py` verifies this contract by selecting a meeting event, calling `renderEmptyState()` and asserting those elements are removed. The current published dataset cannot reach an empty filter through the UI, so the probe exercises the contract directly.

## Marker titles follow runtime language switches (v53)

`js/app.js::reconcileMarkers()` must refresh each marker's native `title`/`alt` (tooltip and accessible name) whenever the computed marker title changes, including runtime `#lang-toggle` switches. Leaflet copies `options.title` only when an icon element is created and reuses the existing div on `setIcon()`, so updating `options.title` alone is not enough — the `title` attribute must also be written to the current icon element. `browser_gate.py` asserts the zh→en→zh marker title prefix for an event that has `titleEn`. Events without `titleEn` keep the Chinese title as an explicit data-translation gap.

## Core scope has one definition (v54)

The default core scope is exactly `layer === 'march'` plus `spark_march` events of the four named spark columns (`red_west_route`, `spark_qiongya`, `spark_dongbei`, `spark_dongjiang`), defined once as `isInCoreScope(event)` in `js/app.js`. Every path that decides whether a target event needs the scope relaxed to `all` — list filtering, `?event=` query state and `popstate`, `#event=` hash deep links, place-search jumps — and the hidden-clue count must call that predicate; do not test `layer === 'march'` directly. Deep links to events outside the core scope still relax to `scope=all` so the target stays reachable. `browser_gate.py` asserts both directions (core-spark stays `core`; out-of-core spark relaxes to `all`).

## Query-less URL means the default map view (v55)

A bare `map.html` URL (no `event`/`scope`/`evidence`/`force`, possibly only `?lang=`) always means the initial default view: `scope=core`, `evidence=verified`, all forces enabled, and the latest visible event selected. `applyQueryState()` must restore that default when the browser navigates back to such an entry after a `pushState`, instead of returning early and leaving the previous event/filters on screen. If the same URL also carries a `#event=`/`#place=` hash, reset the filters first and then let `applyHashEvent()` re-relax the scope for the hash target so deep links keep working. URLs written by the app always include `scope`/`evidence`, so this default state is ambiguous-free.

## Frontend helpers and map rules have one home (v56)

Pure browser helpers shared by more than one page live in `js/shared.js` (`window.RedMap`), and map scope/filter rules live in `js/map-state.js` (`window.RedMapState`). Page scripts keep only their page-specific behavior. `relaxFiltersForEvent(event, scopeMode, evidenceMode)` is the single implementation used by `?event=`/popstate, `#event=` and place-search jumps; do not reintroduce per-entry-point copies. All four consumer pages must load `js/shared.js` before their page script, and `map.html` must load `js/map-state.js` before `js/app.js`. The modules are plain IIFEs with no build step and no network access, so they stay usable from a static file server. `check_project.py` requires both files and syntax-checks them; `tests/test_frontend_modules.py` covers escaping, safe URLs, core scope, filter relaxation and script order.

## URL state is a full snapshot per history entry (v57)

Each map history entry is a complete snapshot, not a patch over the previous selection. `applyQueryState()` restores `scope`, `evidence` and `force` wholesale from the URL: `force` is a comma-separated list of force ids, `force=none` means no forces, and an absent `force` means all forces. `syncUrlState()` writes immediately on explicit user actions (no debounce timer): timeline steps push a history entry; force toggles, select/clear-all, slider release, language toggle, place jumps and marker clicks replace the current entry. Slider drags render without writing history; automatic playback never writes URLs. Written URLs drop `#event`/`#place` anchors once their target is represented by `?event=`, so a reload cannot let a stale anchor override the snapshot. `popstate` restores the interface language from `?lang=` and stops playback. `tools/browser_gate.py::wait_map_ready()` waits for `window.marchMap.sortedEvents().length > 0 && urlSyncReady`; `check_force_history()` covers direct single-route links, prev, clear-all (`force=none`), multi-route, back/forward, language back/forward, reload, keyboard slider, select-all, and place deep links.

## Game-text clues are upgraded one at a time, each with its own independent source (v60)

`certainty=low` events carry only `src_steam_longmarch_1934_1936`, and the gate forbids promoting them without an authoritative source. v60 promotes three and replaces their sourceIds rather than keeping the game source alongside: `steam_sg_19330301_0f21f603` (date fixed from "1933年3月" to 1933-03-08, 中共陕甘边区特委在照金成立, per 甘肃党史网), `steam_sg_19330405_a46bd176` (陕甘边区工农兵代表大会 at 薛家寨, 周冬至 / 习仲勋, per 银川党史网), and `steam_r2_19340811_ce75b747`, whose title the game text had wrong: on 1934-08-11 it was the 红六军团 that reached 桂东寨前圩 (9700 men, 誓师 on 8-12), not "红二、红六军团" — 红二军团 was in 湘西 and the two armies only met at 木黄 on 10-24. Each row's `notes` says 由原游戏文本线索升级 and names what was corrected; the remaining 37 low events are untouched until someone finds a source for each.

## Museum halls render when near the viewport; the gate serves gzip (v58)

The museum page is the only page over the Lighthouse budget, and its cost is nearly all main-thread style and layout: eleven halls plus the route map were laid out and painted on first load, on top of the 1.24 MB event JSON. v58 keeps only the first screen eager (hero, metrics, hall nav, route exhibit) and renders every other hall when its section comes within 60% of the viewport (`renderSectionWhenNear` in `js/museum.js`), while CSS `content-visibility: auto` + `contain-intrinsic-size: auto 720px` on those sections lets the browser skip their layout until they scroll in. The route map iframe is not loaded until `#route` is near (`data-src` + IntersectionObserver in `initDeferredMap`). Two exceptions are deliberate: `#new-longmarch` keeps its section visible and puts `content-visibility` on `.new-longmarch-panel`, because axe evaluates text contrast inside skipped content against the page background and reports false failures under the dark gradient; and `#catalog-tabs` carries `role="group"` so the empty tab strip is valid before the hall renders. `bindImageFallbacks()` is one delegated `error` listener guarded by `bindImageFallbacks.bound`, so images rendered later still get the fallback class. The hero background is `docs/readme-home.webp` (89 KB instead of the 345 KB PNG; `data_edit/visual_assets.csv` points at it), and `#museum-loading` is a small bottom pill instead of a full-screen cover so first paint is not blocked. `tools/browser_gate.py` serves gzip for text assets (as GitHub Pages does) and its museum interaction probes scroll to `#catalog` / `#martyrs` and wait for the lazy hall before clicking. Gate result on this machine: Lighthouse perf 0.81–0.93, TBT 110–760 ms, LCP 3.1–3.2 s, acc 0.96, CLS 0 (the spread is machine noise; budget 0.75 / 4 s / 0.90).

## The explore entry merges into the museum home as a link directory (v59)

`explore.html` was a fourth parallel entry (after `index.html` → museum, `map.html` and the immersive scroll) offering the same persons, forces, places and events that the museum catalog and halls already expose, with its own CSS/JS and a wall of 35 cards. v59 removes it as a page: the four question-driven picks become a `#enter` hall on the museum home (between the curatorial lanes and the route exhibit), rendered by `renderEnterHall()` in `js/museum.js` with the same deep links the old page used. It is a four-column directory of links (name + one meta line), not cards, so the museum does not grow another card grid; the nav no longer carries a second link into the museum. `explore.html` stays as a redirect to `museum.html#enter` so old links keep working; `js/explore.js`, `css/explore.css` and the explore baselines are deleted, and the gate checks 4 pages. On phones (≤720px) each group shows only its first 6 links. Because v58's lazy halls change the height of everything above them after first layout, hash jumps to a hall drifted (up to ~540px on mobile in the probe); `js/museum.js` now re-aligns the hash target after each hall renders during the 1.5 s after load/hashchange, and `.hall-section` carries `scroll-margin-top` so the sticky nav never covers the heading.

## Visual baselines are per platform (CI Linux, local Windows)

Screenshots are rasterised with the platform's own fonts: Windows/Edge resolves the stack to Microsoft YaHei, the GitHub ubuntu runner to Noto Sans CJK. The first cloud run of the gate failed only on `explore: 4.91% > 0.5%` while every other page sat inside its tolerance — the difference is the font, not the code. `tools/browser_gate.py` now selects `tests/baselines/<name>-linux.png` on Linux and `<name>.png` elsewhere (`BASELINE_SUFFIX`). The Linux baselines are captured on the same ubuntu-latest runner as Quality by `.github/workflows/baselines.yml` (`python tools/browser_gate.py --update --no-lighthouse` with `CI` emptied so `check_update_allowed` lets it through), triggered by the `baselines` label on a PR (or `workflow_dispatch` once the file is on main); the uploaded artifact `baselines-linux` is committed as `tests/baselines/*-linux.png`. Do not raise the explore tolerance to hide a platform difference, and do not compare a Linux screenshot against a Windows baseline.
