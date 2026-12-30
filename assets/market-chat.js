(()=>{
const host=document.getElementById('market-chat');
if(!host)return;
const ui=host.attachShadow({mode:'open'});
ui.innerHTML=`<style>
:host{display:block;font:16px/1.55 system-ui,sans-serif;color:#142e38}
section{max-width:760px;margin:auto;height:100vh;height:100dvh;display:flex;flex-direction:column;box-sizing:border-box;padding:0 16px env(safe-area-inset-bottom)}
header{display:flex;align-items:center;gap:16px;font-size:20px;font-weight:750;padding:15px 0;border-bottom:1px solid #deebe6}
header a{margin:0;text-decoration:none;color:#076554;font-size:24px;line-height:1.3;padding:4px 10px}
#picks{text-align:center}#picks button{padding:7px 10px;font-size:15px}article button{display:block;text-align:left;width:100%}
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
<div id="ideas"><button>삼성전자 지금 사도 돼?</button><button>금리가 오르면 기술주는?</button><button>중동 전쟁이 길어지면?</button></div>
<div id="picks"><button>한국 주식 추천</button><button>미국 주식 추천</button></div>
<form><input aria-label="주식 또는 경제 질문" required maxlength="180" autocomplete="off" placeholder="한국·미국 종목명, 코드, 경제 질문"><button>질문</button></form>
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
const won=n=>Math.round(n).toLocaleString('ko-KR')+'원';
const krAlias={'K뱅크':'279570','K은행':'279570','KBANK':'279570','케뱅':'279570','카뱅':'323410','삼전':'005930','삼전우':'005935','삼성전자우선주':'005935','삼성전자보통주':'005930','하이닉스':'000660','에스케이하이닉스':'000660','네이버':'035420','현대차':'005380','현대자동차':'005380','기아차':'000270','엘지에너지솔루션':'373220','엘지엔솔':'373220','LG엔솔':'373220','삼바':'207940','에코프로비엠':'247540','한화에어로':'012450','포스코홀딩스':'005490','두산에너빌리티':'034020','삼성에스디아이':'006400','케이티':'030200','엘지화학':'051910','셀트리온':'068270','카카오':'035720','케이비금융':'105560','현대일렉트릭':'267260','에이치엘비':'028300'};
let koreanCache;
async function korea(){
 if(koreanCache&&Date.now()-koreanCache.time<900000)return koreanCache;
 const data=await get('market/chat/kr/index.json');
 if(!Array.isArray(data['005930'])||!Array.isArray(data['247540']))throw Error();
 const boards={},items={},names={};
 for(const [code,[name,board,...prices]] of Object.entries(data)){
  if(!['KOSPI','KOSDAQ'].includes(board)||!/^\d{4}[A-Z0-9]{2}$/.test(code))continue;
  items[code]=[board,name,...prices];
  (names[norm(name)]??=[]).push(code);
  const group=boards[board]??={dates:{},state:'unknown'};
  const [d,x,,b]=prices;
  if(d&&x>0&&b>0){const v=group.dates[d]??=[0,0];v[0]++;if(x>=b)v[1]++}
 }
 for(const group of Object.values(boards)){
  const latest=Object.entries(group.dates).filter(([,v])=>v[0]>=200).sort().at(-1);
  if(!latest)continue;
  group.date=latest[0];group.share=latest[1][1]/latest[1][0];
  group.state=group.share<.25?'risk':group.share<.45?'watch':'normal';
 }
 for(const [name,s] of Object.entries(krAlias))if(items[s])names[norm(name)]??=[s];
 return koreanCache={items,boards,names,time:Date.now()};
}
function koreanHits(q,kr){
 const raw=q.toUpperCase().trim(),key=norm(q);
 const codes=[...raw.matchAll(/(?:^|[^A-Z0-9])A?(\d{4}[0-9A-Z]{2})(?:\.(KS|KQ))?(?![A-Z0-9]|원|달러)/g)].map(x=>x[1]);
 if(codes.length)return [...new Set(codes)];
 if(!kr||/미국주식|미국종목|미국주식중/.test(key)||/\$[A-Z]/.test(raw))return [];
 const domestic=/한국|국내|국장|코스피|코스닥/.test(key);
 if(/^(삼성|삼성주식)(은|이|어때|살까|사도|지금|\?|$)/.test(key))return ['005930','005935'].filter(s=>kr.items[s]);
 const hits=[];
 for(const [name,ids] of Object.entries(kr.names)){
  if(!name||!key.includes(name))continue;
  if(name.length<=2&&/^[가-힣]+$/.test(name)&&!raw.includes(name)&&/^(한국|미국|국내|국장|코스피|코스닥)\s/.test(raw)&&!key.slice(2).includes(name))continue;
  if(name==='국전'&&!key.replace(/한국전쟁|미국전쟁/g,'').includes(name))continue;
  if(['대상','대신','우리','동일','한화','한진','동양','화성','금호','미래'].includes(name)&&key!==name&&!key.startsWith(name))continue;
  if(name.length<=2&&/^[가-힣]+$/.test(name)&&!['삼전','삼바','기아'].includes(name)&&key!==name&&!domestic&&!new RegExp('^'+name+'(은|는|이|가|을|를|주식|지금|주가|팔|살|사도|어때|보유|매수|매도|실적|재무|[?])').test(key))continue;
  if(/^[A-Z0-9]+$/.test(name)&&name!=='NAVER'&&!domestic&&(/^[A-Z]{1,3}$/.test(name)||!/^[A-Z0-9]+$/.test(raw)&&!key.startsWith(name)))continue;
  
  
  const pos=key.indexOf(name);
  hits.push({pos,end:pos+name.length,ids});
 }
 const best=hits.filter(x=>!hits.some(y=>y!==x&&y.pos<=x.pos&&y.end>=x.end));
 return [...new Set(best.flatMap(x=>x.ids))];
}
function krTopic(q){
 if(/금리|연준|국채/.test(q))return '금리가 오르면 빚이 많은 기업의 이자 부담이 커져요. 반대로 금리가 내리면 부담이 줄지만 매출도 함께 확인하세요.';
 if(/환율|달러|원화/.test(q))return '원화가 약해지면 달러 매출을 원화로 바꾼 금액은 늘지만, 수입 원가와 외화 빚도 커질 수 있어요.';
 if(/대만|중국|미중|관세/.test(q))return '한국 반도체 기업은 수출 규제와 부품 조달 차질을 함께 봐야 해요. 실제 수출액과 고객 주문 변화를 확인하세요.';
 if(/중동|유가|이란|호르무즈/.test(q))return '유가와 원·달러 환율이 함께 오르면 한국 항공사와 원료 수입 기업의 비용 부담이 커져요. 반대로 둘 다 내리면 부담이 줄어요.';
 if(/전쟁|분쟁|북한|군사|방산|휴전|종전/.test(q))return '한국 방산 기업은 실제 수출 계약과 납품 일정을, 수입 기업은 원화 약세와 운송비 변화를 살펴보세요.';
 return '';
}

const banks=new Set('279570 323410 024110 006220 007330 105560 138930 139130 175330 316140 055550 086790'.split(' '));
// Supplemental figures are specific to the issuer and reporting period.
const bankNotes={'279570.KS/2026-09-30':{
 delinquency:.62,previous:.60,bis:19.6,
 creditUrl:'https://www.yna.co.kr/amp/view/AKR20261030115100002',
 capitalUrl:'https://corp.kt.com/attach/irdata/10906/3Q26_KT_NDR_PT_KOR_FIN_%EC%B6%94%EA%B0%80.pdf#page=14'
}};
function bankStatement(f,q,age){
 const limited={limited:true,bank:true,reason:'최근 은행 실적을 확인하지 못해 가격 흐름만 보여드려요.'};
 if(!f||f.currency!=='KRW'||!(age(f.end)>=0&&age(f.end)<=185&&age(f.checked)<=21)||!Number.isFinite(f.net))return limited;
 const note=bankNotes[f.symbol+'/'+f.end],n=f.net,p=f.netPrev;
 const amount=v=>(Math.abs(v)/1e8).toLocaleString('ko-KR',{maximumFractionDigits:1})+'억 원';
 const delta=n>0&&p>0?(n/p-1)*100:null;
 const comparison=delta!==null?('전년 동기보다 '+Math.abs(delta).toFixed(1)+'% '+(delta>0?'늘었어요.':delta<0?'줄었어요.':'변동이 없어요.')):n>0&&p<0?'흑자로 돌아섰어요.':n<0&&p>0?'적자로 돌아섰어요.':'';
 let reason=f.end+'까지 3개월간 '+(n<0?'순손실':'순이익')+'은 '+amount(n)+'이에요. '+comparison;
 if(note)reason+=' 연체율은 전 분기 '+note.previous.toFixed(2)+'%에서 '+note.delinquency.toFixed(2)+'%로 소폭 올랐어요. 손실에 대비한 자기자본비율(BIS)은 '+note.bis+'%예요.';
 else reason+=' 같은 분기의 연체율과 은행 자본비율은 따로 확인해야 해요.';
 const details=[];
 if(/실적|재무|자산|부채|자본|현금|연체|BIS|건전성/i.test(q)){
  for(const [k,label] of [['assets','자산'],['liabilities','부채'],['equity','자본']])if(Number.isFinite(f[k]))details.push(label+' '+amount(f[k]));
  if(/현금/.test(q))details.push(Number.isFinite(f.flow)?'영업현금흐름 '+(f.flow<0?'−':'')+amount(f.flow):'이번 분기 영업현금흐름 미확인');
 }
 return {bank:true,limited:false,note,reason,details:details.join(' · '),risky:n<=0||delta!==null&&delta< -25||f.equity<=0,
 url:'https://finance.yahoo.com/quote/'+f.symbol+'/financials/',source:'분기 재무제표 ↗'};
}

function statement(f,q,age){
 const num=Number.isFinite;
 const missing={limited:true,reason:'최근 분기 재무제표를 확인하지 못해 재무 판단을 보류해요.'};
 const domestic=f?.currency==="KRW";
 if(!f||!/^\d{4}-\d{2}-\d{2}$/.test(f.end)||!(domestic?/^\d{4}[A-Z0-9]{2}\.K[QS]$/.test(f.symbol):/^[A-Z-]{1,9}$/.test(f.symbol))||!(age(f.end)>=0))return missing;
 const stale=age(f.end)>185||!(age(f.checked)<=21);
 const fmt=x=>{
  const n=Math.abs(x),[div,u]=domestic&&n>=1e12?[1e12,'조']:n>=1e8?[1e8,'억']:n>=1e4?[1e4,'만']:[1,''];
  return (x<0?'−':'')+(n/div).toLocaleString('ko-KR',{maximumFractionDigits:2})+u+(domestic?' 원':' 달러');
 };
 const change=(v,p)=>{if(!num(p)||p<=0)return '';
 const d=(v/p-1)*100;
 return Math.abs(d)<0.05?'전년 동기와 비슷해요':'전년 동기보다 '+Math.abs(d).toFixed(1)+'% '+(d>0?'늘었어요':'줄었어요')};
 const lines=[];
 const risk=[];
 if(num(f.sales)){
  lines.push((f.operatingOnly?'영업수익은 ':'매출은 ')+(change(f.sales,f.salesPrev)||fmt(f.sales)+(domestic?'이에요':'예요'))+'.');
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
  lines.push(word+'은 '+fmt(Math.abs(f.net))+(domestic?'이에요':'예요')+(note?'. '+note:'')+'.');
  if(f.net<=0||f.netPrev>0&&f.net<f.netPrev*.75)risk.push('이익 약화');
 }
 if(num(f.flow)){
  lines.push(f.flow<0?'영업으로 현금이 '+fmt(-f.flow)+' 빠져나갔어요.':'영업으로 남긴 현금은 '+fmt(f.flow)+(domestic?'이에요.':'예요.'));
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

function adjust(a,b,r,f,row,state,held,p){
 if(!r||a.endsWith('판단 보류'))return [a,b];
 const prefix=a.slice(0,a.lastIndexOf(' · ')+3);
 const answer=(title,why)=>[a.includes(' · ')?prefix+title:title,why];
 if(r.bank){
  const [,,date,x,short,mid,long]=row;
  const weak=x<short&&short<mid&&mid<long;
  const why='종가가 20일 평균 '+won(short)+(x<short?'보다 낮아요.':x>short?'보다 높아요.':'과 같아요.')+(x<mid?' 50일 평균 '+won(mid)+'을 회복하는지 보세요.':' 50일 평균은 '+won(mid)+'이에요.');
  if(held)return answer(weak&&r.risky?'일부 매도 검토':weak||r.risky||r.limited||!r.note||state==='risk'||x<mid?'보유 주의':'보유 유지 검토',why);
  if(weak||state==='risk'||r.risky)return answer('지금은 매수 피하기',why);
  if(x>short*1.08)return answer('추격 매수 피하기',why);
  if(x<mid||x<short||mid<long)return answer('반등 확인 후 재검토',why);
  if(r.limited||!r.note||!Number.isFinite(f.equity))return answer('주가 강세 · 은행 건전성 확인',why);
  return answer(r.note.delinquency>r.note.previous?'연체율 안정 확인 후 재검토':'매수 검토',why);
 }
 if(held){
  if(r.limited&&a.endsWith('일부 매도 검토'))return answer('보유 주의',b);
  if((r.risky||r.limited)&&a.endsWith('보유 유지 검토'))return answer('보유 주의','주가는 버티고 있지만 다음 실적에서 이익과 현금흐름을 확인하세요.');
  return [a,b];
 }
 if(state==='risk')return answer('신규 매수 피하기','시장 위험 경보가 풀리는지 먼저 확인하세요.');
 if(r.limited){
  const [, , ,price,short,mid,long]=row||[];
  const fmt=v=>row?.[0]==='KOSPI'||row?.[0]==='KOSDAQ'?won(v):'USD '+v.toFixed(2);
  if(price>0&&mid>0){
   const weak=price<short&&short<mid&&mid<long;
   return answer(weak?'하락 흐름 · 신규 매수 주의':'매수 판단 보류','종가가 50일 평균 '+fmt(mid)+(price<mid?'보다 낮아요. 이 가격을 회복하는지 보세요.':price>mid?'보다 높아요. 실적이 뒷받침되는지 확인하세요.':'과 같아요.'));
  }
  return answer('매수 판단 보류',b);
 }
 const [, , ,x,m20,m50,m200]=row||[];
 const valid=[x,m20,m50,m200].every(v=>Number.isFinite(v)&&v>0);
 const usd=f?.currency==='KRW'?won:v=>'$'+v.toFixed(2);
 const falling=valid&&x<m20&&m20<m50&&m50<m200;
 if(r.risky){
  if(f.assets<f.liabilities||f.net<0&&f.flow<0)return answer('신규 매수 피하기',f.assets<f.liabilities?'부채가 자산보다 많아 재무 구조가 개선되는지 먼저 봐야 해요.':'적자에 현금 유출까지 겹쳤어요. 영업으로 현금이 들어오기 시작하는지 확인하세요.');
  if(f.net<=0&&f.salesPrev>0&&f.sales>f.salesPrev&&f.flow>0)return answer('매수보다 실적 개선 확인','매출은 늘었지만 아직 이익이 나지 않아요. 다음 분기에 적자가 줄면서 영업 현금도 계속 남는지 보세요.');
  return answer('신규 매수 피하기',f.current<f.due*.7&&f.fcf<0?'단기 부채가 단기 자산보다 많고 투자 후 현금도 부족해요. 다음 분기 현금 잔액을 보세요.':f.flow<=0?'영업으로 현금이 남는지 다음 분기에 다시 확인하세요.':f.net<=0||f.op<0?'분기 흑자가 확인되는지 먼저 보세요.':'매출이나 이익이 크게 줄었다면 다음 분기에 회복되는지 확인하세요.');
 }
 if(a.endsWith('매수 검토'))return [a,b];
 if(!valid)return answer('매수 조건 미충족',b);
 if(f?.currency!=='KRW'&&x<5)return answer('저가주 · 변동 위험 확인',b);
 if(falling||p?.code==='avoid')return answer('지금은 매수 피하기',x<m50?'주가가 50일 평균('+usd(m50)+')을 회복하는지 먼저 보세요.':b);
 if(p?.code==='riskwait')return answer('손실 위험이 커요',b);
 if(p?.code==='overextended'||x>m20*1.08)return answer('추격 매수 피하기','20일 평균은 '+usd(m20)+'예요. 가격이 이 평균에 가까워질 때도 상승 흐름이 이어지는지 보세요.');
 const quality=f.salesPrev>0&&f.sales>f.salesPrev&&f.netPrev>0&&f.net>=f.netPrev&&f.fcf>0&&f.op>0&&f.assets>f.liabilities&&!(f.current<f.due);
 const near=x>=m20*.97&&x<=m20*1.03&&x>=m50&&m20>=m50&&m50>m200;
 if(quality&&near&&(!p||['pullback','watch','breakout'].includes(p.code)))return answer('분할 매수 후보','매출이 늘고 투자 후에도 현금이 남았어요. 상승 흐름에서 20일 평균('+usd(m20)+') 근처예요. 50일 평균('+usd(m50)+') 아래로 내려가면 다시 판단하세요.');
 if(p?.code==='breakout'&&p.breakoutLevel>0)return answer('고점 돌파 확인','종가가 최근 고점 '+usd(p.breakoutLevel)+'을 넘는지 지켜보세요.');
 if(quality&&!p&&x>m20&&x>=m50&&m20>=m50&&x<=m20*1.03&&x>=m200&&m50<=m200&&m50>=m200*.97)return answer('회복 초기 · 소액 분할 매수 후보','매출과 이익이 뒷받침되고 주가가 세 평균선 위에 있어요. 50일 평균이 아직 200일 평균을 넘지 않아 장기 상승은 확인 전이에요.');
 if(x<m50)return answer(quality?'실적 양호 · 주가 회복 확인':'반등 확인 후 재검토','종가가 50일 평균 '+usd(m50)+'을 회복하면 다시 살펴볼 만해요.');
 if(x<m200||m50<=m200)return answer('장기 추세 회복 확인','50일 평균은 '+usd(m50)+', 200일 평균은 '+usd(m200)+'예요. 주가와 50일 평균이 모두 200일 평균 위에 있는지 보세요.');
 return answer('관심 종목 · 반등 확인','20일 평균 '+usd(m20)+' 부근에서 가격이 다시 오르는지 보세요. 50일 평균 '+usd(m50)+'을 밑돌면 주의하세요.');
}
function scenario(q){
 const peace=/휴전|종전|끝나|끝났|끝날|완화|평화|종식|협상 타결/.test(q)&&!/결렬|깨지|파기|실패|재개|안 끝/.test(q);
 const oil=/중동|호르무즈|이란|이스라엘|사우디|유가|원유|홍해|석유|항공주|oil|iran/i;
 const asia=/대만|양안|taiwan/i;
 const europe=/러시아|우크라|ukraine|russia/i;
 const war=/전쟁|분쟁|확전|침공|공습|충돌|군사|방산|미사일|공격|전면전|전시|전투|나토|북한|war\b/i;
 if(/언제|몇 월|몇월/.test(q)&&(war.test(q)||peace))return [war,'날짜를 예측하기보다 휴전 이행과 물류 회복을 보세요','협상 발표 뒤에도 실제 공격이 줄고 항로가 다시 열리는지 확인하세요. 유가와 항공유가 함께 내려가면 항공주 비용 부담이 줄 수 있어요.',['DAL','XOM']];
 if(/무역전쟁|관세전쟁|무역 전쟁|관세 전쟁/.test(q))return [/관세|무역/,'관세가 오르면 수입 비용을 떠안는 기업이 불리해요','부품을 해외에서 사는 기업은 마진이 줄 수 있어요. 애플(AAPL) 같은 기업의 관세 면제 여부와 다음 분기 이익 전망을 확인하세요.',['AAPL']];
 if(/미중|중국/.test(q)&&war.test(q)&&!asia.test(q))return [/중국|미중/,'미중 충돌이 커지면 반도체와 전자제품 공급망이 취약해요','칩 수출 제한은 엔비디아(NVDA)의 판매에, 조립·운송 차질은 애플(AAPL)의 출하에 부담이 될 수 있어요. 수출 허가와 생산 일정을 보세요.',['NVDA','AAPL']];
 if(asia.test(q))return [asia,peace?'대만 긴장 완화 시 반도체 공급 위험이 줄어요':'대만 해협이 막히면 반도체·전자제품에 부담이에요',peace?'운송과 생산이 정상화되면 엔비디아(NVDA)와 애플(AAPL)의 출하 지연 우려가 줄어요. 실제 납기가 짧아지는지 보세요.':'대만산 칩 출하가 늦어지면 엔비디아(NVDA)와 애플(AAPL)도 제품을 제때 팔기 어려워져요. TSMC의 생산 공지와 선박 운항부터 확인하세요.',['NVDA','AAPL']];
 if(europe.test(q))return [europe,peace?'유럽 재건과 에너지 비용 하락에 주목하세요':'유럽 가스 공급이 줄면 미국 가스 수출주에 기회가 생겨요',peace?'가스 공급이 회복되면 제조업 비용이 줄 수 있어요. 캐터필러(CAT) 같은 장비 업체는 재건 예산과 실제 계약이 나오는지 확인하세요.':'유럽이 미국산 액화천연가스 구매를 늘리면 셰니어 에너지(LNG)에 유리할 수 있어요. 반대로 가스를 많이 쓰는 유럽 공장은 부담이 커져요. 유럽 가스 가격과 신규 계약을 보세요.',peace?['CAT','LNG']:['LNG','LMT']];
 if(oil.test(q)){
 const down=peace||/하락|내리|떨어|급락/.test(q)&&!/급등|상승|봉쇄/.test(q);
 return [oil,down?'유가가 내리면 항공사는 유리하고 원유 생산사는 불리해요':'유가 상승은 원유 생산에 유리하고 항공사에 불리해요',down?'항공유 가격도 내려야 델타항공(DAL)의 비용이 줄어요. 반면 엑슨모빌(XOM)은 원유 판매 가격이 낮아질 수 있어요. 실제 운송 재개와 항공유 가격을 보세요.':'유가가 오르면 엑슨모빌(XOM)의 원유 판매에는 유리하지만 델타항공(DAL)은 연료비가 늘어요. 호르무즈 해협 통항량과 브렌트유를 보세요. 운송이 정상화되면 효과가 반대로 바뀔 수 있어요.',['XOM','DAL']];
 }
 if(/방산|군수/.test(q)&&!peace)return [/방산|군수/,'방산주는 신규 계약과 실제 이익을 같이 보세요','록히드마틴(LMT)과 RTX를 비교해 보세요. 발주가 늘어도 계약 금액이 고정돼 있으면 원가 상승으로 이익이 줄 수 있어요. 수주 잔액과 영업이익을 함께 확인하세요.',['LMT','RTX']];
 if(war.test(q)||peace)return [war,peace?'휴전 뒤에는 유가와 실제 군수 주문을 보세요':'군수 주문이 늘면 방산주, 원유 공급이 줄면 에너지주가 유리해요',peace?'유가가 내리면 델타항공(DAL)은 연료비 부담이 줄어요. 록히드마틴(LMT)은 기존 계약이 있어 휴전만으로 매출이 바로 줄지는 않아요.':'록히드마틴(LMT)은 정부가 실제로 무기를 추가 주문하는지 보세요. 엑슨모빌(XOM)은 유가가 오를 때 유리할 수 있고, 항공사는 같은 이유로 비용이 늘어요.',['LMT',peace?'DAL':'XOM']];
 if(/금리|연준|국채/.test(q)&&/동결/.test(q))return [/금리|연준/,'동결이 예상됐는지가 중요해요','인하를 기대했던 시장이라면 기술주가 흔들릴 수 있어요. 발표 직후 미국 10년물 국채 금리가 오르는지 보세요.'];
 if(/달러|환율/.test(q)&&/약세|하락|내리/.test(q))return [/달러|환율/,'달러 약세는 미국 수출 기업에 유리할 수 있어요','해외 매출을 달러로 환산하면 금액이 커져요. 반면 부품을 수입하는 기업은 비용이 늘 수 있어요.'];
 const pair=topics.find(([re])=>re.test(q));
 if(!pair)return null;
 const title=['반도체 공급을 확인하세요','관세 인상은 수입 원가가 큰 기업에 부담이에요','유가와 항공유 가격을 함께 보세요','수출 규제가 늘면 중국 매출이 큰 기업이 불리해요','에너지 비용을 확인하세요','국제 정세는 운송비와 신규 주문부터 보세요','물가가 예상보다 높으면 성장주에 부담이에요',/인하|내리|떨어|하락/.test(q)?'금리 인하는 성장주에 유리할 수 있어요':'금리 상승은 기술주에 부담이에요','강달러는 해외 매출이 큰 미국 기업에 부담이에요','경기가 둔화되면 소비 관련주부터 살펴보세요','대출이 줄면 차입금이 많은 기업이 불리해요'][topics.indexOf(pair)];
 return [pair[0],title,pair[1]];
}
function examples(topic,extra,age){
 const rows=[];
 for(const s of topic[3]||[]){
  const row=extra?.[s];
  if(!row||row[2]!==extra.AAPL?.[2]||!(age(row[2])>=0&&age(row[2])<=5&&row[3]>0&&row[5]>0))continue;
  const gap=(row[3]/row[5]-1)*100;
  rows.push(s+' '+(gap>=0?'+':'')+gap.toFixed(1)+'%');
 }
 return rows.length?extra.AAPL[2]+' 종가와 50일 평균의 차이 · '+rows.join(' / '):'';
}
async function ideas(extra,index,m,age,say,add,home,kr,market){
 const state=TechnicalGuide.marketState(m);
 if(!kr&&(!extra||!index||state==='unknown'||state==='risk'))return say('시장 위험부터 확인하세요','시장 경보가 있거나 최신 자료가 부족해 종목 선정을 쉬고 있어요.');
 const base=new Set(index?.items.map(x=>x.symbol)||[]),pool=[];
 const files={};
 for(const [s,row] of Object.entries(extra)){
  const [en,ko,date,x,a,b,c]=row;
  if(kr&&(market&&en!==market||['unknown','risk'].includes(kr.boards[en].state)))continue;
  if(base.has(s)||date!==(kr?kr.boards[en].date:extra.AAPL?.[2])||!(age(date)>=0&&age(date)<=5&&x>=5&&x>=b&&a>=b&&b>c&&c>0&&Math.abs(x/a-1)<=.03))continue;
  pool.push([s,row]);
  files[s[0]]=null;
 }
 const letters=Object.keys(files);
 for(let i=0;i<letters.length;i+=6)await Promise.all(letters.slice(i,i+6).map(async l=>{files[l]=await get((kr?'market/chat/kr/f':'market/chat/financials/')+l+'.json').catch(()=>null)}));
 let picks=[];
 for(const [s,row] of pool){
  const f=files[s[0]]?.[s];
  if(!f||(kr?f.currency!=='KRW'||f.symbol!==s+(row[0]==='KOSPI'?'.KS':'.KQ'):f.symbol!==s.replace('.','-')))continue;
  const report=statement(f,'',age);
  if(report.limited||report.risky||!(f.salesPrev>0&&f.sales>f.salesPrev&&f.netPrev>0&&f.net>=f.netPrev&&f.fcf>0&&f.op>0&&f.assets>f.liabilities&&!(f.current<f.due)))continue;
  picks.push({s,row,f,gap:Math.abs(row[3]/row[4]-1)});
 }
 picks.sort((a,b)=>a.gap-b.gap);
 const cache={};
 const selected=[];
 for(let i=0;i<picks.length&&selected.length<3;i+=10){
   const batch=picks.slice(i,i+10);
   await Promise.all(batch.map(async p=>{p.info=await contextFor(p.s,age,home,cache)}));
   selected.push(...batch.filter(p=>!p.info.risk&&p.info.tone>=0));
 }
 picks=selected.sort((a,b)=>b.info.rank-a.info.rank||a.gap-b.gap);
 choices=picks.slice(0,3).map(p=>p.s);
 if(!picks.length)return say('조건을 확인한 후보가 없어요','수집된 자료에서 실적과 상승 흐름을 모두 충족하는 종목을 찾지 못했어요.');
 say((kr?(market||'한국 주식')+' 후보 ':'S&P 500 밖에서 살펴볼 후보 ')+Math.min(3,picks.length)+'개','매출과 이익, 현금흐름을 확인하고 20일 평균에 가까운 종목 중 최근 뉴스와 공개 매매를 반영했어요.');
 for(const {s,row,f,info} of picks.slice(0,3)){
  const button=add('button',(aliases[s]?.[0]||row[1]||row[0])+' ('+(kr?row[0]+' ':'')+s+') · '+(kr?won(row[3]):String.fromCharCode(36)+row[3].toFixed(2))+' · 매출 증가율 +'+((f.sales/f.salesPrev-1)*100).toFixed(1)+'%'+(info.label?' · '+info.label:''));
  button.type='button';
  button.onclick=()=>{if(!busy){input.value=s+' 지금 사도 돼?';$('form').requestSubmit()}};
 }
 add('small',(kr?picks[0].row[2]:extra.AAPL[2])+' 종가 기준 · 매출은 전년 동기 대비 · 종목을 누르면 위험 요인도 볼 수 있어요.');
}
function outside(s,row,held,m,add,say,age,board){
 const [en,ko,date,px,ma20,ma50,ma200]=row;
 const name=aliases[s]?.[0]||ko||en||s;
 const label=name+' ('+(board?en+' ':'')+s+') · ';
 const state=board?.state||TechnicalGuide.marketState(m);
 const fmt=board?won:n=>'$'+n.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:4});
 const missing=!(age(date)>=0&&age(date)<=5&&date===(board?board.date:listings?.data?.AAPL?.[2])&&Number.isFinite(px)&&px>0);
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
  else if(rising&&px<=ma20*1.08&&(board||px>=5))say(label+'매수 검토','최근 평균 가격이 꾸준히 높아지고 있어요. '+evidence);
  else say(label+'지금은 매수 대기',!board&&px<5?'주가가 5달러 미만이라 이 분석에서는 매수 판단을 보류해요.':rising?'최근 20거래일 평균보다 8% 넘게 올라 가격이 안정되는지 지켜볼 때예요.':evidence+' 아직 꾸준한 상승 흐름을 확인하기 어려워요.');
 }
 if(date&&Number.isFinite(px))add('small',date+' 종가 '+fmt(px)+(missing?' · 과거 자료':''));
 if(board){
  if(board.date)add('small',en+' · '+board.date+' 기준 50일 평균 이상인 종목 '+Math.round(board.share*100)+'%');

  return;
 }
 add('small','미국 추가 종목 · 거래량 미반영');

}
let listings=null;
async function universe(){
 if(listings&&Date.now()-listings.at<900000)return listings.data;
 const data=await get('market/chat/us.json');
 if(!data||!Array.isArray(data.AAPL))throw Error();
 listings={data,at:Date.now()};return data;
}
const get=async path=>{const r=await fetch(path,{cache:'no-cache',signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error();return r.json()};
function digest(s,rows,home,age,signals={}){
 const recent=d=>age(d)>=0&&age(d)<7;
 const events=new Map();
 function note(key,weight,sign,msg){
  if(!events.has(key)||events.get(key).weight<weight)events.set(key,{key,weight,sign,msg});
 }
 // Each theme gets one vote, regardless of how many outlets repeated it.
 const rules=[
 ['credit',8,1,/법인\s*대출.{0,15}(확대|진출)|기업\s*대출\s*확대/,'기업 대출 확대는 이자 수입을 늘려 주가에 힘이 될 수 있어요.'],
 ['arrears',10,-1,/연체율.{0,10}(상승|올라|늘어)/,'연체율이 오르면 못 받을 돈에 대비해 비용을 더 쌓아야 해 이익이 줄 수 있어요.'],
 ['capex',7,-1,/데이터센터.{0,12}(신설|착공|건립|구축)|신규 공장 착공|공장 증설/,'설비를 늘리는 데 먼저 돈이 들어가요. 새 설비가 매출이나 비용 절감으로 이어져야 주가에 힘이 돼요.'],
 ['capex',8,-1,/AI.{0,8}데이터센터.{0,12}(신설|착공|건립|구축)/i,'AI 데이터센터를 새로 지으면 초기에 비용이 들어 당분간 이익이 줄 수 있어요.'],
 ['memory',9,-1,/메모리 비용.{0,24}(증가|상승)|메모리 가격 급등|rising memory costs/i,'메모리 구입비가 오르면 제품 가격을 올리지 못할 경우 한 대를 팔아 남기는 돈이 줄어요.'],
 ['competition',9,-1,/칩 경쟁.{0,8}(증가|심화)|경쟁.{0,5}격화|rising competition/i,'칩 경쟁이 치열해져 고객사가 다른 업체로 주문을 돌리면 가격을 낮춰야 할 수 있어 이익과 주가에 부담이에요.'],
 ['forecast',7,1,/(수익|이익).{0,42}(성장|증가).{0,12}(예상|전망)|실적 전망 상향|raises guidance/i,'이익이 늘 거라는 전망은 주가에 힘이 되지만 실제 실적이 기대에 못 미치면 하락 폭도 커질 수 있어요.'],
 ['forecastDown',9,-1,/실적 전망 하향|lowers guidance|cuts outlook/i,'실적 전망을 낮췄다는 소식은 앞으로 벌 돈에 대한 기대를 줄여 주가에 부담이 될 수 있어요.'],
 ['orderLost',10,-1,/(공급|수주)계약.{0,4}(해지|취소|해제)/,'계약이 취소되면 기대했던 매출이 빠져 주가가 약해질 수 있어요.'],
 ['order',9,1,/수주 성공|공급계약.{0,5}체결|wins contract/i,'새 계약은 납품이 시작되면 매출을 늘릴 수 있어요. 원가가 높으면 이익 증가 폭은 작아져요.'],
 ['earnings',9,1,/흑자\s*전환|영업이익.{0,12}(증가|급증)|beats earnings/i,'이익 개선은 주가에 유리해요. 일회성 수익이라면 효과가 오래가기는 어려워요.'],
 ['loss',10,-1,/적자\s*전환|영업이익.{0,12}(감소|급감)|earnings miss/i,'실적 악화로 회사가 벌어들일 돈에 대한 기대가 낮아지면 주가도 약해질 수 있어요.'],
 ['dilution',9,-1,/유상증자 결정|유상증자 발표/,'새 주식을 발행하면 같은 이익도 더 많은 주식에 나뉘어 기존 주주에게 부담이 될 수 있어요.'],
 ['device',6,1,/모니터.{0,25}(공개|출시)/,'새로 공개한 모니터는 판매가 늘어야 실적에 도움이 돼요.'],
 ['phone',7,1,/아이폰.{0,10}(성장|판매 증가)|iphone sales rise/i,'아이폰 판매 성장이 이어지면 기기 매출이 늘어 주가를 뒷받침할 수 있어요.'],
 ['product',4,1,/신제품.{0,18}(공개|출시)|신차 출시|launches new/i,'신제품 출시로 판매량이 늘면 매출에 도움이 되지만 초기 마케팅 비용이 이익을 줄일 수도 있어요.'],
 ['buyback',7,1,/자사주.{0,5}소각 결정/,'자사주를 없애면 같은 이익이라도 주식 한 주에 돌아가는 몫이 커질 수 있어요.'],
 ['manager',3,0,/경영인.{0,10}자사주 취득|임원.{0,10}장내매수/,'경영진의 자사주 매입 소식은 투자 심리에 긍정적일 수 있어요.'],
 ['regulation',9,-1,/수출 (통제|규제) 강화|tighter export controls/i,'수출 규제가 강화되면 판매할 수 있는 시장이 좁아져 매출에 부담이 될 수 있어요.'],
 ['recall',9,-1,/리콜 실시|대규모 리콜/,'리콜에 드는 수리 비용과 판매 차질로 이익이 줄 수 있어요.']
 ];
 for(const [date,title,,status,reason] of rows){
  if(!recent(date)||!title||/부인|사실무근|오보|철회|denies|not true/i.test(title))continue;
  for(const [key,w,sign,re,msg] of rules){
   if(!re.test(title))continue;
   if(key==='memory'&&/^(005930|000660|MU)$/.test(s))continue;
   if(key==='product'&&/모니터/.test(title))continue;
   if(/예상|전망|검토|가능성|추진|계획|우려|루머|설$/.test(title)&&!['forecast','forecastDown','credit','capex'].includes(key))continue;
   note(key,w,sign,msg);
  }
  if(reason&&['positive','negative'].includes(status)&&/[가-힣]/.test(reason))
   note('impact'+status,2,status==='positive'?1:-1,reason);
 }
 for(const n of home?.news||[]){
  if(!recent(n.publishedAt))continue;
  const h=n.headlineKo||'';
  if(/호르무즈|유가 급등|원유 공급 차질/.test(h)){
   if(/^(UAL|DAL|003490|AAL|LUV)$/.test(s))note('oil',8,-1,'원유 공급 불안으로 유가가 오르면 항공유 비용이 늘어 이익이 줄 수 있어요.');
   if(/^(XOM|CVX|OXY|COP)$/.test(s))note('oil',8,1,'원유 공급 불안으로 가격이 오르면 같은 양의 원유를 팔아도 수입이 늘 수 있어요.');
  }
  if(/대만 해협|대만.{0,10}(봉쇄|군사훈련|긴장)/.test(h)&&/^(NVDA|AMD|AVGO|TSM|AAPL|005930|000660)$/.test(s))
   note('taiwan',8,-1,'대만 주변 긴장이 반도체 운송 차질로 이어지면 납품이 늦어져 매출이 밀릴 수 있어요.');
  if(/기준금리 인하/.test(h)&&/^(279570|323410|105560|055550)$/.test(s)&&/한국은행|한은/.test(h))
   note('rates',7,-1,'한국의 금리 인하로 대출 금리가 예금 금리보다 빨리 내려가면 은행의 이자 이익이 줄 수 있어요.');
 }
 const list=[...events.values()].sort((a,b)=>b.weight-a.weight);
 if(!list.length)return rows.some(a=>recent(a[0]))?'최근 보도에서 매출이나 비용을 바꿀 만한 구체적인 변화는 확인되지 않았어요.':'최근 7일간 분석할 회사·업종 기사를 확보하지 못했어요.';
 for(const e of list){
  if(e.weight<6||['device','manager','oil','taiwan','rates','forecast','earnings','loss'].includes(e.key))continue;
  if(e.sign>0)signals.up=true;
  if(e.sign<0)signals.down=true;
  if(['orderLost','recall'].includes(e.key))signals.severe=true;
 }
 const first=list[0],second=list.find(x=>x.sign*first.sign<0)||list[1];
 const pair=second?[first,second]:[first];
 return pair.map(x=>x.msg).join(second&&first.sign*second.sign<0?' 다만 ':' ');
}
function factors(s,payload,age,home){
 const v=payload?.[s]||{}, news={};
 const text=digest(s,Array.isArray(v.news)?v.news.filter(Array.isArray):[],home,age,news);
 const trades=(Array.isArray(v.trades)?v.trades:[]).filter(a=>Array.isArray(a)&&age(a[0])>=0&&age(a[0])<30&&['Buy','Sale'].includes(a[1])&&Number(String(a[2]).replace(/,/g,''))>0).sort((a,b)=>age(a[0])-age(b[0]));
 const days=side=>new Set(trades.filter(a=>a[1]===side&&a[5]==='open_market').map(a=>a[0])).size;
 const buy=days('Buy'),sell=days('Sale'),asOf=v.screen||payload?._screen;
 const fresh=age(asOf)>=0&&age(asOf)<5;
 const flow=!fresh||buy&&sell?0:buy>=2?1:sell>=2?-1:0;
 const tone=news.up&&news.down?0:news.up?1:news.down?-1:0;
 const risk=!!news.severe||tone<0&&flow<0;
 const rank=risk?-3:tone*2+flow;
 const label=[news.up&&news.down?'뉴스 엇갈림':tone>0?'긍정적 뉴스':tone<0?'부정적 뉴스':'',
  flow>0?'확인된 장내 매수 여러 날':flow<0?'확인된 장내 매도 여러 날':buy&&sell?'확인된 매수·매도 혼재':trades.length?'내부자 매매 참고만':''].filter(Boolean).join(' · ');
 return {v,text,trades,flow,tone,risk,rank,label,screen:payload?._screen};
}
async function contextFor(s,age,home,cache={}){
 const key=s[0];
 cache[key]??=get('market/chat/context/'+key+'.json').catch(()=>null);
 return factors(s,await cache[key],age,home);
}
function combined(a,b,r,f,row,state,held,c){
 if(!c||!r||r.limited||/판단 보류|확인 필요/.test(a)||!row||!row.slice(3,7).every(x=>Number.isFinite(x)&&x>0))return [a,b];
 const [,,,x,m20,m50,m200]=row;
 const weak=x<m50&&x<m20;
 const strong=x>=m50&&m20>=m50&&m50>m200&&x>=m20*.97&&x<=m20*1.03;
 const change=(title,reason)=>[a.slice(0,a.lastIndexOf(' · ')+3)+title,b+' '+reason];
 if(held){
  if(a.endsWith('일부 매도 검토'))return [a,b];
  if(c.risk&&weak)return change('일부 매도 검토','주가가 20일·50일 평균을 밑도는 데다 악재가 겹쳐 비중을 줄이는 쪽으로 봤어요.');
  if((c.risk||c.rank<0)&&a.endsWith('보유 유지 검토'))return change('보유 주의','추가 위험을 반영해 보유 의견을 한 단계 낮췄어요.');
  return [a,b];
 }
 if(r.risky||state==='risk'||state==='unknown')return [a,b];
 if(/매수 검토$|매수 후보$/.test(a)){
  if(c.risk||c.tone<0)return change('신규 매수 대기','최근 악재가 실적에 미칠 영향을 확인한 뒤 매수하는 편이 나아요.');
  if(c.flow<0&&!c.tone&&a.endsWith('매수 검토'))return change('분할 매수 후보','사전계획 표시 없는 장내 매도가 여러 날 확인돼 한 번에 매수하기보다 나눠 접근하는 쪽으로 봤어요.');
  if(c.rank>=2&&strong&&a.endsWith('분할 매수 후보')&&!r.bank)return change('매수 검토','실적과 상승 흐름에 긍정적인 뉴스까지 겹쳤어요.');
 }
 if(!r.bank&&strong&&c.rank>=1&&f.net>0&&f.op>0&&f.flow>0&&f.fcf>0&&f.sales>f.salesPrev&&/관심 종목 · 반등 확인$/.test(a))
  return [a.split(' · ')[0]+' · 분할 매수 후보','매출이 늘고 현금이 남았어요. 주가가 상승 흐름에서 20일 평균에 가깝고 '+(c.tone>0?'뉴스도 긍정적이에요.':'사전계획 표시 없는 내부자 장내 매수가 여러 날 확인됐어요.')];
 return [a,b];
}
async function companyContext(s,add,age,home,c){
 const kr=/^\d/.test(s);
 const {v,text,trades,screen}=c||await contextFor(s,age,home);
 add('div','최근 7일 뉴스 · '+text);
 const a=trades[0],scope=kr?'주요주주 등':'내부자';
 const intentLabel=a=>a[5]==='planned'?'사전 매매계획(10b5-1) · 판단 제외':a[5]==='non_discretionary'?'자동·비재량 거래 · 판단 제외':a[5]==='open_market'?'공시상 사전계획 표시 없는 장내 거래':'거래 성격 미확인 · 판단 제외';
 if(a){
  const both=trades.some(b=>b[1]!==a[1]);
  add('div',scope+' · '+(both?'매수·매도 모두 확인, 예시 ':'')+a[0].slice(5)+' '+(a[4]?a[4]+' ':'')+a[2]+'주 '+(a[1]==='Buy'?'매수':'매도')+' · '+intentLabel(a));
  const count=trades.filter(t=>t[5]==='planned').length;
  if(count)add('small','최근 30일 확인된 사전계획 거래 '+count+'건은 매수·매도 점수에서 제외했어요.');
 }else{
  const d=kr?v.screen:null;
  add('div',scope+' · '+(!kr&&screen&&age(screen)>=0&&age(screen)<5?'최근 공개 목록에서 매매를 찾지 못했어요.':age(d)>=0&&age(d)<5?'최근 30일 수집분에 매수·매도 내역이 없어요.':'최근 매매 확인 필요'));
 }
}

let last='',held=false,context='',choices=[];
function reference(q){
 const text=q.replace(/[\s,.?!？!~…]/g,'').replace(/^(그럼|그러면|그래서|그렇다면|근데|혹시|만약에?|나는|내가|난|지금은|지금|현재|이미|아직|오늘|일단|좀|이거는?|그거는?|이건데|그건|이건|그종목은?|이종목은?|이주식은?|그주식은?)*/,'');
 const pick=text.match(/^(첫번째|첫째|첫번|1번|두번째|둘째|2번|세번째|셋째|3번|마지막)/);
 const ordinal=pick?(/첫|1/.test(pick[1])?0:/두|둘|2/.test(pick[1])?1:/마지막/.test(pick[1])?choices.length-1:2):null;
 const follow=/^(있으면|있는데|있어|있다면|있다|있을|내주식|반만|다팔|전부팔|그냥|수익중|손해중|손실중|이미샀|평단|없는|없다|없으|없어|없는데|안샀|샀|산상태|사놨|사뒀|갖고|가진|들고|가지고|보유|남겨|홀딩|유지|정리|처분|매도|팔|파는|손절|익절|추매|추가|물타|매수|사도|살까|사야|사면|사말아|사$|더사|더살|더들고|더가지고|더보유|더기다|언제팔|언제사|어떻게|어때|어쩌|기다|계속|왜|이유|근거|뉴스|최근뉴스|관련뉴스|최근소식|호재|악재|내부자|인사이더|인사이드|공시|재무|실적|부채|현금|매출|적자|흑자|순이익|영업이익|빚|영업현금|자산|영업적자|연체율|자본비율|건전성|차트|주가|전망|[0-9]+주(있|보유|들고|샀))/.test(text);
 return {ordinal,follow:follow&&!/[a-z]/i.test(text)};
}
function position(q,previous){
 const text=q.replace(/\s/g,'').replace(/팔란티어|페이팔|홀딩스/g,'');
 if(/내부자|주요주주|임원|인사이더|인사이드/.test(text))return previous;
 if(/미보유|안샀|없으면|없는데|없어|없다면|다팔았|전량매도했|신규매수|추매|추가매수|더사|더살|물타|살까|사도|사야|사면|사[?？]?$/.test(text))return false;
 if(/팔|파는|매도|보유|가지고|갖고|들고|샀|사놨|사뒀|손절|익절|홀딩|정리할|처분|있으면|있다면|있는데|있어|있을때|매수했/.test(text))return true;
 return /매수/.test(text)?false:previous;
}
async function answer(q,box){
 function add(tag,t){const el=document.createElement(tag);el.textContent=t;box.append(el);return el}
 let report,financial,priceRow,plan,board,info;
 function say(a,b){
  box.replaceChildren();
  if(report)[a,b]=adjust(a,b,report,financial,priceRow,board?.state||TechnicalGuide.marketState(m),held,plan);
  if(report&&info)[a,b]=combined(a,b,report,financial,priceRow,board?.state||TechnicalGuide.marketState(m),held,info);
  add('strong',a);
  if(report&&held)add('small','보유 중인 경우');
  if(info?.label)add('small','종합 판단 · '+info.label+(report?.limited||a.endsWith('판단 보류')?' · 참고만':''));
  if(report){
   add('div',report.reason);
   if(report.details)add('small',report.details);
   
  }
  add('div',b);


 }
 const more=context&&/^(그럼|그러면|그래서|그렇다면)?\s*(휴전|종전|끝나|확전|길어지|어떤 종목|어떤 주식|뭘 사|뭐 사|수혜|피해)/.test(q);
 const compact=q.replace(/\s/g,'');
 const domestic=/한국|우리나라|국내|국장|코스피|코스닥|KOSPI|KOSDAQ/i.test(compact.replace(/미국장/g,''));
 const topic=scenario(more?context+' '+q:q);
 context=topic?.[3]?(more?context:q):'';
 const [kr,extra,index,m,home]=await Promise.all([korea().catch(()=>null),universe().catch(()=>null),...['forecasts/by-symbol/index.json','market/latest.json','market/home.json'].map(p=>get(p).catch(()=>null))]);
 if(!domestic&&(!topic||(!topic[3]&&/주식시장|증시/.test(q)))&&(/^(그럼|그러면)?미국(장|주식)?(은|도|는|추천|TOP3)[?？!]*$/i.test(compact)||/^(지금|오늘|요즘|그럼|지금은|미국|소형주|중소형주|미국주식|주식)*((뭐|뭘|어떤종목|무슨주식|어떤주식|뭐를)(을|를)?(사|살|매수)|살만한|매수후보|종목추천|추천종목|추천해|주식추천|매수할만한)/.test(compact))){
  last='';choices=[];return ideas(extra,index,m,d=>(Date.now()-Date.parse(d))/86400000,say,add,home);
 }
 const localHits=koreanHits(q,kr);
 const wantsPicks=/추천|살까|사야|살만|(뭐[를가]?|뭘|무엇을|어떤주식|무슨주식)(사|살|매수|좋|괜찮)|어디에?투자|[1-9]개만|후보|매수할|어떤종목|골라|뽑아|뭐가좋|top\d*|베스트|종목.*알려|주식도?알려/i.test(compact)||/^(그럼|그러면)?(한국|우리나라|국내|국장|코스닥|코스피)(주식)?(은|는|도)[?？!]*$/.test(compact);
 if(domestic&&!localHits.length&&wantsPicks&&!krTopic(q)&&(!topic||(!topic[3]&&/증시|주식시장/.test(compact)))){
  last='';choices=[];
  if(!kr)return say('한국 시세 확인 중','국내 종목 자료를 불러오지 못했어요.');
  return ideas(kr.items,null,m,d=>(Date.now()-Date.parse(d))/86400000,say,add,home,kr,/코스닥|KOSDAQ/i.test(q)?'KOSDAQ':/코스피|KOSPI/i.test(q)?'KOSPI':'');
 }
 const hits=localHits.length||domestic?localHits:match(q,index?.items||[],extra||{});
 if(hits.length>1){last='';choices=hits.slice(0,5);return say('판단 보류 · 종목을 골라 주세요.',hits.slice(0,5).map(x=>kr?.items[x]?kr.items[x][1]+' '+x:x).join(' 또는 ')+' 중 한 종목의 코드를 입력해 주세요.')}
 const {follow,ordinal}=reference(q);
 const selected=ordinal===null?'':choices[ordinal];
 const s=hits[0]||selected||(ordinal===null&&follow&&!domestic&&(!topic||/뉴스|소식/.test(q)&&!topic?.[3])?last:'');
 if(!s&&ordinal!==null&&!topic)return say('종목을 골라 주세요','직전에 나온 목록의 번호나 종목명을 알려 주세요.');
 if(!s&&follow&&!domestic&&!topic)return say('어느 종목인가요?','종목명이나 코드를 한 번 알려 주면 이어서 답할게요.');
 if(s){
  held=position(q,s===last&&held);
  last=s;
 }
 const age=d=>(Date.now()-Date.parse(d))/86400000;
 if(s&&/뉴스|최근 *소식|호재|악재|내부자|인사이더|인사이드/.test(q)&&!/(사도|살까|매수할|매도할|팔아|팔까|보유)/.test(q)){
  box.replaceChildren();add("strong",(kr?.items[s]?.[1]||window.CompanyNames?.[s]?.[0]||extra?.[s]?.[1]||s)+" · 주가에 미칠 영향");
  return companyContext(s,add,age,home);
 }
 if(s){
 info=await contextFor(s,age,home);
 if(/^\d/.test(s)){
  const row=kr?.items[s];
  if(!row){last='';return say('한국 종목 확인 필요',kr?'해당 코드를 찾지 못했어요. 코스피·코스닥 종목명이나 6자리 코드를 입력하세요.':'국내 종목 자료를 불러오지 못했어요.')}
  priceRow=row;board=kr.boards[row[0]];
  const f=(await get('market/chat/kr/f'+s[0]+'.json').catch(()=>null))?.[s];
  financial=f?.currency==='KRW'&&f.symbol===s+(row[0]==='KOSPI'?'.KS':'.KQ')?f:null;
  report=banks.has(s)?bankStatement(financial,q,age):statement(financial,q,age);
  outside(s,row,held,m,add,say,age,board);
 }else{
 const filings=await get('market/chat/financials/'+s[0]+'.json').catch(()=>null);
 financial=filings?.[s]?.symbol===s.replace('.','-')?filings[s]:null;
 report=statement(financial,q,age);
 priceRow=extra?.[s];
 if(!index?.items.some(item=>item.symbol===s)){
  if(!extra?.[s])return say('판단 보류','추가 종목 시세를 확인하지 못했어요. 잠시 뒤 다시 시도해 주세요.');
  outside(s,extra[s],held,m,add,say,age);
 }else{
 const e=await StockSnapshot.reader((url)=>fetch(url,{cache:'no-cache',signal:AbortSignal.timeout(12000)})).stock(index,s);
 const p=TechnicalGuide.plan(e,null,m),h=p.holding;plan=p;priceRow=[null,null,e.asOf,e.price,e.inputs?.ma20,e.inputs?.ma50,e.inputs?.ma200];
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

 }
 }
  await companyContext(s,add,age,home,info).catch(()=>{});
 }else{
 last='';
 if(domestic&&krTopic(q)){
   say('한국 주식 · '+(/환율|원화|달러/.test(q)?'수출과 수입 비용을 함께 보세요':/금리|국채|연준/.test(q)?'차입금과 이자 부담을 확인하세요':/유가|중동|이란|호르무즈/.test(q)?'원유 도입 비용과 항공주에 주목하세요':/대만|중국|미중|관세/.test(q)?'반도체 수출과 공급망을 확인하세요':'실제 수출 계약과 원화 흐름을 확인하세요'),krTopic(q));return;
 }
 if(domestic&&kr&&/코스피|코스닥|한국 증시|한국 시장|국장|KOSPI|KOSDAQ/i.test(q)&&!topic?.[3]){
  const markets=Object.entries(kr.boards).filter(([k,g])=>g.date&&age(g.date)>=0&&age(g.date)<=5&&(!/코스닥|KOSDAQ/i.test(q)||k==='KOSDAQ')&&(!/코스피|KOSPI/i.test(q)||k==='KOSPI'));
  if(markets.length)return say('국내 시장 · 50일 평균과 비교',markets.map(([k,g])=>k+' · '+g.date+' 기준으로 '+Math.round(g.share*100)+'%의 종목이 50일 평균 이상이에요.').join('\n'));
 }
 if(!topic)return say('판단 보류',index&&extra?'종목을 찾지 못했어요. 한국은 삼성전자 또는 005930, 미국은 AAPL처럼 입력해 주세요.':'종목 목록을 불러오지 못했어요. 잠시 후 다시 시도해 주세요.');
 say(topic[1],topic[2]);
 }
 if(topic){
 if(s&&report?.bank&&/금리|기준금리|연준/.test(q))add('div','은행은 대출금리와 예금금리 차이가 커지는지, 연체가 늘어나는지 함께 보세요.');else if(s){if(!report?.bank||!/은행|금융/.test(topic[1]))add('div','시장 변수 · '+(board&&krTopic(q)||topic[2]));}else{const note=examples(topic,extra,age);if(note)add('small',note)}
 const id=/달러|환율|원화/.test(q)?'DTWEXBGS':/금리|국채|연준|물가|채권/.test(q)?'DGS10':'';
 const i=!board&&m?.indicators?.find(x=>x.id===id&&x.status==='ready'&&Number.isFinite(x.value)&&age(x.asOf)>=0&&age(x.asOf)<=7);
 if(i)add('small',(id==='DGS10'?'미국 10년물 국채 수익률 '+i.value+'%':'미국 광의 달러 지수 '+i.value)+' · '+i.asOf);
 if(topic[3])add('small','상황별 전망 · 종목 코드를 입력하면 실적과 주가를 확인할 수 있어요.');

 }
}
let busy=false;
$('#picks').onclick=$('#ideas').onclick=e=>{if(!busy&&e.target.tagName==='BUTTON'){input.value=e.target.textContent;$('form').requestSubmit()}};
$('form').onsubmit=async ev=>{
 ev.preventDefault();const q=input.value.trim();if(!q||busy)return;
 busy=true;input.value='';
 const me=document.createElement('article'),box=document.createElement('article');
 me.className='me';me.textContent=q;box.textContent='자료 확인 중…';log.append(me,box);log.scrollTop=log.scrollHeight;
 try{await answer(q,box)}catch{box.textContent='판단 보류\n자료를 확인하지 못했어요. 잠시 후 다시 질문해 주세요.'}
 busy=false;log.scrollTop=log.scrollHeight;
};
})();
