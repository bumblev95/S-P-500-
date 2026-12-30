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
    return table(f'https://finviz.com/insidertrading.ashx?or=-1&tv=100000&tc=7&o=-filingdate&r={page}')
for fn in [lambda:news('005930'),lambda:dart(today,1),lambda:trades(1)]:
    try:
        rows=fn()
        print(len(rows),str(rows[:2])[:850],str(rows[-2:])[:550])
    except Exception as e: print(str(e))
