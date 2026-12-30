// Run with node scripts/test_chat_fundamentals.cjs
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const dom={},root={attachShadow:()=>({querySelector:k=>dom[k]??={}})};
const now=new Date(),today=now.toISOString().slice(0,10);
const stock={symbol:'RKLB',end:today,checked:today,months:3,net:10,flow:15,assets:100,liabilities:20,sales:120,salesPrev:100};
let f;
const ctx={document:{getElementById:()=>root,createElement:()=>({})},window:{CompanyNames:{}},
 TechnicalGuide:{marketState:()=> 'normal'},AbortSignal,location:{hash:''},
 fetch:async path=>({ok:true,json:async()=>path.includes('financials/')?{RKLB:f}:path.includes('us.json')?
 {AAPL:['Apple','애플',today],RKLB:['Rocket Lab','로켓랩',today,101,100,95,90]}:{items:[]}})};
const code=fs.readFileSync('assets/market-chat.js','utf8');
vm.runInNewContext(code.replace('let busy=false','globalThis.ask=answer;let busy=false'),ctx);
async function test(data,expected,q='로켓랩 사도 돼?'){
 f=data;const out=[];
 await ctx.ask(q,{replaceChildren(){out.length=0},append(el){out.push(el.textContent)}});
 assert.ok(out[0].endsWith(expected),out.join(' '));
}
(async()=>{
 await test(stock,'매수 검토');
 for(const diff of [{net:-2},{flow:-1},{sales:80},{assets:15},{netPrev:25},{op:-1}])
   await test({...stock,...diff},diff.net<0?'매수보다 실적 개선 확인':'신규 매수 피하기');
 await test({...stock,net:-5},'보유 주의','RKLB 보유할까?');
 await test(undefined,'매수 판단 보류');
 await test({...stock,flow:null},'매수 판단 보류');
 await test({...stock,end:'2000-01-01'},'매수 판단 보류');
 await test({...stock,symbol:'ZZZ'},'매수 판단 보류');
 await test(stock,'유가 상승은 원유 생산에 유리하고 항공사에 불리해요','중동 전쟁이 길어지면?');
 await test(stock,'유가가 내리면 항공사는 유리하고 원유 생산사는 불리해요','그럼 휴전하면?');
 await test(stock,'대만 해협이 막히면 반도체·전자제품에 부담이에요','대만 전쟁이 나면?');
 console.log('15 checks passed');
})();