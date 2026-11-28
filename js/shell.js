/* ============================================================
   shell.js — 全站共享外壳行为
   导航当前态、减弱动效开关、iframe 嵌入模式、跳过链接。
   无框架、无全局污染，只在 DOMContentLoaded 后运行。
   ============================================================ */
(function () {
  'use strict';

  function currentPage() {
    var file = (window.location.pathname.split('/').pop() || 'museum.html').toLowerCase();
    if (!file || file === '' || file === 'index.html') return 'museum.html';
    return file;
  }

  function markNav() {
    var page = currentPage();
    document.querySelectorAll('.site-nav a[href]').forEach(function (a) {
      if (a.classList.contains('sn-brand')) return;
      var href = (a.getAttribute('href') || '').split(/[?#]/)[0].toLowerCase();
      if (href === page) a.setAttribute('aria-current', 'page');
    });
  }

  function applyMotion(reduced) {
    document.body.classList.toggle('reduce-motion', reduced);
    var btn = document.querySelector('[data-motion-toggle]');
    if (btn) btn.setAttribute('aria-pressed', String(reduced));
    try { window.localStorage.setItem('redmap-reduce-motion', reduced ? '1' : '0'); } catch (e) { /* 存储不可用时忽略 */ }
    document.dispatchEvent(new CustomEvent('redmap:motionchange', { detail: { reduced: reduced } }));
  }

  function initMotion() {
    var btn = document.querySelector('[data-motion-toggle]');
    var stored = null;
    try { stored = window.localStorage.getItem('redmap-reduce-motion'); } catch (e) { /* 忽略 */ }
    var prefers = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    var reduced = stored === null ? prefers : stored === '1';
    applyMotion(reduced);
    if (btn) {
      btn.addEventListener('click', function () {
        applyMotion(!document.body.classList.contains('reduce-motion'));
      });
    }
  }

  function initEmbed() {
    var qs = new URLSearchParams(window.location.search);
    if (qs.get('embed') !== '1') return;
    document.body.classList.add('is-embed');
    var nav = document.querySelector('.site-nav');
    var skip = document.querySelector('.skip-link');
    var extras = document.querySelectorAll('.museum-link, .admin-link');
    if (nav) nav.hidden = true;
    if (skip) skip.hidden = true;
    extras.forEach(function (el) { el.hidden = true; });
    document.body.style.paddingTop = '0';
    var container = document.getElementById('container');
    if (container) container.style.height = '100vh';
  }

  function initSkipLink() {
    var skip = document.querySelector('.skip-link');
    if (!skip) return;
    skip.addEventListener('click', function () {
      var target = document.querySelector(skip.getAttribute('href'));
      if (target && typeof target.focus === 'function') {
        target.setAttribute('tabindex', '-1');
        target.focus({ preventScroll: false });
      }
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    initEmbed();
    markNav();
    initMotion();
    initSkipLink();
  });
})();
