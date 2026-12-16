/**
 * 红飘带项目 v5（原长征星火路线）
 * - 数据源：data/long_march_events.json
 * - 播放：全局时间顺序
 * - 连线：只连接同一部队/路线
 * - 色彩：按部队统一，不再按事件类型染色
 * - 点位：取消内部文字，减少地图噪音；最新点位更大且置顶
 * - 特效：会师、牺牲、七律诗句、敌军围堵触发叙事横幅
 */

const DATA_URL = 'data/long_march_events.json';
const TILE_URL = 'https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=7&x={x}&y={y}&z={z}';

let map = null;
let marchData = null;
let allNormalizedEvents = [];
let sortedEvents = [];
let currentSortedIndex = 0;
let activeForces = new Set();
let scopeMode = 'core';        // 'core' (核心长征 1934-36) | 'all' (全域星火+专题+文献史)
let evidenceMode = 'verified'; // 'verified' (权威+一手) | 'high' (仅权威) | 'all' (全部含待证线索)
let highlightedPerson = '';
let sourceById = new Map();
let subjectById = new Map();
let variantIndex = new Map();
let playTimer = null;
let playSpeed = 1;
let currentZoom = 5;
let currentLang = 'zh';
let effectLayer = null;
let meetingFlagLayer = null;
let gazetteer = [];
let gazetteerByName = new Map();
let placeMarker = null;

const markerById = new Map();
const routeByKey = new Map();
const labelByKey = new Map();

const EVENT_TYPE_MAP = {
  '战斗': '战斗', '战役': '战斗', '围堵': '战斗', '追堵': '战斗', '封锁': '战斗', '空袭': '战斗', '突围': '战斗', '起义': '战斗',
  '行军': '行军', '转进': '行军', '转移': '行军', '整编': '行军', '根据': '行军', '根据地': '行军', '启程': '行军', '出发': '行军', '到达': '行军', '胜利': '行军', '总结': '行军', '行动': '行军',
  '决策': '决策', '会议': '决策', '分歧': '决策', '转折': '决策',
  '渡险': '渡险', '渡河': '渡险', '险阻': '渡险', '自然险阻': '渡险', '雪山': '渡险', '草地': '渡险',
  '会师': '会师',
  '牺牲': '牺牲', '被俘': '牺牲',
  '民生': '民生', '民族': '民生', '民族工作': '民生', '生活': '民生', '医疗': '民生', '诞生': '民生', '出生': '民生',
  '史料': '史料', '里程': '史料', '传播': '史料', '其他': '行军'
};

const TYPE_LABELS_EN = {
  '战斗':'Battle','行军':'March','决策':'Decision','渡险':'Crossing / Hazard',
  '会师':'Convergence','牺牲':'Sacrifice','民生':'People & Unity','史料':'Historiography'
};

const UI = {
  zh: {
    appTitle: '红飘带项目',
    subtitle: '多路红军星火铺开 · 突破围追堵截 · 最终大会师 · 延伸至1927–1955',
    routes: '路线', all: '全选', clear: '清空', speed: '速度', editor: '本地数据编辑',
    statsTitle: '动态统计', joinedLabel: '参征人数', lossLabel: '损失人数', victoryLabel: '胜利记录', enemyLabel: '歼俘敌', distanceLabel: '里程推进', durationLabel: '历时',
    statsNote: '统计为史实口径与点位累积结合：参征/损失为约数，歼俘敌只汇总有明确数字的条目。',
    detail: '事件详情', time: '时间', force: '路线', type: '类型', place: '地点', result: '结果', casualties: '损失', participants: '人物 / 群体',
    loading: '正在加载长征数据...', langBtn: 'English', days: '天', li: '里', approx: '约',
    meetingKicker: '会师', meetingSubtitle: '分散的星火汇流，长征胜利向前推进。',
    sacrificeKicker: '牺牲', sacrificeSubtitle: '以生命守护队伍前行，壮烈不应被路线遮蔽。',
    enemyKicker: '围堵', enemySubtitle: '敌军围追堵截形成压迫，红军在夹缝中机动突围。',
    poemKicker: '七律·长征', poemSubtitle: '诗句在这里落到山川、河流与行军现场。',
    scopeCore: '核心长征 1934–36', scopeAll: '全域星火',
    evVerified: '权威+一手', evHigh: '仅权威', evAll: '含待证线索',
    sourcesTitle: '来源考证', archiveLink: '参考书目 ↗',
    placeSearch: '地名检索', placeSearchPlaceholder: '输入地名，如 两河口 / 老山界 / 通道',
    placeResults: '处相关地点', placeNoResult: '未找到匹配地名', placeDisambig: '同名消歧',
    placeModern: '今属', placeHistorical: '旧称', placeEvents: '相关事件',
    placeOpen: '展开地名检索', placeClose: '收起地名检索',
    forceCollapse: '折叠路线面板', forceExpand: '展开路线面板', routesFilter: '路线筛选',
    filterScope: '时空范围', filterEvidence: '证据层级',
    timelineLabel: '事件时间轴', playLabel: '播放时间轴', speedLabel: '播放速度',
    closeLabel: '关闭', detailCloseLabel: '关闭事件详情',
    memorialToggle: '◈ 烈士纪念设施', memorialMissing: '◈ 纪念设施数据缺失',
    noEvents: '当前筛选没有事件', emptyHint: '请放宽时空范围或证据层级后重试。'
  },
  en: {
    appTitle: 'Red Ribbon Project',
    subtitle: 'Routes spread out, broke encirclement, converged; sparks extend 1927–1955',
    routes: 'Routes', all: 'All', clear: 'Clear', speed: 'Speed', editor: 'Local Data Editor',
    statsTitle: 'Dynamic Stats', joinedLabel: 'Participants', lossLabel: 'Losses', victoryLabel: 'Victory nodes', enemyLabel: 'Enemy defeated', distanceLabel: 'Mileage', durationLabel: 'Elapsed',
    statsNote: 'Figures combine historical conventions and event-level accumulation. Losses and participants are approximate; enemy defeated only includes nodes with explicit figures.',
    detail: 'Event Details', time: 'Time', force: 'Route', type: 'Type', place: 'Place', result: 'Result', casualties: 'Losses', participants: 'People / groups',
    loading: 'Loading Long March data...', langBtn: '中文', days: 'days', li: 'li', approx: 'approx.',
    noEvents: 'No events match the current filters', emptyHint: 'Relax the scope or evidence level and try again.',
    meetingKicker: 'Convergence', meetingSubtitle: 'Scattered sparks converge, pushing the Long March toward victory.',
    sacrificeKicker: 'Sacrifice', sacrificeSubtitle: 'Lives were given so the columns could continue.',
    enemyKicker: 'Encirclement', enemySubtitle: 'Pursuit and blockade pressed from all sides; mobility became survival.',
    poemKicker: 'Qilu · Long March', poemSubtitle: 'A poetic line meets the actual mountains and rivers on the route.',
    scopeCore: 'Core 1934–36', scopeAll: 'All Sparks',
    evVerified: 'Verified', evHigh: 'Authoritative', evAll: 'All + Clues',
    sourcesTitle: 'Sources & Provenance', archiveLink: 'Bibliography ↗',
    placeSearch: 'Place search', placeSearchPlaceholder: 'Type a place, e.g. Lianghekou / Laoshanjie',
    placeResults: 'matching places', placeNoResult: 'No matching place found', placeDisambig: 'Disambiguation',
    placeModern: 'Modern', placeHistorical: 'Historical', placeEvents: 'events',
    placeOpen: 'Open place search', placeClose: 'Collapse place search',
    forceCollapse: 'Collapse route panel', forceExpand: 'Expand route panel', routesFilter: 'Route filter',
    filterScope: 'Time & space range', filterEvidence: 'Evidence level',
    timelineLabel: 'Event timeline', playLabel: 'Play timeline', speedLabel: 'Playback speed',
    closeLabel: 'Close', detailCloseLabel: 'Close event details',
    memorialToggle: '◈ Memorial sites', memorialMissing: '◈ Memorial data unavailable'
  }
};

const TITLE_EN_FALLBACK = {
  '中央红军主力开始战略转移': 'The Central Red Army begins its strategic transfer',
  '中央红军渡过于都河': 'The Central Red Army crosses the Yudu River',
  '湘江战役开始': 'The Xiang River Campaign begins',
  '陈树湘壮烈牺牲，红三十四师成为“绝命后卫”': 'Chen Shuxiang sacrifices himself; the 34th Division becomes the rear guard',
  '遵义会议召开': 'The Zunyi Meeting is held',
  '巧渡金沙江开始': 'The Jinsha River crossing begins',
  '刘伯承与小叶丹彝海结盟': 'Liu Bocheng and Xiao Yedan form the Yihai alliance',
  '飞夺泸定桥': 'The assault on Luding Bridge',
  '红一、红四方面军前锋在达维会师': 'The First and Fourth Front Army vanguards meet at Dawei',
  '中央红军到达吴起镇': 'The Central Red Army reaches Wuqi',
  '红四方面军与红一方面军会宁会师': 'The Fourth and First Front Armies meet at Huining',
  '红二方面军到达将台堡，三大主力会师完成': 'The Second Front Army reaches Jiangtaibao, completing the convergence',
  '三大主力红军会师庆祝大会（会宁）': 'Celebration of the Three Main Forces’ Convergence (Huining)',
  '海南岛解放二十三年红旗不倒': 'Hainan Island liberated: the red flag flies for 23 years'
};

// Meeting labels use the event location name; a few nodes lack a nameEn column in the table,
// so keep a tiny code-level fallback (same pattern as TITLE_EN_FALLBACK) instead of editing canonical data.
const LOCATION_EN_FALLBACK = {
  '甘肃会宁静宁会宁广场': 'Huining, Gansu'
};

function t(key) { return (UI[currentLang] && UI[currentLang][key]) || UI.zh[key] || key; }

document.addEventListener('DOMContentLoaded', initApp);

async function initApp() {
  try {
    // index-en.html is a thin entry that lands on map.html?lang=en; keep the
    // query-parameter path first-class so there is only one map markup source.
    const queryLang = new URLSearchParams(window.location.search).get('lang');
    currentLang = (document.body?.dataset?.lang === 'en' || queryLang === 'en') ? 'en' : 'zh';
    document.body.dataset.lang = currentLang;
    document.documentElement.lang = currentLang === 'en' ? 'en' : 'zh-CN';
    marchData = await loadDataFromFile();
    await loadVariantGroupsForMap();
    prepareData();
    initMap();
    initMapFilters();
    initForcePanel();
    initMemorialLayer();
    initPlaceSearch();
    initTimeline();
    bindPanelClose();
    bindLanguageToggle();
    applyLanguage();
    applyHashEvent();
    applyQueryState();
    bindHashNavigation();
    bindPlaybackA11y();
    fitAllEvents();  // 首屏按面板留白取景，东北/海南不被压在边上
    renderCurrentState(true);
    urlSyncReady = true;
    hideLoading();
  } catch (err) {
    console.error(err);
    showLoadingError(err);
  }
}

async function loadDataFromFile() {
  // Revalidate instead of re-downloading 1.2MB on every visit: Pages serves
  // ETag/Last-Modified, so `no-cache` still guarantees freshness via 304.
  const res = await fetch(DATA_URL, { cache: 'no-cache' });
  if (!res.ok) throw new Error(`数据文件加载失败：${res.status} ${res.statusText}`);
  return await res.json();
}

async function loadVariantGroupsForMap() {
  try {
    const res = await fetch('data/variant_groups.json', { cache: 'no-cache' });
    if (!res.ok) return;
    const payload = await res.json();
    variantIndex = new Map();
    (payload.groups || []).forEach(g => (g.variants || []).forEach(v => variantIndex.set(v.eventId, g)));
  } catch (_) {
    variantIndex = new Map();
  }
}

function prepareData() {
  if (!marchData || !Array.isArray(marchData.subjects) || !Array.isArray(marchData.events)) throw new Error('数据格式错误：必须包含 subjects 与 events。');
  sourceById = new Map((marchData.sources || []).map(s => [s.id, s]));
  subjectById = new Map((marchData.subjects || []).map(s => [s.id, s]));
  gazetteer = Array.isArray(marchData.gazetteer) ? marchData.gazetteer : [];
  gazetteerByName = new Map(gazetteer.map(p => [p.name, p]));
  marchData.subjects.forEach(s => { if (s.id === 'enemy_kmt' || s.id === 'enemy_japan') s.isEnemy = true; });
  const forceIds = new Set(marchData.subjects.filter(s => s.type === 'force').map(s => s.id));
  const seen = new Set();
  const dropped = [];
  marchData.events = marchData.events.filter(e => {
    if (!e || !e.id || !e.date || !e.forceId || !e.location || !Array.isArray(e.location.coordinates)) {
      dropped.push({ id: e?.id || '', reason: '缺少 id/date/forceId/location/coordinates' });
      return false;
    }
    if (!forceIds.has(e.forceId)) {
      dropped.push({ id: e.id, reason: `未知 forceId：${e.forceId}` });
      return false;
    }
    const key = `${e.date}|${e.forceId}|${e.title}|${e.location.name}`;
    if (seen.has(e.id) || seen.has(key)) {
      dropped.push({ id: e.id, reason: 'id 重复或同日期/主体/标题/地点重复' });
      return false;
    }
    seen.add(e.id); seen.add(key);
    e.type = normalizeType(e.type);
    e.layer = e.layer || 'march';
    e.datePrecision = e.datePrecision || 'day';
    return true;
  });
  if (dropped.length) {
    console.error('[map] 数据异常，已中止渲染：', dropped);
    throw new Error(`数据异常：${dropped.length} 条事件无法安全显示（${dropped[0].id || '未知 id'}：${dropped[0].reason}）`);
  }
  allNormalizedEvents = [...marchData.events].sort((a,b) => new Date(a.date) - new Date(b.date) || Number(a.sequence || 0) - Number(b.sequence || 0) || String(a.id).localeCompare(String(b.id),'zh-CN'));
  activeForces = new Set(marchData.subjects.filter(s => s.type === 'force').map(s => s.id));
  rebuildVisibleEvents(null);
}

// 默认视图里要可见的“星火”纵队（汤老师点名的四支）。其余 spark_march 早期事件仍归全域。
const CORE_SPARK_FORCES = new Set(['red_west_route','spark_qiongya','spark_dongbei','spark_dongjiang']);
// Single definition of "visible in the default core scope": main march layer plus the
// four spark columns. Deep links / place jumps / filter summary must use this too, or
// they would wrongly force a core-scope event into ?scope=all.
function isInCoreScope(event) {
  const layer = event?.layer || 'march';
  return layer === 'march' || (layer === 'spark_march' && CORE_SPARK_FORCES.has(event.forceId));
}
function eventPassesFilters(e) {
  if (scopeMode === 'core' && !isInCoreScope(e)) return false;
  const cert = String(e.certainty || 'medium').toLowerCase();
  if (evidenceMode === 'high' && cert !== 'high') return false;
  if (evidenceMode === 'verified' && cert === 'low') return false;
  return true;
}

function rebuildVisibleEvents(anchorEventId = null) {
  const prevId = anchorEventId || sortedEvents[currentSortedIndex]?.id || null;
  sortedEvents = allNormalizedEvents.filter(eventPassesFilters);
  // Do NOT fall back to the full set: an empty filter result must stay empty,
  // otherwise the map shows 550 nodes while the filter buttons claim otherwise.
  sortedEvents.forEach((e, idx) => { e._globalOrder = idx + 1; });
  if (prevId) {
    const idx = sortedEvents.findIndex(e => e.id === prevId);
    currentSortedIndex = idx >= 0 ? idx : Math.min(currentSortedIndex, Math.max(0, sortedEvents.length - 1));
  } else {
    currentSortedIndex = Math.max(0, sortedEvents.length - 1);
  }
  const slider = document.getElementById('timeline-slider');
  if (slider) {
    slider.min = 0;
    slider.max = Math.max(sortedEvents.length - 1, 0);
    slider.value = currentSortedIndex;
  }
  updateTimelineLabels();
  updateFilterSummary();
}

function initMapFilters() {
  const box = document.getElementById('map-filter-box');
  if (!box) return;
  box.querySelectorAll('[data-scope]').forEach(btn => {
    btn.addEventListener('click', () => {
      const next = btn.dataset.scope || 'core';
      if (next === scopeMode) return;
      scopeMode = next;
      userChangedUrlState = true;
      syncMapFilterButtons();
      rebuildVisibleEvents();
      renderCurrentState(false);
    });
  });
  box.querySelectorAll('[data-evidence]').forEach(btn => {
    btn.addEventListener('click', () => {
      const next = btn.dataset.evidence || 'verified';
      if (next === evidenceMode) return;
      evidenceMode = next;
      userChangedUrlState = true;
      syncMapFilterButtons();
      rebuildVisibleEvents();
      renderCurrentState(false);
    });
  });
  syncMapFilterButtons();
}

function syncMapFilterButtons() {
  document.querySelectorAll('#map-filter-box [data-scope]').forEach(btn => btn.classList.toggle('active', btn.dataset.scope === scopeMode));
  document.querySelectorAll('#map-filter-box [data-evidence]').forEach(btn => btn.classList.toggle('active', btn.dataset.evidence === evidenceMode));
  updateFilterSummary();
}

function updateFilterSummary() {
  const el = document.getElementById('map-filter-summary');
  if (!el) return;
  const hiddenLow = evidenceMode === 'verified'
    ? allNormalizedEvents.filter(e => (scopeMode === 'all' || isInCoreScope(e)) && e.certainty === 'low').length
    : 0;
  const coreSpark = scopeMode === 'core' ? sortedEvents.filter(e => CORE_SPARK_FORCES.has(e.forceId)).length : 0;
  const sparkNote = coreSpark ? (currentLang === 'en' ? ` · incl. ${coreSpark} sparks` : ` · 含星火 ${coreSpark}`) : '';
  const countText = currentLang === 'en'
    ? `${sortedEvents.length} / ${allNormalizedEvents.length} nodes${sparkNote}${hiddenLow ? ` (${hiddenLow} clues hidden)` : ''}`
    : `当前 ${sortedEvents.length} / ${allNormalizedEvents.length} 节点${sparkNote}${hiddenLow ? `（已滤 ${hiddenLow} 条待证线索）` : ''}`;
  const hlHtml = highlightedPerson
    ? `<button type="button" class="person-hl-clear" id="clear-person-hl">${escapeHTML(highlightedPerson)} ×</button>`
    : '';
  el.innerHTML = `<span>${escapeHTML(countText)}</span>${hlHtml}`;
  document.getElementById('clear-person-hl')?.addEventListener('click', () => {
    highlightedPerson = '';
    updateFilterSummary();
    refreshAllMarkerIcons();
    updateEventPanel(sortedEvents[currentSortedIndex]);
  });
}

function normalizeType(type) {
  const raw = String(type || '其他').trim();
  const mapped = EVENT_TYPE_MAP[raw] || raw;
  return mapped.length === 2 ? mapped : (EVENT_TYPE_MAP[mapped] || mapped.slice(0, 2));
}

function initMap() {
  map = L.map('map', { center:[32.6,106.5], zoom:5, minZoom:4, maxZoom:10, zoomControl:false, attributionControl:true, scrollWheelZoom:true });
  const attribution = currentLang === 'en' ? '&copy; AutoNavi / Amap (Chinese basemap)' : '&copy; 高德地图 / AutoNavi（中文底图）';
  L.tileLayer(TILE_URL, { attribution, subdomains:['1','2','3','4'], maxZoom:18 }).addTo(map);
  // 边界必须覆盖东北抗联（最北 45.8°N/130°E）与琼崖（最南 18.5°N）；原来 43/125 把抗联锁在界外
  map.setMaxBounds(L.latLngBounds([15, 70], [58, 135]));
  L.control.zoom({ position:'bottomright' }).addTo(map);
  map.on('zoomend', () => { currentZoom = map.getZoom(); renderCurrentState(false); });
}

/* 视口安全边距：右侧路线面板 / 左侧详情卡 / 底部时间轴会遮住地图边缘。
   用 fitBounds 的 padding 让内容落进可见区域，而不是让用户自己拖。 */
function elementWidth(el) {
  if (!el) return 0;
  const measured = el.offsetWidth;
  if (measured) return measured;
  // display:none panels have offsetWidth 0 but still expose their computed width.
  const computed = parseFloat(window.getComputedStyle(el).width);
  return Number.isFinite(computed) ? computed : 0;
}
function safePadding() {
  const w = window.innerWidth;
  const timeline = document.querySelector('.timeline-control');
  const timelineH = timeline ? timeline.offsetHeight : 0;
  if (w <= 900) return { paddingTopLeft: [8, 8], paddingBottomRight: [8, Math.max(220, timelineH + 120)] };
  // 按面板实际宽度留白：固定 360/350 在 901–1180px 会把地图挤成一条缝。
  const header = document.querySelector('.header');
  const headerH = header ? header.offsetHeight : 0;
  const left = 16 + Math.max(286, elementWidth(document.getElementById('event-panel'))) + 12;
  const right = 16 + Math.max(40, elementWidth(document.getElementById('force-panel'))) + 12;
  const top = Math.max(90, headerH + 16);
  const bottom = Math.max(170, timelineH + 40);
  return { paddingTopLeft: [left, top], paddingBottomRight: [right, bottom] };
}
function fitAllEvents() {
  if (!map) return;
  // 只按“实际要显示的事件”取界，避免 historiography 的海外点把视野拉到南亚
  const pts = sortedEvents
    .filter(e => e.location?.coordinates)
    .map(e => e.location.coordinates)
    .filter(p => p[1] >= 70 && p[1] <= 135 && p[0] >= 15 && p[0] <= 58);
  if (!pts.length) return;
  const pad = safePadding();
  map.fitBounds(L.latLngBounds(pts), { ...pad, maxZoom: 6, animate: false });
}

function initForcePanel() {
  const container = document.getElementById('force-list');
  container.innerHTML = '';
  const toolbar = document.createElement('div');
  toolbar.className = 'force-toolbar';
  toolbar.innerHTML = `<button type="button" id="select-all-forces"></button><button type="button" id="clear-all-forces"></button>`;
  container.appendChild(toolbar);
  const forces = getForcesSorted();
  // 反馈(2026-05-28)：路线按「红军主线 / 星星之火 / 敌军」视角分组显示
  const groupOrder = ['红军主线', '星星之火', '敌军'];
  const groupI18n = {
    '红军主线': { zh: '红军主线', en: 'Main Red Armies' },
    '星星之火': { zh: '星星之火', en: 'Sparks' },
    '敌军': { zh: '敌军', en: 'Opposing Forces' }
  };
  const grouped = new Map();
  forces.forEach(force => {
    const g = force.group || (force.isEnemy ? '敌军' : '红军主线');
    if (!grouped.has(g)) grouped.set(g, []);
    grouped.get(g).push(force);
  });
  const orderedGroups = [...groupOrder.filter(g => grouped.has(g)), ...[...grouped.keys()].filter(g => !groupOrder.includes(g))];
  orderedGroups.forEach(groupName => {
    const header = document.createElement('div');
    header.className = `force-group-heading${groupName === '敌军' ? ' force-group-enemy' : ''}`;
    const label = groupI18n[groupName] || { zh: groupName, en: groupName };
    header.innerHTML = `<span class="force-group-title" data-group-zh="${escapeAttr(label.zh)}" data-group-en="${escapeAttr(label.en)}">${escapeHTML(label.zh)}</span><span class="force-group-count">${grouped.get(groupName).length}</span>`;
    container.appendChild(header);
    grouped.get(groupName).forEach(force => {
      const item = document.createElement('div');
      item.className = `force-item active ${force.isEnemy ? 'force-enemy' : ''}`;
      item.dataset.forceId = force.id;
      item.innerHTML = `
        <div class="force-color" style="background:${escapeAttr(force.color || '#777')}"></div>
        <div class="force-info">
          <div class="force-name"></div>
          <div class="force-short"></div>
          <div class="force-subunits"></div>
        </div>
        <span class="force-switch" aria-hidden="true"></span>`;
      item.addEventListener('click', ev => { ev.preventDefault(); toggleForce(force.id); });
      container.appendChild(item);
    });
  });
  document.getElementById('select-all-forces').addEventListener('click', ev => { ev.stopPropagation(); getForcesSorted().forEach(f => activeForces.add(f.id)); syncForcePanel(); renderCurrentState(false); });
  document.getElementById('clear-all-forces').addEventListener('click', ev => { ev.stopPropagation(); activeForces.clear(); syncForcePanel(); renderCurrentState(false); });
  syncForcePanel();
}
function getForcesSorted() { return marchData.subjects.filter(s => s.type === 'force').sort((a,b) => (a.isEnemy === b.isEnemy ? Number(a.sort || 999) - Number(b.sort || 999) : (a.isEnemy ? 1 : -1))); }
function toggleForce(forceId) { activeForces.has(forceId) ? activeForces.delete(forceId) : activeForces.add(forceId); userChangedUrlState = true; syncForcePanel(); renderCurrentState(false); }
function syncForcePanel() {
  document.querySelectorAll('.force-item').forEach(item => {
    const force = getSubject(item.dataset.forceId) || {};
    item.classList.toggle('active', activeForces.has(force.id));
    const switcher = item.querySelector('.force-switch'); if (switcher) switcher.textContent = activeForces.has(force.id) ? '●' : '○';
    const name = item.querySelector('.force-name'); if (name) name.textContent = getSubjectName(force);
    const desc = item.querySelector('.force-short'); if (desc) desc.textContent = currentLang === 'zh' ? (force.leader || '') : (force.leaderEn || force.descriptionEn || '');
    const sub = item.querySelector('.force-subunits'); if (sub) renderSubUnits(sub, force);
  });
  document.querySelectorAll('.force-group-title').forEach(el => { el.textContent = currentLang === 'en' ? (el.dataset.groupEn || el.textContent) : (el.dataset.groupZh || el.textContent); });
  const selectAll = document.getElementById('select-all-forces'); if (selectAll) selectAll.textContent = t('all');
  const clearAll = document.getElementById('clear-all-forces'); if (clearAll) clearAll.textContent = t('clear');
}
function renderSubUnits(container, force) {
  const raw = currentLang === 'en' ? (force.subUnitsEn || '') : (force.subUnits || '');
  const units = String(raw || '').split(/[;；|｜]/).map(s => s.trim()).filter(Boolean);
  container.innerHTML = units.map(u => `<span class="subunit-chip">${escapeHTML(u)}</span>`).join('');
}

function initTimeline() {
  const slider = document.getElementById('timeline-slider');
  slider.min = 0; slider.max = Math.max(sortedEvents.length - 1, 0); slider.value = currentSortedIndex;
  document.getElementById('prev-btn').addEventListener('click', () => stepTimeline(-1));
  document.getElementById('next-btn').addEventListener('click', () => stepTimeline(1));
  document.getElementById('play-btn').addEventListener('click', togglePlay);
  document.getElementById('speed-select').addEventListener('change', ev => { playSpeed = Number(ev.target.value) || 1; if (playTimer) { stopPlay(); startPlay(); } });
  slider.addEventListener('input', ev => { currentSortedIndex = Number(ev.target.value); renderCurrentState(true); });
  updateTimelineLabels();
}
function updateTimelineLabels() {
  const labels = document.querySelector('.timeline-labels');
  if (!labels) return;
  const fmt = currentLang === 'en' ? formatDateEn : formatDateZh;
  const first = sortedEvents[0];
  const last = sortedEvents[sortedEvents.length - 1];
  labels.innerHTML = `<span>${first ? fmt(first.date) : '—'}</span><span>${last ? fmt(last.date) : '—'}</span>`;
}
function bindPanelClose() {
  const panel = document.getElementById('event-panel');
  const close = document.getElementById('panel-close');
  const toggle = document.getElementById('event-panel-toggle');
  const setOpen = (open) => {
    panel?.classList.toggle('show', open);
    toggle?.setAttribute('aria-expanded', String(open));
  };
  close?.addEventListener('click', () => setOpen(false));
  toggle?.addEventListener('click', () => setOpen(!panel?.classList.contains('show')));
  const forceToggle = document.getElementById('force-panel-toggle');
  const forcePanel = document.getElementById('force-panel');
  forceToggle?.addEventListener('click', () => {
    const open = forcePanel?.classList.toggle('show');
    forceToggle.setAttribute('aria-expanded', String(!!open));
  });
  // 桌面端路线面板折叠/展开：让出地图边缘，东北/海南不再被压住
  const collapse = document.getElementById('force-panel-collapse');
  collapse?.addEventListener('click', () => {
    const folded = forcePanel?.classList.toggle('folded');
    collapse.setAttribute('aria-expanded', String(!folded));
    collapse.textContent = folded ? '+' : '−';
    collapse.title = t(folded ? 'forceExpand' : 'forceCollapse');
    // 折叠后地图视野重新避开浮层
    if (!folded) fitAllEvents();
  });
  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape') { setOpen(false); forcePanel?.classList.remove('show'); forceToggle?.setAttribute('aria-expanded', 'false'); }
  });
}
function bindLanguageToggle() {
  const btn = document.getElementById('lang-toggle');
  if (!btn) return;
  btn.addEventListener('click', () => {
    currentLang = currentLang === 'zh' ? 'en' : 'zh';
    document.documentElement.lang = currentLang === 'zh' ? 'zh-CN' : 'en';
    applyLanguage(); syncLangParam(); syncForcePanel(); refreshAllMarkerIcons(); updateTimelineDisplay(); updateStats(); updateEventPanel(sortedEvents[currentSortedIndex]); updateSpecialEffects(sortedEvents[currentSortedIndex]);
  });
}
/* Keep ?lang= in sync with the toggle so a reload does not silently revert
   an English visitor back to the previous language after switching. */
function syncLangParam() {
  const url = new URL(window.location.href);
  if (currentLang === 'en') url.searchParams.set('lang', 'en');
  else url.searchParams.delete('lang');
  if (url.href === window.location.href) return;
  try { window.history.replaceState(window.history.state, '', url.href); } catch (_) { /* file:// */ }
}
function bindHashNavigation() {
  window.addEventListener('hashchange', () => {
    if (applyHashEvent()) renderCurrentState(true);
  });
  window.addEventListener('popstate', () => {
    if (applyQueryState()) renderCurrentState(true);
  });
}
/* URL 即状态：?event=&scope=&evidence=&force=&person= 可分享、可后退 */
function applyQueryState() {
  const qs = new URLSearchParams(window.location.search);
  const hasStateParams = qs.has('event') || qs.has('scope') || qs.has('evidence') || qs.has('force');
  if (!hasStateParams) {
    // A bare map.html (possibly only ?lang=) is the initial default view. After the
    // first pushState, history holds this entry, so pressing Back lands here: restore
    // defaults instead of leaving the previous filtered/selected view on screen.
    let reset = false;
    if (scopeMode !== 'core') { scopeMode = 'core'; reset = true; }
    if (evidenceMode !== 'verified') { evidenceMode = 'verified'; reset = true; }
    const allForceIds = (marchData?.subjects || []).filter(s => s.type === 'force').map(s => s.id);
    if (allForceIds.length && (activeForces.size !== allForceIds.length || allForceIds.some(id => !activeForces.has(id)))) {
      activeForces = new Set(allForceIds);
      reset = true;
    }
    if (reset) {
      rebuildVisibleEvents(null);
      syncMapFilterButtons();
    }
    const hashParams = new URLSearchParams(window.location.hash.replace(/^#/, ''));
    if (hashParams.has('event') || hashParams.has('place')) {
      // 裸 URL 但带事件/地名 hash 深链（如 #event=范围外事件）：先归位默认筛选，
      // 再由 hash 目标自行放宽范围并定位，不能把深链目标冲掉。
      if (applyHashEvent()) reset = true;
    } else {
      const defaultIdx = Math.max(0, sortedEvents.length - 1);
      if (currentSortedIndex !== defaultIdx) { currentSortedIndex = defaultIdx; reset = true; }
    }
    return reset;
  }
  let changed = false;
  let target = null;
  const scope = qs.get('scope');
  const evidence = qs.get('evidence');
  if ((scope === 'core' || scope === 'all') && scope !== scopeMode) { scopeMode = scope; changed = true; }
  if (['verified', 'high', 'all'].includes(evidence) && evidence !== evidenceMode) { evidenceMode = evidence; changed = true; }
  const force = qs.get('force');
  if (force) {
    const valid = (marchData?.subjects || []).some(s => s.id === force);
    if (valid && !activeForces.has(force)) { activeForces.clear(); activeForces.add(force); changed = true; }
  }
  const eventId = qs.get('event');
  if (eventId && allNormalizedEvents.length) {
    target = allNormalizedEvents.find(e => e.id === eventId) || null;
    if (target) {
      if (scopeMode === 'core' && !isInCoreScope(target)) { scopeMode = 'all'; changed = true; }
      if (evidenceMode === 'high' && target.certainty !== 'high') { evidenceMode = target.certainty === 'low' ? 'all' : 'verified'; changed = true; }
      else if (evidenceMode === 'verified' && target.certainty === 'low') { evidenceMode = 'all'; changed = true; }
      changed = true;
    }
  }
  if (changed) {
    // A shared URL may change scope/evidence without naming an event; the
    // visible set must be rebuilt, not just the filter buttons.
    rebuildVisibleEvents(target ? target.id : null);
    syncMapFilterButtons();
  }
  if (target) {
    const sortedIdx = sortedEvents.findIndex(e => e.id === target.id);
    if (sortedIdx >= 0) currentSortedIndex = sortedIdx;
  }
  return changed;
}
let urlSyncTimer = null;
let urlSyncReady = false;   // 首屏不写 URL，避免把"当前事件"固化进分享链接
let userChangedUrlState = false;
let urlPushNext = false;  // 下一步同步用 pushState（用户翻页），之后自动清
let urlHistoryMode = 'replace';  // 'push' = 用户主动翻页（可后退）；'replace' = 拖拽/滤镜
function syncUrlState(pushHistory = false) {
  if (!urlSyncReady || !userChangedUrlState) return;
  if (pushHistory || urlPushNext) { urlHistoryMode = 'push'; urlPushNext = false; }
  // Coalesce rapid renders into one history write instead of stacking timers.
  if (urlSyncTimer) { window.clearTimeout(urlSyncTimer); urlSyncTimer = null; }
  urlSyncTimer = window.setTimeout(() => {
    const event = sortedEvents[currentSortedIndex];
    const qs = new URLSearchParams(window.location.search);
    qs.set('event', event ? event.id : '');
    if (!event) qs.delete('event');
    qs.set('scope', scopeMode);
    qs.set('evidence', evidenceMode);
    if (activeForces.size === 1) qs.set('force', [...activeForces][0]);
    else qs.delete('force');
    const url = window.location.pathname + '?' + qs.toString() + window.location.hash;
    try {
      if (urlHistoryMode === 'push' && window.location.href !== new URL(url, window.location.href).href) {
        window.history.pushState(null, '', url);
      } else {
        window.history.replaceState(null, '', url);
      }
    } catch (e) { /* file:// 下忽略 */ }
    userChangedUrlState = false;
    urlHistoryMode = 'replace';
  }, 220);
}
function applyHashEvent() {
  const raw = window.location.hash.replace(/^#/, '');
  if (!raw || !allNormalizedEvents.length) return false;
  const params = new URLSearchParams(raw);
  const eventId = params.get('event');
  const placeName = params.get('place');
  let target = null;
  if (eventId) {
    target = allNormalizedEvents.find(e => e.id === eventId);
  } else if (placeName) {
    // 地名深链：优先 gazetteer 精确命中（含同名消歧），再退回到模糊包含匹配
    const gaz = gazetteerByName.get(placeName);
    if (gaz) {
      const exact = allNormalizedEvents.filter(e => e.location?.name === placeName);
      target = exact.find(e => e.certainty === 'high') || exact[0] || null;
    }
    if (!target) {
      target = sortedEvents.find(e => (e.location?.name || '').includes(placeName))
        || allNormalizedEvents.find(e => (e.location?.name || '').includes(placeName));
    }
  }
  if (!target) return false;
  // 若目标事件在当前滤镜之外，自动放宽模式确保可达
  let changed = false;
  if (scopeMode === 'core' && !isInCoreScope(target)) { scopeMode = 'all'; changed = true; }
  if (evidenceMode === 'high' && target.certainty !== 'high') { evidenceMode = target.certainty === 'low' ? 'all' : 'verified'; changed = true; }
  else if (evidenceMode === 'verified' && target.certainty === 'low') { evidenceMode = 'all'; changed = true; }
  if (changed) { syncMapFilterButtons(); rebuildVisibleEvents(target.id); }
  let idx = sortedEvents.findIndex(e => e.id === target.id);
  if (idx < 0) { rebuildVisibleEvents(target.id); idx = sortedEvents.findIndex(e => e.id === target.id); }
  if (idx < 0) return false;
  currentSortedIndex = idx;
  return true;
}

/* ============ 地名检索（gazetteer 驱动） ============ */
function initPlaceSearch() {
  const input = document.getElementById('place-search-input');
  const panel = document.getElementById('place-panel');
  const toggle = document.getElementById('place-panel-toggle');
  const closeBtn = document.getElementById('place-panel-close');
  if (!input || !panel || !toggle) return;

  const openPanel = () => {
    panel.classList.add('open');
    toggle.setAttribute('aria-expanded', 'true');
    toggle.querySelector('span').textContent = t('placeClose');
    input.focus();
    if (!input.value.trim()) renderPlaceResults('');
  };
  const closePanel = () => {
    panel.classList.remove('open');
    toggle.setAttribute('aria-expanded', 'false');
    toggle.querySelector('span').textContent = t('placeSearch');
  };
  toggle.addEventListener('click', () => panel.classList.contains('open') ? closePanel() : openPanel());
  if (closeBtn) closeBtn.addEventListener('click', closePanel);
  input.addEventListener('input', () => renderPlaceResults(input.value.trim()));
  input.addEventListener('keydown', ev => {
    if (ev.key === 'Escape') { closePanel(); }
    if (ev.key === 'Enter') {
      const first = document.querySelector('#place-results .place-result');
      if (first) first.click();
    }
  });
}

function normalizePlaceKey(value) {
  return String(value || '').replace(/[\s　]/g, '').replace(/[（(].*?[)）]/g, '');
}

function searchGazetteer(query) {
  const q = normalizePlaceKey(query);
  if (!q) return [];
  const scored = [];
  for (const place of gazetteer) {
    const name = normalizePlaceKey(place.name);
    const modern = normalizePlaceKey(place.modernName || '');
    const hist = normalizePlaceKey(place.historicalNames || '');
    let score = 0;
    if (name === q) score = 100;
    else if (name.includes(q)) score = 80 - Math.min(20, name.length - q.length);
    else if (modern.includes(q)) score = 60;
    else if (hist && hist.includes(q)) score = 50;
    if (!score) continue;
    // 有消歧注释的地名优先，避免同名地点抢占首位
    if (place.disambiguationNote) score += 5;
    scored.push({ place, score });
  }
  scored.sort((a, b) => b.score - a.score || a.place.name.localeCompare(b.place.name, 'zh-CN'));
  return scored.map(s => s.place);
}

function eventsAtPlace(place) {
  return allNormalizedEvents.filter(e => e.location?.name === place.name);
}

function renderPlaceResults(query) {
  const box = document.getElementById('place-results');
  const hint = document.getElementById('place-hint');
  if (!box) return;
  if (!query) { box.innerHTML = ''; if (hint) hint.hidden = true; return; }
  const matches = searchGazetteer(query);
  if (!matches.length) {
    box.innerHTML = `<div class="place-empty">${escapeHTML(t('placeNoResult'))}</div>`;
    if (hint) hint.hidden = true;
    return;
  }
  box.innerHTML = matches.slice(0, 12).map(place => {
    const evs = eventsAtPlace(place);
    const alias = [];
    if (place.modernName && place.modernName !== place.name) alias.push(`${t('placeModern')}${currentLang === 'en' ? ': ' : '：'}${place.modernName}`);
    if (place.historicalNames) alias.push(`${t('placeHistorical')}${currentLang === 'en' ? ': ' : '：'}${place.historicalNames}`);
    return `<button type="button" class="place-result${place.disambiguationNote ? ' has-note' : ''}" data-place="${escapeAttr(place.name)}">
      <span class="place-result-name">${escapeHTML(place.name)}</span>
      <span class="place-result-meta">${escapeHTML(place.province || '')} · ${evs.length} ${escapeHTML(t('placeEvents'))}</span>
      ${alias.length ? `<span class="place-result-alias">${escapeHTML(alias.join(' · '))}</span>` : ''}
      ${place.disambiguationNote ? `<span class="place-result-note"><b>${escapeHTML(t('placeDisambig'))}</b> ${escapeHTML(place.disambiguationNote)}</span>` : ''}
    </button>`;
  }).join('');
  box.querySelectorAll('.place-result').forEach(btn => {
    btn.addEventListener('click', () => focusPlace(btn.dataset.place));
  });
  if (hint) hint.hidden = true;
}

function focusPlace(placeName) {
  const place = gazetteerByName.get(placeName);
  const evs = eventsAtPlace({ name: placeName });
  if (!evs.length) return;
  // 选中最能代表该地点的一条：优先权威、其次最早
  const target = [...evs].sort((a, b) => {
    const rank = e => (e.certainty === 'high' ? 0 : e.certainty === 'medium' ? 1 : 2);
    return rank(a) - rank(b) || String(a.date).localeCompare(String(b.date));
  })[0];

  // 若目标不在当前筛选内，自动放宽到可见
  if (!eventPassesFilters(target)) {
    if (scopeMode === 'core' && !isInCoreScope(target)) scopeMode = 'all';
    if (evidenceMode === 'high' || (evidenceMode === 'verified' && target.certainty === 'low')) {
      evidenceMode = target.certainty === 'low' ? 'all' : 'verified';
    }
    syncMapFilterButtons();
    rebuildVisibleEvents(target.id);
  }
  const idx = sortedEvents.findIndex(e => e.id === target.id);
  if (idx >= 0) { currentSortedIndex = idx; renderCurrentState(true); }

  // 消歧提示优先于地图操作，保证 UI 反馈不依赖地图动画成功
  const hint = document.getElementById('place-hint');
  if (hint) {
    if (place?.disambiguationNote) {
      hint.innerHTML = `<b>${escapeHTML(t('placeDisambig'))}</b> ${escapeHTML(place.disambiguationNote)}`;
      hint.hidden = false;
    } else {
      hint.hidden = true;
    }
  }

  if (place?.coordinates) {
    if (placeMarker) map.removeLayer(placeMarker);
    placeMarker = L.circleMarker(place.coordinates, {
      radius: 12, color: '#1f6feb', weight: 3, fillColor: '#1f6feb', fillOpacity: 0.18
    }).addTo(map);
    map.setView(place.coordinates, Math.max(map.getZoom(), 6), { animate: true });
  }
}
function applyLanguage() {
  document.querySelectorAll('[data-i18n]').forEach(el => el.textContent = t(el.dataset.i18n));
  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => el.placeholder = t(el.dataset.i18nPlaceholder));
  document.querySelectorAll('[data-i18n-aria]').forEach(el => el.setAttribute('aria-label', t(el.dataset.i18nAria)));
  const collapse = document.getElementById('force-panel-collapse');
  if (collapse) collapse.title = t(collapse.getAttribute('aria-expanded') === 'false' ? 'forceExpand' : 'forceCollapse');
  const memorialBtn = document.getElementById('memorial-toggle');
  if (memorialBtn) memorialBtn.textContent = t(memorialBtn.dataset.state === 'missing' ? 'memorialMissing' : 'memorialToggle');
  document.title = t('appTitle');
  const btn = document.getElementById('lang-toggle'); if (btn) btn.textContent = t('langBtn');
  // index-en.html carries Chinese fallback tooltips; translate them here without touching HTML structure.
  const tooltips = currentLang === 'en'
    ? { 'prev-btn': 'Previous event', 'play-btn': 'Play', 'next-btn': 'Next event', 'panel-close': 'Close' }
    : { 'prev-btn': '上一个事件', 'play-btn': '播放', 'next-btn': '下一个事件', 'panel-close': '关闭' };
  Object.entries(tooltips).forEach(([id, label]) => { const el = document.getElementById(id); if (el) el.title = label; });
  updateTimelineLabels(); updateFilterSummary();
}
function bindPlaybackA11y() {
  const play = document.getElementById('play-btn');
  const slider = document.getElementById('timeline-slider');
  if (play) { play.setAttribute('aria-label', t('playLabel')); play.setAttribute('aria-pressed', 'false'); }
  if (slider) {
    slider.setAttribute('aria-label', t('timelineLabel'));
    slider.setAttribute('aria-describedby', 'timeline-progress');
  }
  if (!document.getElementById('timeline-progress')) {
    const progress = document.createElement('span');
    progress.id = 'timeline-progress';
    progress.className = 'sr-only';
    progress.setAttribute('aria-live', 'polite');
    // Must live OUTSIDE .timeline-labels: updateTimelineLabels() rewrites that
    // container's innerHTML on every filter/language change and would delete
    // the live region (screen readers then stop announcing the timeline).
    (document.querySelector('.timeline-control') || document.body).appendChild(progress);
  }
}
function stepTimeline(delta) { const next = Math.max(0, Math.min(sortedEvents.length - 1, currentSortedIndex + delta)); if (next !== currentSortedIndex) { currentSortedIndex = next; userChangedUrlState = true; urlPushNext = true; renderCurrentState(true); } }
function togglePlay() { playTimer ? stopPlay() : startPlay(); }
function getPlaybackDelay(event) {
  const base = Math.max(1200, 2600 / playSpeed);
  return event?.type === '会师' ? Math.max(base + 2200, 4400) : base;
}
function startPlay() {
  if (!sortedEvents.length) return;
  if (currentSortedIndex >= sortedEvents.length - 1) {
    currentSortedIndex = 0;
    renderCurrentState(true);
  }
  document.getElementById('play-btn').textContent = '⏸';
  document.getElementById('play-btn').setAttribute('aria-pressed', 'true');
  scheduleNextStep();
}
function scheduleNextStep() {
  if (playTimer) window.clearTimeout(playTimer);
  playTimer = window.setTimeout(() => {
    if (currentSortedIndex >= sortedEvents.length - 1) { stopPlay(); return; }
    currentSortedIndex += 1;
    renderCurrentState(true);
    scheduleNextStep();
  }, getPlaybackDelay(sortedEvents[currentSortedIndex]));
}
function stopPlay() { if (playTimer) window.clearTimeout(playTimer); playTimer = null; document.getElementById('play-btn').textContent = '▶'; document.getElementById('play-btn').setAttribute('aria-pressed', 'false'); }

function renderCurrentState(panToCurrent = true) {
  if (!map) return;
  if (!sortedEvents.length) { renderEmptyState(); return; }
  const displayed = sortedEvents.slice(0, currentSortedIndex + 1);
  const activeDisplayed = displayed.filter(e => activeForces.has(e.forceId));
  const latestByForce = getLatestEventByForce(activeDisplayed);
  reconcileRoutes(activeDisplayed);
  reconcileMarkers(activeDisplayed, latestByForce);
  reconcileLabels(activeDisplayed, latestByForce);
  updateTimelineDisplay(); updateStats(activeDisplayed, displayed); updateEventPanel(sortedEvents[currentSortedIndex]); updateSpecialEffects(sortedEvents[currentSortedIndex]);
  syncUrlState();
  const currentEvent = sortedEvents[currentSortedIndex];
  if (!document.body.classList.contains('reduce-motion') && panToCurrent && currentEvent && activeForces.has(currentEvent.forceId) && currentEvent.location?.coordinates) map.panTo(currentEvent.location.coordinates, { animate:true, duration:.55 });
}
function renderEmptyState() {
  // Empty filter result: clear every layer instead of leaving stale markers,
  // routes or statistics on screen.
  reconcileRoutes([]);
  reconcileMarkers([], new Map());
  reconcileLabels([], new Map());
  updateTimelineDisplay();
  resetStats();
  updateEventPanel(null);
  updateSpecialEffects(null);
  syncUrlState();
}
function resetStats() {
  ['stat-joined', 'stat-loss', 'stat-victory', 'stat-enemy', 'stat-distance', 'stat-duration']
    .forEach(id => setText(id, '—'));
  setText('stats-note', t('statsNote'));
}
function getLatestEventByForce(events) { const latest = new Map(); events.forEach(e => { const old = latest.get(e.forceId); if (!old || e._globalOrder > old._globalOrder) latest.set(e.forceId, e); }); return latest; }

function isRouteLayerEvent(event) {
  const layer = event?.layer || 'march';
  return layer === 'march' || layer === 'spark_march';
}

function reconcileRoutes(events) {
  const wanted = new Set();
  const routeEvents = events.filter(isRouteLayerEvent);
  const byForce = groupBy(routeEvents, e => e.forceId);
  Object.entries(byForce).forEach(([forceId, forceEvents]) => {
    const force = getSubject(forceId); if (!force || forceEvents.length < 2) return;
    const sorted = [...forceEvents].sort(sortEventAscending);
    for (let i=1; i<sorted.length; i++) {
      const prev = sorted[i-1], curr = sorted[i];
      const key = `${prev.id}__${curr.id}`; wanted.add(key);
      const isHeadSegment = i === sorted.length - 1;
      const opts = getRouteOptions(force, isHeadSegment);
      if (!routeByKey.has(key)) {
        const line = L.polyline([prev.location.coordinates, curr.location.coordinates], opts).addTo(map);
        let decorator = null;
        if (L.polylineDecorator) decorator = L.polylineDecorator(line, { patterns:[{ offset:'74%', repeat:0, symbol:L.Symbol.arrowHead({ pixelSize: force.isEnemy ? 6 : 9, polygon:false, pathOptions:{ color:opts.color, weight:force.isEnemy ? 1 : 2, opacity: force.isEnemy ? .35 : .72 } }) }] }).addTo(map);
        routeByKey.set(key, { line, decorator });
      } else {
        routeByKey.get(key).line.setStyle(opts);
      }
    }
  });
  for (const [key, rec] of [...routeByKey.entries()]) if (!wanted.has(key)) { map.removeLayer(rec.line); if (rec.decorator) map.removeLayer(rec.decorator); routeByKey.delete(key); }
}
function getRouteOptions(force, isHeadSegment=false) {
  if (force?.isEnemy) {
    const isJapan = force.id === 'enemy_japan';
    return {
      color: force.color || '#1a1a1a',
      weight: isHeadSegment ? (isJapan ? 4 : 3.4) : (isJapan ? 2.6 : 2),
      opacity: isHeadSegment ? .62 : .3,
      dashArray: isJapan ? '14 6' : '9 9',
      lineCap: 'round', lineJoin: 'round',
      className: isJapan ? 'route-enemy route-japan' : 'route-enemy'
    };
  }
  return { color: force?.color || '#333', weight: isHeadSegment ? 7 : Math.max(2.4, currentZoom >= 6 ? 3.6 : 2.8), opacity: isHeadSegment ? .96 : .62, lineCap:'round', lineJoin:'round', className: isHeadSegment ? 'route-head' : 'route-normal' };
}

function reconcileMarkers(events, latestByForce) {
  const wanted = new Set(events.map(e => e.id));
  const coordCounter = new Map();
  events.forEach(event => {
    const coords = event.location.coordinates;
    const coordKey = `${coords[0].toFixed(3)},${coords[1].toFixed(3)}`;
    const count = coordCounter.get(coordKey) || 0; coordCounter.set(coordKey, count + 1);
    const adjusted = offsetCoordinates(coords, count);
    const status = markerStatus(event, latestByForce);
    const force = getSubject(event.forceId) || {};
    const markerTitle = `${getEventTitle(event)}｜${getDisplayDate(event)}｜${getSubjectName(force)}`;
    if (!markerById.has(event.id)) {
      const marker = L.marker(adjusted, { icon:makeEventIcon(event, force, status), zIndexOffset:status.zIndex, title:markerTitle, alt:markerTitle, keyboard:true }).addTo(map).bindPopup(getPopupHTML(event, force), { className:'mono-popup' });
      marker.on('click', () => { currentSortedIndex = event._globalOrder - 1; renderCurrentState(false); marker.openPopup(); });
      markerById.set(event.id, { marker, statusKey:status.key, title:markerTitle });
    } else {
      const rec = markerById.get(event.id);
      rec.marker.setLatLng(adjusted); rec.marker.setZIndexOffset(status.zIndex);
      // Leaflet only copies options.title/alt onto the icon element when the icon is created,
      // so a language switch must refresh them explicitly or the tooltip/accessible name stays stale.
      const titleChanged = rec.title !== markerTitle;
      if (titleChanged) {
        rec.marker.options.title = markerTitle;
        rec.marker.options.alt = markerTitle;
        rec.title = markerTitle;
      }
      if (rec.statusKey !== status.key) { rec.marker.setIcon(makeEventIcon(event, force, status)); rec.statusKey = status.key; }
      // Leaflet reuses the existing div icon on setIcon and never re-applies options.title there.
      if (titleChanged) rec.marker.getElement()?.setAttribute('title', markerTitle);
      rec.marker.setPopupContent(getPopupHTML(event, force));
    }
  });
  for (const [id, rec] of [...markerById.entries()]) if (!wanted.has(id)) { map.removeLayer(rec.marker); markerById.delete(id); }
}

function reconcileLabels(events, latestByForce) {
  const candidates = [];
  const used = new Set();
  events.forEach(event => {
    if (!shouldShowLocationLabel(event, latestByForce)) return;
    const force = getSubject(event.forceId) || {};
    const text = getLocationLabelText(event);
    const coords = event.location?.coordinates;
    if (!text || !coords) return;
    const key = `${event.date}|${event.type}|${text}|${coords[0].toFixed(2)}|${coords[1].toFixed(2)}`;
    if (used.has(key)) return;
    used.add(key);
    candidates.push({ key, event, force, text, coords });
  });

  const wanted = new Set(candidates.map(c => c.key));
  const placements = computeMeetingLabelPlacements(candidates, events);

  candidates.forEach(c => {
    const placement = placements.get(c.key);
    if (!placement) return;
    const color = c.force.isEnemy ? '#777' : (c.force.color || '#555');
    const cls = ['location-label', 'location-label-meeting', c.force.isEnemy ? 'location-label-enemy' : ''].join(' ');
    const html = `<div class="${cls}" style="--label-color:${escapeAttr(color)};width:${placement.w}px"><span>${escapeHTML(c.text)}</span></div>`;
    const icon = L.divIcon({ className:'location-label-wrapper', html, iconSize:[placement.w, placement.h], iconAnchor:[placement.w / 2, placement.h / 2] });
    const labelLatLng = map.unproject(L.point(placement.x, placement.y), map.getZoom());
    const leaderLatLng = map.unproject(L.point(placement.x, placement.y + placement.h * 0.12), map.getZoom());
    const lineOpts = { color, weight:1.4, opacity:.45, dashArray:'3 5', lineCap:'round', interactive:false, className:'meeting-label-leader' };

    if (!labelByKey.has(c.key)) {
      const marker = L.marker(labelLatLng, { icon, interactive:false, zIndexOffset: 9300 }).addTo(map);
      const leader = L.polyline([c.coords, leaderLatLng], lineOpts).addTo(map);
      labelByKey.set(c.key, { marker, leader, html, x:placement.x, y:placement.y });
    } else {
      const rec = labelByKey.get(c.key);
      rec.marker.setLatLng(labelLatLng);
      if (rec.leader) rec.leader.setLatLngs([c.coords, leaderLatLng]).setStyle(lineOpts);
      if (rec.html !== html) { rec.marker.setIcon(icon); rec.html = html; }
    }
  });

  for (const [key, rec] of [...labelByKey.entries()]) {
    if (!wanted.has(key)) {
      if (rec.leader) map.removeLayer(rec.leader);
      map.removeLayer(rec.marker);
      labelByKey.delete(key);
    }
  }
}

function computeMeetingLabelPlacements(candidates, visibleEvents) {
  const placements = new Map();
  if (!map || !candidates.length) return placements;
  const viewport = map.getSize();
  const usedRects = [];
  const routeSegments = buildScreenRouteSegments(visibleEvents);
  const defaultOffsets = [
    [92, -58], [-108, -58], [94, 52], [-112, 52],
    [140, -10], [-156, -10], [18, -104], [18, 96],
    [150, 58], [-166, 58], [150, -82], [-166, -82]
  ];

  candidates.forEach((c, idx) => {
    const base = map.project(c.coords, map.getZoom());
    const textLen = [...String(c.text || '')].length;
    // v21: convergence labels must show the full place name; do not let the
    // Huining / Jiangtaibao labels be clipped or ellipsized.
    const w = Math.min(260, Math.max(116, textLen * (currentLang === 'en' ? 8.2 : 15.0) + 34));
    const h = 34;
    let best = null;
    let bestScore = Infinity;
    const text = `${c.text || ''}${c.event?.title || ''}${c.event?.location?.name || ''}`;
    let offsets = defaultOffsets;
    // Keep the final two convergence labels close to the nodes but on opposite sides:
    // Huining/Gansu to the left, Jiangtaibao/Ningxia to the right.
    if (/会宁|Huining/i.test(text)) offsets = [[-116, -42], [-118, 42], [-150, -6], [-90, -76], [-90, 72], ...defaultOffsets];
    if (/将台堡|西吉|Jiangtaibao|Xiji/i.test(text)) offsets = [[116, -42], [118, 42], [150, -6], [90, -76], [90, 72], ...defaultOffsets];

    offsets.forEach((off, offIdx) => {
      const dx = off[0] + (idx % 2) * 8;
      const dy = off[1] + (idx % 2) * 6;
      const center = L.point(base.x + dx, base.y + dy);
      const rect = rectFromCenter(center, w, h, 8);
      let score = Math.abs(dx) * 0.08 + Math.abs(dy) * 0.08 + offIdx;
      if (!rectWithinViewport(rect, viewport, 12)) score += 10000;
      usedRects.forEach(r => { if (rectsOverlap(rect, r, 14)) score += 6000; });
      routeSegments.forEach(seg => { if (segmentIntersectsRect(seg, rect)) score += 950; });
      if (pointInRect(base, expandRect(rect, 16))) score += 8000;
      if (score < bestScore) { bestScore = score; best = { x:center.x, y:center.y, w, h, rect }; }
    });

    if (!best) {
      const fallback = L.point(base.x + 140 + idx * 10, base.y - 90 - idx * 8);
      best = { x:fallback.x, y:fallback.y, w, h, rect:rectFromCenter(fallback, w, h, 8) };
    }
    usedRects.push(best.rect);
    placements.set(c.key, best);
  });
  return placements;
}

function buildScreenRouteSegments(events) {
  const segments = [];
  const byForce = groupBy(events.filter(e => e.location?.coordinates), e => e.forceId);
  Object.values(byForce).forEach(forceEvents => {
    const sorted = [...forceEvents].sort(sortEventAscending);
    for (let i = 1; i < sorted.length; i++) {
      segments.push({
        a: map.project(sorted[i - 1].location.coordinates, map.getZoom()),
        b: map.project(sorted[i].location.coordinates, map.getZoom())
      });
    }
  });
  return segments;
}

function rectFromCenter(center, w, h, pad=0) {
  return { left:center.x - w/2 - pad, right:center.x + w/2 + pad, top:center.y - h/2 - pad, bottom:center.y + h/2 + pad };
}
function expandRect(r, pad) { return { left:r.left-pad, right:r.right+pad, top:r.top-pad, bottom:r.bottom+pad }; }
function rectWithinViewport(r, size, margin=0) { return r.left >= margin && r.top >= margin && r.right <= size.x - margin && r.bottom <= size.y - margin; }
function rectsOverlap(a, b, margin=0) { return !(a.right + margin < b.left || a.left - margin > b.right || a.bottom + margin < b.top || a.top - margin > b.bottom); }
function pointInRect(p, r) { return p.x >= r.left && p.x <= r.right && p.y >= r.top && p.y <= r.bottom; }
function segmentIntersectsRect(seg, rect) {
  const r = expandRect(rect, 3);
  if (pointInRect(seg.a, r) || pointInRect(seg.b, r)) return true;
  const edges = [
    [{x:r.left,y:r.top},{x:r.right,y:r.top}], [{x:r.right,y:r.top},{x:r.right,y:r.bottom}],
    [{x:r.right,y:r.bottom},{x:r.left,y:r.bottom}], [{x:r.left,y:r.bottom},{x:r.left,y:r.top}]
  ];
  return edges.some(edge => segmentsIntersect(seg.a, seg.b, edge[0], edge[1]));
}
function segmentsIntersect(p1, p2, p3, p4) {
  const d1 = direction(p3, p4, p1), d2 = direction(p3, p4, p2), d3 = direction(p1, p2, p3), d4 = direction(p1, p2, p4);
  return ((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0));
}
function direction(a, b, c) { return (c.x - a.x) * (b.y - a.y) - (b.x - a.x) * (c.y - a.y); }

function shouldShowLocationLabel(event, latestByForce) {
  // Only keep place labels for the final convergence nodes.
  // Intermediate place boxes are intentionally suppressed to keep the route map clean.
  if (event.type !== '会师') return false;
  const text = `${event.title || ''}${event.location?.name || ''}`;
  return /(会宁|将台堡|三大主力|大会师|会师完成|长征胜利)/.test(text);
}

function getLocationLabelText(event) {
  const name = getLocationName(event).replace(/一带|地区|区域|流域/g, '').trim();
  if (!name) return '';
  if (event.type === '会师') return currentLang === 'en' ? `${name} Convergence` : `${name}会师`;
  return name.length > 12 ? name.slice(0, 12) : name;
}
function markerStatus(event, latestByForce) {
  const current = event.id === sortedEvents[currentSortedIndex]?.id;
  const latest = latestByForce.get(event.forceId)?.id === event.id;
  const meeting = event.type === '会师';
  const sacrifice = event.type === '牺牲';
  const enemy = getSubject(event.forceId)?.isEnemy;
  const poem = Boolean(event.poem);
  const nonRoute = !isRouteLayerEvent(event);
  const personHl = Boolean(highlightedPerson && Array.isArray(event.participants) && event.participants.includes(highlightedPerson));
  const key = [current?'current':'', latest?'latest':'', meeting?'meeting':'', sacrifice?'sacrifice':'', enemy?'enemy':'', poem?'poem':'', nonRoute?'nr':'', personHl?'phl':'', currentLang, currentZoom].join('|');
  const zIndex = personHl ? 9800 : enemy ? 500 : current ? 10000 : latest ? 8500 : meeting ? 7600 : sacrifice ? 7300 : poem ? 7000 : 1000 + event._globalOrder;
  return { current, latest, meeting, sacrifice, enemy, poem, nonRoute, personHl, key, zIndex };
}
function refreshAllMarkerIcons() { markerById.forEach(rec => rec.statusKey = 'refresh'); renderCurrentState(false); }
function makeEventIcon(event, force, status) {
  const size = getMarkerSize(status);
  const color = status.enemy ? '#777' : (force.color || '#555');
  const cls = ['event-marker', status.current?'event-marker-current':'', status.latest?'event-marker-latest':'', status.meeting?'event-marker-meeting':'', status.sacrifice?'event-marker-sacrifice':'', status.enemy?'event-marker-enemy':'', status.poem?'event-marker-poem':'', status.nonRoute?'event-marker-nonroute':'', status.personHl?'event-marker-person-hl':''].join(' ');
  const html = `<div class="marker-shell ${cls}" style="width:${size}px;height:${size}px;--marker-color:${escapeAttr(color)}"><div class="marker-core"></div></div>`;
  return L.divIcon({ className:'event-marker-wrapper', html, iconSize:[size,size], iconAnchor:[size/2,size/2] });
}
function getMarkerSize(status) {
  let base = status.enemy ? 8 : 9;
  if (status.latest) base = status.enemy ? 16 : 20;
  if (status.current && status.latest) base = Math.max(base, status.enemy ? 18 : 22);
  const scale = 1 + (currentZoom - 5) * .055;
  return Math.max(7, Math.min(28, base * scale));
}

function updateSpecialEffects(event) {
  if (effectLayer) { map.removeLayer(effectLayer); effectLayer = null; }
  if (meetingFlagLayer) { map.removeLayer(meetingFlagLayer); meetingFlagLayer = null; }
  const banner = document.getElementById('narrative-banner'); if (banner) banner.classList.add('hidden');
  if (!event || !activeForces.has(event.forceId)) return;
  const force = getSubject(event.forceId) || {};
  let show = false, kicker = '', title = getEventTitle(event), subtitle = '', radius = 50000, color = force.color || '#555';
  if (event.poem) {
    show = true; kicker = t('poemKicker');
    title = currentLang === 'zh' ? `${event.poem.line}｜${event.poem.title || getEventTitle(event)}` : (event.poem.titleEn || getEventTitle(event));
    subtitle = currentLang === 'zh' ? (event.poem.text || t('poemSubtitle')) : (event.poem.textEn || t('poemSubtitle'));
    radius = 72000;
  } else if (event.type === '会师') { show = true; kicker = t('meetingKicker'); subtitle = t('meetingSubtitle'); radius = 76000; }
  else if (event.type === '牺牲') { show = true; kicker = t('sacrificeKicker'); subtitle = t('sacrificeSubtitle'); radius = 52000; }
  else if (force.isEnemy && ['战斗','追堵','封锁','围堵','空袭'].includes(event.type)) { show = true; kicker = t('enemyKicker'); subtitle = t('enemySubtitle'); radius = 56000; color = '#777'; }
  if (show && event.location?.coordinates) {
    effectLayer = L.circle(event.location.coordinates, { radius, color, weight:event.type === '会师' ? 3 : 2, fillColor:color, fillOpacity:event.poem ? .08 : .06, opacity:.62, className:'event-effect-circle' }).addTo(map);
    if (event.type === '会师') showMeetingFlag(event);
    if (banner) {
      document.getElementById('banner-kicker').textContent = kicker;
      document.getElementById('banner-title').textContent = title;
      document.getElementById('banner-subtitle').textContent = subtitle;
      banner.classList.remove('hidden');
      window.clearTimeout(updateSpecialEffects._timer);
      updateSpecialEffects._timer = window.setTimeout(() => banner.classList.add('hidden'), event.poem ? 7800 : (event.type === '会师' ? 4200 : 5000));
    }
  }
}
function showMeetingFlag(event) {
  if (!event.location?.coordinates) return;
  const html = `<div class="meeting-flag">🚩</div>`;
  const icon = L.divIcon({ className:'meeting-flag-wrapper', html, iconSize:[44,44], iconAnchor:[16,38] });
  meetingFlagLayer = L.marker(event.location.coordinates, { icon, interactive:false, zIndexOffset: 12000 }).addTo(map);
  window.clearTimeout(showMeetingFlag._timer);
  showMeetingFlag._timer = window.setTimeout(() => {
    if (meetingFlagLayer) { map.removeLayer(meetingFlagLayer); meetingFlagLayer = null; }
  }, 4300);
}

function offsetCoordinates(coords, count) { if (count === 0) return coords; const angle = (count * 47) * Math.PI / 180; const radius = .022 + Math.floor(count / 6) * .012; return [coords[0] + Math.sin(angle) * radius, coords[1] + Math.cos(angle) * radius]; }

function updateTimelineDisplay() {
  const slider = document.getElementById('timeline-slider');
  const event = sortedEvents[currentSortedIndex];
  if (!event) {
    if (slider) {
      slider.value = 0;
      slider.setAttribute('aria-valuetext', t('noEvents'));
    }
    setText('current-date', '—');
    setText('current-event-title', t('noEvents'));
    setText('timeline-step-count', '0 / 0');
    document.getElementById('timeline-progress')?.replaceChildren(document.createTextNode(t('noEvents')));
    return;
  }
  slider.value = currentSortedIndex;
  slider.setAttribute('aria-valuetext', `${getDisplayDate(event)}${currentLang === 'en' ? ', ' : '，'}${getEventTitle(event)}`);
  document.getElementById('current-date').textContent = getDisplayDate(event);
  document.getElementById('current-event-title').textContent = getEventTitle(event);
  const progressText = currentLang === 'en'
    ? `${currentSortedIndex + 1} / ${sortedEvents.length}: ${getDisplayDate(event)} ${getEventTitle(event)}`
    : `第 ${currentSortedIndex + 1} / ${sortedEvents.length} 条：${getDisplayDate(event)} ${getEventTitle(event)}`;
  document.getElementById('timeline-progress')?.replaceChildren(document.createTextNode(progressText));
  const count = document.getElementById('timeline-step-count');
  if (count) count.textContent = `${currentSortedIndex + 1} / ${sortedEvents.length}`;
}
function getEvidenceBadgeHTML(certainty) {
  const c = String(certainty || 'medium').toLowerCase();
  const mapZh = { high: ['权威史实', 'map-ev-high'], medium: ['一手见闻', 'map-ev-medium'], low: ['线索待证', 'map-ev-low'] };
  const mapEn = { high: ['Authoritative', 'map-ev-high'], medium: ['Firsthand', 'map-ev-medium'], low: ['Unverified clue', 'map-ev-low'] };
  const [label, cls] = (currentLang === 'en' ? mapEn : mapZh)[c] || [c, 'map-ev-medium'];
  return `<span class="map-ev-badge ${cls}">${escapeHTML(label)}</span>`;
}

function getPrecisionBadgeHTML(prec) {
  const p = String(prec || 'day').toLowerCase();
  if (p === 'day') return '';
  const labels = currentLang === 'en'
    ? { month: 'Month-level', range: 'Date range', approx: 'Approximate' }
    : { month: '仅知月份', range: '时间区间', approx: '约略日期' };
  return labels[p] ? `<span class="map-ev-badge map-ev-prec">${escapeHTML(labels[p])}</span>` : '';
}

function getLayerBadgeHTML(layer) {
  if (!layer || layer === 'march') return '';
  const labels = currentLang === 'en'
    ? { spark_march: 'Extended Spark', theme_stat: 'Thematic / Stat', historiography: 'Historiography' }
    : { spark_march: '延伸星火', theme_stat: '专题/统计', historiography: '文献传播史' };
  return labels[layer] ? `<span class="map-ev-badge map-ev-layer">${escapeHTML(labels[layer])}</span>` : '';
}

function extractCitationHint(event) {
  const notes = String(event?.notes || '').trim();
  if (!notes) return '';
  const m = notes.match(/据《[^》]+》[^；。\n]{0,42}/);
  if (m) return m[0];
  const m2 = notes.match(/《红军长征记》[^；。\n]{0,36}/);
  return m2 ? m2[0] : '';
}

function renderEventSourcesHTML(event) {
  const sids = Array.isArray(event?.sourceIds) ? event.sourceIds : [];
  if (!sids.length) return '';
  const hint = extractCitationHint(event);
  const pills = sids.map(id => {
    const src = sourceById.get(id);
    if (!src) return `<span class="source-pill">${escapeHTML(id)}</span>`;
    const kind = src.mediaType === '专著'
      ? (currentLang === 'en' ? 'Book' : '书')
      : src.sourceType === 'game_text'
        ? (currentLang === 'en' ? 'Clue' : '线索')
        : (currentLang === 'en' ? 'Web' : '网');
    const year = src.year ? ` (${src.year})` : '';
    const label = `${src.title}${year}`;
    const href = src.url && /^https?:\/\//.test(src.url) ? src.url : `museum.html?source=${encodeURIComponent(id)}#catalog`;
    const targetAttr = /^https?:\/\//.test(href) ? ' target="_blank" rel="noopener noreferrer"' : '';
    return `<a class="source-pill" href="${escapeAttr(href)}"${targetAttr} title="${escapeAttr(src.publisher || src.title)}"><span class="source-pill-kind">[${kind}]</span><span>${escapeHTML(label)}</span></a>`;
  }).join('');
  return `<div class="event-sources-box">
    <div class="event-sources-head">
      <h4>${escapeHTML(t('sourcesTitle'))}</h4>
      <a href="museum.html#archive" target="_blank" rel="noopener">${escapeHTML(t('archiveLink'))}</a>
    </div>
    ${hint ? `<div class="event-citation-loc">${escapeHTML(hint)}</div>` : ''}
    <div class="source-pill-list">${pills}</div>
  </div>`;
}

function renderMapVariantHTML(event) {
  const g = variantIndex.get(event.id);
  if (!g || !Array.isArray(g.variants) || g.variants.length < 2) return '';
  const items = g.variants.map(v => `<li>
    ${getEvidenceBadgeHTML(v.certainty)} <span>${escapeHTML(v.label || '')}</span>
    <strong>${escapeHTML(v.title || '')}</strong>
    <div>${escapeHTML((v.summary || '').slice(0, 120))}${(v.summary || '').length > 120 ? '…' : ''}</div>
  </li>`).join('');
  const variantLabel = currentLang === 'en'
    ? `⚖ ${g.variants.length} source accounts of the same event (click to compare)`
    : `⚖ 同一史实有 ${g.variants.length} 种来源记载（点击展开对比）`;
  return `<div class="map-variant-box">
    <button type="button" class="map-variant-toggle" id="map-variant-toggle">${variantLabel}</button>
    <ul class="map-variant-list hidden" id="map-variant-list">${items}</ul>
  </div>`;
}

function updateEventPanel(event) {
  const panel = document.getElementById('event-panel');
  const title = document.getElementById('panel-title');
  const content = document.getElementById('panel-content');
  if (!event) {
    if (title) title.textContent = t('noEvents');
    if (content) content.innerHTML = `<p class="event-description">${escapeHTML(t('emptyHint'))}</p>`;
    document.getElementById('event-panel-toggle')?.setAttribute('aria-expanded', 'false');
    return;
  }
  const force = getSubject(event.forceId) || {};

  title.textContent = getEventTitle(event);
  content.innerHTML = `
    <div class="event-badges-row">
      ${getEvidenceBadgeHTML(event.certainty)}
      ${getPrecisionBadgeHTML(event.datePrecision)}
      ${getLayerBadgeHTML(event.layer)}
    </div>
    <div class="event-meta event-meta-compact event-meta-grid-2x2">
      <div class="event-meta-item"><span class="event-meta-label">${t('time')}</span><span class="event-meta-value">${escapeHTML(getDisplayDate(event))}</span></div>
      <div class="event-meta-item"><span class="event-meta-label">${t('force')}</span><span class="event-meta-value"><span class="force-dot" style="background:${escapeAttr(force.color || '#777')}"></span>${escapeHTML(getSubjectName(force))}</span></div>
      <div class="event-meta-item"><span class="event-meta-label">${t('type')}</span><span class="event-meta-value"><span class="event-type-badge" style="background:${escapeAttr(force.color || '#757575')}">${escapeHTML(getTypeLabel(event.type))}</span></span></div>
      <div class="event-meta-item"><span class="event-meta-label">${t('place')}</span><span class="event-meta-value">${escapeHTML(getLocationName(event))}</span></div>
    </div>
    <div class="event-description">${escapeHTML(getEventDescription(event))}</div>
    ${event.poem && event.poem.line ? `<div class="poem-card">
      <div class="poem-line">${escapeHTML(event.poem.line || '')}</div>
      <div class="poem-title">${escapeHTML(event.poem.title || '')}</div>
      <div class="poem-text">${escapeHTML(event.poem.text || '')}</div>
    </div>` : ''}
    ${event.result || event.casualties ? `<div class="event-outcome">
      ${event.result ? `<div class="event-meta-item"><span class="event-meta-label">${t('result')}</span><span class="event-meta-value">${escapeHTML(event.result)}</span></div>` : ''}
      ${event.casualties ? `<div class="event-meta-item"><span class="event-meta-label">${t('casualties')}</span><span class="event-meta-value">${escapeHTML(event.casualties)}</span></div>` : ''}
    </div>` : ''}
    ${Array.isArray(event.participants) && event.participants.length ? `<div class="event-participants"><h4>${t('participants')}</h4><div class="participant-tags">${event.participants.map(p => `<span class="participant-tag clickable${highlightedPerson === p ? ' active' : ''}" data-person-hl="${escapeAttr(p)}" title="${currentLang === 'en' ? 'Click to highlight this person on the map' : '点击在地图上高亮该人物轨迹'}">${escapeHTML(p)}</span>`).join('')}</div></div>` : ''}
    ${renderEventSourcesHTML(event)}
    ${renderMapVariantHTML(event)}`;
  content.querySelectorAll('[data-person-hl]').forEach(tag => {
    tag.addEventListener('click', () => {
      const name = tag.dataset.personHl || '';
      highlightedPerson = highlightedPerson === name ? '' : name;
      updateFilterSummary();
      refreshAllMarkerIcons();
      updateEventPanel(event);
    });
  });
  document.getElementById('map-variant-toggle')?.addEventListener('click', () => {
    document.getElementById('map-variant-list')?.classList.toggle('hidden');
  });
  // 事件卡不再随每次渲染自动弹出（会盖住地图左上/海南方向）；用户点 marker 或“事件详情”才展开
  document.getElementById('event-panel-toggle')?.setAttribute('aria-expanded', 'false');
}
function getPopupHTML(event, force) {
  const firstSrc = (event.sourceIds || []).map(id => sourceById.get(id)?.title).filter(Boolean)[0] || '';
  const desc = getEventDescription(event);
  // Slice BEFORE escaping, otherwise a cut can split an entity (`&#039;`).
  const descHtml = `${escapeHTML(desc.slice(0, 105))}${desc.length > 105 ? '……' : ''}`;
  return `<div class="popup-card"><h4 style="color:${escapeAttr(force.isEnemy ? '#777' : (force.color || '#555'))}">${escapeHTML(getEventTitle(event))}</h4><p>${getEvidenceBadgeHTML(event.certainty)} ${escapeHTML(getDisplayDate(event))}｜${escapeHTML(getSubjectName(force))}｜${escapeHTML(getTypeLabel(event.type))}</p><p>${escapeHTML(getLocationName(event))}</p><p class="popup-desc">${descHtml}</p>${firstSrc ? `<p style="font-size:11px;color:#6e6658;margin-top:5px;">${currentLang === 'en' ? 'Source: ' : '出处：'}${escapeHTML(firstSrc)}</p>` : ''}</div>`;
}

function updateStats(activeDisplayedEvents = null, allDisplayedEvents = null) {
  if (!sortedEvents.length) return;
  if (!allDisplayedEvents) allDisplayedEvents = sortedEvents.slice(0, currentSortedIndex + 1);
  if (!activeDisplayedEvents) activeDisplayedEvents = allDisplayedEvents.filter(e => activeForces.has(e.forceId));
  const redDisplayed = allDisplayedEvents.filter(e => !getSubject(e.forceId)?.isEnemy);
  const redActive = activeDisplayedEvents.filter(e => !getSubject(e.forceId)?.isEnemy);
  const statsModel = marchData.statsModel || {};
  const startDate = new Date(statsModel.startDate || sortedEvents[0].date);
  const endDate = new Date(statsModel.endDate || sortedEvents[sortedEvents.length-1].date);
  const currentDate = new Date(sortedEvents[currentSortedIndex].date);
  const totalDays = Math.max(1, Math.round((endDate - startDate) / 86400000) + 1);
  const elapsedDays = Math.max(1, Math.round((currentDate - startDate) / 86400000) + 1);
  const progress = Math.max(0, Math.min(1, elapsedDays / totalDays));

  const joinedFromEvents = sumMetric(redDisplayed, 'redJoined');
  const joined = Math.min(statsModel.overallParticipantsApprox || 200000, Math.max(joinedFromEvents, Math.round((statsModel.overallParticipantsApprox || 200000) * progress * .72)));
  const knownLosses = sumMetric(redDisplayed, 'redLosses');
  const finalLoss = statsModel.overallLossesApprox || 150000;
  const losses = Math.min(finalLoss, Math.max(knownLosses, Math.round(finalLoss * Math.pow(progress, 1.18))));
  const enemyDefeated = sumMetric(redDisplayed, 'enemyDefeated');
  const victories = redDisplayed.filter(e => e.metrics?.victory || (['战役','战斗','突围'].includes(e.type) && /胜|捷|攻克|突破|歼|击退|打开|跳出/.test(`${e.title || ''}${e.result || ''}`))).length;
  const distance = estimateDistanceLi(redDisplayed, currentDate);

  setText('stat-joined', currentLang === 'zh' ? `${t('approx')}${formatWan(joined)}` : `~${formatNumber(joined)}`);
  setText('stat-loss', currentLang === 'zh' ? `${t('approx')}${formatWan(losses)}` : `~${formatNumber(losses)}`);
  setText('stat-victory', `${victories}`);
  setText('stat-enemy', enemyDefeated ? (currentLang === 'zh' ? `${t('approx')}${formatNumber(enemyDefeated)}` : `~${formatNumber(enemyDefeated)}`) : '—');
  setText('stat-distance', currentLang === 'zh' ? `${formatNumber(distance)}${t('li')}` : `${formatNumber(distance)} ${t('li')}`);
  setText('stat-duration', currentLang === 'zh' ? `${elapsedDays}${t('days')}` : `${elapsedDays} ${t('days')}`);
  setText('joined-label', t('joinedLabel')); setText('loss-label', t('lossLabel')); setText('victory-label', t('victoryLabel')); setText('enemy-label', t('enemyLabel')); setText('distance-label', t('distanceLabel')); setText('duration-label', t('durationLabel'));
  setText('stats-note', t('statsNote'));
}
function sumMetric(events, key) { return events.reduce((sum, e) => sum + Number(e.metrics?.[key] || 0), 0); }
function estimateDistanceLi(redDisplayed, currentDate) {
  const explicit = Math.max(0, ...redDisplayed.map(e => Number(e.metrics?.distanceLi || 0)));
  const centralStart = new Date('1934-10-10');
  const centralEnd = new Date('1935-10-19');
  const final = marchData.statsModel?.centralDistanceLi || 25000;
  if (currentDate >= centralEnd) return final;
  if (currentDate <= centralStart) return Math.max(0, explicit);
  const p = Math.max(0, Math.min(1, (currentDate - centralStart) / (centralEnd - centralStart)));
  return Math.max(explicit, Math.round(final * p));
}
function setText(id, value) { const el = document.getElementById(id); if (el) el.textContent = value; }

function getEventTitle(event) { return currentLang === 'en' ? (event.titleEn || TITLE_EN_FALLBACK[event.title] || event.title) : event.title; }
function getEventDescription(event) { return currentLang === 'en' ? (event.descriptionEn || event.description || '') : (event.description || ''); }
function getSubjectName(force) { if (!force) return ''; return currentLang === 'en' ? (force.shortNameEn || force.nameEn || force.shortName || force.name || force.id) : (force.shortName || force.name || force.id); }
function getLocationName(event) { if (currentLang !== 'en') return event.location?.name || ''; const cn = event.location?.name || ''; return event.location?.nameEn || LOCATION_EN_FALLBACK[cn] || cn; }
function getTypeLabel(type) { return currentLang === 'en' ? (TYPE_LABELS_EN[type] || type) : type; }
function getDisplayDate(event) { return currentLang === 'en' ? formatDateEn(event.date) : formatDateZh(event.date); }
function getSubject(id) { return subjectById.get(id); }
function groupBy(items, fn) { return items.reduce((acc, item) => { const key = fn(item); (acc[key] ||= []).push(item); return acc; }, {}); }
function sortEventAscending(a,b) { return new Date(a.date) - new Date(b.date) || Number(a.sequence || 0) - Number(b.sequence || 0) || (a._globalOrder || 0) - (b._globalOrder || 0); }
function formatDateZh(dateStr) { const d = parseDate(dateStr); return `${d.getFullYear()}年${d.getMonth()+1}月${d.getDate()}日`; }
function formatDateCompact(dateStr) { const d = parseDate(dateStr); return `${d.getFullYear()}-${d.getMonth()+1}-${d.getDate()}`; }
function formatDateEn(dateStr) { const d = parseDate(dateStr); return d.toLocaleDateString('en-US', { year:'numeric', month:'short', day:'numeric' }); }
function parseDate(dateStr) { const m = String(dateStr || '').match(/^(\d{4})-(\d{2})-(\d{2})$/); if (m) return new Date(Number(m[1]), Number(m[2])-1, Number(m[3])); return new Date(dateStr); }
function formatWan(n) { n = Math.round(Number(n) || 0); return n >= 10000 ? `${(n/10000).toFixed(n >= 100000 ? 0 : 1)}万` : formatNumber(n); }
function formatNumber(n) { return Math.round(Number(n) || 0).toLocaleString(currentLang === 'zh' ? 'zh-CN' : 'en-US'); }
function escapeHTML(value) { return String(value ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#039;'); }
function escapeAttr(value) { return escapeHTML(value).replaceAll('`','&#096;'); }
function hideLoading() { document.getElementById('loading')?.classList.add('hidden'); }
function showLoadingError(err) { const loading = document.getElementById('loading'); if (!loading) return; const en = currentLang === 'en'; loading.innerHTML = `<div class="loading-error"><h2>${en ? 'Failed to load data' : '数据加载失败'}</h2><p>${escapeHTML(err.message || err)}</p><p>${en ? 'Start the server from the project root with ' : '请使用项目根目录的 '}<code>start_server.bat</code>${en ? '.' : ' 启动。'}</p></div>`; }

/* ===== 烈士纪念设施图层（数据自主 GeoJSON，无外部 API key）===== */
let memorialLayer = null;
let memorialData = null;
let memorialVisible = false;

async function initMemorialLayer() {
  const btn = document.getElementById('memorial-toggle');
  if (!btn) return;
  try {
    const res = await fetch('data/memorial_sites.geojson', { cache: 'no-cache' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    memorialData = await res.json();
  } catch (err) {
    btn.disabled = true;
    btn.dataset.state = 'missing';
    btn.textContent = t('memorialMissing');
    return;
  }
  btn.addEventListener('click', ev => {
    ev.preventDefault();
    memorialVisible = !memorialVisible;
    btn.setAttribute('aria-pressed', String(memorialVisible));
    btn.classList.toggle('active', memorialVisible);
    if (memorialVisible) showMemorialLayer(); else hideMemorialLayer();
  });
}

function showMemorialLayer() {
  if (!map || !memorialData) return;
  if (memorialLayer) { hideMemorialLayer(); }
  memorialLayer = L.layerGroup().addTo(map);
  (memorialData.features || []).forEach(f => {
    const p = f.properties || {};
    const c = f.geometry?.coordinates || [];
    if (c.length < 2) return;
    const [lng, lat] = c;
    const marker = L.circleMarker([lat, lng], {
      radius: 6,
      color: '#7f1618',
      weight: 2,
      fillColor: '#bd2427',
      fillOpacity: 0.85
    });
    const name = currentLang === 'en' ? (p.nameEn || p.name) : p.name;
    const lines = [
      `<strong>${escapeHTML(name)}</strong>`,
      `<div class="memorial-pop-loc">${escapeHTML(p.location || '')}</div>`,
      `<div class="memorial-pop-meta">${escapeHTML(p.nationalList || '')} · ${escapeHTML(p.related || '')}</div>`,
      `<div class="memorial-pop-note">${escapeHTML(p.precision || '')}</div>`
    ];
    marker.bindPopup(lines.join(''), { maxWidth: 260 });
    marker.bindTooltip(escapeHTML(name), { direction: 'top', offset: [0, -6] });
    marker.addTo(memorialLayer);
  });
}

function hideMemorialLayer() {
  if (memorialLayer && map) { map.removeLayer(memorialLayer); memorialLayer = null; }
}

window.marchMap = {
  data: () => marchData,
  sortedEvents: () => sortedEvents,
  allEvents: () => allNormalizedEvents,
  scopeMode: () => scopeMode,
  evidenceMode: () => evidenceMode,
  setScope: mode => { scopeMode = mode; syncMapFilterButtons(); rebuildVisibleEvents(); renderCurrentState(false); },
  setEvidence: mode => { evidenceMode = mode; syncMapFilterButtons(); rebuildVisibleEvents(); renderCurrentState(false); },
  showEvent: index => { currentSortedIndex = Math.max(0, Math.min(sortedEvents.length - 1, Number(index) || 0)); renderCurrentState(true); },
  activeForces: () => [...activeForces],
  memorialSites: () => memorialData,
  gazetteer: () => gazetteer,
  searchPlaces: query => searchGazetteer(query),
  focusPlace: name => focusPlace(name)
};


