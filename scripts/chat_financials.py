"""Summarize matched SEC filings in USD, using fiscal year-to-date periods."""
import datetime as dt, json, shutil, tempfile, urllib.request, zipfile, time
from pathlib import Path
from collections import defaultdict
from datetime import date
import math
ROOT=Path("market/chat")
def download(url,out):
    for i in range(3):
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"BumbleV Market Brief bumblev95@users.noreply.github.com https://bumblev95.github.io/S-P-500-/contact.html"})
            with urllib.request.urlopen(req,timeout=120) as res:
                if out is None:return json.load(res)
                out.seek(0);out.truncate()
                shutil.copyfileobj(res,out,1024*1024)
                print('bytes',out.tell())
                return
        except Exception as ex:
            print(ex)
            if i==2:raise
            time.sleep(10)
fields={
 'sales':['RevenueFromContractWithCustomerExcludingAssessedTax','Revenues','SalesRevenueNet','RevenueFromContractWithCustomerIncludingAssessedTax','Revenue'],
 'net':['NetIncomeLoss','ProfitLoss'],
 'flow':['NetCashProvidedByUsedInOperatingActivities','CashFlowsFromUsedInOperatingActivities'],
 'cash':['CashAndCashEquivalentsAtCarryingValue','CashAndCashEquivalents'],
 'current':['AssetsCurrent'],'due':['LiabilitiesCurrent'],
 'assets':['Assets'],'liabilities':['Liabilities'],
 'equity':['StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest','StockholdersEquity','Equity']}
def summary(d):
    facts=d.get('facts',{})
    facts=facts.get('us-gaap') or facts.get('ifrs-full',{})
    groups=defaultdict(list)
    for k,tags in fields.items():
        for t in tags:
            for r in facts.get(t,{}).get('units',{}).get('USD',[]):
                if r.get('form','').split('/')[0] not in ('10-Q','10-K','20-F','40-F') or r.get('end','')<cut or not math.isfinite(r['val']):continue
                groups[r['accn']].append((k,t,r))
    def days(a,b):return (date.fromisoformat(b)-date.fromisoformat(a)).days+1
    for acc,rows in sorted(groups.items(),key=lambda g:max(x[2]['filed'] for x in g[1]),reverse=True):
        end=max(r['end'] for _,_,r in rows)
        if end<recent:continue
        periods=[r['start'] for k,t,r in rows if k in ('net','flow','sales') and r['end']==end and r.get('start') and 75<=days(r['start'],end)<=380]
        if not periods:continue
        start=min(periods)
        months=round(days(start,end)/30.44)
        if months not in (3,6,9,12):continue
        out=dict(end=end,start=start,months=months,acc=acc,cik=int(d['cik']),filed=rows[0][2]['filed'],form=rows[0][2]['form'])
        for k,t,r in rows:
            if r['end']!=end or k in out:continue
            if k in ('net','flow','sales'):
                if r.get('start')!=start:continue
                for _,tag,u in rows:
                    if tag==t and u.get('start') and 350<=days(u['end'],end)<=380 and 350<=days(u['start'],start)<=380 and abs(days(u['start'],u['end'])-days(start,end))<=8:
                        out[k+'Prev']=u['val'];break
            elif 'start' in r:continue
            out[k]=r['val']
        if 'net' in out or 'sales' in out:return out
def run():
    symbols=set(json.loads((ROOT/'us.json').read_text()))
    mapping=defaultdict(list)
    records=download('https://www.sec.gov/files/company_tickers_exchange.json',None)
    for row in [dict(zip(records['fields'],r)) for r in records['data']]:
        s=row['ticker'] or ''
        for ticker in {s,s.replace('-','.')} & symbols:mapping[int(row['cik'])].append(ticker)
    print('mapped',len(mapping))
    result={}
    with tempfile.TemporaryFile() as tmp:
        download('https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip',tmp)
        with zipfile.ZipFile(tmp) as z:
            for cik,syms in mapping.items():
                key=f'CIK{cik:010}.json'
                if key not in z.NameToInfo:continue
                item=summary(json.loads(z.read(key)))
                if item:
                    for s in syms:result[s]=item
    print('matched',len(result),'cash flow',sum('flow' in x for x in result.values()))
    assert len(result)>3000 and 'AAPL' in result and 'RKLB' in result
    target=ROOT/'sec';target.mkdir(exist_ok=True)
    for letter in sorted(set(s[0] for s in result)):
        (target/(letter+'.json')).write_text(json.dumps({s:result[s] for s in sorted(result) if s.startswith(letter)},separators=(',',':')))
recent=(date.today()-dt.timedelta(days=480)).isoformat()
cut=(date.today()-dt.timedelta(days=870)).isoformat()
if __name__=='__main__':run()
