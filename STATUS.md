# Status

> 本页只写「现在是什么样」。按日期排列的历史记录（v9–v57）已归档到 [`docs/history/STATUS-v9-v57.md`](docs/history/STATUS-v9-v57.md)。
> 数据计数以 `python tools/check_project.py` 的输出为准，不在这里手工维护。

## 现在是什么（2026-12-24）

- 版本：**v57**（`4db9976`，2026-12-24 提交；工作日期 2026-12-20），本地 `main` 领先 `origin/main`（v33，`9553789`，2026-11-24）17 个提交，尚未推送。
- 形态：静态数字历史 / 数字策展原型。`museum.html` 是首页（`index.html` 跳转过去），`map.html` 是第二视图，`museum-immersive.html` 是长征长卷，`explore.html` 是「从这里进入」入口（已接入全站导航），`index-en.html` 落到 `map.html?lang=en`；`admin/index.html` 是本地数据编辑器，不对外。
- 数据：12 subjects / 135 sources / 550 enabled events / 150 persons / 10 halls / 99 visuals / 384 gazetteer（55 条消歧）/ 15 variant groups；288 条 high 记录、72 条 game-only low 记录、48 条 review ledger 决策（本地私有）。
- 生成链：`data_edit/*.csv` → `python tools/pipeline.py` → `data/long_march_events.json`（确定性，可复现）。

## 当前门禁

- `python tools/check_project.py`：必填文件、表格→JSON 逐字节复现、来源 ID、high 必须有权威源、资产许可元数据、地名表、核验台账、无英文占位描述。
- `python -m unittest discover -s tests`：23 个测试（规则 18 + 前端模块 5）。
- `python tools/browser_gate.py`：5 页（museum / explore / map / immersive / en）+ axe 全量 WCAG + 视觉基线 + URL 后退 + 手机 + 性能预算 + Lighthouse。
- CI：`.github/workflows/quality.yml`（push main / PR / 手动），在 Linux 上跑上述门禁。本地视觉基线由 Windows/Edge 生成，Linux 字体渲染可能让严格视觉容差失败，合并前需开 PR 验证。

## 当前未决（按优先级）

1. **Lighthouse 性能预算不达标**：museum 页 perf=0.37（预算 ≥0.75）、LCP=10.4s（预算 ≤4s），acc=0.98、CLS=0。主因：1.24MB `long_march_events.json` 被 museum 与嵌入的 map iframe 各加载一次；`docs/readme-home.png`（345KB）被 `css/museum.css` 当作 hero 背景；主线程 11.1s。这是目前唯一红灯，方案待定（推荐修性能）。
2. **云端还是 v33**（2026-11-24，524 events）。本地 v57 尚未推送；新版 CI 从未在云端真跑过。
3. 数据缺口：剩余 40 条 low 线索需独立来源；敌军 / 纪念设施坐标精度；地方志 OCR 批次；`titleEn` / `descriptionEn` 翻译缺口；外部图片逐文件许可。
4. 远端陈旧分支 `origin/chore/ai-native-provenance-gates` 待清理；仓库 description 待补。
5. 入口 / UI 收敛（博物馆为唯一首页、explore 并进首页、去掉重叠导航）尚未实施。

## 现在可信的部分

- 表格是唯一可编辑数据层；`data/long_march_events.json` 是生成产物。
- 游戏文本只是候选线索；仅由游戏文本支撑的条目保持 low，直到挂上独立来源。
- 原始第三方抽取文本留在 gitignore 的 `research_private/`，不提交。
- 路线坐标与部分解释性图层是示意，不是精确军事重建。
- 仓库对外身份 CochraneK。

## 文档地图

| 文档 | 作用 |
| --- | --- |
| [`README.md`](README.md) | 项目是什么、怎么跑、怎么改 |
| [`HANDOFF.md`](HANDOFF.md) | 给下一个 Agent 的交接：架构、门禁、最近更新 |
| [`DECISIONS.md`](DECISIONS.md) | 决策记录与理由 |
| [`STATUS.md`](STATUS.md) | 本页：当前状态与未决 |
| [`PROVENANCE_STATUS.md`](PROVENANCE_STATUS.md) | 来源 / 资产 provenance 债务 |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | 分阶段路线图（P0–P3） |
| [`docs/EDITING_GUIDE.md`](docs/EDITING_GUIDE.md) | 数据编辑说明 |
| [`docs/architecture.md`](docs/architecture.md) | 架构图与模块边界 |
| [`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md) | 审计报告（历史） |
| [`docs/history/`](docs/history/) | 旧版 STATUS / HANDOFF 条目归档 |
