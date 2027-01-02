import unittest
from audit_overnight_universe import calendar_window, check_symbol


class CalendarBoundaryTests(unittest.TestCase):
    def test_only_saved_requested_share_class_alias_is_accepted(self):
        entry = {'url': 'https://query1.finance.yahoo.com/v8/finance/chart/BRK-B?range=20y'}
        check_symbol('BRK.B', 'BRK-B', entry)
        with self.assertRaises(ValueError):
            check_symbol('BRK.B', 'BRK-A', entry)
        with self.assertRaises(ValueError):
            check_symbol('BRK.B', 'BRK-B', {'url': entry['url'].replace('BRK-B', 'BRK-A')})

    def test_missing_session_blocks_a_numerically_valid_window(self):
        panel = [dict(day=d, usable=True, overnight=.01, intraday=0,
                      positiveOvernightDayReversal=False, naivePositiveOvernightDayReversal=False)
                 for d in ('2020-01-02', '2020-01-06', '2020-01-07')]
        calendar = ['2020-01-02', '2020-01-03', '2020-01-06', '2020-01-07']
        result = calendar_window(panel, calendar, '2020-01-08', 2)
        self.assertTrue(result['usable'])
        self.assertFalse(result['safeUsable'])

    def test_url_encoded_index_identity(self):
        check_symbol('^VIX', '^VIX', {'url': 'https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX?range=20y'})

    def test_origin_session_is_excluded_from_alignment(self):
        days = ['2020-01-02', '2020-01-03', '2020-01-06']
        panel = [dict(day=d, usable=True, overnight=.01, intraday=0,
                      positiveOvernightDayReversal=False, naivePositiveOvernightDayReversal=False) for d in days]
        result = calendar_window(panel, days, '2020-01-06', 1)
        self.assertTrue(result['safeUsable'])
        self.assertEqual(result['through'], '2020-01-03')


if __name__ == '__main__':
    unittest.main()
