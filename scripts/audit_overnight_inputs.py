"""Audit frozen OHLC inputs without reading any prediction outcome."""
import argparse
import gzip
import hashlib
import json
import math
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

FOLDER = Path('research/joint-indicator/overnight-input-v1')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def positive(value):
    return isinstance(value, (int, float)) and math.isfinite(value) and value > 0


def pairs(chart):
    quote = chart['indicators']['quote'][0]
    adjusted = chart['indicators']['adjclose'][0]['adjclose']
    times = chart['timestamp']
    if any(len(field) != len(times) for field in (quote['open'], quote['close'], adjusted)):
        raise ValueError('Unequal daily field lengths')
    previous, previous_date, output = None, None, []
    for stamp, opening, close, adj in zip(times, quote['open'], quote['close'], adjusted):
        day = datetime.fromtimestamp(stamp, ZoneInfo('America/New_York')).date().isoformat()
        if previous_date and day <= previous_date:
            raise ValueError('Duplicate or unordered session')
        valid = all(positive(v) for v in (opening, close, adj))
        result = dict(day=day, prior=previous_date, usable=False)
        if valid and previous is not None:
            prev_close, prev_adj = previous
            factor = adj / close
            overnight = math.log(opening * factor / prev_adj)
            intraday = math.log(close / opening)
            total = math.log(adj / prev_adj)
            raw_overnight = math.log(opening / prev_close)
            error = abs(overnight + intraday - total)
            if error > 1e-12:
                raise ValueError('Inconsistent decomposition')
            result.update(usable=True, overnight=overnight, intraday=intraday,
                          identityError=error, rawOvernight=raw_overnight,
                          logAdjustmentDifference=overnight - raw_overnight,
                          positiveOvernightDayReversal=overnight > 0 and intraday < 0,
                          naivePositiveOvernightDayReversal=raw_overnight > 0 and intraday < 0)
        output.append(result)
        previous = (close, adj) if valid else None
        previous_date = day
    return output


def window(observations, origin, count):
    past = [r for r in observations if r['day'] < origin]
    selected = past[-count:]
    if len(selected) != count or any(not r['usable'] for r in selected):
        return dict(usable=False, rows=len(selected))
    return dict(usable=True, first=selected[0]['day'], through=selected[-1]['day'],
                count=count, overnightLog=sum(r['overnight'] for r in selected),
                intradayLog=sum(r['intraday'] for r in selected),
                reversalFrequency=sum(r['positiveOvernightDayReversal'] for r in selected) / count,
                naiveReversalFrequency=sum(r['naivePositiveOvernightDayReversal'] for r in selected) / count)


def audit(root):
    raw_protocol = (root / FOLDER / 'PROTOCOL.json').read_bytes()
    protocol = json.loads(raw_protocol)
    result = dict(version=protocol['version'], protocolSha256=sha(raw_protocol),
                  codeSha256=sha(Path(__file__).read_bytes()), sources={}, byOrigin={},
                  predictiveHypothesesTested=0, modelsFitted=0, promotion=False, selection=None)
    for symbol in protocol['symbolOrder']:
        compressed = (root / FOLDER / 'sources' / (symbol + '.json.gz')).read_bytes()
        raw = gzip.decompress(compressed)
        expected = protocol['raw'][symbol]
        if sha(compressed) != expected['storedSha256'] or sha(raw) != expected['rawSha256']:
            raise ValueError('Raw input hash mismatch')
        chart = json.loads(raw)['chart']['result'][0]
        if chart['meta']['symbol'] != symbol:
            raise ValueError('Raw symbol mismatch')
        observations = pairs(chart)
        usable = [r for r in observations if r['usable']]
        result['sources'][symbol] = dict(rows=len(observations), usablePairs=len(usable),
            first=observations[0]['day'], last=observations[-1]['day'],
            adjustedRows=len(chart['indicators']['adjclose'][0]['adjclose']),
            sourceEventTypes=sorted(chart.get('events', {})),
            storedSha256=sha(compressed), rawSha256=sha(raw),
            maximumIdentityError=max(r['identityError'] for r in usable),
            materialAdjustmentPairs=sum(abs(r['logAdjustmentDifference']) > .0001 for r in usable),
            materialSignChanges=sum(abs(r['logAdjustmentDifference']) > .0001 and
                                    ((r['overnight'] > 0) != (r['rawOvernight'] > 0)) for r in usable),
            materialReversalIndicatorChanges=sum(abs(r['logAdjustmentDifference']) > .0001 and
                (r['positiveOvernightDayReversal'] != r['naivePositiveOvernightDayReversal']) for r in usable),
            overnightSignChanges=sum((r['overnight'] > 0) != (r['rawOvernight'] > 0) for r in usable),
            reversalIndicatorChanges=sum(r['positiveOvernightDayReversal'] !=
                                         r['naivePositiveOvernightDayReversal'] for r in usable))
        result['byOrigin'][symbol] = {
            horizon: {origin: {str(n): window(observations, origin, n) for n in (21, 63)}
                      for origin in origins}
            for horizon, origins in protocol['origins'].items()}
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    result = audit(args.root)
    args.output.write_text(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + '\n')
