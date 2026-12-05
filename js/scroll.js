/* scroll.js — 长卷的轻量交互：进度轨、章节淡入、名字墙。无 WebGL。 */
(function () {
  'use strict';

  function buildProgressRail() {
    if (document.querySelector('.progress-rail')) return;
    var rail = document.createElement('div');
    rail.className = 'progress-rail';
    rail.setAttribute('aria-hidden', 'true');
    rail.appendChild(document.createElement('i'));
    document.body.appendChild(rail);
  }

  function updateProgress() {
    var bar = document.querySelector('.progress-rail > i');
    if (!bar) return;
    var h = document.documentElement;
    var max = h.scrollHeight - h.clientHeight;
    var pct = max > 0 ? (h.scrollTop / max) * 100 : 0;
    bar.style.height = pct + '%';
  }

  function observeChapters() {
    var chapters = document.querySelectorAll('.chapter');
    if (!('IntersectionObserver' in window)) {
      chapters.forEach(function (c) { c.classList.add('is-visible'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) {
          e.target.classList.add('is-visible');
          io.unobserve(e.target);
        }
      });
    }, { threshold: 0.22, rootMargin: '0px 0px -8% 0px' });
    chapters.forEach(function (c) { io.observe(c); });
  }

  function buildNamesWall() {
    var grid = document.getElementById('names-grid');
    if (!grid) return;
    // 策展名单：与 persons.csv 大部分重合，个别只上墙、不建档案（如西路军妇女团）。
    // 姓名以 data_edit/persons.csv 为准；改名前先核对人物表。
    var names = [
      '陈树湘', '邓萍', '杨靖宇', '刘志丹', '谢子长', '贺捷生', '小叶丹', '董振堂',
      '杨克明', '毕士梯', '方志敏', '寻淮洲', '瞿秋白', '蔡畅', '康克清', '徐特立', '谢觉哉',
      '吴富莲', '王泉媛', '华全双', '李开芬', '周保中', '冯白驹', '曾生', '赵一曼'
    ];
    var cols = 5;
    names.forEach(function (n, i) {
      var t = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      var x = 40 + (i % cols) * 168;
      var y = 120 + Math.floor(i / cols) * 100;
      t.setAttribute('x', String(x));
      t.setAttribute('y', String(y));
      t.setAttribute('font-size', '24');
      t.setAttribute('letter-spacing', '2');
      t.textContent = n;
      grid.appendChild(t);
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    buildProgressRail();
    buildNamesWall();
    observeChapters();
    updateProgress();
    window.addEventListener('scroll', updateProgress, { passive: true });
    window.addEventListener('resize', updateProgress, { passive: true });
  });
})();
