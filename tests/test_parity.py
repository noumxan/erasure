"""Shared fixtures: the web app's JS engine is tested against the same file (web/core.test.mjs)."""

import json
import unittest
from pathlib import Path

from erasure.audit import audit_reply, score

CASES = json.loads((Path(__file__).parent / "fixtures" / "audit_cases.json").read_text())


class AuditFixtureTest(unittest.TestCase):
    def test_cases(self):
        for case in CASES:
            with self.subTest(case["name"]):
                findings = audit_reply(case["reply"])
                got = {f.rule: f.severity for f in findings}
                for rule, severity in case["expected"].items():
                    self.assertEqual(got.get(rule), severity, f"{case['name']}: {rule}")
                self.assertEqual(score(findings), case["score"])


if __name__ == "__main__":
    unittest.main()
