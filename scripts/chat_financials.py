"""Quarterly USD financial statements from Yahoo Finance. Retain dated observations on failure."""
from datetime import date,timedelta
from pathlib import Path
import os,urllib.request,urllib.parse,json,time,math
from collections import defaultdict
root=Path('market/chat')
target=root/'financials'
target.mkdir(exist_ok=True)
keys=dict(sales='OperatingRevenue',gross='GrossProfit',cost='CostOfRevenue',total='TotalRevenue',net='NetIncome',flow='OperatingCashFlow',cash='CashAndCashEquivalents',current='CurrentAssets',due='CurrentLiabilities',assets='TotalAssets',liabilities='TotalLiabilitiesNetMinorityInterest',equity='StockholdersEquity',op='OperatingIncome',fcf='FreeCashFlow',debt='TotalDebt')
def quote(s):
    t=s.replace('.','-')
    url='https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/'+t+'?symbol='+t+'&type='+','.join('quarterly'+k for k in keys.values())+'&period1='+str(int(time.time())-800*86400)+'&period2='+str(int(time.time()))
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=10) as res:r=json.load(res)['timeseries']['result']
    bydate=defaultdict(dict)
    for item in r or []:
        if t not in item['meta']['symbol']:continue
        for k,tag in keys.items():
            for p in item.get('quarterly'+tag,[]) or []:
                if not p or p.get('currencyCode')!='USD':continue
                if k in ('sales','total','cost','gross','net','flow','op','fcf') and p.get('periodType')!='3M':continue
                v=p['reportedValue']['raw']
                if math.isfinite(v):bydate[p['asOfDate']][k]=v
    for row in bydate.values():
        if 'total' in row:row['sales']=row['total']
        elif 'cost' in row and 'gross' in row:row['sales']=row['cost']+row['gross']
        elif 'sales' in row:row['operatingOnly']=True
    for d in sorted(bydate,reverse=True):
        row=bydate[d].copy()
        if not ('net' in row or 'sales' in row):continue
        for prev in sorted(bydate,reverse=True):
            if 355<=(date.fromisoformat(d)-date.fromisoformat(prev)).days<=375:
                for k in ('sales','net','flow','op'):
                    if k=='sales' and row.get('operatingOnly')!=bydate[prev].get('operatingOnly'):continue
                    if k in bydate[prev]:row[k+'Prev']=bydate[prev][k]
                break
        return dict(row,end=d,months=3,symbol=t)
symbols=set(json.loads((root/'us.json').read_text()))
result={}
for source in [root/'sec',target]:
    for f in source.glob('?.json'):
        result.update(json.loads(f.read_text()))
        if source!=target:f.unlink()
base=[r['symbol'] for r in json.loads(Path('forecasts/by-symbol/index.json').read_text())['items']]
symbols.update(base)
result={s:r for s,r in result.items() if s in symbols}
full=os.environ.get('GITHUB_EVENT_NAME') in ('push','workflow_dispatch')
priority='AAPL RKLB NVDA RGTI SOUN IONQ MSFT TSLA PLTR AMZN META GOOG GOOGL AMD ACHR LCID SOFI OKLO OPEN ASTS ONDS QBTS LUNR PL HIMS BBAI JOBY SMR KULR QUBT IREN INTC MU ORCL NFLX HOOD GME RIVN CRSP TEM MARA RIOT'.split()
ordered=list(dict.fromkeys(priority+base+sorted(symbols,key=lambda s:(result.get(s,{}).get('attempt',''),s))))
errors=ok=0
for i,s in enumerate(ordered):
    if s not in symbols:continue
    try:
        row=quote(s)
        if i%250==0:print('processed',i,'matched',ok)
        if row:
            result[s]=row;ok+=1
        result.setdefault(s,{})['attempt']=str(date.today())
        if row:result[s]['checked']=str(date.today())
        errors=0
    except Exception as ex:
        errors+=1
        if errors<4:print(s,ex)
        if errors>=6 or getattr(ex,'code',None)==429:break
    if i==9 and not ok:break
    time.sleep(.16)
    if not full and i>=1250:break
print('matched',ok,'total',len(result))
assert ok>=5
for letter in sorted(set(s[0] for s in result)):
    (target/(letter+'.json')).write_text(json.dumps({s:result[s] for s in sorted(result) if s.startswith(letter)},separators=(',',':')))
