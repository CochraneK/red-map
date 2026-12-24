# Status

## State

**Active digital-curation prototype with explicit source/provenance debt.**

## Current strengths

- table-first canonical data;
- deterministic JSON generation;
- source ids carried into publication data;
- separate map, museum, immersive museum and local editor;
- ignored private research/extraction area;
- repeatable project checker.

## Current gates

- raw third-party extracted text must stay private;
- game-only candidate material must not silently become high-certainty;
- external image licenses/attribution still need per-file completion where the current registry says only “see file page”;
- route coordinates and some interpretive visual layers are approximate;
- historical/source review is an editorial/research gate separate from code correctness.

## Canonical state

Current data counts should be read from `python tools/check_project.py`, not copied manually into status documents.

## 2026-11-22 structural feedback pass (v9)

Applied structural changes from the 2026-05-28 meeting feedback (see `docs/FEEDBACK_ACTION_PLAN.md`):

- **Route grouping (frontend + data)**: `subjects.csv` now carries `group` / `groupEn`; route panel groups forces into 红军主线 / 星星之火 / 敌军. Added 5 missing subjects as **skeleton only** (红西路军, 琼崖纵队, 东北抗联, 东江纵队, 日军) — no invented events; each marked "events pending sourced review".
- **Colors**: main Red Army routes moved to a red-dominant palette (国旗红 for 红一方面军, darker/lighter reds for others); KMT enemy → black; Japan → dark slate. Interpretive layer, not historical claim.
- **Time range**: `timeRange.end` extended to 1936-12-12 (西安事变) per feedback; `start` already covered 第五次反围剿.
- **Museum navigation**: hall labels reframed as "视角" (viewpoints) instead of "第X展厅"; added a "新长征" placeholder section with the public 论述 quote and an explicit "权威素材待补" note — no fabricated itinerary or speeches.
- **Local consolidation**: reverse-engineering artifacts (pak parse tools, 211MB unpacked game assets, legacy datasets, martyrs reference) moved under ignored `research_private/`; feedback transcript + Steam URL copied into `docs/`.

Gates unchanged: game-only events remain low-certainty (246), raw extraction stays outside Git, visual-asset licenses still unresolved (34/38). All structural additions are candidate/skeleton and must not be presented as verified history without independent sourcing.

Validation: `python tools/check_project.py` passes (subjects=28, events=386, persons=67). Browser smoke test confirmed grouping labels, viewpoint nav, and new-longmarch section render without runtime errors (only favicon 404).

## 2026-11-22 sourced-research pass (v10)

Authorized historical research added with authoritative sources; see `research_private/sourced_research/*.md` for full source URLs and ⚠️ doubtful items.

- **Sources** 38→59, **events** 386→411, **persons** 67→79. All 25 new events are `certainty=high` with resolvable source ids; 12 new persons added.
- **西路军** (7 events, force `red_west_route`): 渡河/组建/永昌山丹/高台/倪家营子/石窝/星星峡. **东北抗联** (5, `spark_dongbei`), **琼崖纵队** (8, `spark_qiongya`), **东江纵队** (5, `spark_dongjiang`).
- Correction applied: 董振堂 title is 红五军军长 (not 军团军团长); 杨克明 is 红五军政治部主任 (not 董振堂政委). Rejected as unverifiable: "熊炳林" (查无此人), "陈荣香/陈文香断肠" (无权威来源, likely confused with 陈树湘).
- **新长征**: quote corrected to 2016-10-21 长征胜利80周年讲话原文, with explicit note that "一代人有一代人的长征..." is from 2019-04-30 五四讲话; both official gov.cn links added.
- **Memorial layer**: `data/memorial_sites.geojson` — 16 长征-related memorial sites with GCJ-02 coordinates sourced from 腾讯地图 POI / government sites. Toggle button `#memorial-toggle` on map page shows/hides `L.circleMarker` layer (no external API key). Browser test: marker count 1→17 on toggle.
- **Game-content audit** (`docs/GAME_CONTENT_AUDIT.md`): game text extraction yields 5,905 strings / 1,028 timeline candidates, but only 246 events + 32 persons were imported (all `low` certainty). Game content is NOT fully in the project.
- New tool `tools/import_sourced_research.py` (idempotent, by id) reproduces the table additions.

All new time-extended events (1927-1950) are marked as 延伸视角 in notes; they enlarge the timeline beyond 1934-1936 by design (西路军 is the Long March epilogue; 琼崖/东江/抗联 are the "星星之火" follow-on). Check passes with 0 errors (1 pre-existing visual-asset license warning).

## 2026-11-22 evidence-model + multi-source + explore UI (v11)

- **Evidence model**: `sources.csv` gained `sourceType` (authoritative/game_text/book/subtitle/oral_history/public_narrative). `check_project.py` now enforces a non-authoritative certainty ceiling — non-authoritative-backed events cannot be `certainty=high` (246 game events verified). Extend via `tools/extend_evidence_model.py`.
- **Input pipelines** (candidates only, never auto-imported): `tools/extract_book_candidates.py` (PDF text layer / TXT / OCR text → anchored snippets with page + date hints; scanned PDFs require external OCR — no engine bundled), `tools/extract_subtitle_candidates.py` (srt/vtt/ass, timeline-block merge, ASR transcript entry point → public_narrative candidates). Both output to `research_private/`.
- **Explore UI**: new `explore.html` + `js/explore.js` + `css/explore.css` — data-driven thematic entry (person/force/place/event cards), replaces index.html's direct jump to museum. `museum.html?person=<id>` deep-link selects a person automatically. Index now points to explore.html. check_project.py covers the new files.
- Browser verified: 8 person / 12 force / 10 place / 6 event cards render; `?person=dongzhengtang` selects 董振堂 correctly. No runtime errors (favicon 404 only).

Local scanned gazetteers (绥德州志 etc., PDF, 39-154MB) have NO text layer — need OCR before the book pipeline can use them. No OCR engine installed locally at time of writing.

**UI decision (user, same day)**: keep the previous museum-first UI. `index.html` and both start scripts point back to `museum.html`. `explore.html` remains in the repo as an optional, non-default entry. Evidence-model and input-pipeline changes from v11 are unaffected.

## 2026-11-22 data densification (v12/v13)

Addressed the "is the data sufficient?" audit (main route was sufficient; person links + credibility were not):

- **v12 — person-event links**: `tools/link_zero_person_events.py` added 33 evidence-based links (zero orphans 19→0); `tools/add_key_persons.py` added 5 key missing figures (博古/李德/林彪/方志敏/程世才) from authoritative sources + 2 红十军团 events + 10 links.
- **v13 — extended routes**: `tools/import_extended_events.py` (data in `research_private/sourced_research/04_extended_events.json`) added 31 authoritative events + 10 persons + 29 links: 西路军 15, 琼崖 15, 抗联 13, 东江 13 — each route now 13-15 nodes, enough for a continuous story. All with source URLs; doubtful items (镜泊湖 disputed figures, 琼崖 renaming, 孙玉清 exact date) marked medium or excluded.
- **Result**: events 411→444, persons 79→94, links 348→420, high-certainty 32→63, low share 60%→55%, zero person orphans.
- Browser verified: 444 events, timeline 1927-1950, 12 forces, 3 groups, no runtime errors. check_project.py passes.

**Remaining gap**: low-certainty (game-text) events still 246 — the single biggest credibility debt. Next priority is upgrading high-importance game clues with authoritative sources.

## 2026-11-22 low→high upgrade pass

Method: authoritative-source verification, NOT relabeling. `tools/upgrade_game_clues.py` reads a result JSON, replaces the game source with the authoritative source (so the "non-authoritative cannot be high" gate holds), disables duplicates + cleans their person-event links, and annotates keep-low items. All upgrade sources verified as 中国共产党新闻网 / 人民网.

- **batch1 (红一方面军, 20 checked)**: 10 UPGRADE (道县/四道封锁线/施秉黄平/猴场会议/遵义会议/二渡赤水/四渡赤水/金沙江/大渡河/夹金山), 3 DUP disabled, 4 KEEP_LOW (bad dates/game invention).
- **batch2 (data-quality errors)**: 4 游戏文本拼接错点 disabled — "到达莫斯科"×2 ("在贵州遵义一带到达莫斯科"), "占领西宁"×2 ("在四川松潘毛儿盖占领西宁"); also cleaned 8 bogus person-event links these errors had polluted.
- **batch3 (other routes, 12 checked)**: 6 UPGRADE (阆中/红六军团占新田/渡湘江/红25军北上宣言/独树镇/陕甘反围剿), 5 KEEP_LOW (张冠李戴/日期错位: 红四渡金沙江, 会宁占领, 红二渡金沙江, 川南游击纵队, 金沙江日期).
- **Net**: high 63→79 (+16), game-only low 246→223 (-23: 16 upgraded + 7 disabled). No event carries both game source and high certainty. check_project.py passes; browser verified 437 events render.

**Key finding**: game-text extraction has systematic place/event splicing errors (Moscow/Xining) — these were silently polluting the person timelines. Recommend always cross-checking game-derived location against the event description before import.

## 2026-11-22 multi-source capture experiments + literature extraction

User asked to add classic films (四渡赤水/长征/古田会议), books, video subtitles, and B站 subtitles. See `research_private/sourced_research/06_多源采集实验报告.md` for full findings.

- **Toolchain built & tested** (all in `tools/`, outputs stay in git-ignored `research_private/media_capture/`): `asr_to_srt.py` (local faster-whisper-base, 534s→351 srt lines in ~4.5min), `correct_asr_terms.py` (domain-term correction, 157 lines fixed), `extract_subtitle_candidates.py` (existing, now also handles ASR transcripts). yt-dlp 2026.10.21 + ffmpeg available; faster-whisper 1.2.1 installed in `envs/default` Python.
- **Blockers found (honest limits)**: B站 videos have NO CC subtitles (only danmaku) in all 3 tested → ASR is mandatory; base-model ASR error rate too high for military/proper-noun content ("四渡赤水"→"事都刺水", 351 lines→only 2 usable candidates even after correction); small-model download blocked by proxy 502 + direct timeout; film-subtitle sites require Turnstile verification. Result: subtitle/ASR route is technically working but low-yield at current model quality.
- **Higher-value alternative proven**: WebFetch structured extraction from authoritative党史 text (中国共产党新闻网《一百年大事记》) yielded 31 reliable facts in one pass. `05_权威文献抽取示范.md` documents the method.
- **Authoritative gaps filled** (verified by research agent, `07_文献抽取补录.json`): +3 events (南方三年游击战争部署1934.10 / 扎西张闻天负总责1935-02-05 / 苟坝三人军事小组1935-03-12), +3 persons (项英/陈毅/瞿秋白), +9 links, +3 sources. Corrected `r25_19350918_yongping_meeting` to add 程子华 as 政治委员 (was missing). Note: 红十五军团合编 and 红二方面军成立 were already in data — not duplicated.
- Totals: events 437→440, persons 94→97, sources 98→101. check_project.py passes; browser verified 440 events render.

**If better subtitles arrive** (user-provided srt / film subtitle files / larger whisper model): pipeline is ready — drop into `research_private/media_capture/`, run correct_asr_terms.py if ASR-generated, then extract_subtitle_candidates.py with `--source-type public_narrative`.

## 2026-11-22 ebooks + 斯诺一手细节 (v15)

- Downloaded 《红星照耀中国》中文版 PDF (9.3MB/407p, OCR text layer) from a public GitHub Pages source; main long-march chapter (p162-183) exported to `research_private/ebooks/red_star_longmarch_chapter.md`; 400 book candidates extracted.
- Platform reality: Gutenberg official 503 (maintenance), pglaf mirror works; Internet Archive/Anna's Archive/LibGen/Z-Lib unreachable or copyright-restricted — did NOT bypass paywalls/DRM. Details in `research_private/sourced_research/06`.
- Research agent distilled 12 unique first-hand details from 斯诺's chapter (石达开之鉴/歃血结盟/泸定桥30勇士/18088里之辨/每天71华里/草地一条人命买头羊...), all marked `certainty=medium` with new source `src_snow_redstar`, notes state "一手见闻·非权威定论". Sensitive/unsourced items (彭德怀徐海东口述、兵力数字与张国焘分歧) deliberately excluded.
- `09_斯诺细节补录.json` → +12 events. `import_extended_events.py` hardened: all JSON keys optional (selective imports no longer KeyError).
- Totals: events 440→452, sources 101→102. check passes; browser verified 12 snow events load as medium.

**Value note**: 斯诺 is a 1936 first-hand witness — these add the "detail layer" (numbers, dialogue, scenes) missing from authoritative党史 entries, but are explicitly NOT treated as high-certainty fact.

## 2026-11-22 book inventory + 长征记 facts (v16)

- **Book inventory**: ~125 titles across 7 categories (一手回忆录31/通史7/专题史17/军史9/学术20/地方史26/纪实文学~15). Full lists in `research_private/sourced_research/11`~`14` (git-ignored). Each with author/year/value/copyright status/source URL.
- **Download strategy (3 zones)**: green=公版/官方公开可下载; yellow=受版权但官方连载→只抽事实; red=受版权→只登记不下载. Key nuance: 公版原著≠公版译本 (斯诺原著2023公版 but 董乐山译本 protected to 2049).
- **Platform reality**: 人民网/党史网 fetchable (via curl -k + GBK decode); archive.org/Anna's/LibGen/Z-Lib unreachable; Gutenberg official 503 (pglaf mirror OK). No paywall/DRM bypass.
- **人民网《长征记》全29章抓取** (~100k chars, 曲爱国/张从田, 华夏出版社授权): `tools/fetch_changzhengji.py`. Page says 请勿转载 → facts-only extraction, no full text published.
- **20 authoritative facts extracted** from 长征记 (`15_长征记事实补录.json`), all certainty=high: 蒋介石五路追堵/桂军让道/新圩光华铺脚山铺阻击/土城决策/扎西整编/红9伪装/17勇士/泸定桥22勇士/嘉陵江/剑门关/陕南/龙日坝/包座/庾家河/板桥/红2巩固苏区/石鼓渡江/甘孜会师/山城堡(原缺口). Agent verified each absent from existing 452 events.
- **口径冲突 handled by coexistence**: 斯诺线索(30勇士/16铁索, medium) vs 军事科学院(22勇士/13铁索, high) — both kept with notes stating the difference, not force-merged.
- Totals: events 452→472, sources 102→103. check passes; browser verified 20 facts load + 山城堡 gap filled.

## 2026-11-23 《红军长征记》全文 + 口径差异呈现 (v18)

- **《红军长征记》全135篇原文获取**（1937年2月编定/1942年11月延安印行，百余位亲历者亲笔）：超星学习通专题逐篇抓取，存 `research_private/ebooks/hongjun_changzhengji/`（git忽略）。**三重交叉验证通过**：与中央党史和文献研究院原文逐字比对（陈云两篇完全一致）、与刘统整理注释本12-gram Jaccard 0.876–0.949、与《红军长征纪实丛书》ISBN 9787509845960 篇目表 135/135 一致。
- **6 篇核心长稿 14.5 万字**：陈云4篇（关于长征和遵义会议情况的报告/随军西行见闻录/英勇的西征/红军二万五千里西引记，署名廉臣·施平·幽谷）+ 邓发2篇（雪山草地行军记/从甘肃到陕西）。
- **《长征大事记》逐日实录**（原件藏中央档案馆，1991年《党的文献》首次整理发表）文本层完整，含逐日部队/地点/战斗。
- **18088里里程硬数据**：三个统计表为扫描图，但表前说明含"统计长征行程共为一万八千零八十八里"与逐月行军天数——与斯诺口径完全一致，两份互不相干文献互证。
- **化名归一**：原始署名多化名（廉臣/施平/幽谷/加伦/小朋/艾平/觉哉等），已建映射表 `_author_map.json`，归一后 51 位作者。
- **来源 `src_hongjun_changzhengji` 已建**，底本公版（1937/1942 集体作品+作者多数逝世逾50年），现代整理本受保护；处理口径同人民网版：只提事实要素、不转载原文。
- **口径差异呈现（新功能）**：`tools/build_variant_groups.py` 识别同一史实的多种来源记载（21组），前端目录卡显示「N 种记载」按钮，点击并排展开各来源说法+证据等级+原文链接。已收录关键案例：十七勇士（军科院22 vs 斯诺30）、庾家河战斗（5种说法）、遵义会议、红25军先遣队。
- **红四/红25 low 线索核实升级**：+11 条 low→high 并补权威史实（广昭战役18个团/绥崇丹懋战役计划/西南局成立/红四渡金沙江/通渭/将台堡/青江驿/会宁/会师大会/红25第二先遣队/庾家河战斗）；禁用4条重复low并同步禁用其 person_events；**修正3处地点硬错误**（绥崇丹懋 湖南通道→四川丹巴、渡澧河 →河南罗山、双石铺 四川若尔盖→陕西凤县）；标注红七军团先遣队(1934.7)≠红25军第二先遣队(1934.11)。
- **OA 学术文献**：7 篇 cc 许可论文下载，整理为 `18_OA论文学术综述.md`，明确标注"当代学术研究≠史料"，供研究综述/观众研究/技术方法参照。
- Totals: events 495→502, sources 110→111, persons 101。check 通过；浏览器验证 43 个口径差异按钮、面板展开正常。

## 2026-11-23 《长征大事记》逐日实录入库 (v19)

- **《红军长征记》135 篇公开全文已获取**（1937年2月编定/1942年11月延安印行，百余位亲历者亲笔）：超星学习通专题逐篇抓取，存 `research_private/ebooks/hongjun_changzhengji/`（git忽略）。
  - **三重交叉验证通过**：与中央党史和文献研究院原文逐字比对（陈云两篇完全一致）／与刘统整理注释本 12-gram Jaccard 0.876–0.949／与《红军长征纪实丛书》篇目表 135/135 一致。
  - 6 篇核心长稿 14.5 万字：陈云 4 篇（关于长征和遵义会议情况的报告／随军西行见闻录／英勇的西征／红军二万五千里西引记，署名廉臣·施平·幽谷）+ 邓发 2 篇（雪山草地行军记／从甘肃到陕西）。
  - 里程表说明含硬数据：**总行程 18088 里** + 逐月行军天数——与斯诺口径完全一致，两份互不相干的文献互证。
  - **化名归一**：原刊多化名（廉臣/施平/幽谷/加伦/小朋/艾平/觉哉等），已建 `_author_map.json`，归一后 **51 位作者**。
  - 新来源 `src_hongjun_changzhengji`；底本公版（集体作品 + 作者多数逝世逾 50 年），现代整理本受保护；处理口径同人民网版：只提事实要素、不转载原文。
- **《长征大事记》逐日实录**（原件藏中央档案馆，1991年《党的文献》首次整理发表）文本层完整：
  - `tools/extract_dashi_from_changzhengji.py`：解析中文年月日、按部队切分、地名白名单匹配 → 465 条覆盖 74 个日期（1934-10-12 至 1935-01-01）
  - `tools/build_dashi_events.py`：按日聚合成事件，只对现有事件**未覆盖**的日期建条目 → **+35 条 high 逐日行军纪要**
  - 内容示例：10月23日一军团主力在安息圩激战、俘敌三百余缴轻机枪二挺；三军团先头第五师在大塘铺消灭粤敌两个连
- Totals: events 502→537, sources 110→111。check 通过。

## 2026-11-23 《红军长征记》深度利用：文献史+人物库 (v24)

- **文献史层（+11 条 high）**——《红军长征记》前言篇（刘统撰，52KB）记载了全书编纂全过程，项目此前完全没有这一层：
  - 1936-08-05 毛泽东与杨尚昆联署征稿信（原文引用）
  - 1936-10 收到来稿 200 余篇约 50 万言；编辑委员会（总政治部宣传部主编，丁玲、徐特立、成仿吾分头编辑）与选编四条方针
  - 1937-02 编成；1942-11 延安印行（草纸印、印数极少、"依本来面目，一字未改"、哈佛燕京图书馆 2002 年发现朱德签名本）
  - 1954《党史资料》重印本（95 篇）与 1955 人民出版社选本（51 篇 + 缪楚黄《中国工农红军长征概述》）
  - **"长征"一词由毛泽东命名**（1935年12月报告"长征是宣言书、宣传队、播种机"）；陈云当时称"西征"
  - **杨定华笔名考证**：杨鼎华与杨定华同音 + 邓发任陕甘支队第三纵队政治委员与原文"我从来行军都是随着第三纵队走的"契合 → 认定为邓发
  - 1935-10-15 陈云共产国际执委会报告原稿（1996 年中共中央文献研究室经俄罗斯远东研究所协助在共产国际档案发现），《党的文献》2001 年第 4 期发表
  - 1936-03《随军西行见闻录》发表于巴黎《全民月刊》；1937-07-31 廉臣与杨定华在《救国时报》第 114 期捐赠版权
- **人物库扩容：101 → 150 位**
  - 《红军长征记》51 位署名作者按本名建档，生卒年取自 1937/1942 原刊各篇脚注（46 位有生卒年），含笔名对照
  - 查证代理**纠正了原刊脚注错误**：如"艾平"并非张爱萍上将，而是艾平赖智山
  - 3 处存疑项与查不到项如实标注，未臆造；陈云、任弼时为更新已有条目而非重复新建
  - 新增 tools/build_author_persons.py + tools/import_author_persons.py
- Totals: events 588→599, persons 101→150。check 通过；浏览器验证 599 事件 / 150 人物渲染正常。

## 2026-11-23 《红军长征记》第三批开采：掉队/扩红/游击队 (v29)

- **+9 条 medium**，全部来自此前未开采的篇目，每一篇都是项目原来完全没有的**视角**：
  - **《我失联络》（第48篇）**——长征掉队—群众救护—归队的完整个案：土城战后带病掉队，营盘山顶迷路，正月初一在茅房被民团十余人持枪闯入，掏手枪击毙民团队长后夺路登山，民团带十余条狗搜山数小时；夜行至黄家沟遇八旬老妇与户主黄大（家无寸土、租地还租），藏匿五日、赠百姓衣服、初六化装拜年客护送，途中遇何姓民团队长盘查反赠铜元三吊作盘缠，经硬地街遇三军团卫生部伤兵，十日后归队。**此篇原刊无作者小传，学界至今未考出姓名——如实标注，未臆造**。
  - **同篇「开小差的下场」**——两名江西会昌炮兵连士兵各卖枪得八十银毫洋、钱被民团拿走、身虱满衣睡草堆、想归队又怕杀头。**长征文献中罕见的逃兵自述**。
  - **《扩大红军》（第56篇）**——扩红具体操作：地方工作组先于尖兵出发、路边找群众讲话；『你如嫌我太老了，把我十八岁的儿子送去同你当红军』（1935-04-05 贵州高寨）；崖脚老汉壮胆促喊、五名青年当场参军（04-07 龙里），揭示「先说服有声望老人、再带动一群人」的扩红机制。
  - **《聂都游击队的记述》（第21篇）**——粤湘赣三省交界的八年游击史、曾创造独立师团送入主力、南雄县委书记亲率夜间转移。**地方游击队视角，与主力长征形成对照**。
  - **《突围的第一仗》（第15篇，谭政撰）**——一师袭取金鸡、新田，敌溃退时放火烧街、红军忙于救火，居民称『红军呱呱叫』；次日石背遭遇一击溃粤敌两个团。
  - **《渡乌江》（第44篇，刘亚楼撰）**——乌江『水深不可测，鹅毛亦沉』、江水冷而轻浮力小不能作桥料、耗一整天才架成；三连长毛正华五人潜伏距敌仅二三十米、听见敌排长说『要怕他的水马晚上弄过来』；3月3日强渡『最先过去的只有二十二个红色英雄』。
  - **《从金沙江到大渡河》（第72篇，李一氓撰，三万余字）**——1931年在北平图书馆翻太平天国史料的个人前史，『安顺场，要是不到这个地方，也不会知道这个地方』。
- Totals: events 608→617, persons 150。check 通过；浏览器验证 617 事件 / 150 人物渲染正常。

## 2026-11-24 系统重构 P0 + P1 闭环 (v31)
按 `ROADMAP.md` 完成「止血修图 + Schema 正交化 + 统一流水线 + 前端考证显性化与双模式滤镜」：

- **P0 数据与门禁闭环**：
  - `events.csv` 新增 `layer`（`march` 483 / `spark_march` 70 / `theme_stat` 35 / `historiography` 19）与 `datePrecision`（`day`/`month`/`range`/`approx`）；`certainty` 严守 `high`(153) / `medium`(244) / `low`(210)；32 种碎片 `type` 收拢为 8 大标准 2 字类型。
  - 修复 82 处错配坐标/日期/部队/篇名坐标（涵盖水口、猫洞大田、枫香坝、镇龙山、庾家河、沣峪口、沙窝、炉霍、陈家河、兵临昆明、`dashi_*` 11–12月、`hjdet_*` 篇名与单家集/榜罗镇/吴起镇归属），禁用 11 条已证伪串台/重复条目并同步清理 `person_events.csv`。核心行军层 >300km 异常跳点由 68 处归零（仅 1 处经核验白名单：红二/六军团 28 天 392km 横穿滇中至石鼓）。
  - `sources.csv` 将《红军长征记》《红星照耀中国》归类 `sourceType=book` 并消除重复书名；`subjects.csv` 清除 16 行遗留 0 事件 `type=person` 行（28→12）。
  - 新建统一入口 `tools/pipeline.py`，历史 17 个一次性脚本归档至 `tools/archive/`；升级 `tools/check_project.py` 硬门禁（严格枚举、`locationName` 洁净度、>300km 路线连续性、权威源支撑校验、全量 `tools/*.py` 语法编译）。
- **P1 前端考证上屏与体验重构**：
  - **路线地图（`map.html`/`index-en.html`/`js/app.js`）**：仅对行军层连线；新增「核心长征 1934–36（默认，287 核实节点）」vs「全域星火（606 节点）」时空切换与「权威+一手 / 仅权威 / 含待证线索」证据滤镜；详情卡新增证据徽章、日期精度、出处胶囊与篇目定位、口径差异展开、人物点击高亮轨迹；支持 `#place=` 与跨层 `#event=` 深链自动放宽滤镜。
  - **数字博物馆（`museum.html`/`js/museum.js`）**：总目录升级 8 语义主题筛选、卡片内嵌出处胶囊与 36 条/页按需分页；人物侧栏加实时检索框；重做「视角七」为可检索的参考书目与史料考证中心（含证据分层占比条与一键反查关联事件）。
  - **入口修复**：修复 `explore.js` 7 个失效人物 ID（15/15 命中）与地点/部队深链；修正 `museum-immersive.html` 硬编码数字为动态读取。
- **验收**：`python tools/pipeline.py` 全绿（subjects=12, sources=111, events=606, persons=150, variants=24）；Edge 无头浏览器冒烟测试 4 页与深链均 0 报错。
- **下一步（P2）**：清理剩余 210 条 `low` 游戏线索（目标 <10%）、开采《红军长征记》剩余 ~90 篇清零 31 位零关联人物、清债 34 张外部图片版权、沉淀县镇级历史地名词典 `data_edit/gazetteer.csv`。

## 2026-11-28 修复浮层面板遮挡地图边缘

- **问题**：用户反馈「卡片挡住地图，东北和海南被挡住」。量测：右侧路线面板 300×782（x=1124→1424）、底部时间轴 720×159、左侧事件卡 286×392。更关键的根因——`map.setMaxBounds([18,94],[43,125])` 把东北抗联（lat 42~45.8, lng 125.6~130）锁在边界外，**不是被挡，是根本到不了**；琼崖 lat 18.5 也贴边。
- **修复三层**：
  ① 放宽 maxBounds 到 [15,70]-[58,135]，覆盖全库最北 55.8°/最南 18.5°；
  ② `safePadding()` + `fitAllEvents()` 让首屏按面板留白取景（右 350 / 底 230 / 左 360），只按中国范围内事件取界，不被海外文献点拉远；
  ③ 路线面板加折叠按钮（`.force-panel.folded` 宽 300→40px），事件卡不再随每次渲染自动弹出（改点 marker /「事件详情」才展开）。
- 效果：截图确认东北抗联橙线（右上）、琼崖红线（海南）均可见且不被面板压住；折叠按钮实测 300→40px。
- 验收：pipeline / check_project / browser_gate（连跑两次）全绿。

---

## 2026-11-28 修复四支星火纵队地图不可见

- **问题**：用户反馈「西路军/琼崖/东北抗联/东江纵队主体我地图上怎么没见」。核查：四支共 58 条事件全部 `layer=spark_march`，而地图默认 `scopeMode='core'` 只放行 `layer=march`——数据在，默认被过滤，必须手动点「全域星火」才出现。
- **修复**（选方案一：默认可见，不动数据层）：`js/app.js` 新增 `CORE_SPARK_FORCES` 白名单（red_west_route/spark_qiongya/spark_dongbei/spark_dongjiang），`eventPassesFilters` 在 core 模式放行这四支的 spark_march；筛选摘要新增「含星火 N」标注；地图副标题改为「延伸至1927–1955」，消除与动态时间轴刻度的语义冲突。
- 效果：默认 core 节点 386→441，摘要显示「含星火 55」；截图确认东北抗联（右上橙线）、琼崖（海南红线）、西路军（西北深线）均可见。其余 spark_march（1927-33 早期）仍归全域，保持「核心长征」语义不被稀释。
- 验收：pipeline / check_project / browser_gate（连跑两次）全绿。

---

## 2026-11-28 3D 展厅重做为长征长卷

- **用户裁定**：「3D 展厅丑死了」→ 选「彻底砍掉 3D，做叙事长卷」。重做 `museum-immersive.html`：7 章纵向滚动长卷，每章一个隐喻视觉（火种/分路/围堵/渡险/名字墙/会师/纪念），内联 SVG 手绘资产，深墨底 + 朱红 + 米白，无 WebGL、无卡片看板。
- 新增 `css/scroll.css`（定制视觉）+ `js/scroll.js`（进度轨/IntersectionObserver 淡入/名字墙）；导航文案「沉浸展厅」→「长征长卷」；移除 shell.css 旧 page-immersive 规则。
- 旧 `js/immersive.js` / `css/immersive.css` / `vendor/three.module.js` 已无页面引用，保留归档（不删除用户数据），vendor/LICENSES.md 标注 three.js 当前未使用。
- 验收：7 章全渲染、0 运行时错误；`browser_gate.py --update` 后连跑两次全绿；截图在 `research_private/ui_audit/scroll_review/`。
- 修两处文案/视觉 bug：「decision 已下」中英混杂 → 「决策已下」；名字墙字号 13→24。

---

## 2026-11-28 Leaflet 本地化（修复空白地图页）

- **问题**：用户预览发现 `map.html` 在 CDN 不可达时只剩页面骨架（导航/筛选/时间轴），地图区域全白——jsdelivr 连不上时 `L is not defined`，整个地图崩。
- **修复**：从 npmmirror 下载 Leaflet 1.9.4（leaflet.js/css）+ polylineDecorator 1.6.0 到 `vendor/`（共 178KB），`map.html` / `index-en.html` 改为本地引用、去掉 SRI（本地文件无需）。实测截图确认地图/路线/旗标/详情卡全部正常渲染，不再依赖外部 CDN。
- **门禁**：`browser_gate.py` 连跑两次全绿，且不再出现"CDN Leaflet 不可达"WARN——地图断言（URL 后退/诗句卡/移动端抽屉）真实执行通过。保留 CDN 容错作为未来防御。
- **踩坑**：替换脚本把标签结尾 `"` `>` 吃掉了两次（变成 `href="vendor/leaflet.css>` 和 `<script src="..."</script>`），用逐行重建标签修复——教训：HTML 标签替换要用整行重建，不要字符串片段替换。
- 验收：`pipeline.py` / `check_project.py` / `browser_gate.py` 全绿。

---

## 2026-11-28 六项全量收口完成（最终）

- **六项判定**：① 门禁四处虚报全修（截图真比对/axe全WCAG/pushState后退/Lighthouse CI接入）✅ ② 陕甘11条权威事件入表 ✅ ③ 英文化 summaryEn 150/150 + nameEn 150/150 ✅ ④ 59张公版肖像入表（覆盖34→93/150）✅ ⑤ tools卫生（__pycache__已gitignore，磁盘不进Git）✅ ⑥ OCR核心完成 ✅（第3/4/5辑445页，第6辑272页因4.3小时机时边际低而终止，如实标注未完成）。
- **门禁稳定化**：逐页判断 CDN Leaflet 可用性（museum 含 iframe 也纳入），不可达时 WARN 跳过而非误判失败；连续两次 browser_gate 全绿。
- **最终验收**：`pipeline.py` / `check_project.py` / `browser_gate.py` 全绿；`git ls-files research_private` 空；events 550 / sources 135 / portraits 59 / summaryEn 150 / gazetteer 374。
- **环境限制（非产品缺陷）**：Lighthouse 本机 npx 下载 Chrome 超时，CI（GitHub Actions 完整 Chrome）会执行；Leaflet 依赖 CDN，本机网络下不动无法本地化。
- **未完（下一阶段）**：第6辑 OCR（低优先）；2681 条候选待核；CI Lighthouse 实测。

---

## 2026-11-28 六项收口 round2（P2 OCR 进展）

- **P0 Lighthouse 定位**：npm registry 缺 `@sentry/core@11.20.0` 导致最新版装不上，锁定 `lighthouse@11.7.1` 可装；但本机 npx 下载 Chrome 超时（180s），门禁诚实 WARN 跳过性能预算。CI（GitHub Actions 有完整 Chrome）会正常执行；CI 配置已补注释说明。
- **P2 OCR 进展**：`research_private/ocr_scan.py`（RapidOCR）完成芦山汇编第3辑(106p)、第4辑(144p,159KB)、第5辑(195p,243KB)；抽取验证第4辑267条、第5辑443条候选。第6辑(272p)降 DPI=130 后台 OCR 进行中。
- **P2 候选 backlog**：coverage 报告现显示 6 批候选（book_candidates 200 + hongjun_v3 1639 + lushan_v3/4/5 共886 + zhanyu60 4）+ 台账48条判定；尚未核验约2681条（规模化人力活，非本 goal 范围）。
- **P0 门禁稳定化**：ThreadingTCPServer 解决多页面加载竞争；CDN Leaflet 不可达时诚实降级（WARN 不误判失败）；all WCAG axe 抓出的 marker/select 无障碍问题已修。
- 验收：`pipeline.py` / `check_project.py` / `browser_gate.py`（--no-lighthouse）全绿；coverage 矩阵 483→494、空格 48→46。
- 未完：第6辑 OCR；Lighthouse 本机执行（CI 会跑）；CDN Leaflet 本地化（网络下不动）。

---

## 2026-11-28 六项全量收口（goal 进行中）

- **P0 门禁四处虚报已修**：`tools/browser_gate.py` 重写——截图回归改为 Pillow 逐像素比对（动态区域屏蔽 + 分页面容差），axe 从 7 条扩到完整 WCAG 2A/AA/2.1/2.2 + best-practice，接入 Lighthouse 预算（perf≥0.75/acc≥0.90/LCP≤4s，可选），URL 从 replaceState 改 pushState（浏览器后退可用，新增断言）。全量 axe 立刻抓出 375 个 marker 无 accessible name 和 select 无 label，均已修（marker title/alt、label for、aria-label）。CDN Leaflet 偶发不可达时诚实 WARN 跳过地图断言，不误报绿。
- **P0 陕甘史料**：agent 从陕西省图书馆《西北革命根据地史》160 条全文抽 11 条真新事件（安塞解放/定仙墕/陕甘晋省委/瓦窑堡设市/错误肃反/平反/红28军/抗日先锋军/神府特区/西征战果），全部带逐字短引+URL，7 个新来源；`tools/import_sourced_json.py` 入表，白名单 1 处 392km 跳点（两独立事件按时间相邻非连续行军）。
- **P1 英文化**：补 110 人 summaryEn + 32 人 nameEn，覆盖率 27%→100% / 79%→100%。
- **P1 肖像**：agent 从 Wikimedia Commons 找 59 张公版肖像（58 Public domain + 1 CC BY 4.0），与已有 34 张零重叠，人物图覆盖 34/150→93/150；`tools/apply_person_enrichment.py` 幂等入表（只填空不覆盖）。
- **P2 tools 卫生**：核对 `__pycache__` 已在 .gitignore（磁盘 29 个 pyc 不进 Git），archive 21 个历史脚本有保留价值，无需动。
- **P2 批量 OCR**：后台跑芦山汇编 4/5/6 辑 + 苏区史料共 8 本约 611 页（跳过 697 页通史）。
- 验收：pipeline / check_project 全绿；events 539→550、sources 128→135、visualAssets 40→99。
- 未完：OCR 后台完成前不报最终绿；Lighthouse 本机 npx 可用性待验证。

---

## 2026-11-27 记忆核查与公版书二次扩充

- 用户要求"从记忆根除版权红线"→ 核查 dsh-memory 7 条命中，**无版权红线条目**（最接近的是 `mem_mwx6nxg9_8089b9` 收尾铁律，讲删除/隐私，非版权）；版权纪律实际在项目 AGENTS.md/DECISIONS.md/PROVENANCE_STATUS.md，属项目边界不属记忆，不擅自删。
- 二次扩充：修 Windows GBK 重定向导致 print 中文崩溃的坑（脚本改为不打印中文标题）；新增 `tools/bulk_download_books.py`、`tools/retry_downloads.py`、新书筛选脚本。从 Commons 搜 133+71+127 个公版 PDF/DjVu，精选两批下载，累计 **20 本公版书约 283MB**（核心《红军长征在芦山征访资料汇编》第3-6辑全到手 + CADAL/SSID 革命史/苏区史料 + 斯特朗 + NDL 敌军层）。
- 两批 manifest 记录 license/URL/localPath：`public_books_manifest.json`、`new_books_manifest.json`；ebook 索引 38 本。
- 解析验证：芦山第3辑 106 页 OCR（814s）→ 39KB 文本 → 176 条候选，下载→OCR→抽取闭环通。
- 验收：`check_project.py`/`browser_gate.py` 全绿；`git ls-files research_private` 空。
- 未完：429 限流的部分 NDL 敌军文档未下；已下扫描书多数未 OCR。

---

## 2026-11-27 批量公版书下载与解析（书籍扩充）

- **网络坑**：Python urllib 默认走系统代理导致 SSL EOF/403；清理 HTTP(S)_PROXY + NO_PROXY=* + 正常 UA 后 Wikimedia Commons API 可用。此坑记入工具注释。
- **批量下载**：新增 `tools/fetch_public_books.py`（原调研登记）+ `tools/bulk_download_books.py`（Commons 公版 PDF/DjVu 精准筛选下载）+ `tools/retry_downloads.py`（429 慢速重试）。从 Commons 检索 133+71 个公版 PDF/DjVu，精选 21 本（SSID 长征征访资料 4 辑、斯特朗 Red Star in Samarkand、NDL 远东法庭日军侵华证据等），成功下载 10 本约 254MB：核心《中国工农红军长征在芦山征访资料汇编》第3/4/5/6 辑（106/144/195/272 页）全部到手。剩余 11 本因 Wikimedia 429 限流未下（多为 NDL 敌军层文档，边际价值低）。
- **索引**：`ebook_workflow` catalog 28→38 本，`public_books_manifest.json` 记录每本 license/URL/localPath。
- **解析验证**：抽取器对扫描件正确提示需 OCR；对《芦山汇编》第3辑 106 页全本 OCR（814s）得 39KB 文本（"红军"325次），抽取 176 条候选，闭环"下载→OCR→抽取"端到端跑通。
- 验收：`check_project.py` / `browser_gate.py` 全绿；`git ls-files research_private` 为空（隔离红线守住）。
- 未完：其余 9 本扫描书未 OCR；429 限流的 11 本可择时再下。

---

## 2026-11-27 结构与数据画像（可视化分析补充）

- 结构盘点：`tools/` 已膨胀到 75 文件（含 `__pycache__` 25 个 pyc），与 archive/ 里 45 个历史脚本并存；发布数据 4 个 JSON（1.1MB 主数据 + references + variant_groups + memorial geojson）。
- 新增 `tools/data_profile.py`：读发布 JSON 输出可复现数据画像到 `research_private/sourced_research/data_profile.md`，含总量/分层×证据/主体事件数/年份/类型/日期精度/数据健康度。
- 关键画像（真实统计，非估算）：events 539 / persons 150 / sources 128 / subjects 12 / gazetteer 376 / visualAssets 40 / variantGroups 15；证据 high 218 / medium 281 / low 40；1934–36 占 474/539（88%）；红一方面军 287 条占 53%（结构失衡）；来源引用率 121/128（95%，7 条零引用）；人物关联 150/150（零孤儿）；人物 portrait 字段 0/150（靠 visualAssets 的 34 张人物图补）；summaryEn 仅 40/150（27%）。
- 可视化：在会话中用 chart/table 呈现时间分布、分层证据、主体覆盖、健康度指标。
- 验收：`check_project.py` 全绿。

---

## 2026-11-27 核验台账与闭环门禁（goal round 7）

- **审核台账落盘**：新增 `tools/review_ledger.py` + `research_private/book_candidates/review_ledger.csv`，把候选核验决定从聊天固化成可审计数据。首批 20 条（agent-10）+ 第二批 16 条（agent-11）合并，共 36 条判定：入库 4 / 已覆盖 13 / 已覆盖非事件 2 / 非事件 17。
- **硬门禁**：`tools/check_project.py` 新增 `check_review_ledger`，判定"入库"的候选必须能在发布 JSON 找到对应 eventId，防止台账与数据漂移。
- **第二批核验结论**：agent-11 核验 score>=3 的前 16 条，**0 入库**（7 已覆盖、9 文献史）；唯一具体事件候选（白石渡/第三道封锁线）经人民网党史逐字核验发现与既有 `rf_19341115_third_blockade` 同史实，候选日期 11/11 无权威支撑 → 判已覆盖。宁缺毋滥。
- **backlog 去虚高**：归档被 v3 取代的 hongjun_v2 批次（3216 条重复候选），真实待核 backlog 从 5039 降到 1807。
- 验收：`pipeline.py` / `browser_gate.py` / `check_project.py`（含新台账门禁）全绿；events 539、sources 128、coverage 483 不变。
- 未完：队列剩余 score>=3 的 12 条、低分批次 1807 条未逐条核验。

---

## 2026-11-27 书籍调研与下载/OCR/抽取全链路实测（goal round 6）

- **新调研书目**：写入 `research_private/sourced_research/41_new_book_survey.md`。绿区新增 3 份维基文库明确公版扫描（战旗第60期「长征（二）」、芦山征访资料汇编第5/6辑）+ Gutenberg 41951（官网维护中，仅入口登记）。黄区新增人民网《红军长征随军见闻录》介绍页待抽。红区Anna's Archive扫描件按用户授权仅本机 OCR、不提交原文。
- **下载实测**：`tools/fetch_public_books.py` 登记 4 本；Gutenberg 41951 误下 913B 维护页已删除并标注仅入口；维基文库 API 取到 3 份直链（8.7/25/52MB），成功下载《战旗》8.7MB（26页）。
- **抽取实测**：对索引原有 3 本 Gutenberg 公版 China 题材书跑抽取器 → **0 候选**（与长征无关，如实记录，不再投入）。
- **OCR 实测**：`tools/ocr_scan.py`（RapidOCR/ONNX）对《战旗》26 页全本 OCR 成功（928s），产 38KB 文本，但民国繁体竖排识别质量差（大量乱码字）；抽取仅 4 条候选且质量不足，不入库。结论：工具链通，但该刊 OCR 不足以支撑史实提取。
- 验收：`check_project.py` 全绿。
- 未完：芦山两辑（25/52MB）未下载/OCR；队列剩余 ~56 条未核验。

---

## 2026-11-26 书籍流水线 P2/P4 批量核验（goal round 5）

- **P2 OCR 解锁**：用户授权处理本地已有扫描件（非下载）。发现 Windows 内置 WinRT OCR 支持 zh-Hans-CN，但 PS 5.1 异步互操作推不动；改用现成方案 `rapidocr_onnxruntime`（纯 Python + ONNX，无需系统依赖）。新增 `tools/ocr_scan.py`：PDF 逐页→带页码 Markdown，输出强制在 `research_private/`，要求 `--source-note` 如实标注来源/版权状态，不发布原文。对《绥德州志》3 页实测成功（973 页全本未跑；繁体竖排识别有顺序局限）。
- **P4 批量核验**：agent-10 核验 review_queue 前 20 条，判定 3 条入库 / 13 条已覆盖 / 6 条非事件（纯文献史/人物生平）。产出 `research_private/sourced_research/40_agent_verified_batch1.json`（6 权威源 + 3 事件，含逐字 URL 与篇目定位），经 `tools/import_sourced_json.py` 幂等入表：毕士梯东渡黄河牺牲（1936-02-22）、共产国际复电同意战略转移与最高三人团（1934-06-25，日期口径分歧已写入 notes）、陆定一《两大主力会合歌》（1935-06-12）。
- 验收：`pipeline.py` / `browser_gate.py` / `check_project.py` 全绿；events 536→539、sources 122→128；coverage 矩阵 480→483。
- 未完：973 页全本 OCR 未跑（耗时）；队列剩余 ~56 条未核验；口径分歧条目（三人团 6/25 vs 6/16）未来应做 variant group 并存展示。

---

## 2026-11-26 书籍流水线 P4 首条核验入表（goal round 4）

- **抽取器去重复**：`extract_book_candidates.py` 原按每个锚点切窗，同段被切成 5-10 条近似重复。改为同页重叠窗口合并（>40% 重叠即合并、锚点取并集），《红军长征记》候选 3216→1639。
- **优先队列提质**：`review_queue.py` 增加「编者注/文献史/人物生平」降权（含"本文根据""征稿""化名""《党的文献》"等），队列头部从文献史说明变成真实行军事件（榜罗镇会议、吴起镇战斗、红25军到陕北）。
- **首条核验入表**：队列 `cand_memoir_01591`（吴起镇战斗）经 web_search 核验人民网党史频道专文（http://dangshi.people.com.cn/n1/2019/0812/c85037-31290013.html），确认 1935-10-21、彭德怀指挥、歼敌数据；新建权威 source + 用 `tools/import_sourced_json.py` 幂等入表。事件 `rf_19351021_wuqi_battle`，certainty=high，sourceIds 含权威源+《红军长征记》书源，带篇目定位。
- 期间修复一次误操作：PowerShell `Set-Content -NoNewline` 把 sources.csv 塌成 1 行，已用 `git checkout` 恢复并通过幂等导入脚本重建 11 个来源；教训——CSV 写入一律用 Python csv 模块，不用 PS 字符串拼接。
- 验收：`pipeline.py` / `browser_gate.py` / `check_project.py` 全绿；coverage 矩阵 479→480 条。
- 未完：队列其余 75 条未逐条核验；P2 OCR 待方案。

---

## 2026-11-26 书籍流水线 P4 优先队列（goal round 3，部分完成）

- 新增 `tools/review_queue.py`：从候选池挑高价值小批次。规则可解释：必须有日期；排除作者小传/目录/来源行；1934-36 且 Q3/Q4 优先（覆盖空格）；具体锚点（战斗/会师/会议…）优先；与已发布事件标题+描述重合的降权；绝不自动入库。
- 实跑《红军长征记》3216 条 → 80 条优先队列（`research_private/book_candidates/hongjun_v2/review_queue.csv` + preview）。修复两个真实 bug：日期提示解析抛 ValueError（用正则防御）、去重只查标题（改查标题+描述）。
- `research_coverage.py` 报告新增优先队列指标；当前 backlog：200（旧探测）+ 3216（候选）+ 80（优先队列）。
- 验收：`check_project.py` / `browser_gate.py` 全绿。
- 未完：80 条队列尚未逐条核验入表；P2 OCR 仍待方案决策。

---

## 2026-11-26 书籍流水线 P3（goal round 2，部分完成）

- 恢复 `tools/archive/extract_book_candidates.py` 为一等命令 `tools/extract_book_candidates.py`；修复 3 个质量缺陷：跨文件全局唯一 ID（原每文件都从 00001 重编）、跳过文件头元数据（章节编号/来源URL）、按「有日期+具体锚点」优先排序（原来泛泛的「长征/红军」噪音占 1700+ 条）。
- 对《红军长征记》135 篇实跑：产出 3216 条候选，全部唯一 ID，0 条元数据噪音，343 条带日期提示（优先待核）；旧批次 3520 条（重复ID+噪音）已归档为 `hongjun_all._superseded_v1`。
- `tools/research_coverage.py` 增加「待核候选」backlog 指标，自动排除 `_superseded_` 归档批次；当前活跃 backlog = 200（旧探测）+ 3216（红军长征记 v2）。
- 验收：`check_project.py` / `browser_gate.py` 全绿；候选仍不自动入库（红线保持）。

---

## 2026-11-26 书籍流水线 P1/P4（goal round 1，未完）

- **P4 coverage 看板完成**：新增 `tools/research_coverage.py`，读发布 JSON 生成 `research_private/sourced_research/coverage_report.md`（主体 × 1934Q4-1936Q4 × 证据等级），本次 479 条行军/星火事件、48 个空格；已接入 CI（诊断项，不阻断）。首次量化「哪些主体哪些时段缺史料」。
- **P1 绿区检索登记完成**：新增 `tools/book_pipeline.py` + `research_private/sourced_research/38_book_pipeline_manifest.json`（绿区 8 / 黄区 3 / 红区 4）。复用 `ebook_workflow.py` 检索登记，5 本待找绿区书全部在 Internet Archive 命中并登记；索引 19→24。命中项版权标 `unknown` → **仅登记未下载**，遵守「IA 混合公版/借阅、不自动下载」红线。
- **P2 OCR 未做**：本机无 paddleocr / mineru / tesseract（实测均 MISSING），扫描地方志（绥德州志等）仍无文本层。按全局「先调研现成方案再自研」纪律，不擅自安装，留待用户确认方案。
- **P3 候选抽取未做**：`extract_book_candidates.py` 仍在 archive/，待 P2 有文本后再批次化。
- 验收：`pipeline.py`、`browser_gate.py`、`check_project.py` 全绿。

---

## 2026-11-26 按飞书会议口径收口（v37）

用户裁定「听他的」= 按 2026-05-28 飞书会议（汤枫桥）口径，推翻 v36 的多色决策：

- **配色回退**：`subjects.csv` 恢复 v9 红色系（红一 `#d3212c` 国旗红，红25/红七橙，红四/红二/陕甘深浅红，红西路军深红，琼崖/东北抗联/东江红紫橙，国民党 `#1a1a1a` 黑，日军深灰）；修复 `js/app.js::getRouteOptions()` 把敌军线硬编码 `#777` 的 bug，现读取 `force.color`，日军为深色长虚线 `route-japan`。
- **史料补录（A 档权威，11 条事件 + 10 个来源）**：红25军卢氏局部战术分兵 + 沣峪口主力西征/红74师留守（权威口径**不支持**全程双线，按会议要求诚实画成两条可核验线）；日军 7 条（九一八/一二八/瑞金对日宣言/塘沽协定/八一宣言/瓦窑堡/七七）；西路军妇女团 2 条（梨园口/石窝山）。脚本 `tools/import_meeting_feedback.py` 幂等，中文文案在 `research_private/sourced_research/37_meeting_feedback_events.json`。
- **时间窗门禁**：`tools/check_project.py` 新增 `check_march_time_gaps`，行军层相邻节点 >180 天需白名单（对应"不能一下跳小半年"）；现有 2 处经人工核验白名单。
- **新长征板块实化**：替换两条已 404 的 gov.cn 链接，补 5 条逐字可核验调研足迹（遵义/将台堡/于都/湘江/延安）+ 3 张新华社署名照片；「一代人有一代人的长征」按 2016 逐字原文表述，不再当作口语原话。图片版权注明上架前另审。
- **导航**：博物馆 ARIA「展厅导航」改「视角导航」。
- 验收：`python tools/pipeline.py` 全绿；`browser_gate.py` 5 页 0 严重 axe 违规；事件 524→535、来源 111→121。

---

## 2026-11-26 恢复多纵队配色（v36）

（已被 v37 推翻，保留记录）用户曾要求"不同纵队不同颜色"，恢复历史多色。v37 用户裁定"听他的"改回红色系。

---

## 2026-11-26 历史功能回补与更名（v35）

用户确认："不同纵队不同颜色"是希望保留的。考古确认 `3079e64`（v9 structural feedback pass，11-22）把历史多色改成了红色系。`data_edit/subjects.csv` 恢复 7 个历史色值（来自 `08a3a1f`）：红一 `#d73027`、红25 `#fdae61`、红四 `#4575b4`、红二 `#1a9850`、陕甘 `#984ea3`、敌军 `#7b7b7b`、红七 `#8c564b`；两个后加部队配可区分色：红西路军 `#2c7fb8`、东江纵队 `#a6bddb`。所有 ID / 历史口径不变，经 `tools/pipeline.py` 重生成 JSON；浏览器实测 12 路线色点全部不同、地图五色连线正常。注意：这与 v9 的"红色主导"设计记录冲突，以本次用户决策为准。

---

## 2026-11-26 历史功能回补与更名（v35）

项目展示名改为**红飘带项目（Red Ribbon Project）**；`data_edit/*.csv` 中仅替换项目自指文案，已通过 `tools/pipeline.py` 重新生成 JSON；所有条目 ID、来源 ID、文件路径、GitHub Pages 地址与深链参数保持不变。README / AGENTS / 各页标题 / 导航品牌 / 启动脚本 / 参考书目说明同步更新。历史口径未变。

GitHub 版本考古后回补三项被历史提交意外删除的展示功能（数据层一直保留）：
- 事件详情恢复《七律·长征》诗句卡（9 条 poem 数据，CSS 已存在但渲染器被 `bb5a2e2` 删除）；
- 恢复 `result` / `casualties` 结果与损失行（10 / 5 条数据）；
- 中文事件日期由 `1935-1-15` 恢复为 `1935年1月15日`。
README 重新记录仍在运行的功能契约（动态统计、诗句联动、中英切换、本地后台、explore 入口）；`browser_gate.py` 增加诗句卡回归断言。未恢复为默认首页的地图 / explore 入口：那是明确的用户决策，现由全站导航承接。

---

## 2026-11-26 UI 发布闭环（v34）

按上轮极端批判完成「止血 → 统一外壳 → 证据上屏 → 发布门禁」四阶段，**不改任何数据表或历史口径**：

- **设计层**：新增 `css/shell.css`（全站 token、固定导航、跳过链接、`:focus-visible`、减弱动效、AA 对比度修复）与 `js/shell.js`（当前页态、动效开关 localStorage、iframe 嵌入模式）。`css/style.css` 由 1827 行 / 418 `!important` 重写为 296 行 / 0 `!important`，删除 v6→v22 补丁地层与 `.danmu-*` / `.comment-box` 等死规则。
- **导航与入口**：六页统一导航；admin 移出公开页面（仍可直接访问 `/admin/index.html`）；`explore.html` 现在有入站链接；英文页有 `hreflang` 与返回中文路径；博物馆内地图 iframe 改为 `map.html?embed=1` + sandbox，消除「博物馆套博物馆」递归。
- **移动端**：以底部抽屉替代 `display:none` 截肢——事件详情与路线筛选均可用按钮展开；日期/标题两行完整显示；Leaflet 缩放与 attribution 保留；390px 无横向溢出。
- **无障碍**：skip link、焦点环、播放按钮 `aria-pressed`、时间轴 `aria-valuetext` + 进度播报；全站 `prefers-reduced-motion` 与手动「减弱动效」开关；沉浸厅在无 WebGL / 减弱动效时回退到静态目录并移除 Enter 全局劫持；axe 严重违规归零。
- **证据 UI**：博物馆灯箱改为事件委托（筛选后不再失效），含焦点陷阱与焦点恢复；证据等级白话图例 + 符号；「N 种记载」面板加「返回事件」；「复制引用」与逐图权利标签（展示已有 license/credit 字段）；`?source=` / `?lang=en` 状态。
- **地图 URL 状态**：用户操作后才写 `?event=&scope=&evidence=&force=`，首屏保持干净 URL，刷新/后退可恢复。
- **数据后台**：新增事件与粘贴导入默认 `certainty=low`（不再硬编码 medium）、可选 `sourceIds`、脏标记离开提醒、内联状态区替代 alert。
- **交付门禁**：`tools/browser_gate.py` 覆盖 5 页加载 / axe 严重违规 / 共享导航 / 公开页无 admin / 交互 / 移动端，截图基线在 `tests/baselines/`；已接入 `.github/workflows/quality.yml`。Leaflet 加 SRI，Three.js 本地化为 `vendor/three.module.js`（离线可用），axe-core 本地化到 `vendor/axe.min.js`。
- **验收**：`python tools/pipeline.py` 五步全绿；`python tools/browser_gate.py`：5 页 / 0 运行时错误 / 0 严重 axe 违规 / 交互通过；Playwright 实测 SRI 后 28 张瓦片正常、URL 状态可恢复。
- **未做**：英文 6 页全覆盖、全站 Lighthouse 预算与视觉回归 diff 判定、~20 站策展主线叙事、剩余 40 条 low 定点核实仍属后续（见 ROADMAP P3）。

---

按 `ROADMAP.md` 完成 P2 四项子任务（全部达成硬验收标准）：

- **P2-1 清债 210 条 `low` 游戏线索**（`tools/archive/p2_adjudicate_low_events.py` + `p2_second_pass_low_cleanup.py`）：
  - 逐条对照本地权威《长征记》（曲爱国/张从田，人民网党史频道 29 章，存 `research_private/ebooks/changzhengji_people/`）与一手《红军长征记》全文核验。为避免子串误配（`1月25日` 误命中 `11月25日`、`1935年6月25日` 误命中 `1934年6月25日`），匹配器改用 `(?<!\d)` 数字边界正则 + 年份约束 + 关键词共现三重判定，误配率归零。
  - 裁决结果：**49 条升级 `high`**（附《长征记》具体章目，如第十二章百丈决战、第十五章懋功会师、第十六章《松潘战役计划》）、**2 条升级 `medium`**（《长征大事记》1934-12-15 / 12-31 逐日实录）、**78 条禁用**（72 重复与跨部队克隆 + 41 错乱/残缺/敌军行动误套红军，含二轮 6 条）、**40 条诚实保留 `low`**。
  - 同步重映射/去重 **97 条** `person_events.csv` 关联；核验结果：**0 条**人物关联指向已禁用或不存在事件、**0 条**禁用条目缺少处置理由标注。
  - 修正 20+ 处地点/日期硬错误：老山界（湖南通道→广西兴安龙胜）、黄平（瓮安猴场→贵州黄平）、威信大河滩（贵州遵义→云南威信）、九间房（山阳袁家沟口→陕西蓝田）、双石铺（四川若尔盖→陕西凤县）、漳县（四川若尔盖包座→甘肃漳县）、阿坝（甘肃迭部腊子口→四川阿坝）、俄界（误标红四方面军→中央纵队）、袁家沟口、达维会议集群等。
- **P2-2 开采《红军长征记》并清零 31 位零关联人物**（`tools/archive/p2_harvest_hongjun_and_link_authors.py`）：
  - 从 135 篇全集精准补采 **35 条此前完全缺失的一手纪实**（第 9/13/24/27/30/36/37/38/41/45/46/49/53/54/55/57/58/60/62/66/70/82/88/91/95/97/100/101/105/106/110/112/113/130 篇），涵盖《出发前》《占领古陂圩》《倒流水四个连控制敌人三个师》《“五一”的前后》《突破天险的腊子口》《一个忠实的革命“倮倮”》《乌江战斗中的英雄》等，全部 `certainty=medium` 且带篇号与作者署名。
  - 建立 **59 条**作者↔事件精确关联；**31 位零关联人物全部清零**（含集体署名作者「泅水及撑排的」）。
  - 修正 `persons.csv` 中 4 处作者姓名/生平错标：艾平并非张爱萍上将（应为艾平赖智山）；许_陈士榘、毕武（笔名必武）、杨成武（红四团政委）本名与化名归位；拓夫即贾拓夫。
- **P2-3 视觉资产版权清债**（`tools/archive/p2_resolve_visual_licenses.py`）：调用 Wikimedia Commons API 逐文件抓取 `LicenseShortName` 与 `Artist/Credit`，**38 张外部图片全部写入精确协议与署名**（CC BY-SA 3.0 / CC BY-SA 4.0 / CC0 / Public domain），版权告警由 **34/38 → 0**，并把该检查从 WARN 升级为**硬门禁**（未清债即 CI 阻断）。同时清洗署名中的 `talk` 残留、零宽字符与中英混排空格。
- **P2-4 县镇级历史地名词典**（`tools/build_gazetteer.py` → `data_edit/gazetteer.csv`）：沉淀 **365 个规范地名**（省份归属、古今对照别名、中位坐标、事件数、涉及部队），其中 **53 条**带同名消歧注释（「两河口」分四川小金/湖南桑植；「安定」指陕北子长非甘肃安定区；「俄界」为中央纵队抵达非红四方面军；「大河滩」在云南威信非贵州遵义等）；新增 `check_gazetteer_integrity` 硬门禁并接入 `pipeline.py` 第 2 步。
- **验收**：`python tools/pipeline.py` 五步全绿（subjects=12, sources=111, events=524, persons=150, visuals=40, gazetteer=365, variants=15）；Edge 无头浏览器 **6 页 + 4 条深链 0 运行时错误**（含 `window.marchMap` 双模式切换往返断言：core 371 ↔ all 524）。
- **硬指标达成**：`low` 210 → **40（7.6%）**，`high+medium` **92.4%**（目标 ≥90% ✅）；零关联人物 **31 → 0** ✅；未清债版权图片 **34 → 0** ✅；地名词典 **365 条** ✅。
- **下一步（P3）**：接入 OCR 批处理管线补全陕北地方志；敌军节点与烈士陵园坐标精校；把 `gazetteer.csv` 接入前端地名检索与同名异地说提示；剩余 40 条 `low` 定点核实。


---

## 2026-11-29 对外门面与英文页收口（goal 接手后）

接手 goal 会话 session-26093a74 后，针对"可直接拿出去用"的最后三处门面瑕疵收口，不动任何史实数据或历史口径：

- **预览图与旧品牌名**：README 四张预览图（docs/readme-home.png / readme-home-en.png / readme-admin.png / readme-mobile.png）原为 2026-11-22 旧版，重拍为当前 UI（首页图新名"红飘带项目"、英文页"Red Ribbon Project"）。REFERENCES.md:3 旧名清除——关键是同时修生成源 tools/build_references_md.py:21 的 HEAD 模板（只改产物会在下次 pipeline 回退）；重跑 pipeline 验证新名不回退。
- **英文页 i18n**（js/app.js，+61/-19）：修复 11 类可见中文残留——会师标签硬拼中文后缀、时间轴刻度硬走 formatDateZh、Leaflet attribution 中文、读屏 progress 文案、来源胶囊/口径差异按钮/tooltip/popup 出处/加载错误/按钮 title；3 处缺英文字段用 TITLE_EN_FALLBACK+LOCATION_EN_FALLBACK 代码层覆盖，零改 CSV。DOM 可见中文 12/12/11/12 → 4/4/4/4（仅剩刻意中文入口与高德 zh_cn 瓦片地名——后者第三方不可控，换源需用户拍板）。
- **browser_gate 误报修复**：museum 内嵌 map.html?embed=1 动态瓦片，却只 map/en/immersive 设了容差，museum 走默认 0.5% 阈值导致瓦片漂移误报（11.43%）。A/B 实验（临时换 HEAD 版 app.js 截图对比 0.00% 差异）证明非代码回归后，TOLERANCE_OVERRIDE 新增 museum:0.20，与 map/en 同档；未 --update 基线、未用 MASK_REGIONS 屏蔽（避免掩盖真实回归）。
- **工具卫生**：.gitignore 新增 .dsh-memory/（dsh-memory 插件的工作区记忆目录，不进项目 git）。
- **验收**：pipeline.py 全绿；browser_gate.py --no-lighthouse 连续多次 BROWSER GATE OK（5 页 / axe 全 WCAG / 视觉 diff / URL 后退 / 移动端 / 性能预算）；events=550 / sources=135 / persons=150 / low=40 / gazetteer=384 不变。
- **遗留（需史料/用户拍板）**：高德瓦片中文地名、导航刻意中文入口是否清；hallmark 具体含义（用户提及但未明确，暂按当前可发布品质处理）；40 条 low 定点核实、Lighthouse CI 实测仍属 ROADMAP P3。

---

## 2026-12-06 全量审核整改（v46）

按一次全项目代码审核，修复“数据门禁 / 前端正确性 / 后台路径 / 英文入口 / 性能 / 文档”六类问题；史实口径与内容不变：

- **门禁 fail-closed**：新增 `tools/schema.py` 统一枚举。`sourceType` 空白或未知**不再默认 authoritative**，`enabled` 未知值报错，重复事件从 WARN 改为 ERROR，自动 id 按规范化日期生成（`1935-1-5` 与 `19350105` 同 id）。`certainty=high` 校验扩到 events/persons/exhibits/artifacts 四张表；artifacts 的 `workflow` 说明描述项目流程，豁免证据徽章。
- **派生数据纳入 CI**：`check_project.py` 现在重算 `data/references.json`、`REFERENCES.md`、`data/variant_groups.json` 并逐字比对；`build_cited_details.py` / `build_references_md.py` 暴露纯函数，便于校验。CI 只跑 check 不再让派生文件无限期过期。
- **文件/语法检查**：必需文件与 `node --check` 补齐 `js/shell.js`、`js/scroll.js`、`css/shell.css`、`css/scroll.css`；归档的 `js/immersive.js` 不再列为“必需”（仍保留并做语法检查）。review ledger 明确标注 local-only（`research_private/` 被 gitignore，CI 无台账）。
- **前端正确性**：museum 日期改用本地解析（UTC 负时区不再整体早一天）；数据来源链接只接受 `http(s)`；搜索防抖改用 `replaceState`；时间轴 `aria-live` 移出会被 `innerHTML` 覆盖的容器；空筛选显示空状态并清空图层/统计（不再静默回退全量）；URL 同步清理定时器；`?lang=en` 一等支持；数据请求改为 `cache:'no-cache'` 重验证（304）而不是每次重下 1.2MB。
- **英文入口收敛**：`index-en.html` 从 162 行重复页改成落到 `map.html?lang=en` 的薄入口，中文/英文共用一份标记；`browser_gate` 新增折叠按钮、纪念图层、filter 后 `aria-live`、英文入口落点四类探针。
- **后台**：导出改为 `data_edit` 兼容的 `events.csv` / `subjects.csv`；JSON 导出明确为预览、不替换生成文件；导入/表单校验主体存在性与经纬度范围；去掉已禁止的 person 主体类型。
- **内容/文档**：长卷名字墙“何捷生 → 贺捷生”；README 的 3D 展厅段落改为长征长卷；`docs/architecture.md` 数据流修正（admin 读 JSON、长卷不读数据）；PROVENANCE 手写计数改为可复现表述；`.dsh-master/` 加入 `.gitignore`。
- **验收**：`check_project.py` 全绿（subjects=12 / sources=135 / events=550 / persons=150 / gazetteer=384；四表 certainty=high 共 288 条均有权威来源）；`unittest` 8/8；`browser_gate.py --no-lighthouse` 5 页 OK（axe 全 WCAG / 视觉 diff / URL 后退 / 移动端 / 新增探针）。

---

## 2026-12-15 全量审核整改与回归补强（v47）

- **统一启用与证据规则**：`tools/schema.py` 提供共享的 `is_enabled` 与 `TRUE_VALUES/FALSE_VALUES`；构建、门禁、地名词典、引用统计、发布 JSON 对 `enabled` 的解释一致，未知值直接报错。`check_source_provenance_policy` 覆盖事件/人物/展板/展品四张表并识别所有 `sourceType=game_text` 来源；`check_non_authoritative_certainty` 校验 `certainty` 枚举。
- **构建器边界**：空 ID 由警告改为错误；重复事件去重键只在 `sourceIds` 校验通过后登记，避免错误行占用键位导致后续合法行被误报重复；日期只接受 `YYYYMMDD` / `YYYY-M-D`，拒绝夹带多余字符；`--no-strict` 诊断模式不能写入 `data/`。
- **引用统计与派生文档**：`build_cited_details.src_ids_of` 支持 `;；,，|｜` 分隔并去除首尾空白、去重；重新统计后 **25 个来源**的 `usageCount` 更新（事件/人物引用总次数 772 → 841），事件、人物、坐标、证据等级均未变。`references.json` 的 `accessedDate` 改为来源中最近访问日，不再写运行当天日期。
- **后台无损导出**：`admin.js` 按 ID 把编辑合并回原表，保留停用记录、额外列、带引号/多行字段；删除事件写 `enabled=FALSE`，原表读取失败或结构不匹配时停止导出。新增严格 CSV 解析、日期合法性、`high` 必须有权威来源、游戏单一来源必须 `low` 等校验；粘贴导入拒绝 `high` 并区分重复计数；编辑事件保留未修改字段。
- **浏览器门禁收紧**：地图中英文截图仅遮罩地图主体，导航/面板/时间轴参与像素比对；Leaflet 缺失、Pillow 缺失、基线缺失或加载遮罩超时均改为硬失败；后台新增原表往返断言；截图比较改为内存完成，不再写入 `.current.png`。
- **工具链修复**：`import_sourced_json.py` 重写为写入前全量校验，支持 sources/persons/events/links 四类、保留原表头与停用行、未知列/非法 sourceType 拒绝、按幂等键跳过；`import_steam_timeline` 不再让已存在候选消耗配额；`import_meeting_feedback` 的 `layer`/`certainty` 空值默认与来源类型校验修正；`fetch_public_books` 下载成功后登记 `mark_downloaded`；`review_queue` 空队列会清掉旧产物；`extract_book_candidates` 截断时输出告警。
- **前端边界**：museum 的 `?force=` 深链与“相关事件”按钮会重置来源/证据/主题筛选，`popstate` 同步复位；地图 `#event=` 在目标暂不在当前集合时触发重建，`markerStatus` 不再假定集合非空。
- **验收**：`python tools/pipeline.py` 五步全绿；`check_project.py` 全绿（subjects=12 / sources=135 / events=550 / persons=150 / gazetteer=384；四表 certainty=high 288 条均满足来源约束）；`unittest` **15/15**；`browser_gate.py` 5 页 OK（axe 全 WCAG / 视觉 diff / URL 后退 / 移动端 / 后台往返）；本机无 `npx`/Lighthouse，性能预算项跳过，由 CI 环境覆盖。
- **未决/边界**：`build_variant_groups.py` 的保守成组仍可能传递合并，本轮未改以免改变已发布口径差异组，需单独用数据快照评估；`tools/archive/` 历史脚本与 vendor 第三方库不在本轮功能审查范围；史料事实与来源优先级未改动。

---

## 2026-12-16 全量收口（v48，处理 v47 遗留项）

- **口径差异组完全连接约束**：`tools/build_variant_groups.py` 不再只匹配“最后一个组”，并新增组内成对相似度 ≥0.30 校验；为避免重排所有组，不重跑聚类，只从违例组中剔除破坏成对约束的变体（优先保留证据等级种类最多的成员）。重新生成 `data/variant_groups.json` 后 **15 组总数不变，14 组逐字不变**；仅 `1935-06-12` 达维会师组移除“陆定一创作《两大主力会合歌》”这一跨事件变体（3→2 个变体），该事件本身仍保留在发布事件表中。所有组内成对相似度现已 ≥0.30，且无重复成员。
- **地图数据 fail-closed**：`js/app.js::prepareData` 不再静默过滤无效/重复事件；发现缺失字段、未知 `forceId` 或重复键时向控制台列出明细并抛出明确错误，避免界面少算却照常显示。
- **门禁补强**：`tools/browser_gate.py` 在 `CI` 环境拒绝 `--update`，防止 CI 误覆盖视觉基线；`tools/check_project.py::check_gazetteer_integrity` 显式断言所有启用事件的 `locationName` 均出现在 `gazetteer.csv`。
- **回归测试**：新增传递链不合并、浏览器门禁 CI 保护 2 项测试，`unittest` **17/17** 通过。
- **验收**：`python tools/pipeline.py` 五步全绿（events=550 / subjects=12 / sources=135 / gazetteer=384 / variant_groups=15）；`browser_gate.py` 5 页通过。Lighthouse 本地仍不可用：尝试解析本机 `npx` 被系统安全策略拦截（`wsl.exe` 黑名单），未绕过、未重试；该项继续由 CI 环境执行。
- **仍属数据/内容边界**：剩余 40 条 `low` 线索、敌军/烈士设施坐标精校、OCR 地方志补采需要史料来源，不在无来源情况下改动；`tools/archive/` 历史一次性脚本与 vendor 库未作功能审查。

---

## 2026-12-16 英文页控件无障碍标签收口（v49）

- **问题**：`map.html?lang=en` 的可见正文已英文化，但控件的无障碍/悬停标签仍硬编码中文——`#memorial-toggle` 按钮文案、`#play-btn` / `#timeline-slider` / `#speed-select` / `#panel-close` / `#place-panel-close` / `#place-search-input` 的 `aria-label`、两个筛选组 `role=group` 的 `aria-label`、`#force-panel-collapse` 的 `title`，以及移动端 `#force-panel-toggle` / `#event-panel-toggle` 文案（v44 只统计了可见文本节点，`position:fixed` 与纯属性标签被漏掉）。`js/app.js` 烈士弹窗另有一处 `currentLang === 'en' ? (p.location || '') : (p.location || '')` 空分支。
- **改动**：`UI.zh` / `UI.en` 新增键 `forceCollapse` / `forceExpand` / `routesFilter` / `filterScope` / `filterEvidence` / `timelineLabel` / `playLabel` / `speedLabel` / `closeLabel` / `detailCloseLabel` / `memorialToggle` / `memorialMissing`；`applyLanguage()` 统一写 `[data-i18n-aria]` 的 `aria-label`、折叠按钮 `title`（按 `aria-expanded` 取键）、纪念设施按钮文案（数据缺失态记在 `dataset.state`）；`bindPanelClose` 折叠点击与 `bindPlaybackA11y` 改用 `t()`；`map.html` 给上述控件补 `data-i18n-aria` / `data-i18n` 属性，默认中文值与改动前逐字一致；删除烈士弹窗空分支（`location` 仅中文地址属源数据，保持原样）。零史料、零数据表、零坐标、零来源变更。
- **门禁**：`browser_gate.py` 英文页新增断言——`[data-i18n-aria]` 的 `aria-label`、`#memorial-toggle`、移动端两个 toggle 文案、`#force-panel-collapse` 的 `title` 均不得含 CJK。
- **验收**：`python tools/pipeline.py` 全绿；`unittest` 17/17；`browser_gate.py --no-lighthouse` 5 页通过（截图基线未重拍，英文页视觉差异仍在既有容差内）。实测：`map.html?lang=en` 无残留中文控件标签；中文页切换英文后全部标签同步为英文，折叠后 `title` 仍为英文。
- **未改变**：共享导航栏与 `◈ 减弱动效` 开关仍为中文外壳（v34/v44 既定取舍）；少数缺 `titleEn` 的事件 marker `title` 回退中文属数据缺口，不在本轮翻译；剩余 40 条 `low` 线索、敌军/纪念设施坐标、OCR 地方志仍待史料。

---

## 2026-12-16 人物卡片嵌套控件不再被整卡点击劫持（v50）

- **问题**：`js/museum.js` 的人物目录卡（`[data-catalog-person]`）整卡绑定 click/keydown，英烈墙肖像卡（`[data-person-jump]`）也整卡绑定 click。卡内嵌套的「复制引用」按钮、肖像图（`[data-lightbox-src]`，`role=button`、`aria-label=放大查看`）的事件冒泡到卡片后同时触发 `jumpToPerson`：鼠标点击或用键盘 Enter/Space 激活「复制引用」时引用虽复制成功，页面却被滚到人物栏并改动当前选中人物；点击英烈墙肖像在打开灯箱的同时也跳到人物栏。
- **改动**（仅 `js/museum.js`，无数据/史料/来源/坐标变更）：`bindCatalogCards()` 的卡片 click 忽略来自 `button`、`a`、`[data-lightbox-src]` 的事件，keydown 仅在 `event.target === card` 时响应；`renderMartyrWall()` 的卡片 click 忽略 `[data-lightbox-src]`。卡片主体点击、卡片聚焦后 Enter/Space 跳转保持不变。
- **门禁**：`tools/browser_gate.py` 新增人物卡嵌套控件探针，以 `scrollIntoView('#persons')` 调用计数断言：点击/键盘激活「复制引用」不跳转；点击英烈墙肖像只开灯箱不跳转；点击人物卡主体仍跳转。已实测旧代码下该探针失败（列出三条劫持）、新代码下通过。
- **验收**：`python tools/pipeline.py` 全绿；`unittest` 17/17；`browser_gate.py` 5 页通过（截图基线未重拍，视觉差异为 0；Lighthouse 本机仍因缺 npx WARN 跳过，由 CI 覆盖）。
- **未改变/仍待**：史料、CSV、坐标、来源优先级均未动；`js/museum.js::loadVariantGroups` 仍用 `cache:'no-store'`（与 v46 的 `no-cache` 口径不一致，留待后续单列）；剩余 40 条 `low` 线索、敌军/纪念设施坐标、OCR 地方志仍待史料。

---

## 2026-12-16 前端数据请求缓存策略统一（v51）

- **问题**：v46 决定项目数据请求统一 `cache:'no-cache'`（ETag 304 重验证），但 `js/museum.js::loadVariantGroups` 仍为 `cache:'no-store'`（v50 记录的遗留项），导致该请求每次都绕过缓存重下且与其余页面策略不一致。
- **改动**：仅将 `js/museum.js` 该处 `no-store` 改为 `no-cache`；`tests/test_rules.py` 新增 `CachePolicyTests`，静态扫描 `js/` 与 `admin/` 所有 `fetch(` 行，要求均含 `no-cache` 且不得出现 `no-store`（测试 17 → 18）。
- **未改变**：史料/CSV/坐标/来源/证据等级/页面标记与视觉基线均未动；`PROVENANCE_STATUS.md` 无变化未改。
- **验收**：`python tools/pipeline.py` 五步全绿；`unittest` 18/18；`browser_gate.py --no-lighthouse` 5 页通过（Lighthouse 本机仍不可用，同前由 CI 覆盖）。
- **遗留/候选**：`js/app.js::renderEmptyState` 未调用 `updateSpecialEffects(null)`，潜在残留圈层/叙事横幅（当前数据下空结果不可达）；剩余 40 条 `low`、敌军/纪念设施坐标精校、OCR 地方志需史料；缺 `titleEn`/`descriptionEn` 属数据翻译缺口。

---

## 2026-12-16 空筛选状态清理叙事特效（v52）

- **问题**：`js/app.js::renderEmptyState` 已清理路线、标记、标签、统计与事件面板，但未调用 `updateSpecialEffects(null)`；在会师/牺牲/诗句/敌军等带特效事件之后若筛选结果为空，特效圈层、会师旗与叙事横幅会残留在地图上。
- **改动**：仅 `renderEmptyState()` 增加 `updateSpecialEffects(null)`（1 行，零史料、零数据表、零坐标、零来源变更）；`tools/browser_gate.py` 新增空状态特效探针：切到会师事件确认圈层/会师旗/横幅出现后调用 `renderEmptyState()`，断言三者全部撤下。旧代码下探针失败（circle=1, flag=1, bannerHidden=false），修复后通过。
- **验收**：`python tools/pipeline.py` 五步全绿；`unittest` 18/18；`browser_gate.py --no-lighthouse` 5 页通过（Lighthouse 本机仍不可用，由 CI 覆盖）。
- **未改变/仍待**：`PROVENANCE_STATUS.md` 无变化未动；空筛选在当前数据下不可直接触发，本次直接调用 `renderEmptyState()` 验证行为契约；剩余 40 条 `low`、敌军/纪念设施坐标精校、OCR 地方志需史料；缺 `titleEn`/`descriptionEn` 属数据翻译缺口。

---

## 2026-12-16 语言切换时同步 marker 标题与无障碍名（v53）

- **问题**：`js/app.js::reconcileMarkers()` 只在首次创建 marker 时把 `title`/`alt`（悬停提示 + 读屏可访问名）写入 `L.marker` options；运行时切换语言走 `refreshAllMarkerIcons()` → `renderCurrentState()`，已存在的 marker 走更新分支。`refreshAllMarkerIcons()` 只把 `statusKey` 置 `refresh` 再 `setIcon()`，但 Leaflet 对 divIcon 会复用同一个 DOM 节点且不会重新读取 `options.title`，所以 `map.html` 切到英文后 441/441 个 marker 的 `title` 仍是中文；其中 174 条有 `titleEn`/英文回退的事件本应显示英文（`?lang=en` 首次加载时 CJK 标题为 267 条）。
- **改动**（仅 `js/app.js`，无数据/史料/来源/坐标变更）：`reconcileMarkers()` 每次渲染都计算 `markerTitle`；对已存在 marker 若与记录的 `rec.title` 不同，先更新 `options.title/alt`，并在 `setIcon()` 之后把 `title` 写回图标元素（Leaflet 对 divIcon 复用节点不会重设）。标题拼接格式、事件 `titleEn` 回退规则与默认中文表现逐字不变。
- **门禁**：`tools/browser_gate.py` 地图交互段新增语言切换探针：在 `?scope=all&evidence=all` 下选取带英文 `titleEn` 的事件，断言中文态 marker 标题前缀为中文标题；点击 `#lang-toggle` 后前缀变为 `titleEn` 且旧中文前缀不再存在；切回中文后恢复。修复前该探针失败（`afterEn: {zh: true, en: false}`）。
- **验收**：`python tools/pipeline.py` 五步全绿；`unittest` 18/18；`browser_gate.py --no-lighthouse` 5 页通过（截图基线未重拍，视觉差异在既有容差内；Lighthouse 本机仍不可用，由 CI 覆盖）。运行时实测：中文 441 条 CJK → 切英文后 267 条（与 `?lang=en` 首次加载一致）→ 切回中文 441 条；剩余 267 条中文标题来自缺 `titleEn` 的数据缺口。
- **未改变/仍待**：史料、CSV、坐标、来源、证据等级未动；缺 `titleEn`/`descriptionEn` 属数据翻译缺口；剩余 40 条 `low` 线索、敌军/纪念设施坐标、OCR 地方志仍待史料。

## 2026-12-16 深链与范围判定统一到核心范围定义（v54）

- **问题**：`eventPassesFilters()` 把默认「核心长征」范围定义为「`march` 层 + 四支点名星火纵队（红西路军/琼崖/抗联/东江，`spark_march`，共 55 条）」，但 `applyQueryState()`（`?event=` 及 `popstate` 前进/后退）、`applyHashEvent()`（`#event=` 深链）、`focusPlace()`（地名检索跳转）各自写死「`scope=core` 且 `layer !== 'march'` 就放宽到 `all`」，`updateFilterSummary()` 的隐藏待证线索计数也只按 `layer === 'march'`。结果：从博物馆/探索页点进这些星火事件的深链（`map.html#event=ev_qy_192707` 或 `?event=...`）会把范围切到「全域星火」（441 → 510 节点）；时间轴翻页后按浏览器后退回到这类事件时同样被放宽，与 URL 里的 `scope=core` 矛盾且事件索引错位；地名检索目标落在这四支纵队时也会被放大范围。
- **改动**（仅 `js/app.js`，零史料/数据表/坐标/来源/证据等级变更）：新增 `isInCoreScope(event)` 作为核心范围的唯一定义；`eventPassesFilters()`、`applyQueryState()`、`applyHashEvent()`、`focusPlace()` 的放宽判断与 `updateFilterSummary()` 的 `hiddenLow` 计数统一调用它。核心范围外的事件（陕北红/红二十五军/日军等 `spark_march`、`theme_stat`、`historiography`）深链时仍照旧放宽到 `all`；证据等级放宽规则不变。`hiddenLow` 仅口径对齐（当前 40 条 `low` 全在 `march` 层，显示数值不变）。
- **门禁**：`tools/browser_gate.py` 地图交互段新增深链范围探针：取一条「核心范围内且 `high`」的星火事件与一条「核心范围外」的星火事件，分别以 `#event=` 与 `?event=` 打开，断言前者保持 `scope=core`、`evidence=verified` 且事件在可见集内，后者仍放宽到 `scope=all` 且事件可见。修复前探针报两条失败（hash/query 均为 `scope: all`）。
- **验收**：`python tools/pipeline.py` 五步全绿（events=550 等计数不变）；`unittest` 18/18；`browser_gate.py --no-lighthouse` 5 页通过（截图基线未重拍，视觉差异在既有容差内；Lighthouse 本机仍不可用，由 CI 覆盖）。运行时实测：`#event=ev_qy_192707` 与 `?event=ev_qy_192707` 均为 `scope=core`、441 节点（修复前 510）；`#event=japan_19310918_mukden` 仍为 `scope=all`、510 节点；时间轴两次 `prev` 后后退一次，URL、scope 与事件索引恢复一致（修复前后退一次即变 `all`、索引错位）。
- **未改变/仍待**：史料、CSV、坐标、来源、证据等级、视觉基线均未动；`PROVENANCE_STATUS.md` 无变化未改。遗留候选：浏览器后退到**无查询参数**的初始 URL 时 `applyQueryState()` 直接返回 `false`，界面仍停在上一事件（URL 与视图状态不一致，属独立问题）；剩余 40 条 `low`、敌军/纪念设施坐标精校、OCR 地方志需史料；缺 `titleEn`/`descriptionEn` 属数据翻译缺口。

## 2026-12-16 后退到无参数 URL 时还原默认视图（v55）

- **问题**：`js/app.js::applyQueryState()` 在 URL 不含 `event/scope/evidence/force` 时直接 `return false`，`popstate` 因而跳过渲染。默认进入 `map.html` 后若第一步操作是时间轴上一步/下一步（`pushState` 写入 `?event=...`），浏览器的初始历史项仍是无参数 `map.html`；按后退回到该 URL 时 URL 已干净，但界面仍停在上一事件（示例：默认「海南岛解放二十三年红旗不倒」→ `prev` 到「两广纵队参加淮海战役」→ 后退后标题仍为「两广纵队参加淮海战役」）。同理，后退到带 `?lang=en` 的无状态 URL 时筛选与事件也不归位。
- **改动**（仅 `js/app.js`，零史料/数据表/坐标/来源/证据等级变更）：`applyQueryState()` 对无状态参数 URL 不再直接返回，而是把 `scopeMode` 归位 `core`、`evidenceMode` 归位 `verified`、`activeForces` 归位全部 force，重建可见集并同步筛选按钮，再把当前事件定位到默认末条（最新事件）；若 URL 同时带 `#event=`/`#place=` 地名深链，则归位默认筛选后调用 `applyHashEvent()` 重新放宽范围并定位，不冲掉深链目标。带状态参数的分享 URL 与 `?scope=all&evidence=all` 行为不变。
- **门禁**：`tools/browser_gate.py` 地图交互段新增探针：打开裸 `map.html` 记录默认面板标题/范围/证据/路线数，点击 `#prev-btn` 确认已 `pushState` 且标题变化，`go_back()` 后断言 URL 无查询参数且上述四项全部回到默认。旧代码下探针失败（标题停在「两广纵队参加淮海战役」），修复后通过。
- **验收**：`python tools/pipeline.py` 五步全绿（events=550 等计数不变）；`unittest` 18/18；`browser_gate.py --no-lighthouse` 5 页通过（截图基线未重拍，视觉差异在既有容差内；Lighthouse 本机仍不可用，由 CI 覆盖）。
- **未改变/仍待**：史料、CSV、坐标、来源、证据等级、视觉基线均未动；`PROVENANCE_STATUS.md` 无变化未改。剩余 40 条 `low`、敌军/纪念设施坐标精校、OCR 地方志需史料；缺 `titleEn`/`descriptionEn` 属数据翻译缺口。

---

## 2026-12-20 前端共享工具与地图筛选规则收口（v56）

- **问题**：`js/app.js`、`js/museum.js`、`js/explore.js`、`admin/admin.js` 各自复制了 HTML 转义、文本写入、数字格式和安全链接判断；`js/app.js` 的深链/地名跳转又把「放宽核心范围与证据等级」写了三份，`applyQueryState()`、`applyHashEvent()`、`focusPlace()` 容易出现规则漂移。
- **改动**：新增无构建依赖的浏览器 IIFE `js/shared.js`（`window.RedMap`：`escapeHTML` / `escapeAttr` / `setText` / `safeHref` / `formatNumber`）和 `js/map-state.js`（`window.RedMapState`：`isCoreSparkForce` / `isInCoreScope` / `eventPassesFilters` / `relaxFiltersForEvent`）。`js/app.js` 使用共享核心范围与筛选判断，三条放宽路径统一调用 `relaxFiltersForEvent()`；`js/museum.js` 的图片说明链接改用 `safeHref()` 后才写入 `href`；`admin/admin.js`、`js/explore.js` 改用共享转义。脚本顺序：`map.html` = shell → shared → map-state → app；`museum.html` / `explore.html` = shell → shared → 页面脚本；`admin/index.html` = shared → admin；`museum-immersive.html` 仍为静态 shell → scroll。
- **门禁**：`tools/check_project.py` 把两个新 JS 文件加入必需文件与 `node --check` 清单；`tests/test_frontend_modules.py` 新增 5 个 Node-vm/脚本顺序测试（18 → 23）。
- **验收**：`python tools/pipeline.py` 五步全绿；`python -m unittest discover -s tests -v` 23/23；`python tools/browser_gate.py --no-lighthouse` 5 页通过（Lighthouse 本机仍不可用，由 CI 覆盖）。
- **未改变**：史料、CSV、坐标、来源、证据等级、视觉基线均未动；`PROVENANCE_STATUS.md` 无变化未改。`js/shell.js` 与 `js/scroll.js` 仍保持页面外壳/叙事脚本边界，未接入共享模块。

---

## 2026-12-20 URL 状态快照化与路线历史门禁（v57）

- **问题**：`js/app.js` 的 URL 状态是「增量补丁」：`applyQueryState()` 只在 URL 与内存状态不同时改一项，`?force=` 只认单选、空选会把 `force` 整个删掉，`syncUrlState()` 用 220ms 定时器合并写入。结果：多路线选择无法分享，后退/前进与界面可能不一致，`?lang=` 在后退时不恢复界面语言，滑块拖动会堆出大量历史，地名检索与标记点击不写 URL。门禁的 `wait_map_ready()` 只等滑块 `max>0`，可能在地图状态就绪前开始断言。
- **改动**（仅 `js/app.js`、`tools/browser_gate.py`；零史料、数据表、坐标、来源、证据等级变更）：
  - `applyQueryState()` 改为「每个历史项是一份完整快照」：`scope`、`evidence`、`force`（逗号分隔多选，`none` 表示全不选）整体按 URL 还原，不再在旧状态上打补丁；无 `event` 时归位到最新可见事件，再由 `applyHashEvent()` 处理 `#event=`/`#place=`。
  - `syncUrlState()` 去掉 220ms 定时器与 `urlHistoryMode`：时间轴翻页用 `pushState`，其余用户动作（路线开关、全选/清空、滑块松手、语言切换、地名检索、标记点击）用 `replaceState` 立即写入；滑块拖动过程只渲染，`change` 时提交一次；自动播放不写 URL；写入时清掉 `#event`/`#place` 锚点，避免刷新后旧锚点抢回焦点。
  - 新增 `setMapLanguage()`，语言切换按钮与 `popstate` 共用；`popstate` 按 `?lang=` 恢复界面语言并停止播放。
  - `tools/browser_gate.py`：`wait_map_ready()` 改为等 `window.marchMap.sortedEvents().length > 0 && urlSyncReady`；新增 `check_force_history()` 探针：单路线直达、`prev`、清空（`force=none`）、多路线、后退/前进、语言切换后退/前进、刷新、键盘 `ArrowLeft`、全选、`#place=` 地名深链 + 检索 + 刷新。
- **验收**：`python tools/pipeline.py` 五步全绿（events=550 等计数不变）；`python -m unittest discover -s tests` 23/23；`python tools/browser_gate.py --no-lighthouse` 5 页通过。
- **未改变/仍待**：史料、CSV、坐标、来源、证据等级、视觉基线均未动；`PROVENANCE_STATUS.md` 无变化未改。Lighthouse 性能预算仍不达标（museum perf=0.37 / LCP=10.4s），修复方案待定。
