# -*- coding: utf-8 -*-
"""Frontend helper/module regression tests (no browser, no network).

The shared modules are plain browser IIFEs; run them in a Node vm context so
their pure rules can be tested without starting the static site.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")

PROBE = r"""
const fs = require('fs');
const vm = require('vm');
const ctx = { window: {} };
ctx.globalThis = ctx;
for (const file of ['js/shared.js', 'js/map-state.js']) {
  vm.runInNewContext(fs.readFileSync(file, 'utf8'), ctx, { filename: file });
}
const R = ctx.window.RedMap;
const S = ctx.window.RedMapState;
const highSpark = { layer: 'spark_march', forceId: 'spark_qiongya', certainty: 'high' };
const relaxCases = [
  [highSpark, 'core', 'verified'],
  [{ layer: 'spark_march', forceId: 'spark_other', certainty: 'high' }, 'core', 'verified'],
  [{ layer: 'spark_march', forceId: 'spark_other', certainty: 'low' }, 'core', 'high'],
  [{ layer: 'march', certainty: 'medium' }, 'core', 'high'],
  [{ layer: 'march', certainty: 'low' }, 'core', 'verified'],
  [{ layer: 'march', certainty: 'low' }, 'all', 'all'],
  [{ layer: 'march', certainty: 'high' }, 'core', 'high'],
];
console.log(JSON.stringify({
  escaped: R.escapeHTML('<a href="x">&'),
  attr: R.escapeAttr('`'),
  safeHrefBad: R.safeHref('javascript:alert(1)'),
  safeHrefGood: R.safeHref(' https://example.org/x '),
  number: R.formatNumber(1234567, 'en-US'),
  core: [
    S.isInCoreScope({ layer: 'march' }),
    S.isInCoreScope(highSpark),
    S.isInCoreScope({ layer: 'spark_march', forceId: 'spark_other' }),
    S.isInCoreScope({ layer: 'other' }),
    S.isCoreSparkForce('red_west_route'),
    S.isCoreSparkForce('spark_other'),
  ],
  relax: relaxCases.map(([event, scope, evidence]) => S.relaxFiltersForEvent(event, scope, evidence)),
  passes: [
    S.eventPassesFilters(highSpark, 'core', 'verified'),
    S.eventPassesFilters({ layer: 'spark_march', forceId: 'spark_other', certainty: 'high' }, 'core', 'verified'),
    S.eventPassesFilters({ layer: 'march', certainty: 'low' }, 'core', 'verified'),
    S.eventPassesFilters({ layer: 'march', certainty: 'medium' }, 'core', 'high'),
    S.eventPassesFilters({ layer: 'march', certainty: 'LOW' }, 'core', 'verified'),
    S.eventPassesFilters({ layer: 'march', certainty: 'low' }, 'core', 'all'),
  ],
}));
"""


@unittest.skipUnless(NODE, "node is not available")
class SharedModuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        completed = subprocess.run(
            [NODE, "-e", PROBE],
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
        )
        if completed.returncode:
            raise AssertionError(completed.stderr.strip() or "node probe failed")
        cls.data = json.loads(completed.stdout.strip().splitlines()[-1])

    def test_shared_escaping_and_link_rules(self) -> None:
        self.assertEqual(self.data["escaped"], "&lt;a href=&quot;x&quot;&gt;&amp;")
        self.assertEqual(self.data["attr"], "&#096;")
        self.assertEqual(self.data["safeHrefBad"], "")
        self.assertEqual(self.data["safeHrefGood"], "https://example.org/x")
        self.assertEqual(self.data["number"], "1,234,567")

    def test_core_scope_has_one_definition(self) -> None:
        self.assertEqual(self.data["core"], [True, True, False, False, True, False])

    def test_relax_filters_is_consistent_across_entry_points(self) -> None:
        self.assertEqual(self.data["relax"], [
            {"scopeMode": "core", "evidenceMode": "verified", "changed": False},
            {"scopeMode": "all", "evidenceMode": "verified", "changed": True},
            {"scopeMode": "all", "evidenceMode": "all", "changed": True},
            {"scopeMode": "core", "evidenceMode": "verified", "changed": True},
            {"scopeMode": "core", "evidenceMode": "all", "changed": True},
            {"scopeMode": "all", "evidenceMode": "all", "changed": False},
            {"scopeMode": "core", "evidenceMode": "high", "changed": False},
        ])

    def test_event_filter_uses_normalized_certainty(self) -> None:
        self.assertEqual(self.data["passes"], [True, False, False, False, False, True])


class ScriptWiringTests(unittest.TestCase):
    def test_shared_helpers_load_before_their_consumers(self) -> None:
        cases = {
            "map.html": ["js/shared.js", "js/map-state.js", "js/app.js"],
            "museum.html": ["js/shared.js", "js/museum.js"],
            "explore.html": ["js/shared.js", "js/explore.js"],
            "admin/index.html": ["../js/shared.js", "admin.js"],
        }
        for page, scripts in cases.items():
            html = (ROOT / page).read_text(encoding="utf-8")
            positions = [html.index(script) for script in scripts]
            self.assertEqual(positions, sorted(positions), page)


if __name__ == "__main__":
    unittest.main()
