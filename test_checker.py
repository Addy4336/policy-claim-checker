import unittest

from checker import DEMO_ANSWERS, DEMO_POLICY, check


class CheckerTests(unittest.TestCase):
    def test_demo_claims_and_verbatim_evidence(self):
        expected = {
            "Supported": [("supported", 2)],
            "Unsupported": [("insufficient_evidence", None)],
            "Mixed": [("supported", 1), ("contradicted", 2)],
        }
        for case, rows in expected.items():
            with self.subTest(case=case):
                findings = check(DEMO_POLICY, DEMO_ANSWERS[case])
                self.assertEqual([f.verdict for f in findings], [v for v, _ in rows])
                for finding, (_, line) in zip(findings, rows):
                    self.assertIn(finding.claim, DEMO_ANSWERS[case])
                    expected_quotes = [(line, DEMO_POLICY.splitlines()[line - 1])] if line else []
                    self.assertEqual([(e.line, e.quote) for e in finding.evidence], expected_quotes)

    def test_policy_changes_and_near_misses(self):
        claim = "The shop pays the handling fee."
        first = "The customer pays the handling fee."
        second = "The handling fee is paid by the shop."
        cases = [
            (first, claim, "contradicted"),
            (second, claim, "supported"),
            (first + "\n" + second, claim, "insufficient_evidence"),
            ("The shop pays the delivery fee.", claim, "insufficient_evidence"),
            ("The shop sometimes pays the handling fee.", claim, "insufficient_evidence"),
            (DEMO_POLICY, "Kits can be returned within 30 days of delivery.", "insufficient_evidence"),
            (DEMO_POLICY, "Unopened kits can be returned within 90 days of delivery.", "insufficient_evidence"),
            (DEMO_POLICY, "The customer never pays return postage.", "insufficient_evidence"),
            (DEMO_POLICY, "If delivery is late, you can cancel and the shop pays return postage.",
             "insufficient_evidence"),
        ]
        for reference, answer, verdict in cases:
            with self.subTest(reference=reference, answer=answer):
                self.assertEqual([f.verdict for f in check(reference, answer)], [verdict])


if __name__ == "__main__":
    unittest.main()
