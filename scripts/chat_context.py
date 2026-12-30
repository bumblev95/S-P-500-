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
from concurrent.futures import ThreadPoolExecutor
def sample(url):
    try:
        r=read(url)
        b=BeautifulSoup(r,'html.parser')
        print(url,len(r),(' '.join(b.stripped_strings)[:270] if '<html' in r.lower() else r[:290]))
    except Exception as e: print(url,str(e))
with ThreadPoolExecutor(4) as pool:
    list(pool.map(sample,['https://m.stock.naver.com/api/stock/005930/disclosure?pageSize=30&page=1','https://m.stock.naver.com/api/news/disclosure/005930?pageSize=30&page=1','https://navercomp.wisereport.co.kr/v2/company/c1070001.aspx?cmp_cd=005930','https://dart.fss.or.kr/dsac001/mainD.do','https://comp.fnguide.com/SVO2/ASP/SVD_shareanalysis.asp?pGB=1&gicode=A005930','https://m.stock.naver.com/api/stock/005930/notice?pageSize=30&page=1']))
for row in trades(1):
    if 'fv-insider-row' in row.get('class',[]) and ('Buy' in row.text or 'Sale' in row.text and 'Proposed' not in row.text):
        print([x.get_text(strip=True) for x in row.select('td')],row.select('a')[-1].get('href'))
        break
