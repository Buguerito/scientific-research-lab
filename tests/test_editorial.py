from unittest import TestCase

from examples.editorial_report import classify
from examples.editorial_trial import CASES, instructions, score


class EditorialTests(TestCase):
    def test_score(self):
        result = score([dict(answer=dict(labels="EEuv"), task=1, seconds=1,
                             usage=dict(input_tokens=700, output_tokens=300,
                                        cached_input_tokens=500), within_budget=True)])
        self.assertEqual(result["tp"], 1)
        self.assertEqual(result["fp"], 1)
        self.assertEqual(result["fn"], 1)
        self.assertEqual(result["confident_wrong"], 1)
        self.assertEqual(result["abstain"], 1)
        self.assertEqual(result["per_million"], 1000)

    def test_gate(self):
        a = dict(confident_wrong=1, precision=0.8, sensitivity=0.8,
                 per_million=20, within_budget=True)
        self.assertEqual(classify(a, a), "no_improvement")
        self.assertEqual(classify(a, dict(a, sensitivity=0.9)), "requires_independent_quality_checks")
        self.assertEqual(classify(a, dict(a, per_million=22)), "requires_independent_quality_checks")
        self.assertEqual(classify(a, dict(a, per_million=30, confident_wrong=2)), "regression")
        self.assertEqual(classify(a, dict(a, within_budget=False)), "inconclusive")

    def test_isolation(self):
        for group in "ABCD":
            content = instructions(group)
            self.assertEqual("name: lab-figure-audit" in content, group in "BD")
            self.assertEqual("name: lab-writing-audit" in content, group in "CD")
            for _, key in CASES:
                self.assertNotIn(key, content)
