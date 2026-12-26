"""Frozen historical ablation of pre-origin common volatility scaling."""
import argparse
from collections import Counter
import gzip
import hashlib
import importlib.metadata
import json
from pathlib import Path
import pickle
import sys

from research_relative_blends import (np, HistGradientBoostingRegressor, matrix,
    matured, predict_expert, weighted_score, date_weights, label, blend_gates)

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'research/joint-indicator/volatility-scale-v1'
BASE=ROOT/'research/joint-indicator/relative-v1'


def digest(raw):return hashlib.sha256(raw).hexdigest()
def canonical(value):return (json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode()


def scales(rows,features,members):
    grouped={};seen=set()
    for r in rows:
        key=(r['origin'],members[r['symbol']]['cik'])
        if key in seen:raise ValueError('Duplicate CIK/date')
        seen.add(key)
        f=features[r['symbol']+'|'+r['origin']]
        values=grouped.setdefault(r['origin'],[])
        if f['usable']:
            if any(f.get(k) is not None and f[k]>=r['origin'] for k in ['ownThrough','marketThrough','sectorThrough','residualThrough']):
                raise ValueError('Feature time leakage')
            v=f['absolute'][3]
            values.append(float(v) if np.isfinite(v) and v>0 else None)
        else:values.append(None)
    out={}
    for day,values in grouped.items():
        valid=[v for v in values if v is not None]
        out[day]=dict(scale=float(np.mean(valid)) if len(valid)>=.5*len(values) else None,
                      validIssuers=len(valid),totalIssuers=len(values))
    return out


def fit_scaled(train,test,features,scale,protocol):
    usable=[r for r in train if features[r['symbol']+'|'+r['origin']]['usable'] and scale[r['origin']]['scale'] is not None]
    day=test[0]['origin'];s=scale[day]['scale']
    values=np.array([r['priceOnly'] for r in test])
    info=dict(fitRows=len(usable),fitDates=len({r['origin'] for r in usable}),
              targetThrough=max((r['targetDate'] for r in usable),default=None),clippedRows=0,fallbackRows=len(test))
    if s is None or info['fitDates']<3:return values,info
    model=HistGradientBoostingRegressor(loss='absolute_error',**protocol['regressor'])
    y=[(r['y']-1)/scale[r['origin']]['scale'] for r in usable]
    model.fit(matrix(usable,features,True),y,sample_weight=date_weights(usable))
    raw=1+s*model.predict(matrix(test,features,True))
    bounds=[min(r['y'] for r in train),max(r['y'] for r in train)]
    clipped=np.clip(raw,*bounds)
    mask=np.array([features[r['symbol']+'|'+r['origin']]['usable'] for r in test])
    values[mask]=clipped[mask]
    info.update(modelSha256=digest(pickle.dumps(model,protocol=4)),
                clippedRows=int(np.sum((raw!=clipped)&mask)),fallbackRows=int((~mask).sum()),bounds=bounds)
    return values,info


def evaluate(protocol):
    for p,h in protocol['sources'].items():
        if digest((ROOT/p).read_bytes())!=h:raise ValueError('Source changed: '+p)
    source=json.load(gzip.open(BASE/'sources/environment.json.gz'))
    features=json.load(gzip.open(BASE/'sources/raw-features.json.gz'))['features']
    members=json.loads((BASE/'sources/universe.json').read_bytes())['members']
    frozen=json.load(gzip.open(BASE/'predictions.json.gz'))
    result={};saved={}
    for h in protocol['horizons']:
        history=source['stocks'][str(h)]['outcomes'];scale=scales(history,features,members)
        origins=sorted({r['origin'] for r in history})
        for a,b in zip(origins,origins[1:]):
            if max(r['targetDate'] for r in history if r['origin']==a)>=b:raise ValueError('Overlapping result windows')
        paired=frozen[str(h)]['pairedEvaluation'];folds=[];rows=[]
        for day in sorted({r['origin'] for r in paired}):
            train=matured(history,day);test=[r for r in history if r['origin']==day]
            prior={r['symbol']:r for r in paired if r['origin']==day}
            if {r['symbol'] for r in test}!=set(prior):raise ValueError('Cohort changed')
            raw,raw_info=predict_expert(train,test,features,protocol,True)
            for r,v in zip(test,raw):
                if r['y']!=prior[r['symbol']]['y'] or abs(v-prior[r['symbol']]['methods']['relative_expert']['value'])>1e-10:
                    raise ValueError('Raw control does not reproduce frozen forecasts')
            pred,info=fit_scaled(train,test,features,scale,protocol)
            for r,v in zip(test,pred):
                old=prior[r['symbol']]
                values={k:old['methods'][k]['value'] for k in protocol['controls']}
                values.update(scaled_expert=float(v),scaled_half=float(.5*r['priceOnly']+.5*v))
                rows.append(dict(symbol=r['symbol'],origin=day,targetDate=r['targetDate'],y=r['y'],regime=r['regime'],
                    methods={k:dict(value=float(x),direction=int(label(x))) for k,x in values.items()},
                    inputUsable=features[r['symbol']+'|'+day]['usable'],scale=scale[day]['scale']))
            folds.append(dict(origin=day,rawControl=raw_info,scaledExpert=info,scale=scale[day]))
            print(h,day,'matured',len(train),'fallback',info['fallbackRows'],flush=True)
        names=protocol['controls']+protocol['candidates']
        metrics={k:weighted_score(rows,k) for k in names}
        checks={k:blend_gates(metrics[k],metrics['priceOnly'],metrics['noChange'],protocol) for k in protocol['candidates']}
        correlations={}
        for k in protocol['candidates']:
            m=metrics[k]
            checks[k]['falseWarnings']=m['falseDownWarningRate']<=metrics['priceOnly']['falseDownWarningRate']
            for control in ['simpleTrend','relative_expert']:
                checks[k][control]=m['dateMeanMape']<=metrics[control]['dateMeanMape'] and m['dateMeanReturnMae']<=metrics[control]['dateMeanReturnMae']
            a=np.array([np.log(r['methods']['priceOnly']['value']/r['y']) for r in rows]);b=np.array([np.log(r['methods'][k]['value']/r['y']) for r in rows]);w=date_weights(rows)
            a-=np.average(a,weights=w);b-=np.average(b,weights=w)
            correlations[k]=float(np.average(a*b,weights=w)/np.sqrt(np.average(a*a,weights=w)*np.average(b*b,weights=w)))
        result[str(h)]=dict(metrics=metrics,checks=checks,folds=folds,scales=scale,logErrorCorrelation=correlations,
            regimes={regime:{k:weighted_score([r for r in rows if r['regime']==regime],k) for k in names} for regime in sorted({r['regime'] for r in rows})},
            coverage=1.,abstentionFraction=0.,probability='Not applicable: no probability output',
            selection=None,promotion=False,prospective=False)
        saved[str(h)]=rows
    return result,saved


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    p=(FOLDER/'PROTOCOL.json').read_bytes();result,rows=evaluate(json.loads(p));raw=canonical(rows);stored=gzip.compress(raw,mtime=0)
    final=dict(version='volatility-scale-v1',protocolSha256=digest(p),codeSha256=digest(Path(__file__).read_bytes()),
        reusedCodeSha256={name:digest((ROOT/'scripts'/name).read_bytes()) for name in ['research_relative_blends.py','research_joint_indicator.py','research_indicator_blends.py']},
        dependencies={k:importlib.metadata.version(k) for k in ['numpy','scikit-learn']},pythonVersion=sys.version,
        predictionsSha256=digest(raw),predictionsStoredSha256=digest(stored),horizons=result,selection=None,promotion=False,serviceChanged=False)
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'predictions.json.gz').write_bytes(stored);(args.output/'results.json').write_bytes(canonical(final))
    print(json.dumps({h:{k:{s:round(m[s]*100,3) for s in ['dateMeanMape','dateMeanReturnMae','upRecall','downRecall','falseDownWarningRate']} for k,m in v['metrics'].items()} for h,v in result.items()},indent=2))
