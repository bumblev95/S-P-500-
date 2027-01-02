import unittest
from audit_prospective_target_coverage import coverage

class CohortCoverageTests(unittest.TestCase):
    def issue(self):
        return dict(origin='2026-11-25', targetDate='2026-12-28',
                    cohort={'symbols': ['A', 'B'], 'n': 2}, rows=[{'symbol': s} for s in ['A', 'B']])

    def test_missing_target_blocks_entire_cohort_scores(self):
        r = coverage(self.issue(), {'stocks': {'A': {'asOf': '2026-12-28', 'price': 10}}})
        self.assertEqual(r['available'], 1)
        self.assertFalse(r['targetCohortComplete'])
        self.assertIsNone(r['cohortMetrics'])
        self.assertFalse(r['scoresWritten'])

    def test_wrong_day_or_invalid_price_is_unavailable(self):
        r = coverage(self.issue(), {'stocks': {'A': {'asOf': '2026-12-29', 'price': 10},
                                               'B': {'asOf': '2026-12-28', 'price': 0}}})
        self.assertEqual(r['unavailable'], {'A': 'wrong_date', 'B': 'invalid_price'})

    def test_duplicate_symbols_rejected(self):
        issue = self.issue()
        issue['cohort']['symbols'] = ['A', 'A']
        with self.assertRaises(ValueError):
            coverage(issue, {})

if __name__ == '__main__':
    unittest.main()
