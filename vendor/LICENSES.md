# vendor/ 第三方库许可证

本目录存放本地化的前端依赖，均为开源许可证。提交时保留原始文件，许可证在此集中说明。

| 文件 | 库 | 版本 | 许可证 | 来源 |
|---|---|---|---|---|
| `leaflet.js` / `leaflet.css` | Leaflet | 1.9.4 | BSD-2-Clause | npmmirror `leaflet/1.9.4` |
| `leaflet.polylineDecorator.min.js` | Leaflet.PolylineDecorator | 1.6.0 | MIT | npmmirror `leaflet-polylinedecorator/1.6.0` |
| `three.module.js` | three.js | 0.160.0 | MIT | unpkg（文件头含 `@license`） |
| `axe.min.js` | axe-core | 4.10.3 | Apache-2.0 | jsdelivr（文件头含版权声明） |

## 许可证原文要点

- **Leaflet (BSD-2-Clause)**：Copyright (c) 2010-2023, Vladimir Agafonkin; 2010-2011, CloudMade. 保留版权声明与免责声明即可再分发。
- **Leaflet.PolylineDecorator (MIT)**：Copyright (c) 2014-2020 Bruno BECQUET. 保留版权与许可声明即可。
- **three.js (MIT)**：Copyright © 2010-2024 three.js authors. 文件头已含 `@license`。
- **axe-core (Apache-2.0)**：Copyright (c) 2015-2025 Deque Systems, Inc. 文件头已含版权声明。

本地化目的：消除外部 CDN 依赖导致的地图空白页（地图页曾因 jsdelivr 不可达而只剩骨架）。所有文件原样保留，未修改源码。
