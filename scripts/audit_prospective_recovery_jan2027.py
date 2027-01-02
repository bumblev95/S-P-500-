"""Verify a new prospective issue without scoring its future outcomes."""
import argparse
import csv
import hashlib
import json
from datetime import datetime, time, date
from pathlib import Path
from zoneinfo import ZoneInfo

from prospective_blends import build_methods, component_return, sessions_after, REGISTERED_PROTOCOL_SHA256

FOLDER = Path('research/joint-indicator/prospective-recovery-2027-01-01')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode()


def clock(value):
    stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if stamp.tzinfo is None:
        raise ValueError('Missing timezone')
    return stamp


def verify(issue, publication, protocol, evidence, trends):
    if issue['protocolSha256'] != REGISTERED_PROTOCOL_SHA256:
        raise ValueError('Wrong protocol')
    if issue['containsTargetData'] or publication['containsFutureTargetData']:
        raise ValueError('Outcome data in issue')
    origin, target = issue['origin'], issue['targetDate']
    if issue['targetSessions'] != sessions_after(origin) or target != sessions_after(origin)[-1]:
        raise ValueError('Wrong session calendar')
    if target <= evidence['checkedDate']:
        raise ValueError('Target is no longer future at the recorded audit date')
    if origin < evidence['priorTarget']:
        raise ValueError('Overlapping cohort windows')
    start = datetime.combine(date.fromisoformat(target), time(), ZoneInfo('America/New_York'))
    if not (clock(publication['issuedAt']) <= clock(issue['capturedAt']) <=
            clock(evidence['freezeCommitAt']) < start):
        raise ValueError('Late issue or capture')
    if not clock(evidence['sourceCommitAt']) <= clock(issue['capturedAt']):
        raise ValueError('Input committed after capture')
    if issue['inputCommit'] != evidence['sourceCommit']:
        raise ValueError('Wrong input commit')
    generation = publication['generation']
    if generation['trainTargetThrough'] >= origin or generation['contextThrough'] >= origin:
        raise ValueError('Training or context crosses origin')
    if any(h['lastDate'] > origin for h in publication['histories'].values()):
        raise ValueError('History reaches a future session')
    if clock(publication['issuedAt']) < clock(protocol['registeredAt']):
        raise ValueError('Issue predates registration')
    symbols = issue['cohort']['symbols']
    if symbols != sorted(set(symbols)) or symbols != [r['symbol'] for r in issue['rows']]:
        raise ValueError('Invalid frozen symbols')
    if issue['cohort']['n'] != len(symbols) or publication['counts']['v5'] != len(symbols):
        raise ValueError('Cohort count mismatch')
    trend = {r['symbol']: r for r in trends if r['asOf'] == origin and r['horizon'] == '21'}
    for row in issue['rows']:
        symbol = row['symbol']
        if digest(canonical(trend[symbol])) != row['sourceRows']['simpleTrendSha256']:
            raise ValueError('Trend source row hash mismatch')
        if publication['sourceRowHashes']['v5RowSha256'][symbol] != row['sourceRows']['v5Sha256']:
            raise ValueError('V5 manifest row hash mismatch')
        t = component_return(float(trend[symbol]['base']), float(trend[symbol]['anchor']))
        if t != row['componentReturns']['simpleTrend']:
            raise ValueError('Trend return mismatch')
        expected = build_methods(row['componentReturns']['v5'], t, row['anchor'])
        if canonical(expected) != canonical(row['methods']):
            raise ValueError('Frozen formula mismatch')
        if row['simpleTrendIssuedAt'] != publication['issuedAt'] or row['v5IssuedAt'] != publication['issuedAt']:
            raise ValueError('Component time mismatch')
    return dict(origin=origin, targetDate=target, symbols=len(symbols),
                capturedAt=issue['capturedAt'], issueChecksPassed=True,
                sourceV5BodyIndependentlyVerified=False,
                v5ManifestRowHashesChecked=len(symbols), trendRowsChecked=len(symbols),
                historiesReported=len(publication['histories']),
                missingV5=generation['missingV5'], priorOriginWindowsOverlap=False,
                nextTargetNotYetObserved=True, metrics=None, promotion=False, selection=None)


def audit(root):
    folder = root / FOLDER
    evidence_raw = (folder / 'EVIDENCE.json').read_bytes()
    evidence = json.loads(evidence_raw)
    sources = {}
    for name, expected in evidence['hashes'].items():
        raw = (folder / 'sources' / name).read_bytes()
        if digest(raw) != expected:
            raise ValueError('Source bytes changed: ' + name)
        sources[name] = raw
    import io
    result = verify(json.loads(sources['issue.json']), json.loads(sources['publication.json']),
                    json.loads(sources['protocol.json']), evidence,
                    list(csv.DictReader(io.StringIO(sources['trend.csv'].decode()))))
    result.update(version=evidence['version'], evidenceSha256=digest(evidence_raw),
                  codeSha256=digest(Path(__file__).read_bytes()),
                  helperSha256=digest(Path(__file__).with_name('prospective_blends.py').read_bytes()),
                  sourceHashes=evidence['hashes'], hypothesesTested=0, cohortsFrozen=3,
                  requiredCohorts=5, sourceCommit=evidence['sourceCommit'])
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(json.dumps(audit(a.root), sort_keys=True, indent=2) + '\n')
