"""Causal scale construction and explicit fallback tests."""
import unittest
from research_volatility_scale import scales, fit_scaled


class VolatilityScaling(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(symbol='A',origin='2020-01-03',y=1.1),dict(symbol='B',origin='2020-01-03',y=.9)]
        self.members={'A':{'cik':1},'B':{'cik':2}}
        self.features={s+'|2020-01-03':dict(usable=True,ownThrough='2020-01-02',marketThrough='2020-01-02',residualThrough='2020-01-02',sectorThrough=None,absolute=[0,0,0,v]) for s,v in [('A',.2),('B',.4)]}

    def test_known_scale_ignores_future_return(self):
        original=scales(self.rows,self.features,self.members)
        self.rows[0]['y']=999
        self.assertEqual(scales(self.rows,self.features,self.members),original)
        self.assertAlmostEqual(original['2020-01-03']['scale'],.3)

    def test_duplicate_share_class_rejected(self):
        self.members['B']['cik']=1
        with self.assertRaises(ValueError):scales(self.rows,self.features,self.members)

    def test_future_feature_rejected(self):
        self.features['A|2020-01-03']['ownThrough']='2020-01-03'
        with self.assertRaises(ValueError):scales(self.rows,self.features,self.members)

    def test_insufficient_scale_coverage_is_not_imputed(self):
        for f in self.features.values():f['usable']=False
        self.assertIsNone(scales(self.rows,self.features,self.members)['2020-01-03']['scale'])

    def test_missing_scale_falls_back_and_retains_row(self):
        test=[dict(symbol='A',origin='2020-01-03',priceOnly=1.03)]
        values,info=fit_scaled([],test,self.features,{'2020-01-03':{'scale':None}}, {})
        self.assertEqual(list(values),[1.03])
        self.assertEqual(info['fallbackRows'],1)


if __name__=='__main__':unittest.main()
