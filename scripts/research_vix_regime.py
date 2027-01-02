"""Evaluate the preregistered VIX/market-beta distributions and blends."""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import gzip
import math
import platform
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import numpy as np

from research_indicator_blends import blend_gates
from research_joint_indicator import date_weights, label, validate_source
from research_relative_blends import weighted_score

ROOT = Path(__file__).resolve().parents[1]
FOLDER = Path('research/joint-indicator/vix-regime-v1')
PRIOR = Path('research/joint-indicator/relative-v1/sources')
POINT = ('noChange', 'priceOnly', 'simpleTrend', 'betaOnly',
         'vixExpert', 'fixedHalf', 'maturedStack', 'riskRoute')
DISTRIBUTIONS = ('betaOnly', 'vixExpert')
CLASSES = (-1, 0, 1)
MIN_DATES = 3


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def vix_states(raw):
    days, closes = [], []
    for row in csv.DictReader(raw.decode().splitlines()):
        day = date.fromisoformat(row['session']).isoformat()
        close = float(row['close'])
        if (days and day <= days[-1]) or not math.isfinite(close) or close <= 0:
            raise ValueError('VIX sessions must be strictly ordered with positive finite closes')
        days.append(day)
        closes.append(close)
    return {
        day: {'state': 'high' if closes[i] > median else 'low',
              'close': closes[i], 'priorMedian': median,
              'referenceFrom': days[i - 252], 'referenceThrough': days[i - 1]}
        for i, day in enumerate(days) if i >= 252
        for median in [float(np.median(closes[i - 252:i]))]
    }


def features(row, feature, states):
    day = feature['marketThrough']
    beta_day = feature['residualThrough']
    if any(clock is not None and clock >= row['origin']
           for clock in (day, beta_day, feature['ownThrough'], feature['sectorThrough'])):
        raise ValueError('Feature reaches origin')
    if feature['origin'] != row['origin'] or feature['symbol'] != row['symbol']:
        raise ValueError('Feature identity mismatch')
    beta = feature['relative'][6] if feature['usable'] else None
    if beta is not None and (beta_day is None or not math.isfinite(beta)):
        raise ValueError('Usable beta requires a finite value and a clock')
    group = None if beta is None else 'high' if beta >= 1 else 'low'
    vix = states.get(day, {})
    state = vix.get('state')
    return {**row, 'beta': beta, 'betaGroup': group, 'betaDate': beta_day, 'vixDate': day,
            'vix': vix, 'state': state, 'cell': f'{state}/{group}' if state and group else None,
            'trendLog126': feature['absolute'][1] if feature['usable'] else None}


def panels(rows, members):
    dates = defaultdict(list)
    seen = set()
    for row in rows:
        cik = members[row['symbol']]['cik']
        if not str(cik).isdecimal() or int(cik) == 0:
            raise ValueError('Missing or invalid CIK')
        key = row['origin'], int(cik)
        if key in seen:
            raise ValueError('Duplicate CIK at an origin')
        seen.add(key)
        dates[row['origin']].append(row)
    dates = dict(sorted(dates.items()))
    through = {day: max(r['targetDate'] for r in rows) for day, rows in dates.items()}
    for earlier, later in zip(dates, list(dates)[1:]):
        if through[earlier] >= later:
            raise ValueError('Overlapping origin outcome intervals')
    return dates, through


def distribution(rows):
    origins = sorted({r['origin'] for r in rows})
    if len(origins) < MIN_DATES:
        return None
    order = sorted(rows, key=lambda r: r['y'])
    values = np.array([r['y'] for r in order])
    counts = Counter(r['origin'] for r in order)
    weights = np.array([1 / counts[r['origin']] for r in order])
    total = weights.sum()
    # The tolerance preserves the left inverse when cumulative floating error
    # would place a mathematically exact half just below the threshold.
    rank = int(np.searchsorted(np.cumsum(weights), total * (0.5 - 1e-12)))
    classes = label(values)
    mass = tuple(float(0.99 * weights[classes == c].sum() / total + 0.01 / 3)
                 for c in CLASSES)
    direction = max(zip(CLASSES, mass), key=lambda v: (round(v[1], 14), -(0, -1, 1).index(v[0])))[0]
    return {'value': float(values[rank]), 'mass': mass, 'argmax': direction,
            'origins': origins, 'fitRows': len(order),
            'targetThrough': max(r['targetDate'] for r in rows)}


def fit_distributions(train):
    subsets = defaultdict(list)
    for row in train:
        for group in ('pooled', row['betaGroup'], row['cell']):
            if group is not None:
                subsets[group].append(row)
    return {group: fit for group, rows in sorted(subsets.items())
            if (fit := distribution(rows)) is not None}


def blend_weight(history, through, origin):
    used = [day for day, rows in history.items() if through[day] < origin
            and any(row['exactCell'] for row in rows)]
    dated = {'origins': used,
             'targetThrough': max((through[day] for day in used), default=None)}
    if len(used) < MIN_DATES:
        return {**dated, 'weight': 0.0, 'status': 'priceOnly_fallback'}
    rows = [r for day in used for r in history[day]]
    actual = np.array([r['y'] for r in rows])
    baseline = np.array([r['methods']['priceOnly']['value'] for r in rows])
    expert = np.array([r['methods']['vixExpert']['value'] for r in rows])
    losses = []
    for weight in (0, .25, .5, .75, 1):
        pred = (1 - weight) * baseline + weight * expert
        loss = abs(pred / actual - 1) + abs(pred - actual)
        losses.append([float(np.average(loss, weights=date_weights(rows))), weight])
    return {**dated, 'weight': min(losses)[1], 'status': 'selected_matured_oos',
            'gridLosses': losses}


def predict(row, fits, horizon, bounds, stacking):
    simple = row['priceOnly']
    if row['trendLog126'] is not None:
        simple = float(np.clip(np.exp(horizon / 126 * row['trendLog126']), *bounds))
    base_key = row['betaGroup'] if row['betaGroup'] in fits else 'pooled'
    exact = row['cell'] in fits
    expert_key = row['cell'] if exact else base_key
    base, expert = fits[base_key], fits[expert_key]
    point, specialist = row['priceOnly'], expert['value']
    routed = exact and row['state'] == 'high' and expert['argmax'] == -1
    weight = stacking['weight']
    values = dict(noChange=1.0, priceOnly=point, simpleTrend=simple,
                  betaOnly=base['value'], vixExpert=specialist,
                  fixedHalf=(point + specialist) / 2,
                  maturedStack=(1 - weight) * point + weight * specialist,
                  riskRoute=specialist if routed else point)
    result = {k: row[k] for k in ('origin', 'targetDate', 'symbol', 'y', 'regime',
                                 'state', 'beta', 'betaDate', 'vixDate')}
    result.update(matchedGroup=expert_key, exactCell=exact, routed=routed,
                  methods={key: dict(value=value, direction=int(label(value)))
                           for key, value in values.items()},
                  distributions={'betaOnly': base, 'vixExpert': expert})
    return result


def classifier_metrics(rows, method):
    truth = label([r['y'] for r in rows])
    weights = date_weights(rows)
    if method == 'alwaysUp':
        argmax = np.ones(len(rows), dtype=int)
    else:
        argmax = np.array([r['distributions'][method]['argmax'] for r in rows])
    captured = {}
    for c in CLASSES:
        keep = truth == c
        captured[c] = float(np.average(argmax[keep] == c, weights=weights[keep])) if keep.any() else None
    down, non_down = argmax == -1, truth != -1
    result = dict(accuracy=float(np.average(argmax == truth, weights=weights)),
                  balanced=float(np.mean([v for v in captured.values() if v is not None])),
                  upRecall=captured[1], downRecall=captured[-1], flatRecall=captured[0],
                  downWarnings=int(down.sum()), falseDownWarnings=int((down & non_down).sum()),
                  downPrecision=float(np.average(truth[down] == -1, weights=weights[down])) if down.any() else None,
                  falseDownWarningRate=float(np.average(down[non_down], weights=weights[non_down])) if non_down.any() else None)
    if method == 'alwaysUp':
        return result
    prob = np.array([r['distributions'][method]['mass'] for r in rows])
    actual = truth[:, None] == CLASSES
    result.update(brier=float(np.average(np.sum((prob - actual) ** 2, axis=1), weights=weights)),
                  logLoss=float(np.average(-np.log(prob[actual]), weights=weights)))
    return result


def summaries(rows):
    return dict(points={method: weighted_score(rows, method) for method in POINT},
                direction={method: classifier_metrics(rows, method)
                           for method in (*DISTRIBUTIONS, 'alwaysUp')})


def evaluate(horizon, source, snapshot, members, states, protocol):
    raw = source['stocks'][str(horizon)]['outcomes']
    rows = [features(r, snapshot['features'][r['symbol'] + '|' + r['origin']], states) for r in raw]
    origins, through = panels(rows, members)
    start = list(origins)[len(origins) // 2]
    history, folds = {}, {}
    for day, test in origins.items():
        fit_days = [prior for prior in origins if through[prior] < day]
        if len(fit_days) < MIN_DATES:
            if day >= start:
                raise ValueError('Evaluation origin lacks complete matured fit windows')
            continue
        train = [row for prior in fit_days for row in origins[prior]]
        fit = fit_distributions(train)
        settings = blend_weight(history, through, day)
        bounds = min(row['y'] for row in train), max(row['y'] for row in train)
        history[day] = [predict(row, fit, horizon, bounds, settings) for row in test]
        vix_by_session = {r['vixDate']: r['vix'] for r in test if r['vix']}
        folds[day] = dict(fitOrigins=fit_days, fitTargetThrough=max(through[d] for d in fit_days),
                          fitModelSha256=digest(json.dumps(fit, sort_keys=True).encode()),
                          distributions=fit, stack=settings, bounds=bounds, vix=vix_by_session,
                          usedGroups=dict(Counter(row['matchedGroup'] for row in history[day])),
                          routedRows=sum(row['routed'] for row in history[day]),
                          evaluation=day >= start)
    evaluated = [row for day, rows in history.items() if day >= start for row in rows]
    result = summaries(evaluated)
    by_date = {day: {m: classifier_metrics(rows, m) for m in (*DISTRIBUTIONS, 'alwaysUp')}
               for day, rows in history.items() if day >= start}
    for regime in ('regime', 'state'):
        result[regime + 'Metrics'] = {
            str(group): summaries([r for r in evaluated if r[regime] == group])
            for group in sorted({r[regime] for r in evaluated}, key=str)
        }
    point = result['points']
    baseline, flat, trend = (point[k] for k in ('priceOnly', 'noChange', 'simpleTrend'))
    gates = {}
    for method in protocol['candidates']:
        m = point[method]
        checks = blend_gates(m, baseline, flat, protocol)
        checks.update(falseWarnings=m['falseDownWarningRate'] <= baseline['falseDownWarningRate'],
                      trendMape=m['dateMeanMape'] <= trend['dateMeanMape'],
                      trendMae=m['dateMeanReturnMae'] <= trend['dateMeanReturnMae'])
        if method == 'vixExpert':
            cls = result['direction'][method]
            checks.update(argmaxBalanced=cls['balanced'] > baseline['balancedDirectionAccuracy'],
                          argmaxFalseWarnings=cls['falseDownWarningRate'] <= baseline['falseDownWarningRate'])
        gates[method] = checks
    y, a, b = (np.array(v) for v in ([r['y'] for r in evaluated],
        [r['methods']['priceOnly']['value'] for r in evaluated],
        [r['methods']['vixExpert']['value'] for r in evaluated]))
    weights = date_weights(evaluated)
    a, b = np.log(a / y), np.log(b / y)
    a -= np.average(a, weights=weights)
    b -= np.average(b, weights=weights)
    corr = np.average(a * b, weights=weights) / np.sqrt(
        np.average(a ** 2, weights=weights) * np.average(b ** 2, weights=weights))
    result.update(directionByDate=by_date, gates=gates, folds=folds, logErrorCorrelation=float(corr),
                  evaluationOrigins=list(by_date), coverage=1.0, abstention=0.0,
                  exactRows=sum(r['exactCell'] for r in evaluated), routedRows=sum(r['routed'] for r in evaluated))
    return result, history


def save_rows(path, history, start):
    key = ('origin', 'targetDate', 'symbol', 'y', 'regime', 'state', 'beta', 'betaDate',
           'vixDate', 'matchedGroup', 'exactCell', 'routed')
    dist = [method + suffix for method in DISTRIBUTIONS
            for suffix in ('Down', 'Flat', 'Up', 'Argmax')]
    with path.open('w', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow((*key, 'evaluation', *POINT, *dist))
        for day, rows in history.items():
            for row in rows:
                probs = [v for method in DISTRIBUTIONS
                         for v in (*row['distributions'][method]['mass'],
                                   row['distributions'][method]['argmax'])]
                writer.writerow([row[k] for k in key] + [day >= start]
                                + [row['methods'][m]['value'] for m in POINT] + probs)


def run(root, output):
    raw = (root / FOLDER / 'PROTOCOL.json').read_bytes()
    protocol = json.loads(raw)
    files = {p: (root / p).read_bytes() for p in protocol['inputs']}
    if {p: digest(data) for p, data in files.items()} != protocol['inputs']:
        raise ValueError('Preregistered input hash mismatch')
    source = json.loads(gzip.decompress(files[str(PRIOR / 'environment.json.gz')]))
    snapshot = json.loads(gzip.decompress(files[str(PRIOR / 'raw-features.json.gz')]))
    members = json.loads(files[str(PRIOR / 'universe.json')])['members']
    validate_source(source, protocol)
    states = vix_states(files[str(FOLDER / 'vix-close.csv')])
    output.mkdir(parents=True, exist_ok=True)
    results, predictions = {}, {}
    for h in protocol['horizons']:
        result, history = evaluate(h, source, snapshot, members, states, protocol)
        results[str(h)] = result
        p = output / f'rows-{h}.csv.gz'
        # Keep the uncompressed CSV hash as the cross-platform reproducibility key.
        plain = p.with_suffix('')
        save_rows(plain, history, result['evaluationOrigins'][0])
        data = plain.read_bytes()
        compressed = gzip.compress(data, mtime=0)
        p.write_bytes(compressed)
        plain.unlink()
        predictions[p.name] = dict(csvSha256=digest(data), gzipSha256=digest(compressed))
    import research_indicator_blends, research_joint_indicator, research_relative_blends
    reused = {Path(module.__file__).name: digest(Path(module.__file__).read_bytes())
              for module in (research_indicator_blends, research_joint_indicator, research_relative_blends)}
    out = dict(version=protocol['version'], protocolSha256=digest(raw),
               codeSha256=digest(Path(__file__).read_bytes()), reusedCodeSha256=reused,
               inputSha256=protocol['inputs'], sourceModel=source['model'], sourceGeneratedAt=source['generatedAt'],
               environment={k: importlib.metadata.version(k) for k in ('numpy', 'scikit-learn')},
               python=platform.python_version(), rowFiles=predictions, horizons=results,
               evidence='revisited historical evidence', selection=None, promotion=False,
               noNumericBlendProbability=True, tradingEvaluated=False, newProspectiveIssues=0)
    (output / 'results.json').write_text(json.dumps(out, sort_keys=True, ensure_ascii=False,
                                                   allow_nan=False, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default=ROOT, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    run(args.root, args.output)
