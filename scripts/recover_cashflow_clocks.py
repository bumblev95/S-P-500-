"""Bounded SEC submission-clock recovery for the frozen cashflow input audit.

No model fitting, target-price access, service writes, or invented timestamps.
"""
import argparse
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from audit_cashflow_inputs import ROOT, canonical, digest, clock_status

BASE=ROOT/'research/joint-indicator/cashflow-input-v1'


def identity():
    value=os.environ.get('SEC_USER_AGENT','').strip()
    if '\n' in value or '\r' in value or not re.search(r'\S+@[^\s@]+\.[^\s@]+',value):
        raise ValueError('missing_SEC_USER_AGENT_contact')
    return value


def columns(doc):
    data=doc['filings']['recent'] if 'filings' in doc else doc
    names=('accessionNumber','filingDate','acceptanceDateTime')
    if len({len(data[k]) for k in names})!=1:raise ValueError('Unequal submission columns')
    return list(zip(*(data[k] for k in names)))


def add_clocks(clocks,cik,doc):
    if 'cik' in doc and int(doc['cik'])!=cik:raise ValueError('CIK mismatch')
    for acc,filed,stamp in columns(doc):
        if not stamp:continue
        if 'T' not in stamp:raise ValueError('Date-only acceptance is not an exact clock')
        parsed=datetime.fromisoformat(stamp.replace('Z','+00:00'))
        if parsed.tzinfo is None:raise ValueError('Acceptance timezone missing')
        key=(cik,acc)
        item=dict(filed=filed,acceptedAt=stamp)
        if key in clocks and clocks[key]!=item:raise ValueError('Conflicting exact accession metadata')
        clocks[key]=item


def inputs():
    protocol=json.loads((BASE/'PROTOCOL.json').read_bytes())
    rows_raw=(BASE/'rows.json.gz').read_bytes()
    expected=json.loads((BASE/'results.json').read_bytes())['rowsStoredSha256']
    if digest(rows_raw)!=expected:raise ValueError('Frozen row hash mismatch')
    rows=json.loads(gzip.decompress(rows_raw));clocks={}
    for path,sha in protocol['sources'].items():
        if 'submissions-' not in path:continue
        raw=(ROOT/path).read_bytes()
        if digest(raw)!=sha:raise ValueError('Frozen submissions source changed')
        doc=json.loads(gzip.decompress(raw));add_clocks(clocks,int(doc['cik']),doc)
    needed={}
    for row in rows:
        q=row['policies']['B']
        if not q:continue
        for fact in q['evidence']:
            key=(row['cik'],fact['accession'])
            if key in clocks:
                if clocks[key]['filed']!=fact['filed']:raise ValueError('Frozen filed date mismatch')
                continue
            item=needed.setdefault(key,dict(cik=key[0],accession=key[1],filed=fact['filed'],origins=[]))
            if item['filed']!=fact['filed']:raise ValueError('Conflicting wanted filing dates')
            item['origins'].append(dict(horizon=row['horizon'],origin=row['origin']))
    plan=dict(version='cashflow-clock-recovery-v1',rowsStoredSha256=expected,
        sourceProtocolSha256=digest((BASE/'PROTOCOL.json').read_bytes()),
        scope='Only missing exact CIK/accession clocks from policy B; never reconstruct forecasts.',
        requestsPerSecondMaximum=2,maxRequests=40,retries=0,
        stopOnHttp=[401,403,429],identityEnv='SEC_USER_AGENT',
        missingAccessions=[needed[k] for k in sorted(needed)],
        initialUrls=[f'https://data.sec.gov/submissions/CIK{c:010d}.json' for c in sorted({k[0] for k in needed})],
        scoresAllowed=False,trainingAllowed=False,promotion=False)
    return plan,rows,clocks


def historical_pages(doc,missing):
    # Page names must come from the validated current submissions document.
    out=[]
    for page in doc['filings'].get('files',[]):
        name=page['name']
        if not re.fullmatch(r'CIK\d{10}-submissions-\d+\.json',name):raise ValueError('Invalid history page name')
        if not name.startswith(f"CIK{int(doc['cik']):010d}-"):raise ValueError('History page CIK mismatch')
        if any(page['filingFrom']<=item['filed']<=page['filingTo'] for item in missing):out.append(name)
    return sorted(set(out))


def recover(output,collect=False):
    plan,rows,clocks=inputs();output.mkdir(parents=True,exist_ok=True)
    plan_raw=canonical(plan);path=output/'PLAN.json'
    if path.exists() and path.read_bytes()!=plan_raw:raise ValueError('Refusing to change a saved recovery plan')
    path.write_bytes(plan_raw)
    manifest_path=output/'sources.json'
    manifest=json.loads(manifest_path.read_bytes()) if manifest_path.exists() else {}
    count=0;error=None
    def fetch(cik,name):
        nonlocal count
        url='https://data.sec.gov/submissions/'+name
        if name in manifest:
            entry=manifest[name];stored=(output/'sources'/entry['file']).read_bytes()
            if entry['url']!=url or entry['cik']!=cik or digest(stored)!=entry['storedSha256']:raise ValueError('Saved source mismatch')
            raw=gzip.decompress(stored)
            if digest(raw)!=entry['rawSha256']:raise ValueError('Saved raw source mismatch')
        else:
            if not collect:raise ValueError('Offline replay cannot request missing sources')
            if count>=plan['maxRequests']:raise ValueError('request_cap_reached')
            count+=1
            with urlopen(Request(url,headers={'User-Agent':contact,'Accept':'application/json'}),timeout=20) as response:
                raw=response.read(20_000_001)
                if len(raw)>20_000_000:raise ValueError('Oversized submissions response')
            doc=json.loads(raw)
            if name==f'CIK{cik:010d}.json' and int(doc.get('cik',-1))!=cik:raise ValueError('CIK mismatch')
            columns(doc)  # Validate structure before accepting it as a source.
            directory=output/'sources';directory.mkdir(exist_ok=True)
            stored=gzip.compress(raw,mtime=0);filename=name+'.gz'
            (directory/filename).write_bytes(stored)
            manifest[name]=dict(cik=cik,url=url,file=filename,
                retrievedAt=datetime.now(timezone.utc).isoformat(),rawSha256=digest(raw),storedSha256=digest(stored))
            manifest_path.write_bytes(canonical(manifest))
            time.sleep(.55)
        return json.loads(raw)
    if collect or manifest:
        try:
            contact=identity() if collect else None  # Never print or save its value.
            for cik in sorted({r['cik'] for r in plan['missingAccessions']}):
                if not collect and f'CIK{cik:010d}.json' not in manifest:continue
                doc=fetch(cik,f'CIK{cik:010d}.json');add_clocks(clocks,cik,doc)
                missing=[r for r in plan['missingAccessions'] if r['cik']==cik and (cik,r['accession']) not in clocks]
                for name in historical_pages(doc,missing):
                    if collect or name in manifest:add_clocks(clocks,cik,fetch(cik,name))
        except HTTPError as exc:
            error=f'HTTP_{exc.code}_collection_stopped'
        except Exception as exc:
            error=str(exc) if isinstance(exc,ValueError) else type(exc).__name__
    counts={};joined=[]
    for row in rows:
        q=row['policies']['B']
        if not q:continue
        exact={k:v['acceptedAt'] for k,v in clocks.items()}
        for fact in q['evidence']:
            metadata=clocks.get((row['cik'],fact['accession']))
            if metadata and metadata['filed']!=fact['filed']:raise ValueError('Recovered filing date mismatch')
        status=clock_status(row['cik'],q,exact,row['origin'])
        counts[status]=counts.get(status,0)+1
        joined.append(dict(cik=row['cik'],horizon=row['horizon'],origin=row['origin'],status=status,
            clocks=[dict(accession=e['accession'],metadata=clocks.get((row['cik'],e['accession']))) for e in q['evidence']]))
    (output/'joined-clocks.json').write_bytes(canonical(joined))
    report=dict(version=plan['version'],planSha256=digest(plan_raw),codeSha256=digest(Path(__file__).read_bytes()),
        requestsMade=count,sourceFiles=len(manifest),status='blocked' if error else 'collected' if collect else 'replayed' if manifest else 'plan_only',
        reason=error,policyBRows=len(joined),clockStatus=counts,
        missingUniqueAccessions=len(plan['missingAccessions']),initialIssuerRequests=len(plan['initialUrls']),
        fullHistoricalPITCertified=False,predictiveHypothesesTested=0,scoresWritten=False,selection=None,promotion=False)
    (output/'status.json').write_bytes(canonical(report))
    print(json.dumps(report,sort_keys=True));return 2 if error else 0


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--collect',action='store_true');args=ap.parse_args()
    raise SystemExit(recover(args.output,args.collect))
