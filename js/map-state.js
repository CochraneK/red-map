/**
 * 红飘带项目 · 地图筛选规则（纯函数）
 * - 默认“核心长征”范围 = 主线 march + 四支指定的 spark_march 纵队。
 * - 深链/地名跳转需要放宽筛选时，统一调用 relaxFiltersForEvent，避免三条路径各写一份。
 * - 不读 DOM、不读全局状态；调用方负责写回 scopeMode / evidenceMode。
 */
(function (global) {
  'use strict';

  const CORE_SPARK_FORCE_IDS = Object.freeze([
    'red_west_route',
    'spark_qiongya',
    'spark_dongbei',
    'spark_dongjiang'
  ]);
  const CORE_SPARK_FORCES = new Set(CORE_SPARK_FORCE_IDS);

  function isCoreSparkForce(forceId) {
    return CORE_SPARK_FORCES.has(forceId);
  }

  function isInCoreScope(event) {
    const layer = event?.layer || 'march';
    return layer === 'march' || (layer === 'spark_march' && isCoreSparkForce(event.forceId));
  }

  function eventPassesFilters(event, scopeMode, evidenceMode) {
    if (scopeMode === 'core' && !isInCoreScope(event)) return false;
    const cert = String(event?.certainty || 'medium').toLowerCase();
    if (evidenceMode === 'high' && cert !== 'high') return false;
    if (evidenceMode === 'verified' && cert === 'low') return false;
    return true;
  }

  function relaxFiltersForEvent(event, scopeMode, evidenceMode) {
    let nextScope = scopeMode;
    let nextEvidence = evidenceMode;
    const cert = String(event?.certainty || 'medium').toLowerCase();

    if (nextScope === 'core' && !isInCoreScope(event)) nextScope = 'all';
    if (nextEvidence === 'high' && cert !== 'high') {
      nextEvidence = cert === 'low' ? 'all' : 'verified';
    } else if (nextEvidence === 'verified' && cert === 'low') {
      nextEvidence = 'all';
    }

    return {
      scopeMode: nextScope,
      evidenceMode: nextEvidence,
      changed: nextScope !== scopeMode || nextEvidence !== evidenceMode
    };
  }

  global.RedMapState = Object.freeze({
    isCoreSparkForce,
    isInCoreScope,
    eventPassesFilters,
    relaxFiltersForEvent
  });
})(typeof window !== 'undefined' ? window : globalThis);
