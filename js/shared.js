/**
 * 红飘带项目 · 页面共享的纯工具
 * - 无 DOM 状态、无网络请求，只做字符串/格式化/链接安全判断。
 * - 由各页面在自身脚本之前加载，避免 app/museum/admin/explore 各写一份转义逻辑。
 */
(function (global) {
  'use strict';

  function escapeHTML(value) {
    return String(value ?? '')
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;')
      .replaceAll("'", '&#039;');
  }

  function escapeAttr(value) {
    return escapeHTML(value).replaceAll('`', '&#096;');
  }

  function setText(id, value) {
    const el = global.document?.getElementById(id);
    if (el) el.textContent = value;
  }

  /* sources.csv / visual_assets.csv 有机器填充字段；非 http(s) 链接不得变成可点击 href。 */
  function safeHref(value) {
    const raw = String(value || '').trim();
    return /^https?:\/\//i.test(raw) ? raw : '';
  }

  function formatNumber(value, locale = 'zh-CN') {
    return Number(value || 0).toLocaleString(locale);
  }

  global.RedMap = Object.freeze({
    escapeHTML,
    escapeAttr,
    setText,
    safeHref,
    formatNumber
  });
})(typeof window !== 'undefined' ? window : globalThis);
