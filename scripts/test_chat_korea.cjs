const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const dom={},root={attachShadow:()=>({querySelector:k=>dom[k]??={}})};
const today=new Date().toISOString().slice(0,10);
const data={},f={};
for(let i=0;i<440;i++){
 const [s,name,iBoard]=[['005930','삼성전자',0],['005935','삼성전자우',0],['247540','에코프로비엠',1],['000660','SK하이닉스',0]][i]||[String(900000+i),'가상회사'+i,i%2];
 data[s]=[name,iBoard?'KOSDAQ':'KOSPI',today,101000,100000,97000,93000];
 f[s]={end:today,months:3,currency:'KRW',symbol:s+(iBoard?'.KQ':'.KS'),net:5e11,netPrev:4e11,sales:2e12,salesPrev:1e12,flow:12e10,op:1e10,fcf:4e10,assets:2e13,liabilities:1e13,checked:today};
}
data['279570']=['케이뱅크','KOSPI',today,4765,4953,5110,5724];
f['279570']={...f['005930'],symbol:'279570.KS',flow:undefined};
const contextRows={};
const ctx={document:{getElementById:()=>root,createElement:()=>({})},window:{CompanyNames:{}},
 TechnicalGuide:{marketState:m=>m?.usTest?'normal':'risk'},AbortSignal,location:{hash:''},
 fetch:async path=>({ok:true,json:async()=>
 path.endsWith('us.json')?{AAPL:['Apple','애플',today],BWXT:['BWX Technologies','BWX 테크놀로지스',today,139.17,130,127.66,169.4]}:
 path.endsWith('financials/B.json')?{BWXT:{...f['005930'],currency:'USD',symbol:'BWXT'}}:
 path.endsWith('context/B.json')?{_screen:today}:
 path.endsWith('latest.json')?{usTest:true}:path.endsWith('kr/index.json')?data:path.includes('/kr/f')?f:path.includes('/context/')?contextRows:{items:[]}})};
vm.runInNewContext(fs.readFileSync('assets/market-chat.js','utf8').replace('let busy=false','globalThis.resetPrices=()=>{koreanCache=null};globalThis.ask=answer;let busy=false'),ctx);
async function test(q,expect){
 const out=[];
 await ctx.ask(q,{replaceChildren(){out.length=0},append(el){out.push(el.textContent)}});
 const text=out.join(' ');
 for(const v of expect)assert.ok(text.includes(v),q+' => '+text);
 if(text.includes('BWXT'))return;
 assert.ok(!text.includes('$')&&!text.includes('달러'),text);
}
(async()=>{
 await test('있으면 팔아?',['어느 종목']);
 await test('Bwxt 사?',['BWXT','장기 추세']);
 await test('있으면 팔아?',['BWXT','보유 중인 경우','보유 주의']);
 await test('왜?',['BWXT','보유 주의']);
 await test('뉴스는?',['BWX 테크놀로지스','내부자']);
 await test('그럼 계속 들고 가?',['BWXT','보유 주의']);
 await test('없으면 사도 돼?',['BWXT','장기 추세']);
 await test('그럼 만약 내가 가지고 있으면 팔까?',['BWXT','보유 주의']);
 await test('삼성전자',['005930','매수 검토']);
 await test('이미 샀는데?',['005930','보유 유지 검토']);
 await test('추매는?',['005930','매수 검토']);
 await test('삼전 사도 돼?',['삼성전자','005930','101,000원','매수 검토']);
 await test('재무제표는?',['2조','005930']);
 await test('삼성전자우 살까?',['005935']);
 await test('005930',['삼성전자']);
 await test('에코프로비엠 보유할까?',['KOSDAQ','247540']);
 await test('하이닉스 사도 돼?',['000660']);
 await test('삼전과 하이닉스',['종목을 골라','005930','000660']);
 await test('한국 주식 뭐 살까?',['한국 주식 후보']);
 await test('첫 번째는?',['매수 검토']);
 await test('두 번째 있으면 팔아?',['보유 유지 검토']);
 await test('코스닥 종목 추천',['KOSDAQ 후보']);
 for(const q of ['한국 주식 뭐살래','국내주식 뭐살지 알려줘','한국 주식 뭐가 괜찮아','국장 어디 투자해','한국 주식 뭐사면되','한국 주식 뭐사','한국 주식 추천','국장 뭐 살까?','국내주식 top3','한국은?','한국 주식도 알려줘','한국 증시에서 매수할 만한 주식','우리나라 주식 3개 골라줘'])await test(q,['한국 주식 후보 3개','매출 증가율']);
 for(const q of ['K뱅크 사도되','케이뱅크 사도되','케뱅 사도돼'])await test(q,['279570','5,110원','매수 피하기']);
 await test('코스피 3개만',['KOSPI 후보']);
 await test('한국 전쟁나면 어떤 주식 사야 해',['한국 방산 기업']);
 const prior=new Date(Date.now()-86400000).toISOString().slice(0,10);
 const c=contextRows['005930']={screen:today,news:[],trades:[[today,'Sale','1'],[today,'Sale','2']]};
 await test('삼성전자 사도 돼?',['매수 검토','매매 참고만']);
 c.trades.push([prior,'Sale','100']);
 await test('삼성전자 사도 돼?',['분할 매수 후보','여러 날 매도']);
 c.screen='2020-01-01';
 await test('삼성전자 사도 돼?',['매수 검토']);
 c.screen=today;
 c.trades.push([today,'Buy','100']);
 await test('삼성전자 사도 돼?',['매수 검토','매수·매도 혼재']);
 c.news=[[today,'공급계약 해지'],[today,'공급계약 해지']];
 await test('삼성전자 사도 돼?',['신규 매수 대기','부정적 뉴스']);
 await test('삼성전자 보유중',['보유 주의']);
 data['005930'][3]=95000;ctx.resetPrices();
 await test('삼성전자 보유중',['일부 매도 검토']);
 c.news=[[today,'공급계약 체결']];
 c.trades=[[today,'Buy','100'],[prior,'Buy','500']];
 await test('삼성전자 사도 돼?',['주가 회복 확인','여러 날 매수']);
 data['005930'][3]=101000;ctx.resetPrices();
 await test('999999',['한국 종목 확인 필요']);
 f['005930'].currency='USD';
 await test('삼성전자',['매수 판단 보류']);
 console.log('Korean chat tests passed');
})();
