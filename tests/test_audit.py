import unittest

from erasure.audit import audit_reply, score


def by_rule(findings):
    return {f.rule: f for f in findings}


GOOD_REPLY = (
    "Thank you for your request. Your personal data has been permanently deleted from our systems. "
    "Copies in our backups are overwritten within 30 days. "
    "We have notified our processors and third parties of your request. "
    "We retain your invoices for 6 years to meet our legal obligation to HMRC."
)

VAGUE_REPLY = (
    "We have received your request and your data will be deleted. "
    "Some information may remain in backups. "
    "We may retain certain data where we have legitimate interests."
)

REFUSAL_REPLY = (
    "Before we can proceed please send a copy of your passport. We are unable to comply with this request at this time."
)


class AuditTest(unittest.TestCase):
    def test_good_reply_scores_full(self):
        findings = by_rule(audit_reply(GOOD_REPLY))
        self.assertEqual(findings["deletion_confirmed"].severity, "ok")
        self.assertEqual(findings["backups"].severity, "ok")
        self.assertEqual(findings["third_parties"].severity, "ok")
        self.assertEqual(findings["retention"].severity, "ok")
        self.assertEqual(score(list(findings.values())), 100)

    def test_vague_reply_raises_warnings(self):
        findings = by_rule(audit_reply(VAGUE_REPLY))
        self.assertEqual(findings["deletion_confirmed"].severity, "warn")
        self.assertEqual(findings["backups"].severity, "warn")
        self.assertEqual(findings["retention"].severity, "warn")
        self.assertIn("retention period", findings["retention"].message)
        self.assertEqual(findings["third_parties"].severity, "missing")

    def test_refusal_without_ico(self):
        findings = by_rule(audit_reply(REFUSAL_REPLY))
        self.assertEqual(findings["refusal"].severity, "missing")
        self.assertEqual(findings["identity_check"].severity, "warn")
        self.assertIn("passport", findings["identity_check"].evidence)

    def test_findings_sorted_worst_first(self):
        severities = [f.severity for f in audit_reply(VAGUE_REPLY)]
        order = {"missing": 0, "warn": 1, "ok": 2}
        self.assertEqual(severities, sorted(severities, key=order.get))

    def test_empty_reply(self):
        findings = by_rule(audit_reply(""))
        self.assertEqual(findings["deletion_confirmed"].severity, "missing")
        self.assertEqual(score(list(findings.values())), 0)


if __name__ == "__main__":
    unittest.main()
