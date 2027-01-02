"""Check a frozen target cohort without scoring a survivor-only subset."""
import argparse
import hashlib
import json
import math
from datetime import datetime
from pathlib import Path

FOLDER = Path('research/joint-indicator/prospective-target-2026-12-28')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def coverage(issue, target):
    symbols = issue['cohort']['symbols']
    if symbols != sorted(set(symbols)) or issue['cohort']['n'] != len(symbols):
        raise ValueError('Invalid frozen cohort')
    if [r['symbol'] for r in issue['rows']] != symbols:
        raise ValueError('Frozen row list mismatch')
    statuses = {}
    for symbol in symbols:
        row = target.get('stocks', {}).get(symbol)
        if row is None:
            status = 'absent'
        elif row.get('asOf') != issue['targetDate']:
            status = 'wrong_date'
        elif (not isinstance(row.get('price'), (int, float)) or
              not math.isfinite(row['price']) or row['price'] <= 0):
            status = 'invalid_price'
        else:
            status = 'available'
        statuses[symbol] = status
    unavailable = {s: status for s, status in statuses.items() if status != 'available'}
    return dict(origin=issue['origin'], targetDate=issue['targetDate'], required=len(symbols),
                available=len(symbols) - len(unavailable), unavailable=unavailable,
                statuses=statuses, targetCohortComplete=not unavailable,
                cohortMetrics=None, scoresWritten=False, promotion=False, selection=None)


def audit(root):
    plan = json.loads((root / FOLDER / 'PLAN.json').read_bytes())
    docs = {}
    for name, key in [('issue', 'issueSha256'), ('target', 'targetSha256'), ('PROTOCOL', 'protocolSha256')]:
        raw = (root / FOLDER / 'sources' / (name + '.json')).read_bytes()
        if digest(raw) != plan[key]:
            raise ValueError('Pinned source changed: ' + name)
        docs[name] = json.loads(raw)
    issue = docs['issue']
    if issue['protocolSha256'] != plan['protocolSha256'] or issue['containsTargetData'] is not False:
        raise ValueError('Unregistered or outcome-containing issue')
    start = datetime.fromisoformat(issue['targetDate'] + 'T00:00:00-05:00')
    if datetime.fromisoformat(plan['issueCommitAt'].replace('Z', '+00:00')) >= start:
        raise ValueError('Issue committed after the target began')
    if datetime.fromisoformat(plan['targetFirstAddAt'].replace('Z', '+00:00')) < datetime.fromisoformat(
            plan['targetExpectedClose'].replace('Z', '+00:00')):
        raise ValueError('Target archive predates close')
    out = coverage(issue, docs['target'])
    out.update(version=plan['version'], planSha256=digest((root / FOLDER / 'PLAN.json').read_bytes()),
               codeSha256=digest(Path(__file__).read_bytes()),
               sourceHashes={k: plan[k] for k in ('issueSha256', 'targetSha256', 'protocolSha256')},
               frozenCohorts=plan['frozenCohorts'], requiredCohorts=plan['requiredCohorts'],
               finalGateEvaluable=False, predictiveHypothesesTested=0,
               limitation='Coverage and recorded timestamps checked; complete provenance and the five-cohort scoring audit remain pending.',
               firstTargetArchivePresent=False)
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(json.dumps(audit(a.root), sort_keys=True, indent=2) + '\n')
