import unittest
from datetime import date, timedelta

from research_vix_regime import blend_weight, distribution, features, panels, predict, vix_states


class VixResearchTests(unittest.TestCase):
    def test_state_needs_252_prior_values_and_excludes_current_from_reference(self):
        start = date(2020, 1, 1)
        dates = [str(start + timedelta(i)) for i in range(254)]
        raw = 'session,close\n' + ''.join(
            f'{d},{value}\n' for d, value in zip(dates, [17] * 252 + [42, 17]))
        states = vix_states(raw.encode())
        self.assertNotIn(dates[251], states)
        self.assertEqual(states[dates[252]]['priorMedian'], 17)
        self.assertEqual(states[dates[252]]['referenceThrough'], dates[251])
        self.assertEqual(states[dates[252]]['state'], 'high')
        self.assertEqual(states[dates[253]]['state'], 'low')

    def test_missing_vix_session_is_not_forward_filled(self):
        row = dict(symbol='A', origin='2020-10-05')
        feature = dict(symbol='A', origin=row['origin'], marketThrough='2020-10-02',
                       ownThrough='2020-10-02', sectorThrough=None,
                       residualThrough='2020-10-02', usable=True,
                       relative=[0] * 6 + [1.0], absolute=[0, .02])
        result = features(row, feature, {'2020-10-01': {'state': 'high'}})
        self.assertIsNone(result['cell'])
        self.assertEqual(result['betaGroup'], 'high')
        with self.assertRaisesRegex(ValueError, 'reaches origin'):
            features(row, {**feature, 'residualThrough': row['origin']}, {})

    def test_distribution_equal_date_weights_and_minimum_dates(self):
        history = [dict(origin='2017-01-01', targetDate='2017-06-01', y=.8)] * 30
        history += [dict(origin='2018-01-01', targetDate='2018-06-01', y=1.15),
                    dict(origin='2019-01-01', targetDate='2019-06-01', y=1.3)]
        self.assertIsNone(distribution(history[:-1]))
        result = distribution(history)
        self.assertEqual(result['value'], 1.15)
        self.assertEqual(result['argmax'], 1)
        self.assertAlmostEqual(sum(result['mass']), 1)

    def test_rejects_multiple_share_classes_for_same_cik_and_overlap(self):
        members = {'A': {'cik': '0001'}, 'B': {'cik': '1'}}
        rows = [dict(symbol='A', origin='2017-01-01', targetDate='2017-10-01'),
                dict(symbol='B', origin='2017-01-01', targetDate='2017-11-01')]
        with self.assertRaisesRegex(ValueError, 'Duplicate CIK'):
            panels(rows, members)
        rows[1]['origin'] = '2017-10-01'
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            panels(rows, members)

    def test_stacking_rejects_same_day_outcome_and_requires_exact_cell_dates(self):
        r = dict(exactCell=True, y=.8, methods={'priceOnly': {'value': 1},
                                                'vixExpert': {'value': .8}})
        history = {day: [{**r, 'origin': day, 'exactCell': day != '2020'}]
                   for day in ('2017', '2018', '2019', '2020')}
        through = {'2017': '2018', '2018': '2019', '2019': '2020', '2020': '2021'}
        self.assertEqual(blend_weight(history, through, '2020')['status'], 'priceOnly_fallback')
        settings = blend_weight(history, through, '2022')
        self.assertEqual(settings['origins'], ['2017', '2018', '2019'])
        self.assertEqual(settings['weight'], 1)

    def test_route_uses_argmax_and_retains_numeric_sign(self):
        row = dict(origin='2017-01-01', targetDate='2017-06-01', symbol='A', y=.8,
                   regime='bear', state='high', beta=1.2, betaDate='2016-12-30',
                   vixDate='2016-12-30', betaGroup='high', cell='high/high',
                   priceOnly=1.1, trendLog126=None)
        models = {'pooled': {'value': 1.1, 'argmax': 1},
                  'high/high': {'value': 1.01, 'argmax': -1}}
        result = predict(row, models, 126, (.5, 2), {'weight': 0})
        self.assertTrue(result['routed'])
        self.assertEqual(result['methods']['riskRoute']['direction'], 0)
        result = predict(row, {'pooled': models['high/high']}, 126, (.5, 2), {'weight': 0})
        self.assertFalse(result['routed'])
        self.assertEqual(result['methods']['riskRoute']['value'], 1.1)


if __name__ == '__main__':
    unittest.main()
