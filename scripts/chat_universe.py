"""Refresh US ordinary stocks. No requests from chat users leave the site."""
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
from pathlib import Path
import urllib.request as http, json, re, time, math, io, zipfile, statistics
NY=ZoneInfo("America/New_York")
def read(url):
    return http.urlopen(http.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept":"*/*"}),timeout=18).read()
def day(t):
    return datetime.fromtimestamp(t,NY).date().isoformat()
def valid(s):
    return re.fullmatch("[A-Z]{1,5}([.-][A-Z])?",s)
names={}
for exchange in ['nas','nys','ams']:
    try:
        z=zipfile.ZipFile(io.BytesIO(read(f'https://new.real.download.dws.co.kr/common/master/{exchange}mst.cod.zip')))
        for line in z.read(z.namelist()[0]).decode('cp949','replace').splitlines():
            a=[x.strip() for x in line.split('\t')]
            if len(a)>7 and valid(a[4]): names[a[4]]=a[6]
    except Exception as e: print(exchange,e)
print('aliases',len(names),names.get('AAPL'))
stocks={}
for f in ['nasdaqlisted','otherlisted']:
    lines=read('https://www.nasdaqtrader.com/dynamic/SymDir/'+f+'.txt').decode().splitlines()
    for line in lines[1:]:
        a=line.split('|')
        if len(a)<8: continue
        s,n=a[:2]
        if not valid(s) or (f=='nasdaqlisted' and (a[3]!='N' or a[6]!='N')) or (f=='otherlisted' and (a[2] not in ('A','N') or a[4]!='N' or a[6]!='N')):continue
        if re.search(r'\b(warrants?|rights?|units?|preferred|fund|ETF|ETN|debentures?|notes due)\b',n,re.I):continue
        stocks[s]=[n.split(' - ')[0][:90],names.get(s,'')]
assert len(stocks)>2500
path=Path('market/chat/us.json')
path.parent.mkdir(parents=True,exist_ok=True)
old=json.loads(path.read_text()) if path.exists() else {}
for s,row in stocks.items():
    if s in old: row.extend(old[s][2:])
def batch(tickers):
    url='https://query1.finance.yahoo.com/v7/finance/spark?range=1y&interval=1d&symbols='+','.join(tickers)
    for obj in json.loads(read(url))['spark']['result']:
        s=obj['symbol']
        if s not in tickers:continue
        d=obj['response'][0]
        if d['meta'].get('currency')!='USD':continue
        pairs=[(day(t),p) for t,p in zip(d['timestamp'],d['indicators']['quote'][0]['close']) if p and p>0 and math.isfinite(p)]
        if not pairs:continue
        date,px=pairs[-1]
        if date==datetime.now(NY).date().isoformat() and datetime.now(NY).hour<16:continue
        v=[p for _,p in pairs]
        stocks[s][2:]=[date,round(px,4)]+[round(statistics.mean(v[-k:]),4) if len(v)>=k else None for k in (20,50,200)]
order=sorted(stocks,key=lambda s:(s not in ('RKLB','IONQ','SOFI','ACHR','BBAI','SOUN','RGTI','QBTS','LUNR','ASTS','AAPL','HIMS','OKLO','JOBY','PL','KULR'),s))
errors=0
for i in range(0,len(order),20):
    try:
        batch(order[i:i+20])
        errors=0
    except Exception as e:
        print('price',i,e)
        errors+=1
        if errors>=3:break
    time.sleep(1.05)
print('coverage',len(stocks),sum(len(x)>2 for x in stocks.values()),stocks.get('RKLB'))
assert sum(len(x)>2 for x in stocks.values())>100
path.write_text(json.dumps(stocks,ensure_ascii=False,separators=(',',':')))
