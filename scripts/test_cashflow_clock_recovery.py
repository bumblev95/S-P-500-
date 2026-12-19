"""Synthetic recovery controls; none are real filing evidence."""
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
import recover_cashflow_clocks as recovery


class RecoveryBoundaries(unittest.TestCase):
    def test_metadata_columns_and_conflicts(self):
        d=dict(cik=1,filings=dict(recent=dict(accessionNumber=['a'],filingDate=['2020-01-01'],acceptanceDateTime=['2020-01-01T21:00:00Z'])))
        clocks={};recovery.add_clocks(clocks,1,d)
        with self.assertRaises(ValueError):recovery.add_clocks({},2,d)
        d['filings']['recent']['acceptanceDateTime']=['2020-01-01T22:00:00Z']
        with self.assertRaises(ValueError):recovery.add_clocks(clocks,1,d)
        d['filings']['recent']['acceptanceDateTime']=[]
        with self.assertRaises(ValueError):recovery.columns(d)

    def test_exact_timezone_required(self):
        for stamp in ['2020-01-01','2020-01-01T12:00:00']:
            with self.assertRaises(ValueError):
                recovery.add_clocks({},1,dict(accessionNumber=['a'],filingDate=['2020-01-01'],acceptanceDateTime=[stamp]))

    def test_history_pages_are_issuer_and_date_bounded(self):
        doc=dict(cik=1,filings=dict(files=[dict(name='CIK0000000001-submissions-001.json',filingFrom='2010-01-01',filingTo='2015-12-31'),
            dict(name='CIK0000000001-submissions-002.json',filingFrom='2000-01-01',filingTo='2009-12-31')]))
        self.assertEqual(recovery.historical_pages(doc,[dict(filed='2012-01-01')]),['CIK0000000001-submissions-001.json'])
        doc['filings']['files'][0]['name']='../wrong.json'
        with self.assertRaises(ValueError):recovery.historical_pages(doc,[])

    def test_missing_identity_makes_zero_http_requests(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict('os.environ',{},clear=True),patch.object(recovery,'urlopen') as request:
            self.assertEqual(recovery.recover(Path(tmp),True),2)
            request.assert_not_called()
            status=json.loads((Path(tmp)/'status.json').read_bytes())
            self.assertEqual(status['reason'],'missing_SEC_USER_AGENT_contact')
            self.assertEqual(status['requestsMade'],0)

    def test_denial_stops_remaining_issuers(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict('os.environ',{'SEC_USER_AGENT':'Synthetic test contact@example.org'}),patch.object(recovery,'urlopen',side_effect=HTTPError('https://data.sec.gov',403,'denied',None,None)) as request:
            self.assertEqual(recovery.recover(Path(tmp),True),2)
            self.assertEqual(request.call_count,1)
            self.assertEqual(json.loads((Path(tmp)/'status.json').read_bytes())['reason'],'HTTP_403_collection_stopped')

    def test_offline_plan_is_stable_and_does_not_call_network(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(recovery,'urlopen') as request:
            recovery.recover(Path(tmp));before=(Path(tmp)/'PLAN.json').read_bytes()
            recovery.recover(Path(tmp));self.assertEqual((Path(tmp)/'PLAN.json').read_bytes(),before)
            request.assert_not_called()

    def test_history_recovery_replays_without_identity_or_network(self):
        current=dict(cik=1,filings=dict(recent=dict(accessionNumber=[],filingDate=[],acceptanceDateTime=[]),
            files=[dict(name='CIK0000000001-submissions-001.json',filingFrom='2019-01-01',filingTo='2020-12-31')]))
        historical=dict(accessionNumber=['a'],filingDate=['2020-01-01'],acceptanceDateTime=['2020-01-01T21:00:00Z'])
        plan=dict(version='synthetic-test-only',missingAccessions=[dict(cik=1,accession='a',filed='2020-01-01')],initialUrls=['synthetic'],maxRequests=40)
        rows=[dict(cik=1,horizon='126',origin='2020-01-02',policies={'B':dict(evidence=[dict(accession='a',filed='2020-01-01')])})]
        def frozen_inputs():return copy.deepcopy(plan),copy.deepcopy(rows),{}
        with tempfile.TemporaryDirectory() as tmp,patch.object(recovery,'inputs',side_effect=frozen_inputs),patch.dict('os.environ',{'SEC_USER_AGENT':'Synthetic test contact@example.org'}),patch.object(recovery.time,'sleep'),patch.object(recovery,'urlopen',side_effect=[io.BytesIO(json.dumps(current).encode()),io.BytesIO(json.dumps(historical).encode())]):
            out=Path(tmp)
            self.assertEqual(recovery.recover(out,True),0)
            status=json.loads((out/'status.json').read_bytes())
            self.assertEqual(status['requestsMade'],2)
            self.assertEqual(status['clockStatus'],{'verified_clock_only':1})
            before=(out/'joined-clocks.json').read_bytes()
            with patch.dict('os.environ',{},clear=True),patch.object(recovery,'urlopen') as request:
                self.assertEqual(recovery.recover(out,False),0)
                request.assert_not_called()
            self.assertEqual((out/'joined-clocks.json').read_bytes(),before)
            source=out/'sources/CIK0000000001.json.gz';source.write_bytes(b'tampered')
            self.assertEqual(recovery.recover(out,False),2)


if __name__=='__main__':unittest.main()
