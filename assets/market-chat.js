(()=>{
const host=document.getElementById('market-chat');
if(!host)return;
const ui=host.attachShadow({mode:'open'});
ui.innerHTML=`<style>
:host{display:block;margin:14px 0;font:16px/1.55 system-ui,sans-serif;color:#142e38}
details{background:white;border:1px solid #b4d6cf;border-radius:18px;overflow:hidden}
summary{cursor:pointer;list-style:none;background:#103837;color:white;padding:15px 18px;font-size:18px;font-weight:750}
summary::-webkit-details-marker{display:none}summary:after{content:'열기 ＋';float:right;color:#94f5ce;font-size:15px}
details[open] summary:after{content:'접기 −'}
section{padding:14px}small{color:#506472;display:block;font-size:14px;margin:6px 0}
button,input{font:inherit;border:1px solid #c2d6d3;border-radius:12px;padding:10px;min-width:0}
button{cursor:pointer;background:#ecf9f4;color:#105747;margin:3px 2px}
form{display:flex;gap:5px;margin:10px 0}input{flex:1;background:white;color:#152f38}form button{background:#076554;color:white;margin:0}
article{border-radius:14px;background:#f1f5f7;padding:13px;margin:10px 0;white-space:pre-line;overflow-wrap:anywhere;max-width:85%}
article.me{margin-left:auto;width:fit-content;background:#116555;color:white}
strong,a{display:block}strong{font-size:18px;margin-bottom:5px}a{color:#075e75;margin-top:6px}
#log{max-height:45vh;overflow:auto}
</style><details><summary>주식 · 경제 질문하기</summary><section>
<small>미국 주식 종가와 시장 뉴스로 답하는 규칙형 채팅입니다. 개인별 투자 조언이나 실시간 시세는 제공하지 않아요.</small>
<div id="log" role="log" aria-live="polite"></div>
<div id="ideas"><button>엔비디아 지금 사도 돼?</button><button>애플 계속 보유할까?</button><button>금리가 오르면 기술주는?</button><button>중동 전쟁과 항공주는?</button></div>
<form><input aria-label="주식 또는 경제 질문" required maxlength="180" autocomplete="off" placeholder="종목명이나 경제 이슈를 입력하세요"><button>질문</button></form>
<small>종목은 한 번에 하나씩 입력하세요. 대화는 새로고침하면 사라져요.</small></section></details>`;
const $=s=>ui.querySelector(s),log=$('#log'),input=$('input');
if(location.hash==='#market-chat')$('details').open=true;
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
function match(q,items){
 const key=q.toUpperCase().replace(/\s/g,'');
 const words=q.toUpperCase().match(/[A-Z]+(?:[.-][A-Z]+)?/g)||[];
 const hits=[];
 for(const {symbol:s} of items){
 if(words.includes(s)&&(!['CPI','GDP','SO','IT','ON','ALL','ARE','A','GO','NOW'].includes(s)||key===s||q.includes('hits.push([s,100]);
 for(let a of (window.CompanyNames?.[s]||[])){
 a=a.toUpperCase().replace(/\s/g,'').replace(/,?INC\.$/,'');
 if(a.length>=2&&(/^[A-Z]+$/.test(a)?words.includes(a):key.includes(a)))hits.push([s,a.length]);
 }}
 return [...new Set(hits.filter(x=>x[1]===Math.max(...hits.map(y=>y[1]))).map(x=>x[0]))];
}
const get=async path=>{const r=await fetch(path,{cache:'no-cache',signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error();return r.json()};
let last='',held=false;
async function answer(q,box){
 function add(tag,t){const el=document.createElement(tag);el.textContent=t;box.append(el);return el}
 function say(a,b){box.replaceChildren();add('strong',a);add('div',b)}
 const topic=topics.find(([re])=>re.test(q));
 const [index,m,home]=await Promise.all(['forecasts/by-symbol/index.json','market/latest.json',...(topic?['market/home.json']:[])].map(p=>get(p).catch(()=>null)));
 const hits=match(q,index?.items||[]);
 if(hits.length>1){last='';return say('판단 보류 · 종목을 골라 주세요.',hits.join(' 또는 ')+' 중 한 종목의 영문 코드를 입력해 주세요.')}
 const follow=/^(그럼 *|그건 *|이건 *|그거 *|이거 *)?(왜|계속|팔|보유|살까|사도|추가|매도|매수|가지고|더 사|이미|금리|관세|전쟁)/.test(q)&&!/[a-z]/i.test(q)&&q.length<22;
 const s=hits[0]||(follow?last:'');
 const age=d=>(Date.now()-Date.parse(d))/86400000;
 if(s){
 const holding=/팔|매도|보유|가지고|들고|샀|손절|익절|홀딩/.test(q);
 held=/추가|더 사|미보유|안 샀|없어|매수|살까|사도/.test(q)?false:holding||(!hits.length&&held);
 last=s;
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
 }else{
 last='';
 if(!topic)return say('판단 보류',index?'종목명이나 코드를 확인해 주세요. 금리·환율·관세·전쟁이 주식에 미치는 영향도 물어볼 수 있어요.':'종목 목록을 불러오지 못했어요. 잠시 후 다시 시도해 주세요.');
 say('매매 판단 보류 · 이 이슈만으로는 부족해요.',topic[1]);
 }
 if(topic){
 if(s)add('div','시장 변수 · '+topic[1]);
 const id=/달러|환율|원화/.test(q)?'DTWEXBGS':/금리|국채|연준|물가|채권/.test(q)?'DGS10':'';
 if(!s&&/거시|시장|증시|국제|정세|뉴스|경제/.test(q)){
 const state=TechnicalGuide.marketState(m);
 if(['risk','watch','normal'].includes(state))add('small','사이트 금융시장 위험 신호 · '+({risk:'경고',watch:'주의',normal:'보통'})[state]+' · '+m.generatedAt.slice(0,10));
}
const i=m?.indicators?.find(x=>x.id===id&&x.status==='ready'&&Number.isFinite(x.value)&&age(x.asOf)>=0&&age(x.asOf)<=7);
 if(i)add('small',(id==='DGS10'?'미국 10년물 국채 수익률 '+i.value+'%':'미국 광의 달러 지수 '+i.value)+' · '+i.asOf);
 const news=home?.news?.find(n=>/^https:\/\//.test(n.url)&&age(n.publishedAt)>=0&&age(n.publishedAt)<3&&(topic[0].test(n.headlineKo+' '+n.title)||(/국제|정세/.test(q)&&n.category==='국제경제')));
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
})();+s)))hits.push([s,100]);
 for(let a of (window.CompanyNames?.[s]||[])){
 a=a.toUpperCase().replace(/\s/g,'').replace(/,?INC\.$/,'');
 if(a.length>=2&&(/^[A-Z]+$/.test(a)?words.includes(a):key.includes(a)))hits.push([s,a.length]);
 }}
 return [...new Set(hits.filter(x=>x[1]===Math.max(...hits.map(y=>y[1]))).map(x=>x[0]))];
}
const get=async path=>{const r=await fetch(path,{cache:'no-cache',signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error();return r.json()};
let last='',held=false;
async function answer(q,box){
 function add(tag,t){const el=document.createElement(tag);el.textContent=t;box.append(el);return el}
 function say(a,b){box.replaceChildren();add('strong',a);add('div',b)}
 const topic=topics.find(([re])=>re.test(q));
 const [index,m,home]=await Promise.all(['forecasts/by-symbol/index.json','market/latest.json',...(topic?['market/home.json']:[])].map(p=>get(p).catch(()=>null)));
 const hits=match(q,index?.items||[]);
 if(hits.length>1){last='';return say('판단 보류 · 종목을 골라 주세요.',hits.join(' 또는 ')+' 중 한 종목의 영문 코드를 입력해 주세요.')}
 const follow=/^(그럼|그건|이건|그거|이거|왜|계속|팔|보유|살까|사도|추가|매도|매수|가지고|더 사|이미)/.test(q)&&!/[a-z]/i.test(q)&&q.length<22;
 const s=hits[0]||(follow?last:'');
 const age=d=>(Date.now()-Date.parse(d))/86400000;
 if(s){
 const holding=/팔|매도|보유|가지고|들고|샀|손절|익절|홀딩/.test(q);
 held=/추가|더 사|미보유|안 샀|없어|매수|살까|사도/.test(q)?false:holding||(!hits.length&&held);
 last=s;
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
 }else{
 last='';
 if(!topic)return say('판단 보류',index?'종목명이나 코드를 확인해 주세요. 금리·환율·관세·전쟁이 주식에 미치는 영향도 물어볼 수 있어요.':'종목 목록을 불러오지 못했어요. 잠시 후 다시 시도해 주세요.');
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