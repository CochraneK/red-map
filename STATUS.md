# Status

> 本页只写「现在是什么样」。按日期排列的历史记录（v9–v57）已归档到 [`docs/history/STATUS-v9-v57.md`](docs/history/STATUS-v9-v57.md)。
> 数据计数以 `python tools/check_project.py` 的输出为准，不在这里手工维护。

## 现在是什么（2026-12-28）

- 版本：**v58**（2026-12-28，PR #2 合并进 `main` 并部署），线上 Pages 已是 v58（550 events；此前是 v33 / 524 events）。
- 形态：静态数字历史 / 数字策展原型。`museum.html` 是首页（`index.html` 跳转过去），`map.html` 是第二视图，`museum-immersive.html` 是长征长卷，`explore.html` 是「从这里进入」入口（已接入全站导航），`index-en.html` 落到 `map.html?lang=en`；`admin/index.html` 是本地数据编辑器，不对外。
- 数据：12 subjects / 135 sources / 550 enabled events / 150 persons / 10 halls / 99 visuals / 384 gazetteer（55 条消歧）/ 15 variant groups；288 条 high 记录、72 条 game-only low 记录、48 条 review ledger 决策（本地私有）。
- 生成链：`data_edit/*.csv` → `python tools/pipeline.py` → `data/long_march_events.json`（确定性，可复现）。
- 性能：museum 首屏只渲染首屏（主视觉、概览、路线展板）；策展路径、资料目录、英烈墙、人物、成本、转折、地点、档案、方法、纪念这些展厅接近视口才渲染，路线地图 iframe 接近视口才加载（v58）。Lighthouse 移动端：perf 0.81–0.93、LCP 3.1–3.2s、TBT 110–760ms、acc 0.96、CLS 0（同机多次有波动）。

## 当前门禁

- `python tools/check_project.py`：必填文件、表格→JSON 逐字节复现、来源 ID、high 必须有权威源、资产许可元数据、地名表、核验台账、无英文占位描述。
- `python -m unittest discover -s tests`：23 个测试（规则 18 + 前端模块 5）。
- `python tools/browser_gate.py`：5 页（museum / explore / map / immersive / en）+ axe 全量 WCAG + 视觉基线 + URL 后退 + 手机 + Lighthouse 性能预算。本地服务器对文本资源 gzip，和 GitHub Pages 一致。
- CI：`.github/workflows/quality.yml`（push main / PR / 手动），在 ubuntu runner 上跑上述门禁。视觉基线按平台分开：`<name>.png` 是本机 Windows/Edge，`<name>-linux.png` 是云端（Linux/Noto Sans CJK）；Linux 基线由 `.github/workflows/baselines.yml`（PR 标签 `baselines` 或手动触发）重拍，产物是 artifact `baselines-linux`。

## 当前未决（按优先级）

1. 数据缺口：剩余 40 条 low 线索需独立来源；敌军 / 纪念设施坐标精度；地方志 OCR 批次；`titleEn` / `descriptionEn` 翻译缺口；外部图片逐文件许可。
2. 远端陈旧分支 `origin/chore/ai-native-provenance-gates` 待清理；仓库 description 待补。
3. 入口 / UI 收敛（博物馆为唯一首页、explore 并进首页、去掉重叠导航）尚未实施。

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
