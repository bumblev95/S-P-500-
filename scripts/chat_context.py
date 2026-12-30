import datetime as dt, json, re, time, urllib.request as web, html
from pathlib import Path
from bs4 import BeautifulSoup
from insider_intent import qualify
root=Path('market/chat/context')
root.mkdir(parents=True,exist_ok=True)
today=dt.datetime.now(dt.timezone.utc).date()
def read(url, timeout=10):
    req=web.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; BumbleV Research; https://github.com/bumblev95/S-P-500-)'})
    with web.urlopen(req,timeout=timeout) as r:
        return r.read().decode('utf-8','replace')
def table(url):
    return BeautifulSoup(read(url),'html.parser').select('tr')
def news(s):
    return json.loads(read('https://m.stock.naver.com/api/news/stock/'+s+'?pageSize=20&page=1'))
def trades(page):
    return table(f'https://finviz.com/insidertrading.ashx?r={page}')
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import os
kr=json.loads(Path('market/chat/kr/index.json').read_text())
data=defaultdict(dict)
for path in root.glob('*.json'):
    for s,v in json.loads(path.read_text()).items():
        if s[0].isdigit(): data[s]=v
        elif isinstance(v,dict):
            for a in v.get('trades',[]):
                if 0<=(today-dt.date.fromisoformat(a[0])).days<30:
                    data[s].setdefault('trades',[]).append(a)
def save():
    groups=defaultdict(dict)
    for s,v in data.items():
        if v: groups[s[0]][s]=v
    for k,v in groups.items():
        if k.isalpha() and seen: v['_screen']=str(today)
        out=root/(k+'.json')
        tmp=out.with_suffix('.tmp')
        tmp.write_text(json.dumps(v,ensure_ascii=False,separators=(',',':'),sort_keys=True))
        tmp.replace(out)
us=json.loads(Path('news/latest.json').read_text())
for symbol,cik in us['symbols'].items():
    issuer=us['issuers'].get(str(cik),{})
    data[symbol.replace('-','.')]['checked']=issuer.get('feed',{}).get('lastSuccessAt')
    items=[]
    for a in issuer.get('articles',[]):
        ko=a.get('ko') or {}
        title=ko.get('summary') if ko.get('status')=='ready' else a['title']
        impact=a.get('impact') or {}
        items.append([a['publishedAt'],title[:125],a['source']['url'],impact.get('status'),impact.get('reason')])
    data[symbol.replace('-','.')]['news']=items
def headlines(s):
    name=kr[s][0]
    items=[]
    for group in news(s):
        for a in group.get('items',[]):
            title=html.unescape(a['title']).strip()
            if name.lower() not in title.lower() or not a.get('mobileNewsUrl'): continue
            stamp=dt.datetime.strptime(a['datetime'][:12],'%Y%m%d%H%M').isoformat()+'+09:00'
            items.append([stamp,title[:110],a['mobileNewsUrl']])
            break
    return items
seen=set()
for page in range(1,4001,200):
    try:
        rows=trades(page)
        before=len(seen)
        for row in rows:
            cells=[x.get_text(strip=True) for x in row.select('td')]
            if len(cells)!=10 or cells[4] not in ('Buy','Sale'): continue
            link=row.select('a')[-1].get('href','').replace('http://','https://')
            if not link.startswith('https://www.sec.gov/Archives/'): continue
            day=dt.datetime.strptime(cells[3],"%b %d '%y").date()
            key=tuple(cells)
            if key in seen: continue
            seen.add(key)
            if not 0<=(today-day).days<30: continue
            lst=data[cells[0].replace('-','.')].setdefault('trades',[])
            item=[str(day),cells[4],cells[6],link]
            if item not in lst: lst.append(item)
        if before==len(seen): break
        time.sleep(1)
    except Exception as e:
        print('US',page,str(e))
        break
print('US trades',len(seen),'issuers',len(data))
def owners(s):
    return table('https://navercomp.wisereport.co.kr/v2/company/c1070001.aspx?cmp_cd='+s)
def collect(s):
    v=data[s]
    v['attempt']=dt.datetime.now(dt.timezone.utc).isoformat()
    try:
        v['news']=headlines(s)
        v['checked']=str(today)
    except Exception: pass
    time.sleep(.25)
    try:
        rows=owners(s)
        if not any('변동사유' in r.text for r in rows): return
        items=[]
        for row in rows:
            c=[x.get_text(strip=True) for x in row.find_all('td',recursive=False)]
            if len(c)<7 or not re.fullmatch('장내(매수|매도).*',c[-1]): continue
            if not re.fullmatch('[0-9]{2}/[0-9]{2}/[0-9]{2}',c[-4]): continue
            day=dt.datetime.strptime(c[-4],'%y/%m/%d').date()
            n=c[-3].lstrip('-')
            if not 0<=(today-day).days<30 or not n.replace(',','').isdigit(): continue
            items.append([str(day),'Buy' if '매수' in c[-1] else 'Sale',n,'https://navercomp.wisereport.co.kr/v2/company/c1070001.aspx?cmp_cd='+s,c[-7]])
        v.update(trades=items,screen=str(today))
    except Exception: pass
    time.sleep(.4)
def us_owner(s):
    v=data[s]
    try:
        rows=table('https://finviz.com/quote.ashx?t='+s.replace('.','-'))
        for row in rows:
            cells=[c.get_text(strip=True) for c in row.find_all('td',recursive=False)]
            if len(cells)!=9 or cells[3] not in ('Buy','Sale'): continue
            links=row.select('a[href*="sec.gov/Archives/"]')
            if not links: continue
            url=links[-1]['href'].replace('http://','https://')
            if not url.startswith('https://www.sec.gov/Archives/'): continue
            try: d=dt.datetime.strptime(cells[2],"%b %d '%y").date()
            except ValueError: continue
            if not 0<=(today-d).days<30 or not cells[5].replace(',','').isdigit(): continue
            a=[str(d),cells[3],cells[5],url]
            if a not in v.setdefault('trades',[]): v['trades'].append(a)
    except Exception: pass
    time.sleep(1)
hot='NVDA AAPL TSLA MSFT AMZN META GOOGL PLTR AVGO AMD INTC NFLX COIN MU RKLB IONQ SOFI RGTI SMCI ASTS'.split()
with ThreadPoolExecutor(2) as pool:
    list(pool.map(us_owner,hot))
print('US individual matches',sum(bool(data[s].get('trades')) for s in hot))
# SEC provides the original filing. Unclassified rows are kept for display
# but cannot change directional scores. Bound requests for SEC fair access.
print('SEC filings checked',qualify(data,lambda url:read(url,timeout=5),hot,limit=100,pause=lambda:time.sleep(.15),seconds=120))
priority=list(dict.fromkeys(['279570','005930','000660','126560','950190','281820','323410','247540']+list(kr)[:42]))
rest=[s for s in kr if s not in priority]
rest.sort(key=lambda s:data[s].get('attempt',''))
batch=priority+rest[:75 if os.getenv('GITHUB_EVENT_NAME')=='push' else 680]
with ThreadPoolExecutor(4) as pool:
    list(pool.map(collect,batch))
print('KR requested/news/ownership/traded',len(batch),*[sum(bool(data[s].get(k)) for s in batch) for k in ['checked','screen','trades']])
save()
