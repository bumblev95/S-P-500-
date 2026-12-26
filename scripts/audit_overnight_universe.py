"""Audit the entire frozen price inventory, retaining failed symbols and windows."""
import argparse
import gzip
import json
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit, unquote

from audit_overnight_inputs import pairs, sha, window

FOLDER = Path('research/joint-indicator/overnight-universe-input-v1')


def read_source(root, source_root, commit, entry):
    if source_root is not None:
        return (source_root / Path(entry['path']).name).read_bytes()
    return subprocess.run(['git', '-C', str(root), 'show', commit + ':' + entry['path']],
                          check=True, stdout=subprocess.PIPE).stdout


def check_symbol(symbol, actual, entry):
    expected = {'BRK.B': 'BRK-B', 'BF.B': 'BF-B'}.get(symbol, symbol)
    requested = unquote(urlsplit(entry['url']).path.rsplit('/', 1)[-1])
    if actual != expected or requested != expected:
        raise ValueError('Symbol mismatch')


def calendar_window(observations, calendar, origin, count):
    answer = window(observations, origin, count)
    expected = [d for d in calendar if d < origin][-(count + 1):]
    actual = [r['day'] for r in observations if r['day'] < origin][-(count + 1):]
    aligned = len(expected) == count + 1 and actual == expected
    return {**answer, 'calendarAligned': aligned, 'safeUsable': answer['usable'] and aligned}


def run(root, source_root, output):
    protocol_raw = (root / FOLDER / 'PROTOCOL.json').read_bytes()
    protocol = json.loads(protocol_raw)
    stats, failures = {}, {}
    spy_entry = protocol['raw']['SPY']
    spy_raw = read_source(root, source_root, protocol['sourceCommit'], spy_entry)
    if sha(spy_raw) != spy_entry['storedSha256']:
        raise ValueError('SPY calendar hash mismatch')
    calendar = [r['day'] for r in pairs(json.loads(gzip.decompress(spy_raw))['chart']['result'][0])]
    features = {h: {d: {str(n): {} for n in (21, 63)} for d in dates}
                for h, dates in protocol['origins'].items()}
    for symbol, entry in sorted(protocol['raw'].items()):
        try:
            raw = read_source(root, source_root, protocol['sourceCommit'], entry)
            if sha(raw) != entry['storedSha256']:
                raise ValueError('Compressed source hash mismatch')
            decoded = gzip.decompress(raw)
            if sha(decoded) != entry['rawSha256']:
                raise ValueError('Decoded source hash mismatch')
            chart = json.loads(decoded)['chart']['result'][0]
            check_symbol(symbol, chart['meta']['symbol'], entry)
            panel = pairs(chart)
            valid = [r for r in panel if r['usable']]
            material = [r for r in valid if abs(r['logAdjustmentDifference']) > .0001]
            stats[symbol] = dict(sourceRows=len(panel), validPairs=len(valid),
                invalidBarsOrPairs=len(panel) - len(valid) - 1,
                first=panel[0]['day'], last=panel[-1]['day'],
                sourceEventTypes=sorted(chart.get('events', {})),
                maximumIdentityError=max((r['identityError'] for r in valid), default=None),
                materialAdjustmentPairs=len(material),
                materialSignChanges=sum((r['overnight'] > 0) != (r['rawOvernight'] > 0) for r in material),
                materialReversalChanges=sum(r['positiveOvernightDayReversal'] != r['naivePositiveOvernightDayReversal'] for r in material))
            for horizon, dates in protocol['origins'].items():
                for origin in dates:
                    for n in (21, 63):
                        features[horizon][origin][str(n)][symbol] = calendar_window(
                            panel, calendar, origin, n)
            del panel, valid, material
        except (ValueError, KeyError, IndexError, OSError, subprocess.CalledProcessError) as exc:
            failures[symbol] = type(exc).__name__ + ': ' + str(exc)[:300]
    coverage = {}
    for horizon, dates in protocol['origins'].items():
        coverage[horizon] = {}
        for origin in dates:
            coverage[horizon][origin] = {}
            for n in (21, 63):
                records = features[horizon][origin][str(n)]
                failed = sorted(symbol for symbol, row in records.items() if not row['safeUsable'])
                coverage[horizon][origin][str(n)] = dict(totalInventory=len(protocol['raw']),
                    verifiedSymbols=len(stats), safeSymbols=sum(row['safeUsable'] for row in records.values()),
                    unavailable=failed + sorted(failures),
                    calendarMisaligned=sum(not row['calendarAligned'] for row in records.values()),
                    shortOrInvalid=sum(not row['usable'] for row in records.values()))
    output.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(features, sort_keys=True, allow_nan=False, separators=(',', ':')) + '\n').encode()
    stored = gzip.compress(data, mtime=0)
    (output / 'features.json.gz').write_bytes(stored)
    results = dict(version=protocol['version'], protocolSha256=sha(protocol_raw),
        codeSha256=sha(Path(__file__).read_bytes()),
        helperSha256=sha(Path(__file__).with_name('audit_overnight_inputs.py').read_bytes()),
        sourceCommit=protocol['sourceCommit'], featureSha256=sha(data), featureStoredSha256=sha(stored),
        totalInventory=len(protocol['raw']), verifiedSymbols=len(stats), failures=failures,
        perSymbol=stats, byDate=coverage,
        aggregate=dict(sourceRows=sum(s['sourceRows'] for s in stats.values()),
            validPairs=sum(s['validPairs'] for s in stats.values()),
            materialAdjustmentPairs=sum(s['materialAdjustmentPairs'] for s in stats.values()),
            materialSignChanges=sum(s['materialSignChanges'] for s in stats.values()),
            materialReversalChanges=sum(s['materialReversalChanges'] for s in stats.values()),
            eventPayloads=sum(bool(s['sourceEventTypes']) for s in stats.values())),
        predictiveHypothesesTested=0, modelsFitted=0, selection=None, promotion=False,
        observationUnit='inventory symbol and origin, including multiple share classes and reference indices; no training rows counted',
        probabilityScores=None, noOutcomeScoring=True)
    (output / 'results.json').write_text(json.dumps(results, sort_keys=True, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--source-root', type=Path)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    run(a.root, a.source_root, a.output)
