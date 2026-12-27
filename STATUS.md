# Status

> 本页只写「现在是什么样」。按日期排列的历史记录（v9–v57）已归档到 [`docs/history/STATUS-v9-v57.md`](docs/history/STATUS-v9-v57.md)。
> 数据计数以 `python tools/check_project.py` 的输出为准，不在这里手工维护。

## 现在是什么（2026-12-28）

- 版本：**v60**（2026-12-28，数据：3 条游戏线索补独立党史源并升级为 high，PR #4 已合并、Pages 已上线，550 events）。v59（2026-12-28，入口收敛：explore 并进首页、导航去掉「从这里进入」）。
- 形态：静态数字历史 / 数字策展原型。`museum.html` 是唯一首页（`index.html` 跳转过去），`map.html` 是第二视图，`museum-immersive.html` 是长征长卷，`index-en.html` 落到 `map.html?lang=en`；原 `explore.html` 的「从这里进入」已并入博物馆首页 `#enter` 展厅（四组链接清单），旧地址跳到 `museum.html#enter`；`admin/index.html` 是本地数据编辑器，不对外。
- 数据：12 subjects / 138 sources / 550 enabled events / 150 persons / 10 halls / 99 visuals / 384 gazetteer（55 条消歧）/ 15 variant groups；291 条 high 记录、69 条 game-only low 记录、48 条 review ledger 决策（本地私有）。
- 生成链：`data_edit/*.csv` → `python tools/pipeline.py` → `data/long_march_events.json`（确定性，可复现）。
- 性能：museum 首屏只渲染首屏（主视觉、概览、路线展板）；策展路径、资料目录、英烈墙、人物、成本、转折、地点、档案、方法、纪念这些展厅接近视口才渲染，路线地图 iframe 接近视口才加载（v58）。Lighthouse 移动端：perf 0.81–0.93、LCP 3.1–3.2s、TBT 110–760ms、acc 0.96、CLS 0（同机多次有波动）。

## 当前门禁

- `python tools/check_project.py`：必填文件、表格→JSON 逐字节复现、来源 ID、high 必须有权威源、资产许可元数据、地名表、核验台账、无英文占位描述。
- `python -m unittest discover -s tests`：23 个测试（规则 18 + 前端模块 5）。
- `python tools/browser_gate.py`：4 页（museum / map / immersive / en）+ axe 全量 WCAG + 视觉基线 + URL 后退 + 手机 + Lighthouse 性能预算。本地服务器对文本资源 gzip，和 GitHub Pages 一致。
- CI：`.github/workflows/quality.yml`（push main / PR / 手动），在 ubuntu runner 上跑上述门禁。视觉基线按平台分开：`<name>.png` 是本机 Windows/Edge，`<name>-linux.png` 是云端（Linux/Noto Sans CJK）；Linux 基线由 `.github/workflows/baselines.yml`（PR 标签 `baselines` 或手动触发）重拍，产物是 artifact `baselines-linux`。

## 当前未决（按优先级）

1. 数据缺口（都要外部史料或批量作业，不是代码改动）：
   - 37 条 `certainty=low` 事件全部只挂了游戏文本源 `src_steam_longmarch_1934_1936`，升 certainty 需逐条找到独立来源（v60 已升级 3 条：陕甘边特委成立、陕甘边区革命委员会重建、红六军团抵寨前圩）；
   - 敌军 / 纪念设施坐标：16 处纪念设施里 13 处 POI 精确定位、1 处政府官网坐标、1 处乡镇级估算、1 处政府公布坐标格式有误（勿用）；
   - 地方志 OCR 待跑 6 本 / 1496 页（`research_private/ocr_todo.py`；已跑 4 本小册 55 页，另有 zhanyu_no60 26 页）；
   - `titleEn` 缺 368 条、`descriptionEn` 缺 384 条（共 550 条事件）；人物 `nameEn` / `summaryEn` 已齐。
   - 外部图片逐文件许可已在 v32 结清（见 `PROVENANCE_STATUS.md`），不在此列。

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
