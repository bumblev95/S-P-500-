import datetime as dt, json, re, time, urllib.request as web, html
from pathlib import Path
from bs4 import BeautifulSoup
root=Path('market/chat/context')
root.mkdir(parents=True,exist_ok=True)
today=dt.datetime.now(dt.timezone.utc).date()
def read(url):
    req=web.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; BumbleV Research; https://github.com/bumblev95/S-P-500-)'})
    with web.urlopen(req,timeout=10) as r:
        return r.read().decode('utf-8','replace')
def table(url):
    return BeautifulSoup(read(url),'html.parser').select('tr')
def news(s):
    return json.loads(read('https://m.stock.naver.com/api/news/stock/'+s+'?pageSize=20&page=1'))
def dart(day,page):
    return table(f'https://dart.fss.or.kr/dsac001/mainD.do?selectDate={day}&currentPage={page}')
def trades(page):
    return table(f'https://finviz.com/insidertrading.ashx?r={page}')
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import threading
kr=json.loads(Path('market/chat/kr/index.json').read_text())
data=defaultdict(dict)
def save():
    groups=defaultdict(dict)
    for s,v in data.items():
        if v: groups[s[0]][s]=v
    for k,v in groups.items():
        out=root/(k+'.json')
        tmp=out.with_suffix('.tmp')
        tmp.write_text(json.dumps(v,ensure_ascii=False,separators=(',',':'),sort_keys=True))
        tmp.replace(out)
us=json.loads(Path('news/latest.json').read_text())
for symbol,cik in us['symbols'].items():
    issuer=us['issuers'].get(str(cik),{})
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
            data[cells[0].replace('-','.')].setdefault('trades',[]).append([str(day),cells[4],cells[6],link])
        if before==len(seen): break
        time.sleep(1)
    except Exception as e:
        print('US',page,str(e))
        break
print('US trades',len(seen),'issuers',len(data))
if seen:
    for v in data.values(): v['screen']=str(today)
    data['US']['screen']=str(today)
save()
def owners(s):
    return table('https://navercomp.wisereport.co.kr/v2/company/c1070001.aspx?cmp_cd='+s)
for s in ['005930','279570','000660']:
    try:
        rows=owners(s)
        hits=[r for r in rows if re.search('장내|변동일|매도|매수|변동사유',r.get_text())]
        print(s,len(rows),len(hits))
        for r in hits[:6]: print([c.get_text(strip=True)[:60] for c in r.find_all(['td','th'],recursive=False)][:15])
        print('news',len(headlines(s)))
    except Exception as e: print(str(e))
