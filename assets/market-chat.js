(()=>{
const host=document.getElementById('market-chat');
if(!host)return;
const ui=host.attachShadow({mode:'open'});
ui.innerHTML=`<style>
:host{display:block;font:16px/1.55 system-ui,sans-serif;color:#142e38}
section{max-width:760px;margin:auto;height:100vh;height:100dvh;display:flex;flex-direction:column;box-sizing:border-box;padding:0 16px env(safe-area-inset-bottom)}
header{display:flex;align-items:center;gap:16px;font-size:20px;font-weight:750;padding:15px 0;border-bottom:1px solid #deebe6}
header a{margin:0;text-decoration:none;color:#076554;font-size:24px;line-height:1.3;padding:4px 10px}
#ideas{text-align:center;margin:auto 0;padding:20px 0}
#log:empty{flex:0}#log:not(:empty)+#ideas{display:none}
small{text-align:center;color:#506472;display:block;font-size:14px;margin:6px 0}
button,input{font:inherit;border:1px solid #c2d6d3;border-radius:12px;padding:10px;min-width:0}
button{cursor:pointer;background:#ecf9f4;color:#105747;margin:3px 2px}
form{display:flex;gap:5px;margin:10px 0}input{flex:1;background:white;color:#152f38}form button{background:#076554;color:white;margin:0}
article{border-radius:14px;background:#f1f5f7;padding:13px;margin:10px 0;white-space:pre-line;overflow-wrap:anywhere;max-width:85%}
article.me{margin-left:auto;width:fit-content;background:#116555;color:white}
strong,a{display:block}strong{font-size:18px;margin-bottom:5px}a{color:#075e75;margin-top:6px}
#log{flex:1;min-height:0;overflow:auto}
</style><section><header><a href="./" aria-label="메인으로 돌아가기">←</a>주식채팅</header>
<div id="log" role="log" aria-live="polite"></div>
<div id="ideas"><button>엔비디아 지금 사도 돼?</button><button>로켓랩(RKLB) 보유할까?</button><button>금리가 오르면 기술주는?</button><button>중동 전쟁과 항공주는?</button></div>
<form><input aria-label="주식 또는 경제 질문" required maxlength="180" autocomplete="off" placeholder="미국 종목명이나 티커, 경제 질문"><button>질문</button></form>
<small>종가와 재무제표 · 규칙형 분석 · 투자 참고용</small></section>`;
const $=s=>ui.querySelector(s),log=$('#log'),input=$('input');
const topics=[
[/대만|taiwan/i,'대만에서 반도체 공급이 막히면 칩을 설계하는 엔비디아와 기기를 만드는 애플 모두 제품 출하가 늦어질 수 있어요.'],
[/관세|무역|tariff/i,'관세가 오르면 수입 비용이 늘어요. 판매가를 올리기 어려운 유통사와 해외 생산 비중이 높은 기업은 이익이 줄 수 있어요.'],
[/유가|원유|중동|호르무즈|이란|이스라엘|사우디|석유|항공주|oil|iran/i,'원유 공급이 줄어 유가가 오르면 항공사는 연료비가 늘고 원유 생산사는 더 높은 가격에 팔 수 있어요. 유가가 내리면 반대예요.'],
[/중국|미중|수출규제|china/i,'미국과 중국 사이에 수출 제한이 늘면 반도체 회사가 팔 수 있는 제품이 줄어요. 중국 매출이 큰 기업일수록 영향을 확인해야 해요.'],
[/우크라|러시아|유럽|russia|ukraine/i,'유럽의 가스 공급이 줄면 공장 운영비가 올라 화학·제조업 이익이 줄 수 있어요. 공급이 정상화되면 비용 부담이 낮아져요.'],
[/전쟁|분쟁|국제|정세|지정학|북한|군사|나토|쿠바|휴전|war\b/i,'갈등으로 운송이 막히면 제조업 비용이 늘 수 있어요. 방산주는 실제 정부 주문이 늘어야 매출로 이어져요.'],
[/물가|인플레|CPI|PCE|inflation/i,'물가가 예상보다 많이 오르면 금리 인하가 늦어질 수 있어요. 그러면 미래 이익에 기대가 큰 기술주가 부담을 받아요.'],
[/금리|연준|국채|채권|파월|fed|fomc|rate/i,'금리가 오르면 예금이나 채권의 매력이 커져 기술주에 불리할 수 있어요. 금리 인하는 부담을 덜지만 경기 침체 때문이라면 매출도 살펴야 해요.'],
[/달러|환율|원화|환전|dollar/i,'달러가 강해지면 미국 기업이 해외에서 번 돈을 달러로 바꿀 때 금액이 줄 수 있어요. 해외 매출이 큰 기업에 부담이에요.'],
[/고용|실업|침체|소비|경기|GDP|거시|경제|증시|시황|시장|뉴스|주식시장/i,'고용이 약해지고 소비가 줄면 자동차나 여행처럼 구매를 미룰 수 있는 업종의 매출이 먼저 둔화될 수 있어요.'],
[/은행|신용|유동성|금융/i,'은행이 대출을 줄이면 빚을 내서 운영하는 기업의 비용 부담이 커져요. 현금이 부족한 회사의 주가가 더 흔들릴 수 있어요.']
];
const aliases={
 RKLB:['로켓랩','로켓랩USA','Rocket Lab'],IONQ:['아이온큐','아이온큐스'],SOFI:['소파이','소파이테크놀로지스'],ACHR:['아처에비에이션','아처항공'],JOBY:['조비','조비에비에이션'],RGTI:['리게티','리게티컴퓨팅'],QBTS:['디웨이브','디웨이브퀀텀'],QUBT:['퀀텀컴퓨팅'],BBAI:['빅베어AI','빅베어에이아이'],SOUN:['사운드하운드','사운드하운드AI'],LUNR:['인튜이티브머신스'],ASTS:['AST스페이스모바일','에이에스티스페이스모바일'],PL:['플래닛랩스'],KULR:['쿨러테크놀로지'],OKLO:['오클로'],SMR:['뉴스케일파워','뉴스케일'],HIMS:['힘스','힘스앤허스'],OPEN:['오픈도어'],ONDS:['온다스'],NBIS:['네비우스'],IREN:['아이렌'],PLUG:['플러그파워'],AUR:['오로라이노베이션'],RXRX:['리커전','리커전파마슈티컬스'],TEM:['템퍼스AI','템퍼스에이아이'],CRSP:['크리스퍼테라퓨틱스'],U:['유니티'],HOOD:['로빈후드'],GME:['게임스탑'],RIVN:['리비안'],LCID:['루시드'],NIO:['니오'],MARA:['마라홀딩스'],RIOT:['라이엇플랫폼스']
};
const norm=x=>x.toUpperCase().replace(/[\s,.·()\-]/g,'');
function match(q,items,extra){
 const key=norm(q),words=q.toUpperCase().match(/\$?[A-Z]+(?:[.-][A-Z]+)?/g)||[];
 const universe=new Set([...items.map(x=>x.symbol),...Object.keys(extra)]);
 const direct=new Set();
 for(let w of words){
  const s=w.replace(/^\$/,'');
  if(!universe.has(s))continue;
  if(words.length===1&&q.trim().toUpperCase().startsWith(s)&&/^(사도|보유|팔까|매수|매도|지금|살까)/.test(key.slice(s.length))) {direct.add(s);continue;}
  if(w[0]!=='$'&&key!==norm(s)&&(/^(CPI|GDP|SO|IT|ON|ALL|ARE|A|GO|NOW|AI|CEO|ETF|US|UK|NY|USD|IPO|FOMC|FED|PCE|EPS|PE|PER|USA|TV|EV|AM|PM|FOR|BY|OF|BE|AT|OR|IS|AN|CAN|TO|IN|DO|COSTS|OUT)$/.test(s)||words.length>1&&s.length<3))continue;
  direct.add(s);
 }
 let best=0,hits=new Set();
 for(const s of universe){
  const [en,ko]=extra[s]||[];
  const simple=en?.replace(/[, ]+(?:Inc\.?|Corp(?:oration)?\.?|Ltd\.?|Holdings|Limited|Technologies|Class [AB]|Common Stock)\b.*$/i,'');
  for(const a of [...(window.CompanyNames?.[s]||[]),...(aliases[s]||[]),ko,en,simple]){
   if(!a)continue;
   const k=norm(a);
   if(k.length<2||k.length<best)continue;
   if(/^[A-Z0-9]+$/.test(k)){
    if(k.length<4||!q.toUpperCase().replace(/[^A-Z0-9]+/g,' ').split(' ').includes(k)&&!key.startsWith(k))continue;
    if(k===norm(simple||'')&&/^(MARKET|GLOBAL|FIRST|UNITED|AMERICAN|CHINA|ENERGY|TECHNOLOGY|FINANCIAL|BANK|NATIONAL|POWER|CAPITAL|INTERNATIONAL|HOLDINGS|STOCK|GOLD|SILVER|REAL|WORLD|TRUST|GROUP|APPLE)$/.test(k)&&key!==k&&s!=='AAPL')continue;
   }else if(!key.includes(k))continue;
   if(k.length>best){best=k.length;hits.clear()}
   hits.add(s);
  }
 }
 if(direct.size===1&&hits.has([...direct][0]))return [...direct];
 if(direct.size===1&&best>2&&/[가-힣]/.test(q)&&[...hits].some(s=>key.startsWith(norm(extra[s]?.[1]||'!'))))return [...hits];
 if(direct.size&&!(best>=4&&words.length>1))return [...direct];
 return [...hits];
}
function statement(f,q,age){
 const num=Number.isFinite;
 const missing={limited:true,reason:'최근 분기 재무제표를 확인하지 못해 재무 판단을 보류해요.'};
 if(!f||!/^\d{4}-\d{2}-\d{2}$/.test(f.end)||!(/^[A-Z-]{1,9}$/.test(f.symbol))||!(age(f.end)>=0))return missing;
 const stale=age(f.end)>185||!(age(f.checked)<=21);
 const fmt=x=>{
  const n=Math.abs(x),[div,u]=n>=1e8?[1e8,'억']:n>=1e4?[1e4,'만']:[1,''];
  return (x<0?'−':'')+(n/div).toLocaleString('ko-KR',{maximumFractionDigits:2})+u+' 달러';
 };
 const change=(v,p)=>{if(!num(p)||p<=0)return '';
 const d=(v/p-1)*100;
 return Math.abs(d)<0.05?'전년 동기와 비슷해요':'전년 동기보다 '+Math.abs(d).toFixed(1)+'% '+(d>0?'늘었어요':'줄었어요')};
 const lines=[];
 const risk=[];
 if(num(f.sales)){
  lines.push((f.operatingOnly?'영업수익은 ':'매출은 ')+(change(f.sales,f.salesPrev)||fmt(f.sales)+'예요')+'.');
  if(f.salesPrev>0&&f.sales<f.salesPrev*.9)risk.push('매출 감소');
 }
 if(num(f.net)){
  let word=f.net<0?'순손실':f.net>0?'순이익':'순이익';
  let note='';
  if(num(f.netPrev)){
   if(f.netPrev<0&&f.net>0)note='흑자로 돌아섰어요';
   else if(f.netPrev>0&&f.net<0)note='적자로 돌아섰어요';
   else if(f.netPrev<0&&f.net<0)note=f.net<f.netPrev?'전년 동기보다 적자가 커졌어요':f.net>f.netPrev?'전년 동기보다 적자가 줄었어요':'적자 규모가 같아요';
   else if(f.netPrev>0)note=change(f.net,f.netPrev);
  }
  lines.push(word+'은 '+fmt(Math.abs(f.net))+(note?'예요. '+note:'예요')+'.');
  if(f.net<=0||f.netPrev>0&&f.net<f.netPrev*.75)risk.push('이익 약화');
 }
 if(num(f.flow)){
  lines.push(f.flow<0?'영업으로 현금이 '+fmt(-f.flow)+' 빠져나갔어요.':'영업으로 남긴 현금은 '+fmt(f.flow)+'예요.');
  if(f.flow<=0)risk.push('영업 현금 부족');
 }
 if(num(f.assets)&&num(f.liabilities)&&f.assets<f.liabilities){
  lines.push('전체 부채가 자산보다 많아요.');risk.push('자본 부족');
 }else if(num(f.current)&&num(f.due)&&f.current<f.due){
  lines.push('1년 안에 갚을 부채가 단기 자산보다 많아요.');
  if(f.current<f.due*.7&&f.fcf<0)risk.push('단기 부담');
 }
 if(num(f.debt)&&num(f.cash)&&f.debt>f.cash&&f.flow<0&&f.cash<(-f.flow*2)){
  lines.push('빚이 보유 현금보다 많고, 현금도 최근 영업에서 빠져나간 돈의 두 배가 안 돼요.');risk.push('현금 부족');
 }
 if(f.op<0&&f.net>=0){risk.push('영업적자');lines.push('순이익과 별개로 본업은 적자예요.')}
 const details=[];
 if(/영업|이익|재무|재표|제표|실적|매출|순익|이익|적자|흑자|현금|부채|자산|빚|얼마/.test(q)){
  for(const [k,label] of [['sales',f.operatingOnly?'영업수익':'매출'],['op','영업이익'],['fcf','잉여현금흐름'],['cash','현금·현금성 자산'],['debt','총차입금'],['liabilities','총부채'],['assets','총자산']]){
   if(num(f[k]))details.push(label+' '+fmt(f[k]));
  }
  if(!num(f.flow))details.push('영업현금흐름 미확인');
  if(!num(f.net))details.push('순이익 미확인');
  if(!num(f.sales))details.push('매출 미확인');
 }
 const limited=stale||![f.net,f.flow,f.assets,f.liabilities].every(num);
 const warning=stale?'오래된 자료라 현재 판단에 쓰지 않았어요. ':limited?'일부 손익·현금흐름·자산부채 자료가 부족해요. ':'';
 return {limited,risky:!stale&&risk.length>0,
 reason:warning+f.end+'까지 '+f.months+'개월간 '+lines.slice(0,3).join(' ')+(lines.length>3?' '+lines.slice(3).join(' '):''),
 details:details.join(' · '),
 url:'https://finance.yahoo.com/quote/'+f.symbol+'/financials/',source:'Yahoo Finance · 분기 재무제표 ↗'};
}

function outside(s,row,held,m,add,say,age){
 const [en,ko,date,px,ma20,ma50,ma200]=row;
 const name=aliases[s]?.[0]||ko||en||s;
 const label=name+' ('+s+') · ';
 const state=TechnicalGuide.marketState(m);
 const fmt=n=>'$'+n.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:4});
 const missing=!(age(date)>=0&&age(date)<=5&&date===listings?.data?.AAPL?.[2]&&Number.isFinite(px)&&px>0);
 if(missing)say(label+'판단 보류','최근 종가가 확인되지 않아요. 거래가 멈췄거나 시세 갱신이 늦었을 수 있어요.');
 else if(![ma20,ma50,ma200].every(v=>Number.isFinite(v)&&v>0))
 say(label+'판단 보류','최근 200거래일의 평균 가격을 확인하기에 자료가 부족해요.');
 else if(state==='unknown')say(label+'판단 보류','시장 위험 자료가 아직 갱신되지 않았어요.');
 else{
  const rising=px>ma20&&ma20>ma50&&ma50>ma200;
  const falling=px<ma20&&ma20<ma50&&ma50<ma200;
  const evidence='종가가 최근 50거래일 평균('+fmt(ma50)+')'+(px>ma50?'보다 높아요.':px<ma50?'보다 낮아요.':'과 같아요.');
  if(held&&falling)say(label+'일부 매도 검토','최근 주가가 계속 약해지고 있어요. '+evidence);
  else if(held)say(label+(rising&&state!=='risk'?'보유 유지 검토':'보유 주의'),evidence+(state==='risk'?' 시장 전체의 위험 신호도 커졌어요.':rising?' 단기와 장기 흐름이 모두 좋아요.':' 상승 흐름이 뚜렷하지 않아요.'));
  else if(state==='risk')say(label+'지금은 매수 대기','시장 전체의 위험 신호가 커졌어요. '+evidence);
  else if(rising&&px<=ma20*1.08&&px>=5)say(label+'매수 검토','최근 평균 가격이 꾸준히 높아지고 있어요. '+evidence);
  else say(label+'지금은 매수 대기',px<5?'주가가 5달러 미만이라 이 분석에서는 매수 판단을 보류해요.':rising?'최근 20거래일 평균보다 8% 넘게 올라 가격이 안정되는지 지켜볼 때예요.':evidence+' 아직 꾸준한 상승 흐름을 확인하기 어려워요.');
 }
 if(date&&Number.isFinite(px))add('small',date+' 종가 '+fmt(px)+(missing?' · 과거 자료':''));
 add('small','미국 추가 종목 · 거래량 미반영');
 add('a',en+' ↗').href='https://finance.yahoo.com/quote/'+encodeURIComponent(s.replace('.','-'))+'/';
}
let listings=null;
async function universe(){
 if(listings&&Date.now()-listings.at<900000)return listings.data;
 const data=await get('market/chat/us.json');
 if(!data||!Array.isArray(data.AAPL))throw Error();
 listings={data,at:Date.now()};return data;
}
const get=async path=>{const r=await fetch(path,{cache:'no-cache',signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error();return r.json()};
let last='',held=false;
async function answer(q,box){
 function add(tag,t){const el=document.createElement(tag);el.textContent=t;box.append(el);return el}
 let report;
 function say(a,b){
  box.replaceChildren();
  if(report){
   if(report.limited||report.risky){
    if(a.endsWith('매수 검토'))b=report.limited?'주가 흐름은 좋지만 재무 자료를 더 확인해야 해요.':'주가 흐름은 좋지만 재무 위험이 있어 매수는 기다리는 쪽이에요.';
    a=a.replace(/매수 검토$/,report.limited?'매수 판단 보류':'지금은 매수 대기').replace(/보유 유지 검토$/,'보유 주의');
    if(report.limited)a=a.replace(/일부 매도 검토$/,'보유 주의');
   }
   if(report.risky||report.limited)b=b.replace('아직 보유량을 줄일 신호는 없어요.','');
  }
  add('strong',a);
  if(report){
   add('div',report.reason);
   if(report.details)add('small',report.details);
   
  }
  add('div',b);
  if(report?.url)add('a',report.source).href=report.url;
 }
 const topic=topics.find(([re])=>re.test(q));
 const [extra,index,m,home]=await Promise.all([universe().catch(()=>null),...['forecasts/by-symbol/index.json','market/latest.json',...(topic?['market/home.json']:[])].map(p=>get(p).catch(()=>null))]);
 const hits=match(q,index?.items||[],extra||{});
 if(hits.length>1){last='';return say('판단 보류 · 종목을 골라 주세요.',hits.slice(0,5).join(' 또는 ')+' 중 한 종목의 영문 코드를 입력해 주세요.')}
 const follow=/^(그럼 *|그건 *|이건 *|그거 *|이거 *)?(왜|계속|팔|보유|살까|사도|추가|매도|매수|가지고|더 사|이미|재무|실적|부채|현금|매출|적자|흑자|순이익|영업이익|빚|영업현금|자산|영업적자)/.test(q)&&!/[a-z]/i.test(q)&&q.length<22;
 const s=hits[0]||(follow?last:'');
 const age=d=>(Date.now()-Date.parse(d))/86400000;
 if(s){
 const holding=/팔|매도|보유|가지고|들고|샀|손절|익절|홀딩/.test(q.replace(/팔란티어|페이팔/g,''));
 held=/추가|더 사|미보유|안 샀|없어|매수|살까|사도/.test(q)?false:holding||(!hits.length&&held);
 last=s;
 const filings=await get('market/chat/financials/'+s[0]+'.json').catch(()=>null);
 report=statement(filings?.[s]?.symbol===s.replace('.','-')?filings[s]:null,q,age);
 if(!index?.items.some(item=>item.symbol===s)){
  if(!extra?.[s])return say('판단 보류','추가 종목 시세를 확인하지 못했어요. 잠시 뒤 다시 시도해 주세요.');
  outside(s,extra[s],held,m,add,say,age);
 }else{
 const e=await StockSnapshot.reader((url)=>fetch(url,{cache:'no-cache',signal:AbortSignal.timeout(12000)})).stock(index,s);
 const p=TechnicalGuide.plan(e,null,m),h=p.holding;
 const label=(window.CompanyNames?.[s]?.[0]||s)+' · ';
 if(!e.fresh||e.status!=='ready'||!(e.price>0)||!(age(e.asOf)>=0&&age(e.asOf)<=5)||p.code==='unavailable'||h.code==='unavailable')
 say(label+'판단 보류', '최근 종가나 시장 위험 자료를 충분히 확인할 수 없어요.');
 else{
 const reason={buy:p.strategy==='breakout'?'최근 고점을 넘었고 사이트의 위험 기준도 통과했어요.':'상승 흐름에서 잠시 내렸다가 다시 올랐고 위험 기준도 통과했어요.',avoid:p.market==='risk'?'시장 전체의 위험 신호가 커졌어요.':'최근 몇 달의 주가 흐름이 약해요.',confirm:'가격이 다시 올라 힘을 되찾는지 확인이 필요해요.',overextended:'이미 많이 올라 지금 사면 작은 조정에도 손실이 커질 수 있어요.',riskwait:'기대할 수 있는 이익에 비해 손실 위험이 커요.',breakout:'최근 55거래일의 최고가를 넘는지 지켜볼 때예요.',pullback:'상승 흐름이지만 가격이 쉬었다가 다시 오르는지 확인이 필요해요.'};
 if(held&&h.code==='reduce')say(label+'일부 매도 검토','몇 달간의 흐름이 약해졌거나, 주가가 이전에 하락을 멈췄던 가격 아래로 내려갔어요.');
 else if(held&&h.code==='protect')say(label+'보유 주의','주가 흐름이 약해졌어요. 더 떨어질 경우 감당할 수 있는 손실 범위를 먼저 확인하세요.');
 else if(held)say(label+'보유 유지 검토','현재 가격 흐름이 유지되고 있어요. 아직 보유량을 줄일 신호는 없어요.');
 else say(label+(p.code==='buy'?'매수 검토':'지금은 매수 대기'),reason[p.code]||'아직 꾸준히 오르는 흐름이 뚜렷하지 않아요.');
 }
 add('small',s+' · '+e.asOf+' 종가 '+(Number.isFinite(e.price)?'$'+e.price.toFixed(2):'미확인'));
 add('a','종목 분석 보기').href='stocks.html?symbol='+encodeURIComponent(s);
 }
 }else{
 last='';
 if(!topic)return say('판단 보류',index&&extra?'미국 상장 종목을 찾지 못했어요. 영문 티커로 다시 입력해 주세요. 예시로 $RKLB처럼 쓸 수 있어요.':'종목 목록을 불러오지 못했어요. 잠시 후 다시 시도해 주세요.');
 say('매매 판단 보류 · 이 이슈만으로는 부족해요.',topic[1]);
 }
 if(topic){
 if(s)add('div','시장 변수 · '+topic[1]);
 const id=/달러|환율|원화/.test(q)?'DTWEXBGS':/금리|국채|연준|물가|채권/.test(q)?'DGS10':'';
 const i=m?.indicators?.find(x=>x.id===id&&x.status==='ready'&&Number.isFinite(x.value)&&age(x.asOf)>=0&&age(x.asOf)<=7);
 if(i)add('small',(id==='DGS10'?'미국 10년물 국채 수익률 '+i.value+'%':'미국 광의 달러 지수 '+i.value)+' · '+i.asOf);
 const news=home?.news?.find(n=>/^https:\/\//.test(n.url)&&age(n.publishedAt)>=0&&age(n.publishedAt)<3&&topic[0].test(n.headlineKo+' '+n.title));
 add('small','조건별 영향 설명입니다. 실제 사건 발생 여부는 별도로 확인하세요.');
 if(news){const a=add('a','관련 보도 · '+news.publishedAt.slice(0,10)+' · '+(news.headlineKo||news.title));a.href=new URL(news.url).href;a.target='_blank';a.rel='noopener noreferrer'}
 }
}
let busy=false;
$('#ideas').onclick=e=>{if(!busy&&e.target.tagName==='BUTTON'){input.value=e.target.textContent;$('form').requestSubmit()}};
$('form').onsubmit=async ev=>{
 ev.preventDefault();const q=input.value.trim();if(!q||busy)return;
 busy=true;input.value='';
 const me=document.createElement('article'),box=document.createElement('article');
 me.className='me';me.textContent=q;box.textContent='자료 확인 중…';log.append(me,box);log.scrollTop=log.scrollHeight;
 try{await answer(q,box)}catch{box.textContent='판단 보류\n자료를 확인하지 못했어요. 잠시 후 다시 질문해 주세요.'}
 busy=false;log.scrollTop=log.scrollHeight;
};
})();