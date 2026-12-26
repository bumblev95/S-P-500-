import unittest
from datetime import datetime, timezone
from audit_overnight_inputs import pairs, window


def chart(opens, closes, adjusted):
    return {'timestamp': [datetime(2020, 1, day, 21, tzinfo=timezone.utc).timestamp()
                          for day in range(1, len(opens) + 1)],
            'indicators': {'quote': [{'open': opens, 'close': closes}],
                           'adjclose': [{'adjclose': adjusted}]}}


class InputBoundaryTests(unittest.TestCase):
    def test_adjustment_changes_overnight_sign_while_preserving_identity(self):
        result = pairs(chart([100, 99.5], [100, 100], [99, 100]))[1]
        self.assertLess(result['rawOvernight'], 0)
        self.assertGreater(result['overnight'], 0)
        self.assertLess(result['identityError'], 1e-12)

    def test_missing_bar_blocks_both_adjacent_pairs(self):
        data = pairs(chart([100, None, 101, 102], [100, 100, 101, 102], [100, 100, 101, 102]))
        self.assertFalse(data[1]['usable'])
        self.assertFalse(data[2]['usable'])
        self.assertTrue(data[3]['usable'])
        self.assertFalse(window(data, '2020-01-05', 3)['usable'])

    def test_excludes_origin_and_future_rows(self):
        rows = pairs(chart([100, 101, 102], [100, 101, 102], [100, 101, 102]))
        self.assertEqual(window(rows, '2020-01-03', 1)['through'], '2020-01-02')
        self.assertFalse(window(rows, '2020-01-02', 1)['usable'])

    def test_rejects_duplicate_session_or_bad_lengths(self):
        data = chart([100, 101], [100, 101], [100, 101])
        data['timestamp'][1] = data['timestamp'][0]
        with self.assertRaises(ValueError):
            pairs(data)
        with self.assertRaises(ValueError):
            pairs(chart([100, 101], [100], [100, 101]))


if __name__ == '__main__':
    unittest.main()
