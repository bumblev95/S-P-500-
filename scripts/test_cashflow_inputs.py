"""Research-only data boundaries; fixtures are not empirical evidence."""
import unittest
from audit_cashflow_inputs import normalize, quarter, clock_status

P=dict(taxonomy='us-gaap',tag='NetCashProvidedByUsedInOperatingActivities',unit='USD',
       forms=['10-Q','10-K'],durationDays=[60,400],quarterDays=[60,120],freshnessDays=200)


def fact(start,end,filed,acc,value):
    return dict(start=start,end=end,filed=filed,accession=acc,form='10-Q',value=value)


class InputBoundaries(unittest.TestCase):
    def test_cross_accession_is_flagged_not_silently_same_clock(self):
        facts=[fact('2024-01-01','2024-03-31','2024-05-01','a',10),
               fact('2024-01-01','2024-06-30','2024-08-01','b',25)]
        self.assertIsNone(quarter(facts,'2024-08-02','A',P))
        q=quarter(facts,'2024-08-02','B',P)
        self.assertEqual(q['value'],15)
        self.assertTrue(q['mixedAccessions'])

    def test_same_day_and_future_filing_excluded(self):
        facts=[fact('2024-01-01','2024-03-31','2024-05-01','a',10)]
        self.assertIsNone(quarter(facts,'2024-05-01','A',P))
        self.assertEqual(quarter(facts,'2024-05-02','A',P)['value'],10)

    def test_later_revision_cannot_change_earlier_result(self):
        facts=[fact('2024-01-01','2024-03-31','2024-05-01','a',10)]
        original=quarter(facts,'2024-05-02','B',P)
        facts.append(fact('2024-01-01','2024-03-31','2024-06-01','c',999))
        self.assertEqual(quarter(facts,'2024-05-02','B',P),original)

    def test_zero_cashflow_is_not_missing(self):
        q=quarter([fact('2024-01-01','2024-03-31','2024-05-01','a',0)],'2024-05-02','A',P)
        self.assertEqual(q['value'],0)

    def test_conflicting_same_identity_excluded_independent_of_order(self):
        rows=[dict(start='2024-01-01',end='2024-03-31',filed='2024-05-01',accn='a',form='10-Q',val=x) for x in [10,11]]
        doc={'facts':{'us-gaap':{P['tag']:{'units':{'USD':rows}}}}}
        facts,conflicts=normalize(doc,P)
        self.assertEqual(facts,[])
        self.assertEqual(len(conflicts),1)
        rows.reverse()
        self.assertEqual(normalize(doc,P),(facts,conflicts))

    def test_filing_date_does_not_invent_acceptance_time(self):
        q=dict(evidence=[fact('2024-01-01','2024-03-31','2024-05-01','a',10)])
        self.assertEqual(clock_status(1,q,{},'2024-05-02'),'missing_acceptance')
        self.assertEqual(clock_status(1,q,{(1,'a'):'2024-05-02T14:00:00Z'},'2024-05-02'),'not_before_origin')
        self.assertEqual(clock_status(1,q,{(1,'a'):'2024-05-01T20:00:00Z'},'2024-05-02'),'verified_clock_only')


if __name__=='__main__':unittest.main()
