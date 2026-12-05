"""Frozen exploratory lag-error correction; no service writes or fitting."""
import argparse
import copy
import gzip
import hashlib
import json
import math
import sys
import importlib.metadata
from collections import Counter
from datetime import date
from pathlib import Path

from research_relative_blends import weighted_score
from research_joint_indicator import label

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT/'research/joint-indicator/lag-correction-v1'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return (json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       separators=(',', ':'))+'\n').encode()


def eligible(rows, origin):
    return [r for r in rows if r['origin'] < origin and r['targetDate'] < origin]


def correction(prior, origin, protocol):
    if prior is None:
        return 0., 'missing'
    age = (date.fromisoformat(origin)-date.fromisoformat(prior['targetDate'])).days
    if not 0 < age <= protocol['maxErrorAgeCalendarDays']:
        return 0., 'stale'
    return protocol['coefficient']*(prior['y']-prior['methods']['relative_half']['value']), 'used'


def evaluate(protocol):
    raw = (ROOT/protocol['source']).read_bytes()
    if digest(raw) != protocol['sourceSha256']:
        raise ValueError('Source changed')
    universe = (ROOT/'research/universe.json').read_bytes()
    if digest(universe) != protocol['universeSha256']:
        raise ValueError('Issuer identities changed')
    members = json.loads(universe)['members']
    source = json.loads(gzip.decompress(raw))
    result, predictions = {}, {}
    for horizon in protocol['horizons']:
        source_h = source[str(horizon)]
        history = source_h['historicalOOS']
        seen, windows = set(), {}
        for r in history:
            key = (r['origin'], members[r['symbol']]['cik'])
            if key in seen:
                raise ValueError('Duplicate issuer/date')
            seen.add(key)
            windows.setdefault(r['origin'], set()).add(r['targetDate'])
        origins = sorted(windows)
        for a,b in zip(origins,origins[1:]):
            if max(windows[a]) >= b:
                raise ValueError('Overlapping outcome windows')
        rows, folds, statuses = [], [], {'issuer':Counter(), 'market':Counter()}
        for day in sorted({r['origin'] for r in source_h['pairedEvaluation']}):
            past = eligible(history, day)
            latest = max((r['origin'] for r in past), default=None)
            market_rows = [r for r in past if r['origin'] == latest]
            market = None
            if market_rows:
                # One issuer per date; market error has equal issuer weights.
                market = dict(targetDate=max(r['targetDate'] for r in market_rows),
                    y=sum(r['y'] for r in market_rows)/len(market_rows),
                    methods={'relative_half':{'value':sum(r['methods']['relative_half']['value']
                        for r in market_rows)/len(market_rows)}})
            by_issuer = {}
            for r in sorted(past,key=lambda r:r['origin']):
                by_issuer[members[r['symbol']]['cik']] = r
            folds.append(dict(origin=day, historyOrigins=sorted({r['origin'] for r in past}),
                historyTargetThrough=max((r['targetDate'] for r in past),default=None),
                marketErrorOrigin=latest, marketRows=len(market_rows)))
            for original in [r for r in source_h['pairedEvaluation'] if r['origin']==day]:
                row = copy.deepcopy(original)
                # Exact source ratio/controls are preserved, including missing-feature fallbacks.
                row['corrections'] = {}
                for name, old in [('issuer',by_issuer.get(members[row['symbol']]['cik'])),('market',market)]:
                    delta,status = correction(old,day,protocol)
                    base = row['methods']['relative_half']['value']
                    value = base+delta
                    if not math.isfinite(value) or value<=0:
                        value,status = base,'invalid_ratio_fallback'
                    row['methods'][name] = dict(value=value,direction=int(label(value)))
                    row['corrections'][name] = dict(delta=delta,status=status,
                        priorOrigin=old.get('origin',latest) if old else None,
                        priorTarget=old['targetDate'] if old else None)
                    statuses[name][status]+=1
                rows.append(row)
        names = protocol['controls']+['issuer','market']
        metrics = {name:weighted_score(rows,name) for name in names}
        regimes = {regime:{name:weighted_score([r for r in rows if r['regime']==regime],name)
            for name in names} for regime in sorted({r['regime'] for r in rows})}
        gates = {}
        for name in ['issuer','market']:
            m,p,n = [metrics[k] for k in (name,'priceOnly','noChange')]
            wins = sum(v['mape'] < min(p['byDate'][d]['mape'],n['byDate'][d]['mape'])
                       for d,v in m['byDate'].items())/len(m['byDate'])
            gates[name] = dict(priceError=m['dateMeanMape']<=.98*min(p['dateMeanMape'],n['dateMeanMape']),
                returnError=m['dateMeanReturnMae']<=.98*min(p['dateMeanReturnMae'],n['dateMeanReturnMae']),
                tails=m['p90Mape']<=min(p['p90Mape'],n['p90Mape']) and m['p90ReturnError']<=min(p['p90ReturnError'],n['p90ReturnError']),
                direction=m['directionAccuracy']>max(m['alwaysUpAccuracy'],p['directionAccuracy']),
                balanced=m['balancedDirectionAccuracy']>max(1/3,p['balancedDirectionAccuracy']),
                up=m['upRecall']>=.3,down=m['downRecall']>=.3,
                precision=m['downPrecision'] is not None and m['downPrecision']>=m['downPrevalence']+.05,
                falseWarnings=m['falseDownWarningRate']<=p['falseDownWarningRate'],
                dateConsistency=wins>=.6,prospective=False)
        result[str(horizon)] = dict(metrics=metrics,byRegime=regimes,gates=gates,folds=folds,
            correctionStatus={k:dict(v) for k,v in statuses.items()},
            abstentionRate=0.,coverage=1.,probability='not output; no classifier probabilities attached',
            evidence='revisited historical exploration, not real issued forecasts',selection=None)
        predictions[str(horizon)] = rows
    return result,predictions


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    protocol_raw=(FOLDER/'PROTOCOL.json').read_bytes()
    results,rows=evaluate(json.loads(protocol_raw))
    args.output.mkdir(parents=True,exist_ok=True)
    predictions=canonical(rows)
    stored=gzip.compress(predictions,mtime=0)
    (args.output/'predictions.json.gz').write_bytes(stored)
    result=dict(version='lag-correction-v1',protocolSha256=digest(protocol_raw),
        codeSha256=digest(Path(__file__).read_bytes()),
        metricsCodeSha256=digest((ROOT/'scripts/research_relative_blends.py').read_bytes()),
        dependencies={k:importlib.metadata.version(k) for k in ['numpy','scikit-learn']},
        pythonVersion=sys.version,
        reusedCodeSha256={p:digest((ROOT/'scripts'/p).read_bytes()) for p in
            ['research_relative_blends.py','research_joint_indicator.py','research_indicator_blends.py']},
        predictionsSha256=digest(predictions),predictionsStoredSha256=digest(stored),
        horizons=results,selection=None,promotion=False,serviceChanged=False)
    (args.output/'results.json').write_bytes(canonical(result))
    print(json.dumps({h:{k:{s:round(m[s]*100,3) for s in ['dateMeanMape','dateMeanReturnMae','upRecall','downRecall','falseDownWarningRate']}
        for k,m in v['metrics'].items()} for h,v in results.items()},indent=2))
