"""Read-only frozen cashflow construction audit; no prediction or model fitting."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, time, timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'research/joint-indicator/cashflow-input-v1'


def canonical(v):
    return (json.dumps(v,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()


def digest(v):
    return hashlib.sha256(v).hexdigest()


def gap(a,b):
    return (date.fromisoformat(a)-date.fromisoformat(b)).days


def normalize(payload, protocol):
    rows=payload.get('facts',{}).get(protocol['taxonomy'],{}).get(protocol['tag'],{}).get('units',{}).get(protocol['unit'],[])
    groups=defaultdict(set)
    for row in rows:
        try:
            if row['form'] not in protocol['forms'] or not isinstance(row['val'],(int,float)) or not math.isfinite(row['val']):continue
            if not protocol['durationDays'][0]<=gap(row['end'],row['start'])<=protocol['durationDays'][1]:continue
            if gap(row['filed'],row['end'])<0 or not row.get('accn'):continue
            key=tuple(row[k] for k in ('start','end','filed','accn','form'))
            groups[key].add(row['val'])
        except (KeyError,TypeError,ValueError):
            continue
    conflicts=[dict(zip(('start','end','filed','accession','form'),k),values=sorted(v)) for k,v in groups.items() if len(v)>1]
    facts=[dict(zip(('start','end','filed','accession','form'),k),value=next(iter(v))) for k,v in groups.items() if len(v)==1]
    return sorted(facts,key=lambda r:(r['start'],r['end'],r['filed'],r['accession'],r['form'])), sorted(conflicts,key=lambda r:canonical(r))


def quarter(facts, origin, policy, protocol):
    available=[r for r in facts if r['filed']<origin and 0<=gap(origin,r['end'])<=protocol['freshnessDays']]
    if not available:return None
    end=max(r['end'] for r in available)
    # Fix the endpoint independently of successful construction; never substitute
    # an older quarter to hide an unavailable current one.
    latest={}
    for r in facts:
        if r['filed']>=origin:continue
        key=(r['start'],r['end'])
        if key not in latest or (r['filed'],r['accession'],r['form'])>(latest[key]['filed'],latest[key]['accession'],latest[key]['form']):latest[key]=r
    current=[r for r in (facts if policy=='A' else latest.values()) if r['end']==end and r['filed']<origin]
    candidates=[]
    for row in current:
        if protocol['quarterDays'][0]<=gap(row['end'],row['start'])<=protocol['quarterDays'][1]:
            candidates.append(dict(start=row['start'],end=end,value=row['value'],method='standalone',evidence=[row]))
        elif gap(row['end'],row['start'])>protocol['quarterDays'][1]:
            priors=[p for p in (facts if policy=='A' else latest.values()) if p['start']==row['start'] and p['filed']<origin
                and protocol['quarterDays'][0]<=gap(row['end'],p['end'])<=protocol['quarterDays'][1]
                and (policy=='B' or (p['accession']==row['accession'] and p['filed']==row['filed']))]
            for p in priors:
                from datetime import timedelta
                candidates.append(dict(start=(date.fromisoformat(p['end'])+timedelta(days=1)).isoformat(),end=end,
                    value=row['value']-p['value'],method='ytd_difference',evidence=[row,p]))
    if not candidates:return None
    # Standalone before derived, then latest endpoint filing. No outcome inputs.
    chosen=max(candidates,key=lambda q:(q['method']=='standalone',q['evidence'][0]['filed'],
        q['evidence'][0]['accession'],q['start'],canonical(q)))
    ev=chosen['evidence']
    chosen.update(mixedAccessions=len({e['accession'] for e in ev})>1,
        laterFiledPrior=len(ev)>1 and ev[1]['filed']>ev[0]['filed'],
        availableThrough=max(e['filed'] for e in ev))
    return chosen


def clock_status(cik, q, clocks, origin):
    if q is None:return 'no_quarter'
    stamps=[clocks.get((cik,e['accession'])) for e in q['evidence']]
    if any(s is None for s in stamps):return 'missing_acceptance'
    boundary=datetime.combine(date.fromisoformat(origin),time(9,30),ZoneInfo('America/New_York'))
    for s in stamps:
        dt=datetime.fromisoformat(s.replace('Z','+00:00'))
        if dt.tzinfo is None:return 'invalid_acceptance_timezone'
        if dt>=boundary:return 'not_before_origin'
    return 'verified_clock_only'


def run(protocol):
    payloads,clocks,hashes={}, {}, {}
    for name,expected in sorted(protocol['sources'].items()):
        raw=(ROOT/name).read_bytes()
        if digest(raw)!=expected:raise ValueError('Frozen source changed: '+name)
        decoded=gzip.decompress(raw);doc=json.loads(decoded)
        hashes[name]=dict(stored=digest(raw),raw=digest(decoded))
        if 'submissions-' in name:
            cik=int(doc['cik']);recent=doc['filings']['recent']
            for acc,stamp in zip(recent['accessionNumber'],recent['acceptanceDateTime']):
                if (cik,acc) in clocks and clocks[cik,acc]!=stamp:raise ValueError('Conflicting acceptance clock')
                clocks[cik,acc]=stamp
        else:
            cik=int(doc['cik'])
            if cik in payloads:raise ValueError('Duplicate CIK, do not expand issuer sample')
            payloads[cik]=doc
    rows=[];issuer_checks={}
    for cik,payload in sorted(payloads.items()):
        facts,conflicts=normalize(payload,protocol)
        reverse=json.loads(json.dumps(payload))
        raw_rows=reverse.get('facts',{}).get(protocol['taxonomy'],{}).get(protocol['tag'],{}).get('units',{}).get(protocol['unit'],[])
        raw_rows.reverse()
        if normalize(reverse,protocol)!=(facts,conflicts):raise ValueError('Source-order dependence')
        issuer_checks[str(cik)]=dict(entity=payload.get('entityName'),factCount=len(facts),conflicts=conflicts)
        for horizon,origins in protocol['origins'].items():
            for origin in origins:
                qq={p:quarter(facts,origin,p,protocol) for p in ('A','B')}
                if any(q and q['availableThrough']>=origin for q in qq.values()):raise ValueError('Future filing leakage')
                rows.append(dict(cik=cik,horizon=horizon,origin=origin,policies=qq,
                    acceptance={p:clock_status(cik,q,clocks,origin) for p,q in qq.items()},
                    samePeriod=bool(qq['A'] and qq['B'] and (qq['A']['start'],qq['A']['end'])==(qq['B']['start'],qq['B']['end'])),
                    sameValue=bool(qq['A'] and qq['B'] and qq['A']['value']==qq['B']['value'])))
    summary={}
    for h,origins in protocol['origins'].items():
        subset=[r for r in rows if r['horizon']==h]
        stats={}
        for p in ('A','B'):
            selected=[r for r in subset if r['policies'][p]]
            stats[p]=dict(required=len(subset),available=len(selected),coverage=len(selected)/len(subset),
                constructionCounts=dict(Counter(r['policies'][p]['method'] for r in selected)),
                mixedAccessions=sum(r['policies'][p]['mixedAccessions'] for r in selected),
                laterFiledPrior=sum(r['policies'][p]['laterFiledPrior'] for r in selected),
                clocks=dict(Counter(r['acceptance'][p] for r in subset)),
                byDate={d:dict(required=len(payloads),available=sum(r['policies'][p] is not None for r in subset if r['origin']==d)) for d in origins})
        summary[h]=dict(policies=stats,samePeriodPairs=sum(r['samePeriod'] for r in subset),
            samePeriodDifferentValue=sum(r['samePeriod'] and not r['sameValue'] for r in subset))
    return dict(version=protocol['version'],summary=summary,issuers=issuer_checks,sourceHashes=hashes,
        uniqueIssuers=len(payloads),acceptanceEntries=len(clocks),predictiveHypothesesTested=0,
        fullHistoricalPITCertified=False,sourceOrderInvariant=True,trainingAllowed=False,
        scoresWritten=False,selection=None,promotion=False),rows


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    protocol_raw=(FOLDER/'PROTOCOL.json').read_bytes()
    result,rows=run(json.loads(protocol_raw))
    raw=canonical(rows);stored=gzip.compress(raw,mtime=0)
    result.update(protocolSha256=digest(protocol_raw),codeSha256=digest(Path(__file__).read_bytes()),
        rowsSha256=digest(raw),rowsStoredSha256=digest(stored))
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'rows.json.gz').write_bytes(stored)
    (args.output/'results.json').write_bytes(canonical(result))
    print(json.dumps(result['summary'],indent=2))
