import unittest
from insider_intent import intent, xml_url, qualify

URL='https://www.sec.gov/Archives/edgar/data/1234/000000000000000001/xslF345X06/form4.xml'
DAY='2026-12-14'
ROW=[DAY,'Sale','100',URL]
def tx(shares='100', note='', code='S'):
    return f'''<nonDerivativeTransaction>
    <transactionDate><value>{DAY}</value></transactionDate>
    <transactionCoding><transactionCode>{code}</transactionCode><equitySwapInvolved>0</equitySwapInvolved>{'<footnoteId id="'+note+'"/>' if note else ''}</transactionCoding>
    <transactionAmounts><transactionShares><value>{shares}</value></transactionShares><transactionAcquiredDisposedCode><value>{'A' if code=='P' else 'D'}</value></transactionAcquiredDisposedCode></transactionAmounts>
    </nonDerivativeTransaction>'''
def form(flag='0',rows=None,notes=''):
    return f'''<ownershipDocument><documentType>4</documentType><issuer><issuerTradingSymbol>NVDA</issuerTradingSymbol></issuer>
    <aff10b5One>{flag}</aff10b5One><nonDerivativeTable>{tx() if rows is None else rows}</nonDerivativeTable><footnotes>{notes}</footnotes></ownershipDocument>'''
class IntentTest(unittest.TestCase):
    def test_open_market(self):
        self.assertEqual(intent(form(),'NVDA',ROW),'open_market')
    def test_planned(self):
        note='<footnote id="F1">The reported transaction was effected pursuant to Rule 10b5-1.</footnote>'
        self.assertEqual(intent(form('1',tx('100','F1'),note),'NVDA',ROW),'planned')
        self.assertEqual(intent(form('1',tx('70','F1')+tx('30','F1'),note),'NVDA',ROW),'planned')
        self.assertEqual(intent(form('1',tx('70','F1')+tx('30'),note),'NVDA',ROW),'unknown')
        self.assertEqual(intent(form('1',tx(),note),'NVDA',ROW),'unknown')
    def test_non_discretionary(self):
        self.assertEqual(intent(form('0',tx('100','F1'),'<footnote id="F1">Shares sold to cover tax obligations.</footnote>'),'NVDA',ROW),'non_discretionary')
    def test_unknown(self):
        for xml in ['not xml',form(''),form('1'),form('0',tx('200')),form('0',tx('100','MISSING')),form().replace('<documentType>4','<documentType>4/A')]:
            self.assertEqual(intent(xml,'NVDA',ROW),'unknown',xml)
        self.assertEqual(intent(form(),'OTHER',ROW),'unknown')
        self.assertEqual(intent(form(),'NVDA',[DAY,'Buy','100',URL]),'unknown')
        self.assertEqual(intent(form('1',tx('100','F1'),'<footnote id="F1">Not pursuant to Rule 10b5-1.</footnote>'),'NVDA',ROW),'unknown')
    def test_source_and_qualification(self):
        self.assertEqual(xml_url(URL),URL.replace('xslF345X06/',''))
        self.assertIsNone(xml_url('https://www.sec.gov.example/'+URL))
        self.assertIsNone(xml_url(URL+'?x=1'))
        data={'NVDA':{'trades':[ROW,ROW.copy()]},'005930':{'trades':[ROW]}}
        self.assertEqual(qualify(data,lambda url:form()),1)
        self.assertEqual(len(data['NVDA']['trades']),1)
        self.assertEqual(data['NVDA']['trades'][0][5],'open_market')
        self.assertEqual(len(data['005930']['trades'][0]),4)
        self.assertEqual(qualify(data,lambda url:form()),0)
        self.assertEqual(qualify({'NVDA':{'trades':[ROW]}},lambda url:None,limit=0),0)
if __name__=='__main__':
    unittest.main()
