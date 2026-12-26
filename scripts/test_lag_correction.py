"""Boundary tests for research-only use of matured errors."""
import unittest
from research_lag_correction import eligible, correction


class CausalBoundaries(unittest.TestCase):
    def test_same_day_outcome_not_available(self):
        rows=[dict(origin='2025-01-01',targetDate='2025-06-01',y=99),
              dict(origin='2024-01-01',targetDate='2025-05-31',y=2)]
        self.assertEqual(eligible(rows,'2025-06-01'),[rows[1]])

    def test_future_target_mutation_cannot_change_history(self):
        row=dict(origin='2025-01-01',targetDate='2025-07-01',y=1)
        self.assertEqual(eligible([row],'2025-06-01'),[])
        row['y']=10000
        self.assertEqual(eligible([row],'2025-06-01'),[])

    def test_expiry_and_fixed_coefficient(self):
        prior=dict(targetDate='2025-05-01',y=.8,methods={'relative_half':{'value':1.}})
        protocol=dict(coefficient=.5,maxErrorAgeCalendarDays=30)
        value,status=correction(prior,'2025-05-31',protocol)
        self.assertAlmostEqual(value,-.1)
        self.assertEqual(status,'used')
        self.assertEqual(correction(prior,'2025-06-01',protocol),(0.,'stale'))

    def test_missing_fallback_retained(self):
        self.assertEqual(correction(None,'2025-06-01',{}),(0.,'missing'))


if __name__=='__main__':
    unittest.main()
