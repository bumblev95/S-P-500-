"""Separate KRW data for Korean listings in the stock chat."""
from datetime import date,datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import os,urllib.request,json,time,math,zipfile,io,statistics,re
from collections import defaultdict
root=Path('market/chat/kr')
root.mkdir(parents=True,exist_ok=True)
zone=ZoneInfo('Asia/Seoul')
def read(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
    with urllib.request.urlopen(req,timeout=25) as res:return res.read()
def day(t):return datetime.fromtimestamp(t,zone).date().isoformat()
def directory(market):
    out={}
    try:
        for page in range(1,45):
            data=json.loads(read(f'https://m.stock.naver.com/api/stocks/marketValue/{market}?page={page}&pageSize=100'))
            rows=data['stocks']
            for row in rows:
                code=row['itemCode']
                if re.fullmatch('[0-9]{4}[0-9A-Z]{2}',code) and row.get('stockEndType','stock').lower()=='stock':
                    out[code]=row['stockName']
            if not rows or page*100>=int(data.get('totalCount',5000)):break
            time.sleep(.35)
        if len(out)>700:return out
    except Exception as ex:print('directory',market,ex)
    name=market.lower()+'_code.mst'
    z=zipfile.ZipFile(io.BytesIO(read('https://new.real.download.dws.co.kr/common/master/'+name+'.zip')))
    for line in z.read(name).decode('cp949','replace').splitlines(True):
        code=line[:9].strip()
        if not re.fullmatch('[0-9]{4}[0-9A-Z]{2}',code) or not line[9:21].startswith('KR7'):continue
        title=line[21:-(228 if market=='KOSPI' else 222)].strip()
        if title:out.setdefault(code,title)
    return out
stocks={}
path=root/'index.json'
old=json.loads(path.read_text()) if path.exists() else {}
for board,suffix,ref in [('KOSPI','.KS','005930'),('KOSDAQ','.KQ','247540')]:
    names=directory(board)
    print(board,len(names),names.get(ref))
    assert len(names)>700 and ref in names
    for s,n in names.items():
        stocks[s]=[n,board]+(old[s][2:] if old.get(s,[])[:2]==[n,board] else [])
assert '삼성전자' in stocks['005930'][0]
def yahoo(s):return s+('.KS' if stocks[s][1]=='KOSPI' else '.KQ')
def batch(codes):
    url='https://query1.finance.yahoo.com/v7/finance/spark?range=1y&interval=1d&symbols='+','.join(map(yahoo,codes))
    for obj in json.loads(read(url))['spark']['result']:
        s=obj['symbol'].split('.')[0]
        if s not in codes or obj['symbol']!=yahoo(s):continue
        if not obj.get('response'):continue
        d=obj['response'][0]
        if not d.get('timestamp'):continue
        if d['meta'].get('currency')!='KRW':continue
        vals=[(day(t),v) for t,v in zip(d['timestamp'],d['indicators']['quote'][0]['close']) if v and v>0 and math.isfinite(v)]
        if not vals:continue
        now=datetime.now(zone)
        if now.hour<16:vals=[pair for pair in vals if pair[0]<str(now.date())]
        if not vals:continue
        end,x=vals[-1]
        v=[y for _,y in vals]
        stocks[s][2:]=[end,round(x,2)]+[round(statistics.mean(v[-k:]),2) if len(v)>=k else None for k in (20,50,200)]
leaders='005930 000660 005935 035420 035720 005380 000270 373220 247540 086520 068270 207940 012450 042660 034020 267260 196170 005490 006400 051910 030200 017670 028300 277810'.split()
codes=sorted(stocks,key=lambda s:(s not in leaders,s))
errors=0
for i in range(0,len(codes),20):
    try:batch(codes[i:i+20]);errors=0
    except Exception as e:
        errors+=1;print('prices',i,e)
        if errors>=4:break
    time.sleep(.55)
# Fill late or missing bars with a complete domestic price series, never mix two series.
import xml.etree.ElementTree as ET
from collections import Counter
now=datetime.now(zone)
reference=Counter(r[2] for r in stocks.values() if len(r)>2).most_common(1)[0][0]
late=[s for s in codes if len(stocks[s])<3 or stocks[s][2]<reference]
filled=0
for s in late[:140]:
    try:
        blob=read('https://fchart.stock.naver.com/sise.nhn?symbol='+s+'&timeframe=day&count=260&requestType=0')
        chart=ET.fromstring(blob.decode('cp949','replace'))
        bars={}
        for item in chart.iter('item'):
            fields=item.get('data','').split('|')
            d=datetime.strptime(fields[0],'%Y%m%d').date().isoformat()
            if d<=reference and float(fields[4])>0 and float(fields[5])>0:bars[d]=float(fields[4])
        if reference in bars:
            values=[bars[d] for d in sorted(bars)]
            stocks[s][2:]=[reference,values[-1]]+[round(statistics.mean(values[-k:]),2) if len(values)>=k else None for k in (20,50,200)]
            filled+=1
    except Exception as exc:
        print('domestic price',s,exc)
        if getattr(exc,'code',0)==429:break
    time.sleep(.3)
print('domestic price fixes',filled,'of',len(late),'current',sum(len(r)>2 and r[2]==reference for r in stocks.values()))
print('prices',sum(len(x)>2 for x in stocks.values()),stocks['005930'],stocks['247540'])
assert len(stocks['005930'])>2 and sum(len(x)>2 for x in stocks.values())>1500
path.write_text(json.dumps(stocks,ensure_ascii=False,separators=(',',':')))
keys=dict(sales='OperatingRevenue',gross='GrossProfit',cost='CostOfRevenue',total='TotalRevenue',net='NetIncome',flow='OperatingCashFlow',cash='CashAndCashEquivalents',current='CurrentAssets',due='CurrentLiabilities',assets='TotalAssets',liabilities='TotalLiabilitiesNetMinorityInterest',equity='StockholdersEquity',op='OperatingIncome',fcf='FreeCashFlow',debt='TotalDebt')
def quote(s):
    t=yahoo(s)
    url='https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/'+t+'?symbol='+t+'&type='+','.join('quarterly'+k for k in keys.values())+'&period1='+str(int(time.time())-800*86400)+'&period2='+str(int(time.time()))
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'})
    with urllib.request.urlopen(req,timeout=10) as res:r=json.load(res)['timeseries']['result']
    bydate=defaultdict(dict)
    for item in r or []:
        if t not in item['meta']['symbol']:continue
        for k,tag in keys.items():
            for p in item.get('quarterly'+tag,[]) or []:
                if not p or p.get('currencyCode')!='KRW':continue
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
        return dict(row,end=d,months=3,symbol=t,currency='KRW')

records={}
for file in root.glob('f?.json'):records.update(json.loads(file.read_text()))
records={s:r for s,r in records.items() if s in stocks and r.get('symbol')==yahoo(s)}
ordered=sorted(stocks,key=lambda s:(s not in leaders,records.get(s,{}).get('attempt',''),s))
errors=ok=0
for i,s in enumerate(ordered):
    if i>=600 and os.environ.get('GITHUB_EVENT_NAME')=='schedule':break
    if os.environ.get('GITHUB_EVENT_NAME')=='push' and records.get(s,{}).get('attempt')==str(date.today()):continue
    try:
        row=quote(s)
        if row:
            records[s]=dict(row,checked=str(date.today()));ok+=1
        records.setdefault(s,{'symbol':yahoo(s)})['attempt']=str(date.today())
        errors=0
    except Exception as e:
        errors+=1
        if errors<4:print('report',s,e)
        if errors>=6 or getattr(e,'code',0)==429:break
    if i==15 and ok==0:break
    time.sleep(.18)
print('reports',ok,records.get('005930'),records.get('247540'))
for n in '0123456789':
    (root/('f'+n+'.json')).write_text(json.dumps({s:r for s,r in records.items() if s[0]==n},separators=(',',':')))
