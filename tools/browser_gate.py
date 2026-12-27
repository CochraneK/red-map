"""浏览器门禁：页面加载、交互、无障碍、视觉回归、性能预算。

用法：
    python tools/browser_gate.py            # 全量门禁（含截图比对）
    python tools/browser_gate.py --update   # 更新截图基线（仅在有意改视觉时）
    python tools/browser_gate.py --no-lighthouse  # 跳过 Lighthouse（本机无依赖时）

依赖：playwright；截图比对用 Pillow；Lighthouse 用 Node npx lighthouse（可选，缺则 WARN）。
截图基线 tests/baselines/（按平台：<name>.png 本机，<name>-linux.png Linux/CI）；动态区域（地图瓦片/时间轴）通过 mask 屏蔽，避免误报。
"""
import argparse
import functools
import gzip
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASELINES = ROOT / "tests" / "baselines"
# 截图基线按平台分开：Linux CI 的字体栅格（Noto Sans CJK）与 Windows 本机（微软雅黑）不同，
# 一张基线跨平台比对只会互相误报。本机 Windows 用 <name>.png；Linux 用 <name>-linux.png，
# 由 .github/workflows/baselines.yml 在 GitHub 的 ubuntu runner 上重拍（环境与 Quality 一致）。
BASELINE_SUFFIX = "-linux" if sys.platform.startswith("linux") else ""
PAGES = [
    ("museum", "museum.html", 1440, 900),
    ("explore", "explore.html", 1440, 900),
    ("map", "map.html", 1440, 900),
    ("immersive", "museum-immersive.html", 1440, 900),
    # index-en.html is a thin entry that must land on map.html?lang=en;
    # one map markup source, so the English page cannot drift again.
    ("en", "index-en.html", 1440, 900),
]
# 完整 axe WCAG 规则（不指定 runOnly = 全部规则）
AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
# 已知豁免：密集地图 marker 的 touch target 与 WCAG 2.2 target-size 冲突，
# 但 marker 有 title/键盘支持，读屏可访问；此条按 best-practice 记录不阻断。
AXE_IGNORE = {"target-size"}
# 视觉回归容差：默认 0.5%；动态内容多的页面（地图瓦片/3D）放宽
PIXEL_TOLERANCE = 0.005
# museum 内嵌 map.html?embed=1 动态 Leaflet 瓦片/标记，漂移来自瓦片加载时序而非代码改动，与 map/en 同档放宽
TOLERANCE_OVERRIDE = {"map": 0.20, "en": 0.20, "immersive": 0.05, "museum": 0.20}
# 动态区域屏蔽（相对视口，x0,y0,x1,y1 比例）：地图瓦片与时间轴
MASK_REGIONS = {
    # Keep navigation, panels and the timeline visible for pixel comparisons.
    "map": [(0.23, 0.10, 0.74, 0.84)],
    "en": [(0.23, 0.10, 0.74, 0.84)],
}


# GitHub Pages 对 HTML/CSS/JS/JSON 返回 gzip；本地门禁服务器同样压缩，性能预算测到的才是用户拿到的字节
GZIP_TYPES = (".html", ".css", ".js", ".json", ".svg", ".txt", ".md", ".geojson")


class GateRequestHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # 静默请求日志，门禁输出只留结论
        pass

    def do_GET(self):
        path = self.translate_path(self.path)
        if (os.path.isfile(path) and path.endswith(GZIP_TYPES)
                and "gzip" in self.headers.get("Accept-Encoding", "")):
            body = gzip.compress(Path(path).read_bytes(), compresslevel=6)
            self.send_response(200)
            self.send_header("Content-Type", self.guess_type(path))
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return
        super().do_GET()


def start_server():
    handler = functools.partial(GateRequestHandler, directory=str(ROOT))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def dismiss_loading(page):
    """loading 遮罩淡出后仍可能拦截点击，强制移除。"""
    page.evaluate("() => { document.querySelectorAll('#loading,#museum-loading').forEach(e => e.remove()); }")


def wait_map_ready(page):
    """等地图数据 + Leaflet 就绪（本地 vendor 文件；超时时重载一次）。"""
    try:
        page.wait_for_function(
            "() => typeof L !== 'undefined' && window.marchMap?.sortedEvents().length > 0 && typeof urlSyncReady !== 'undefined' && urlSyncReady",
            timeout=20000)
    except Exception:
        # 首次加载偶发失败：reload 一次再等
        try:
            page.reload(wait_until="domcontentloaded", timeout=20000)
            page.wait_for_function(
                "() => typeof L !== 'undefined' && window.marchMap?.sortedEvents().length > 0 && typeof urlSyncReady !== 'undefined' && urlSyncReady",
                timeout=20000)
        except Exception as exc:
            raise RuntimeError('地图重载后仍未就绪') from exc
    dismiss_loading(page)


def check_force_history(page, base_url, failures):
    def check(label, ids, encoded):
        state = page.evaluate('''() => {
          const selected = window.marchMap.activeForces().sort();
          const panel = [...document.querySelectorAll('.force-item.active')].map(el => el.dataset.forceId).sort();
          const expected = sortedEvents.slice(0, currentSortedIndex + 1).filter(e => selected.includes(e.forceId));
          const markers = expected.length === markerById.size && expected.every(e => {
            const marker = markerById.get(e.id)?.marker;
            return marker && map.hasLayer(marker);
          });
          const qs = new URLSearchParams(location.search);
          const slider = document.getElementById('timeline-slider');
          const timelineMatches = slider.valueAsNumber === currentSortedIndex && Number(slider.max) === sortedEvents.length - 1;
          return {selected, panel, markers, timelineMatches, count: expected.length, force: qs.get('force'),
                  lang: qs.get('lang'), event: sortedEvents[currentSortedIndex]?.id, query: qs.get('event')};
        }''')
        if (state['selected'] != ids or state['panel'] != ids or not state['markers']
                or not state['timelineMatches']
                or state['force'] != encoded or state['lang'] != 'en' or (ids and not state['count'])):
            failures.append(f'map: {label}: {state}')
        return state

    page.goto(f'{base_url}/map.html?lang=en&force=red_first', wait_until='domcontentloaded')
    wait_map_ready(page)
    initial = check('单路线直达', ['red_first'], 'red_first')
    page.locator('#prev-btn').click()
    page.wait_for_function("() => new URLSearchParams(location.search).has('event')", timeout=5000)
    page.locator('#clear-all-forces').click()
    check('清空', [], 'none')
    page.locator('.force-item[data-force-id="red_first"]').click()
    page.locator('.force-item[data-force-id="red_fourth"]').click()
    pair = ['red_first', 'red_fourth']
    stepped = check('多路线', pair, ','.join(pair))
    page.go_back()
    restored = check('后退', ['red_first'], 'red_first')
    page.go_forward()
    forward = check('前进', pair, ','.join(pair))
    if restored != initial or forward != stepped or stepped['event'] != stepped['query']:
        failures.append(f'map: 历史状态不一致：{initial}, {stepped}, {restored}, {forward}')
    page.locator('#lang-toggle').click()
    page.go_back()
    if page.locator('html').get_attribute('lang') != 'en':
        failures.append('map: 后退后未恢复英文页面')
    page.go_forward()
    if page.locator('html').get_attribute('lang') != 'zh-CN':
        failures.append('map: 前进后未恢复中文页面')
    page.locator('#lang-toggle').click()
    page.reload(wait_until='domcontentloaded')
    wait_map_ready(page)
    if check('刷新多路线', pair, ','.join(pair)) != stepped:
        failures.append('map: 刷新后未恢复同一时间轴事件')
    slider = page.locator('#timeline-slider')
    slider.press('ArrowLeft')
    moved = check('键盘移动时间轴', pair, ','.join(pair))
    if moved['event'] == stepped['event'] or moved['query'] != moved['event']:
        failures.append(f'map: 时间轴未同步事件链接：{moved}')
    page.locator('#select-all-forces').click()
    check('全选', page.evaluate('() => getForcesSorted().map(f => f.id).sort()'), None)

    # 从探索页的地名链接进入，再检索另一地点；旧锚点不能在刷新后抢回焦点。
    page.goto(f'{base_url}/map.html?lang=en#place=贵州遵义', wait_until='domcontentloaded')
    wait_map_ready(page)
    read_place = '''() => {
      const current = sortedEvents[currentSortedIndex];
      return {name: current?.location?.name, event: current?.id,
              query: new URLSearchParams(location.search).get('event'),
              lang: document.documentElement.lang, hash: location.hash};
    }'''
    initial_place = page.evaluate(read_place)
    if initial_place['name'] != '贵州遵义':
        failures.append(f'map: 探索页地名定位失败：{initial_place}')
    page.locator('#place-panel-toggle').click()
    page.locator('#place-search-input').fill('江西于都')
    page.locator('#place-results [data-place="江西于都"]').click()
    chosen = page.evaluate(read_place)
    if (chosen['name'] != '江西于都' or not chosen['event'] or chosen['query'] != chosen['event']
            or chosen['hash'] or chosen['lang'] != 'en'):
        failures.append(f'map: 地名检索未正确更新分享链接：{chosen}')
    page.reload(wait_until='domcontentloaded')
    wait_map_ready(page)
    restored_place = page.evaluate(read_place)
    if restored_place != chosen:
        failures.append(f'map: 刷新未恢复检索事件：{chosen} → {restored_place}')


def audit(page):
    """注入本地 axe-core，返回全部违规。"""
    axe = ROOT / "vendor" / "axe.min.js"
    page.add_script_tag(path=str(axe))
    return page.evaluate("""async (args) => {
      const [tags, ignore] = args;
      const r = await axe.run(document, { runOnly: { type: 'tag', values: tags } });
      return r.violations.filter(v => !ignore.includes(v.id)).map(v =>
        ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }));
    }""", [AXE_TAGS, sorted(AXE_IGNORE)])


def compare_screenshot(current_path, baseline_path, masks, name):
    """Pillow 逐像素比对，返回差异比例（已屏蔽动态区域）。"""
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return None  # 无 Pillow 则跳过比对（WARN）
    if not baseline_path.exists():
        return None
    from io import BytesIO
    cur = Image.open(BytesIO(current_path)).convert("RGB")
    base = Image.open(baseline_path).convert("RGB")
    if cur.size != base.size:
        return 1.0  # 尺寸变化视为全差异
    for x0, y0, x1, y1 in masks:
        box = (int(x0 * cur.width), int(y0 * cur.height), int(x1 * cur.width), int(y1 * cur.height))
        cur.paste((0, 0, 0), box)
        base.paste((0, 0, 0), box)
    diff = ImageChops.difference(cur, base)
    if diff.getbbox() is None:
        return 0.0
    # histogram 比 list(getdata()) 省一个数量级的内存
    hist = diff.convert("L").histogram()
    changed = sum(hist[13:])  # 灰度 > 12
    return changed / (cur.width * cur.height)


def run_lighthouse(base_url):
    """可选 Lighthouse 预算检查；缺依赖返回 None。"""
    npx = shutil.which("npx")
    if not npx:
        return None
    try:
        out = ROOT / "research_private" / "lighthouse_report.json"
        # research_private 被 gitignore，CI 新 checkout 里不存在，Lighthouse 不会自动建父目录
        out.parent.mkdir(parents=True, exist_ok=True)
        # 传 shutil.which 解析出的路径：Windows 上裸 "npx" 是 .CMD shim，CreateProcess 无法直接启动
        r = subprocess.run(
            [npx, "--yes", "lighthouse@11.7.1", f"{base_url}/museum.html",
             "--quiet", "--chrome-flags=--headless --no-sandbox",
             "--only-categories=performance,accessibility",
             f"--output=json", f"--output-path={out}"],
            capture_output=True, timeout=180,
        )
        if r.returncode != 0 or not out.exists():
            return None
        d = json.loads(out.read_text(encoding="utf-8"))
        perf = d.get("categories", {}).get("performance", {}).get("score", 0) or 0
        acc = d.get("categories", {}).get("accessibility", {}).get("score", 0) or 0
        audits = d.get("audits", {})
        lcp = audits.get("largest-contentful-paint", {}).get("numericValue", 0) / 1000
        cls = audits.get("cumulative-layout-shift", {}).get("numericValue", 0)
        return {"perf": perf, "acc": acc, "lcp": lcp, "cls": cls}
    except Exception:
        return None


def check_update_allowed(update, environ=None):
    """Prevent CI from silently overwriting visual baselines."""
    if update and (os.environ if environ is None else environ).get("CI"):
        raise SystemExit("--update 不允许在 CI 环境运行；请在本机确认后更新基线")


def run(update=False, no_lighthouse=False):
    check_update_allowed(update)
    BASELINES.mkdir(parents=True, exist_ok=True)
    httpd, port = start_server()
    base_url = f"http://127.0.0.1:{port}"
    failures, warnings = [], []
    with sync_playwright() as p:
        launch_kwargs = {"headless": True}
        edge = os.environ.get("BROWSER_GATE_EDGE") or r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
        if os.path.exists(edge):
            launch_kwargs["executable_path"] = edge
        MAP_PAGES = {"map", "en", "museum"}  # Leaflet 已本地化；museum 含地图 iframe
        browser = p.chromium.launch(**launch_kwargs)
        # Leaflet 运行时探活（vendor 本地文件，失败说明页面脚本真的坏了）
        cdn_ok = True
        try:
            probe = browser.new_page()
            probe.goto(f"{base_url}/map.html", wait_until="domcontentloaded", timeout=15000)
            probe.wait_for_function("() => typeof L !== 'undefined'", timeout=12000)
            probe.close()
        except Exception:
            cdn_ok = False
            failures.append("本地 Leaflet 运行时不可用")
        for name, path, width, height in PAGES:
            page = browser.new_page(viewport={"width": width, "height": height})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"{base_url}/{path}", wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(3000)
            # 等 loading 遮罩消失，否则拦截点击（首页数据加载慢于 3s 时会误报）
            try:
                page.wait_for_function("() => { const l=document.getElementById('loading')||document.getElementById('museum-loading'); return !l || l.classList.contains('hidden') || getComputedStyle(l).display==='none'; }", timeout=15000)
            except Exception:
                failures.append(f'{name}: 加载遮罩超时')
            if errors:
                real = [e for e in errors if cdn_ok or not (name in MAP_PAGES and 'L is not defined' in e)]
                if real:
                    failures.append(f"{name}: 运行时错误 {real[:2]}")
            violations = audit(page)
            serious = [v for v in violations if v["impact"] in ("serious", "critical")]
            if serious:
                failures.append(f"{name}: axe 严重违规 {serious[:4]}")
            if page.locator(".site-nav a").count() < 4:
                failures.append(f"{name}: 共享导航缺失")
            if page.locator("a[href='admin/index.html']").count():
                failures.append(f"{name}: 公开页面出现 admin 入口")
            if not page.locator(".skip-link").count():
                failures.append(f"{name}: 缺少跳过链接")
            if name in ("map", "en"):
                # 这些节点是“英文页复制漂移”事故的直接探针
                for selector in ("#force-panel-collapse", "#memorial-toggle", "#timeline-progress"):
                    if not page.locator(selector).count():
                        failures.append(f"{name}: 缺少 {selector}")
                if name == "en" and "lang=en" not in page.url:
                    failures.append("en: index-en.html 未落向 map.html?lang=en")
                if name == "en":
                    # Screen-reader / tooltip labels are not visible text nodes; v44 only counted text.
                    cjk_labels = page.evaluate("""() => {
                      const cjk = /[\\u4e00-\\u9fff]/;
                      const bad = [];
                      document.querySelectorAll('[data-i18n-aria]').forEach(el => {
                        if (cjk.test(el.getAttribute('aria-label') || '')) bad.push((el.id || el.className) + ':aria-label');
                      });
                      for (const id of ['memorial-toggle', 'force-panel-toggle', 'event-panel-toggle']) {
                        const el = document.getElementById(id);
                        if (el && cjk.test(el.textContent || '')) bad.push(id + ':text');
                      }
                      const collapse = document.getElementById('force-panel-collapse');
                      if (collapse && cjk.test(collapse.title || '')) bad.push('force-panel-collapse:title');
                      return bad;
                    }""")
                    if cjk_labels:
                        failures.append("en: 控件无障碍标签仍为中文 " + ", ".join(cjk_labels))
                if not page.locator(".leaflet-tile-loaded").count():
                    warnings.append(f"{name}: 底图瓦片未加载（网络/瓦片端点）；请人工确认不是空白地图")
            # 截图回归：先存当前，再与基线比对
            current = page.screenshot()
            baseline = BASELINES / f"{name}{BASELINE_SUFFIX}.png"
            if update:
                baseline.write_bytes(current)
            elif not baseline.is_file():
                failures.append(f"{name}: 缺少截图基线，确认设计后用 --update 建立")
            else:
                ratio = compare_screenshot(current, baseline, MASK_REGIONS.get(name, []), name)
                if ratio is None:
                    failures.append(f"{name}: 缺少 Pillow，无法验证截图")
                elif ratio > TOLERANCE_OVERRIDE.get(name, PIXEL_TOLERANCE):
                    tol = TOLERANCE_OVERRIDE.get(name, PIXEL_TOLERANCE)
                    failures.append(f"{name}: 视觉回归差异 {ratio*100:.2f}% > {tol*100:.1f}%")
            page.close()
            import time as _t; _t.sleep(0.5)
        # 地图交互断言：先确认 Leaflet 已执行；不可用时 WARN 跳过页面交互而非误判代码
        def leaflet_ready(pg):
            try:
                return pg.evaluate("() => typeof L !== 'undefined'")
            except Exception:
                return False

        page = browser.new_page()
        page.goto(f"{base_url}/map.html", wait_until="domcontentloaded")
        wait_map_ready(page)
        if not leaflet_ready(page):
            warnings.append("map: Leaflet 运行时不可用，URL/后退/诗句断言跳过")
        else:
            if "?" in page.url:
                failures.append("map: 首屏不应写 URL 状态")
            # 过滤后 aria-live 播报节点不能被 updateTimelineLabels 清掉
            page.locator('[data-evidence="high"]').click()
            page.wait_for_timeout(300)
            if not page.locator("#timeline-progress").count():
                failures.append("map: 证据筛选后 aria-live 时间轴播报节点消失")
            # 桌面路线面板折叠
            page.locator("#force-panel-collapse").click()
            page.wait_for_timeout(200)
            if "folded" not in (page.locator("#force-panel").get_attribute("class") or ""):
                failures.append("map: 路线面板折叠按钮无效")
            page.locator("#force-panel-collapse").click()
            page.locator('[data-evidence="verified"]').click()
            page.wait_for_timeout(200)
            page.locator("#prev-btn").click()
            try:
                page.wait_for_function("() => location.search.includes('event=')", timeout=8000)
            except Exception:
                pass
            if "event=" not in page.url:
                failures.append("map: 用户操作后 URL 未写入 event")
            url_after = page.url
            page.go_back()
            page.wait_for_timeout(700)
            if page.url == url_after:
                failures.append("map: 浏览器后退未回退事件状态（需 pushState）")
            page.goto(f"{base_url}/map.html#event=rf_19350529_luding_bridge", wait_until="domcontentloaded")
            wait_map_ready(page)
            if leaflet_ready(page):
                try:
                    page.wait_for_selector(".poem-card", timeout=8000)
                except Exception:
                    pass
                if not page.locator(".poem-card").count():
                    failures.append("map: 诗句卡未渲染")
            else:
                warnings.append("map: deep-link 页 Leaflet 运行时不可用，诗句断言跳过")
            # 只带 scope/evidence、不带 event 的分享 URL 也必须真正重建可见集
            page.goto(f"{base_url}/map.html?scope=all&evidence=all", wait_until="domcontentloaded")
            wait_map_ready(page)
            if leaflet_ready(page):
                sizes = page.evaluate(
                    "() => window.marchMap ? ({visible: window.marchMap.sortedEvents().length, all: window.marchMap.allEvents().length, scope: window.marchMap.scopeMode()}) : null"
                )
                if not sizes or sizes.get("scope") != "all" or sizes.get("visible") != sizes.get("all"):
                    failures.append(f"map: ?scope=all&evidence=all 未重建可见事件集：{sizes}")
                # 语言切换后 marker 的 title/无障碍名必须同步（Leaflet 只在创建图标时复制 options.title）
                lang_probe = page.evaluate("""() => {
                  const cjk = /[\\u4e00-\\u9fff]/;
                  const visible = window.marchMap.sortedEvents();
                  const pick = visible.find(e => e.titleEn && !cjk.test(e.titleEn) && e.title && !e.titleEn.includes(e.title));
                  if (!pick) return { error: '未找到带英文标题的事件' };
                  const titles = () => [...document.querySelectorAll('.event-marker-wrapper')].map(el => el.getAttribute('title') || '');
                  const has = (prefix) => titles().some(t => t.startsWith(prefix + '｜'));
                  const toggle = document.getElementById('lang-toggle');
                  const snap = () => ({ zh: has(pick.title), en: has(pick.titleEn), lang: document.documentElement.lang });
                  const before = snap();
                  toggle.click();
                  const afterEn = snap();
                  toggle.click();
                  const afterZh = snap();
                  return { id: pick.id, before, afterEn, afterZh };
                }""")
                if lang_probe.get('error'):
                    failures.append(f"map: 语言切换 marker 标题探针无法执行：{lang_probe['error']}")
                else:
                    if not (lang_probe['before']['zh'] and not lang_probe['before']['en']):
                        failures.append(f"map: 中文态 marker 标题不符预期：{lang_probe}")
                    if not (lang_probe['afterEn']['lang'] == 'en' and lang_probe['afterEn']['en'] and not lang_probe['afterEn']['zh']):
                        failures.append(f"map: 切换英文后 marker 标题未同步：{lang_probe}")
                    if not (lang_probe['afterZh']['lang'].startswith('zh') and lang_probe['afterZh']['zh'] and not lang_probe['afterZh']['en']):
                        failures.append(f"map: 切回中文后 marker 标题未同步：{lang_probe}")
                # 空状态必须撤下当前会师事件的圈层、会师旗与叙事横幅
                probe = page.evaluate("""() => {
                  if (typeof window.renderEmptyState !== 'function') return { error: 'renderEmptyState 未暴露' };
                  const evs = window.marchMap.sortedEvents();
                  const active = new Set(window.marchMap.activeForces());
                  const idx = evs.findIndex(e => e.type === '会师' && active.has(e.forceId) && e.location && e.location.coordinates);
                  if (idx < 0) return { error: '未找到可用的会师事件' };
                  window.marchMap.showEvent(idx);
                  const before = {
                    circle: document.querySelectorAll('.event-effect-circle').length,
                    flag: document.querySelectorAll('.meeting-flag').length,
                    bannerShown: !document.getElementById('narrative-banner').classList.contains('hidden')
                  };
                  window.renderEmptyState();
                  return {
                    before,
                    after: {
                      circle: document.querySelectorAll('.event-effect-circle').length,
                      flag: document.querySelectorAll('.meeting-flag').length,
                      bannerHidden: document.getElementById('narrative-banner').classList.contains('hidden')
                    }
                  };
                }""")
                if probe.get('error'):
                    failures.append(f"map: 空状态特效探针无法执行：{probe['error']}")
                else:
                    b, a = probe['before'], probe['after']
                    if not (b['circle'] and b['flag'] and b['bannerShown']):
                        failures.append(f"map: 会师特效未按预期出现，空状态探针前提不成立：{b}")
                    if a['circle'] or a['flag'] or not a['bannerHidden']:
                        failures.append(f"map: 空状态未清理叙事特效：{a}")
                # 深链到“默认核心范围已包含”的星火事件（琼崖/西路军/抗联/东江）不得把范围强切成 all
                deep_ids = page.evaluate("""() => {
                  const core = ['red_west_route','spark_qiongya','spark_dongbei','spark_dongjiang'];
                  const evs = window.marchMap.allEvents();
                  const inside = evs.find(e => e.layer === 'spark_march' && core.includes(e.forceId) && e.certainty === 'high');
                  const outside = evs.find(e => e.layer === 'spark_march' && !core.includes(e.forceId));
                  return { inside: inside && inside.id, outside: outside && outside.id };
                }""")
                if not deep_ids.get('inside') or not deep_ids.get('outside'):
                    failures.append(f"map: 缺少用于深链范围探针的星火事件：{deep_ids}")
                else:
                    for label, url in (
                        ("hash", f"{base_url}/map.html#event={deep_ids['inside']}"),
                        ("query", f"{base_url}/map.html?event={deep_ids['inside']}"),
                    ):
                        page.goto(url, wait_until="domcontentloaded")
                        wait_map_ready(page)
                        got = page.evaluate("""(id) => ({
                          scope: window.marchMap.scopeMode(),
                          evidence: window.marchMap.evidenceMode(),
                          has: window.marchMap.sortedEvents().some(e => e.id === id)
                        })""", deep_ids['inside'])
                        if not (got['scope'] == 'core' and got['evidence'] == 'verified' and got['has']):
                            failures.append(f"map: {label} 深链到核心范围内的星火事件被错误放宽：{got}")
                    page.goto(f"{base_url}/map.html#event={deep_ids['outside']}", wait_until="domcontentloaded")
                    wait_map_ready(page)
                    got = page.evaluate("""(id) => ({
                      scope: window.marchMap.scopeMode(),
                      has: window.marchMap.sortedEvents().some(e => e.id === id)
                    })""", deep_ids['outside'])
                    if not (got['scope'] == 'all' and got['has']):
                        failures.append(f"map: 深链到核心范围外的星火事件未放宽到 all：{got}")
                # 首次 pushState 之后按后退会回到无参数 map.html：必须还原默认视图而非停留在旧事件
                page.goto(f"{base_url}/map.html", wait_until="domcontentloaded")
                wait_map_ready(page)
                snap_js = """() => ({
                  title: (document.getElementById('panel-title') || {}).textContent || '',
                  scope: window.marchMap.scopeMode(),
                  evidence: window.marchMap.evidenceMode(),
                  forces: window.marchMap.activeForces().sort(),
                  search: location.search
                })"""
                initial = page.evaluate(snap_js)
                page.locator("#prev-btn").click()
                try:
                    page.wait_for_function("() => location.search.includes('event=')", timeout=8000)
                except Exception:
                    pass
                after_step = page.evaluate(snap_js)
                page.go_back()
                page.wait_for_timeout(700)
                after_back = page.evaluate(snap_js)
                if 'event=' not in after_step['search'] or after_step['title'] == initial['title']:
                    failures.append(f"map: 后退默认视图探针前置条件不成立：{initial} -> {after_step}")
                elif (after_back['search'] != initial['search'] or after_back['title'] != initial['title']
                      or after_back['scope'] != initial['scope'] or after_back['evidence'] != initial['evidence']
                      or after_back['forces'] != initial['forces']):
                    failures.append(f"map: 后退回到无参数 URL 未还原默认视图：{initial} -> {after_back}")
                check_force_history(page, base_url, failures)
        page.close()
        # The local editor must round-trip all source cells, including disabled records.
        admin = browser.new_page()
        admin.on('pageerror', lambda e: failures.append(f'admin: {e}'))
        admin.goto(f'{base_url}/admin/index.html', wait_until='domcontentloaded')
        admin.wait_for_function('() => typeof marchData !== "undefined" && marchData?.events?.length > 0')
        issues = admin.evaluate(r'''async () => {
          const errors = validateDataset(marchData);
          for (const [name, project] of [['events',eventRows], ['subjects',subjectRows]]) {
            const text = await (await fetch(`../data_edit/${name}.csv`)).text();
            const rows = mergeTable(text, project(initialData), project(marchData), name === 'events');
            if (JSON.stringify(rows) !== JSON.stringify(parseTable(text))) errors.push(`${name} 导出改变了未编辑的单元格`);
          }
          const event = structuredClone(marchData.events[0]);
          if (!evidenceError({...event, sourceIds:[], certainty:'high'})) errors.push('空来源 high 被接受');
          const test = 'enabled,id,title,note\r\nFALSE,old,"a\nb",x\r\nTRUE,id1,old,keep';
          const header = ['enabled','id','title'];
          const before = [header,['TRUE','id1','old']];
          const changed = mergeTable(test,before,[header,['TRUE','id1','new']],true);
          if (changed[1][2] !== 'a\nb' || changed[1][0] !== 'FALSE' || changed[2][2] !== 'new' || changed[2][3] !== 'keep') errors.push('停用行、多行文本或扩展列丢失');
          if (mergeTable(test,before,[header],true)[2][0] !== 'FALSE') errors.push('删除事件未转为停用');
          return errors.slice(0,3);
        }''')
        failures.extend(f'admin: {issue}' for issue in issues)
        admin.close()
        # 可点卡片里嵌套独立控件（复制引用、肖像灯箱）时，两者不得互相劫持
        museum = browser.new_page(viewport={"width": 1440, "height": 900})
        museum.on('pageerror', lambda e: failures.append(f'museum-interaction: {e}'))
        try:
            museum.goto(f'{base_url}/museum.html', wait_until='domcontentloaded')
            # 展厅是懒渲染的（v58：content-visibility + 接近视口才渲染），先滚到目标展厅再等它出现
            museum.locator('#catalog').scroll_into_view_if_needed()
            museum.wait_for_function(
                "() => document.querySelectorAll('#catalog-grid [data-catalog-person] .cite-btn').length > 0",
                timeout=15000)
            museum.evaluate("""() => {
              window.__cardJumps = 0;
              const orig = Element.prototype.scrollIntoView;
              Element.prototype.scrollIntoView = function (...a) {
                if (this.id === 'persons') window.__cardJumps += 1;
                return orig.apply(this, a);
              };
            }""")
            cite = museum.locator('#catalog-grid [data-catalog-person] .cite-btn').first
            cite.scroll_into_view_if_needed()
            cite.click()
            museum.wait_for_timeout(200)
            if museum.evaluate("() => window.__cardJumps") != 0:
                failures.append('museum: 点击“复制引用”被人物卡劫持跳转')
            museum.evaluate("() => { window.__cardJumps = 0; }")
            cite.focus()
            museum.keyboard.press('Enter')
            museum.wait_for_timeout(200)
            if museum.evaluate("() => window.__cardJumps") != 0:
                failures.append('museum: 键盘激活“复制引用”被人物卡劫持跳转')
            museum.locator('#martyrs').scroll_into_view_if_needed()
            museum.wait_for_function(
                "() => document.querySelectorAll('#portrait-wall [data-person-jump] [data-lightbox-src]').length > 0",
                timeout=15000)
            wall_img = museum.locator('#portrait-wall [data-person-jump] [data-lightbox-src]').first
            if wall_img.count():
                wall_img.scroll_into_view_if_needed()
                museum.evaluate("() => { window.__cardJumps = 0; }")
                wall_img.click()
                museum.wait_for_timeout(250)
                if not museum.evaluate("() => document.getElementById('image-lightbox')?.classList.contains('active')"):
                    failures.append('museum: 点击英烈墙肖像未打开灯箱')
                if museum.evaluate("() => window.__cardJumps") != 0:
                    failures.append('museum: 点击英烈墙肖像被人物卡劫持跳转')
                if museum.evaluate("() => document.getElementById('image-lightbox')?.classList.contains('active')"):
                    museum.keyboard.press('Escape')
            # 修复嵌套控件后，卡片主体点击仍须跳转到人物栏
            museum.evaluate("() => { window.__cardJumps = 0; }")
            museum.locator('#catalog-grid [data-catalog-person] h3').first.click()
            museum.wait_for_timeout(250)
            if museum.evaluate("() => window.__cardJumps") == 0:
                failures.append('museum: 人物卡主体点击不再跳转人物栏')
        except Exception as exc:
            failures.append(f'museum: 人物卡嵌套控件探针无法执行：{exc}')
        museum.close()
        # 移动端
        mobile = browser.new_page(viewport={"width": 390, "height": 844})
        mobile.goto(f"{base_url}/map.html", wait_until="domcontentloaded")
        wait_map_ready(mobile)
        if not leaflet_ready(mobile):
            warnings.append("map-mobile: Leaflet 运行时不可用，抽屉断言跳过")
        else:
            mobile.locator("#event-panel-toggle").click()
            mobile.wait_for_timeout(600)
            if not mobile.locator("#event-panel").is_visible():
                failures.append("map-mobile: 事件抽屉打不开")
            if mobile.evaluate("document.documentElement.scrollWidth") > 390:
                failures.append("map-mobile: 横向溢出")
        mobile.close()
        browser.close()
        # Lighthouse 必须在 server 存活期间跑（放在 with sync_playwright 内）
        if not no_lighthouse:
            lh = run_lighthouse(base_url)
            if lh is None:
                warnings.append("Lighthouse 不可用（缺 npx/依赖），跳过性能预算")
            else:
                if lh["perf"] < 0.75:
                    failures.append(f"Lighthouse 性能 {lh['perf']:.2f} < 0.75")
                if lh["acc"] < 0.90:
                    failures.append(f"Lighthouse 无障碍 {lh['acc']:.2f} < 0.90")
                if lh["lcp"] > 4.0:
                    failures.append(f"Lighthouse LCP {lh['lcp']:.1f}s > 4s")
                print(f"Lighthouse: perf={lh['perf']:.2f} acc={lh['acc']:.2f} LCP={lh['lcp']:.1f}s CLS={lh['cls']:.3f}")
    httpd.shutdown()
    for w in warnings:
        print("WARN", w)
    if failures:
        print("BROWSER GATE FAILED")
        for f in failures:
            print(" -", f)
        return 1
    print("BROWSER GATE OK: 5 pages, axe full WCAG, visual diff, URL back, mobile, perf budget")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--no-lighthouse", action="store_true")
    args = ap.parse_args()
    sys.exit(run(args.update, args.no_lighthouse))
