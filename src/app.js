const $=s=>document.querySelector(s),{plan,rank,series,sum}=relayEngine(DATA),M=DATA.metrics;
const fmt=x=>Math.round(x).toLocaleString('en-US'),pct=x=>(100*x).toFixed(1)+'%',money=x=>'R$ '+fmt(x),nice=s=>new Date(s+'T00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',timeZone:'UTC'});
const paths={
 stock:'M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M8 5l9 4',
 truck:'M2 6h12v11H8m-4 0H2V6m12 4h4l4 5v2h-2m-4 0h-2M8 18a2 2 0 1 0-4 0 2 2 0 0 0 4 0m12 0a2 2 0 1 0-4 0 2 2 0 0 0 4 0',
 shop:'M4 10v10h16V10M2 10l3-7h14l3 7q-2 4-5 0-2 4-5 0-3 4-5 0-3 4-5 0M10 20v-5h4v5',
 analytics:'M4 4v16h17M9 15v-4m5 4V5m5 10V9',chart:'M3 19h18M4 14l6-7 4 5 6-8',
 info:'M21 12a9 9 0 1 0-18 0 9 9 0 0 0 18 0M12 11v5m0-9v.2',down:'m6 9 6 6 6-6',
 download:'M12 3v12m-5-5 5 5 5-5M4 15v4q0 1 2 1h12q2 0 2-1v-4',
 warn:'M12 3 2 21h20zM12 10v4m0 3v.2',cash:'M12 2v20M17 7c-1-4-10-4-10 1s10 2 10 8-9 5-10 1',
 settings:'M3 6h3m4 0h11M3 17h11m4 0h3M10 6a2 2 0 1 0-4 0 2 2 0 0 0 4 0m8 11a2 2 0 1 0-4 0 2 2 0 0 0 4 0',
 close:'M6 6l12 12M6 18 18 6'};
const icon=(key,n=18)=>`<svg aria-hidden="true" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[key]}"/></svg>`;
const field=(id,items,val,label)=>`<span class="select"><select aria-label="${label}" id="${id}">${items.map(([k,v])=>`<option value="${k}" ${val==k?'selected':''}>${v}</option>`).join('')}</select>${icon('down')}</span>`;
const table=(cols,rows)=>`<div class="wrap"><table><thead><tr>${cols.map(c=>'<th>'+c+'</th>').join('')}</tr></thead><tbody>${rows.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`;
const info=(label,number,desc,ic='stock',i=0)=>`<div class="card stat"><div class="metric-label">${label}<span class="tile" style="--wash:${['#eaf1ff','#f0edff','#fff1e4','#e0f7f0'][i]};--c:${['#215bd8','#6b51bf','#ba5719','#037761'][i]}">${icon(ic,19)}</span></div><div class="big">${number}</div><div class="meta">${desc}</div></div>`;
const bar=(v,w=1,col='#2866d9')=>`<span class="bar"><i style="--fill:${col};--size:${pct(Math.min(1,v/w))}"></i></span>`;
const titles={stock:'Inventory planner',truck:'Delivery risk',shop:'Seller performance',analytics:'Model results'};
const labels={stock:'Planning',truck:'Delivery risk',shop:'Sellers',analytics:'Models'};
const states={AC:'Acre',AL:'Alagoas',AM:'Amazonas',AP:'Amapá',BA:'Bahia',CE:'Ceará',DF:'Federal District',ES:'Espírito Santo',GO:'Goiás',MA:'Maranhão',MG:'Minas Gerais',MS:'Mato Grosso do Sul',MT:'Mato Grosso',PA:'Pará',PB:'Paraíba',PE:'Pernambuco',PI:'Piauí',PR:'Paraná',RJ:'Rio de Janeiro',RN:'Rio Grande do Norte',RO:'Rondônia',RR:'Roraima',RS:'Rio Grande do Sul',SC:'Santa Catarina',SE:'Sergipe',SP:'São Paulo',TO:'Tocantins'};
let page='stock',cat=-1,compare=false,selectedState='SP',pageNo=0,sort='orders',filter='',query='';
let conf={weeks:1,margin:25,carry:5,shock:0,stock:100};
const reset=()=>conf={weeks:1,margin:25,carry:5,shock:0,stock:100};
const plans=()=>DATA.plans.map(p=>plan(p,{...conf,stock:Math.round(p.stock*conf.stock/100)})).filter((_,i)=>cat<0||cat===i);
const seq=()=>series(DATA.plans[cat]?.category);
const rangeInput=(key,label,min,max,step)=>`<label class="slider"><span class="row"><span>${label}</span><output id="o${key}"></output></span><input type="range" data-k="${key}" min="${min}" max="${max}" step="${step}" value="${conf[key]}"></label>`;
function planning(){
 return `<section class="stats" id="stats" aria-live="polite"></section>
 <section class="split"><article class="card graph">
 <div class="row"><h2>Weekly demand</h2><div class="seg">${['Forecast','Last week'].map((v,i)=>`<button data-comp="${i}" aria-pressed="${+compare===i}">${v}</button>`).join('')}</div></div>
 <div class="small">12-week backtest · 4 June – 26 August 2018</div>
 <div class="legend"><span class="key"><i></i>Actual units</span><span class="key"><i class="dash"></i>${compare?'Previous week':'Predicted units'}</span></div>
 <div class="plot" id="chart"></div><div class="row explain"><span>${fmt(seq().total)} units ordered</span><strong>${pct(compare?seq().naive:seq().wape)} weighted error</strong></div>
 </article><article class="card pane"><div class="row"><h2 class="inline">${icon('settings',20)}What-if planner</h2><button id="reset">Reset</button></div>
 <p class="small">Simulated assumptions · 27 Aug 2018</p>
 <div class="controls">${rangeInput('shock','Demand change',-40,80,5)+rangeInput('weeks','Weeks until next supply',1,4,1)+rangeInput('stock','Stock vs starting plan',0,200,5)+rangeInput('margin','Lost margin per unit',1,80,1)+rangeInput('carry','Excess cost per unit',1,30,1)}</div>
 <div id="simResult"></div></article></section>
 <section class="card"><div class="row"><div><h2>Replenishment plan</h2><p class="small">Select a category for its demand scenarios. Costs use median item prices in Brazilian reais.</p></div><button id="logic">How orders are calculated</button></div><div id="orders"></div></section>`;
}
function updatePlan(){
 const p=plans(),total=k=>sum(p,v=>v[k]);
 for(const x of document.querySelectorAll('.slider input')){
   const key=x.dataset.k,v=conf[key];x.style.setProperty('--pct',pct((v-x.min)/(x.max-x.min)));
   $('#o'+key).textContent=key==='weeks'?v+(v>1?' weeks':' week'):(key==='shock'&&v>0?'+':'')+v+'%';
 }
 $('#stats').innerHTML=info('Projected demand',fmt(total('units')),'Units over '+conf.weeks+' week'+(conf.weeks>1?'s':''),'chart')+
  info('Order now',fmt(total('order')),fmt(total('stock'))+' units on hand','stock',1)+
  info('Lost margin at risk',money(total('lost_margin')),'Before replenishment','warn',2)+
  info('Modelled savings',money(total('saving')),'Expected cost reduction','cash',3);
 $('#simResult').innerHTML=`<div class="row"><span>Expected cost</span><b>${money(total('after'))}</b></div>After ordering, down from ${money(total('cost'))}.`;
 $('#orders').innerHTML=table(['Category','Demand','On hand','Stockout risk','Order now','Risk after','Savings'],p.sort((a,b)=>b.saving-a.saving).map(r=>[`<button data-detail="${DATA.plans.findIndex(e=>e.category===r.category)}">${r.category}</button>`,fmt(r.units),fmt(r.stock),bar(r.stockout,1,'#e78637')+pct(r.stockout),'<b>'+fmt(r.order)+'</b>',pct(r.residual),money(r.saving)]));
}
function plot(){
 const node=$('#chart');if(!node)return;
 const A=seq().weeks,W=node.clientWidth,H=node.clientHeight,small=W<520,fields=['actual',compare?'naive':'forecast'];
 const ceiling=Math.max(...A.flatMap(r=>fields.map(k=>r[k]))),step=ceiling>500?400:ceiling>160?60:ceiling>80?30:20,top=step*Math.ceil(ceiling/step);
 const X=i=>43+i*(W-66)/11,Y=x=>H-30-(H-46)*x/top;
 let s=`<defs><linearGradient id="fade" x2="0" y2="1"><stop stop-color="#427af2" stop-opacity=".17"/><stop offset="1" stop-color="#427af2" stop-opacity=".01"/></linearGradient></defs>`;
 for(let k=0;k<=top;k+=step)s+=`<path d="M43 ${Y(k)}H${W-21}" stroke="#dbe4ef" stroke-dasharray="4 4"/><text x="33" y="${Y(k)+4}" text-anchor="end">${fmt(k)}</text>`;
 fields.forEach((f,i)=>{
   const xy=A.map((r,j)=>X(j)+','+Y(r[f])).join(' '),c=i?'#e06b23':'#215bd8';
   if(!i)s+=`<polygon points="43,${Y(0)} ${xy} ${X(11)},${Y(0)}" fill="url(#fade)"/>`;
   s+=`<polyline points="${xy}" fill="none" stroke="${c}" stroke-width="${i?2.3:2.9}" stroke-linejoin="round" stroke-dasharray="${i?'6 5':'none'}"/>`;
   A.forEach((r,j)=>s+=`<circle cx="${X(j)}" cy="${Y(r[f])}" r="${i?3.1:4}" fill="white" stroke="${c}" stroke-width="2.2"/>`);
 });
 const tips=[];
 A.forEach((r,i)=>{
    const n=nice(r.week);
    if(i%(small?3:W>780?1:2)===0)s+=`<text x="${X(i)}" y="${H-6}" text-anchor="middle">${n}</text>`;
    const words=[n,'Actual · '+fmt(r.actual),(compare?'Prior · ':'Forecast · ')+fmt(r[fields[1]])];
    tips.push(words.join('<br>'));
    const dx=(W-66)/11;
    s+=`<rect class="hit" role="img" tabindex="0" aria-label="${words.join(', ')}" x="${X(i)-Math.min(dx/2,20)}" width="${Math.min(dx,40)}" y="6" height="${H-30}" fill="transparent" data-i="${i}"/>`;
 });
 node.innerHTML=`<svg viewBox="0 0 ${W} ${H}" fill="#596c84" font-size="12" role="group" aria-label="Weekly unit demand">${s}</svg><div class="tip" hidden></div>`;
 const tip=node.querySelector('.tip');
 node.querySelectorAll('.hit').forEach(el=>{
   el.onpointerenter=el.onfocus=el.onclick=()=>{tip.innerHTML=tips[el.dataset.i];tip.hidden=false;tip.style.left=Math.max(0,Math.min(W-148,X(el.dataset.i)-64))+'px'};
   el.onblur=el.onpointerleave=()=>tip.hidden=true;
 });
}
function modal(title,body){
 const m=$('#modal');m.innerHTML=`<div class="row"><h2 id="modalhead">${title}</h2><button id="close" aria-label="Close" class="close">${icon('close')}</button></div>${body}`;
 m.showModal();$('#close').onclick=()=>m.close();
}
function detail(i){
 const item=DATA.plans[i],p=plans().find(x=>x.category===item.category);
 modal(p.category,`<div class="text stack"><p>Cover ${conf.weeks} week(s) at ${money(item.price)} median item price. With ${p.stock} units in stock, order <b>${p.order}</b> now to reach ${p.target} units.</p>${table(['Measure','Current','After order'],[['Stockout risk',pct(p.stockout),pct(p.residual)],['Expected cost',money(p.cost),money(p.after)]])}<p>${p.demand.length} demand scenarios, lowest to highest. Highlighted outcomes would exhaust stock and leave demand unmet after this order.</p><div>${p.demand.map(x=>`<span class="tag ${x>p.target?'warm':''}" style="margin:3px">${x}</span>`).join('')}</div><button class="btn" data-focus="${i}">Plan this category</button></div>`);
}
function logic(){
 modal('Inventory assumptions',`<div class="stack text"><p>Starting stock is an editable scenario equal to 85% of the next weekly forecast, rounded per category. The recommended top-up is assumed available immediately. Weeks until the next supply set the time this stock must cover.</p><p>Each demand scenario applies a consecutive block of historical forecast errors to a flat weekly forecast. The planner recentres the blocks, changes demand by the slider percentage and rounds to units.</p><p>Stockout risk is the fraction of scenarios with demand above available stock. Shortages cost the lost margin per unit. Leftovers incur one excess charge per unit. Both are percentages of the median item price.</p><p>The order minimises average cost across those scenarios, with no disposal of existing stock. Savings compare the modelled costs of ordering and doing nothing. They are hypothetical. Each category is treated as one interchangeable pool.</p></div>`);
}
const tiles={RR:[3,1],AP:[5,1],AM:[2,2],PA:[4,2],MA:[6,2],CE:[8,2],RN:[9,2],AC:[1,3],RO:[2,3],TO:[5,3],PI:[7,3],PB:[9,3],MT:[3,4],GO:[4,4],DF:[5,4],BA:[7,4],PE:[8,4],AL:[9,4],MS:[3,5],MG:[5,5],ES:[6,5],SE:[8,5],SP:[4,6],RJ:[5,6],PR:[4,7],SC:[5,7],RS:[4,8]};
const scales=['#e1edfc','#adcaf7','#5688df','#174994','#e2e7ec'];
const byState=()=>[...DATA.destinations].sort((a,b)=>b.orders-a.orders);
function delivery(){
 const opts=Object.entries(states).map(([k,v])=>[k,k+' · '+v]),origins=opts.filter(([k])=>Object.hasOwn(DATA.model.coef,'origin='+k));
 const inputs=[['promise','Promised days',12,1,90],['units','Items',1,1,30],['price','Items total (R$)',120,1,30000],['freight','Freight (R$)',18,0,5000],['grams','Weight (g)',1000,0,150000]];
 return `<div class="stats">${info('Delivered orders',fmt(M.tested),'Single-seller test cohort','truck')+info('Late orders',fmt(M.late),pct(M.late/M.tested)+' past the promised date','warn',2)+info('Top 10% reviewed',fmt(M.ranked),fmt(M.found)+' late orders identified','analytics',1)+info('Lift over random',(M.found/M.ranked/(M.late/M.tested)).toFixed(2)+'×','At the same review limit','chart',3)}</div>
 <div class="pair"><article class="card"><h2>Late deliveries by state</h2><p class="small">Brazil · schematic map · select a destination</p><div class="map">
 ${DATA.destinations.map(r=>{const k=r.state,f=r.late/r.orders,idx=r.orders<50?4:f<.02?0:f<.04?1:f<.06?2:3;return `<button data-state="${k}" title="${states[k]} · ${pct(f)}" aria-label="${states[k]} ${pct(f)} late" style="grid-column:${tiles[k][0]};grid-row:${tiles[k][1]};--tone:${scales[idx]};--txt:${idx===3?'white':'#10213c'}">${k}</button>`}).join('')}</div>
 <div class="mapkey">${['Under 2%','2 to <4%','4 to <6%','6%+','<50 orders'].map((s,i)=>`<span><i style="background:${scales[i]}"></i>${s}</span>`).join('')}</div><div id="stateResult" class="explain" aria-live="polite"></div></article>
 <article class="card"><h2>Order risk check</h2><p class="small">Change order details to see its priority for review.</p><form class="form" id="riskForm">
 <label>Seller state${field('origin',origins,'SP','Seller state')}</label><label>Customer state${field('dest',opts,'RJ','Customer state')}</label>
 ${inputs.map(([id,label,v,min,max])=>`<label>${label}<input id="${id}" type="number" class="field" min="${min}" max="${max}" step="${['freight','price'].includes(id)?'0.01':1}" required value="${v}"></label>`).join('')}
 <label><span><input type="checkbox" id="weekend"> Weekend order</span></label></form>
 <div class="explain pad" id="riskResult" aria-live="polite"></div><p class="meta pad">Raw scores overpredicted delays. The rate shown is the observed share for a group of similar scores, with no individual guarantee.</p></article></div>
 <article class="card"><h2>Destination performance</h2>${table(['Destination','Orders','Late','Late share','Days in transit','Flagged','Late among flagged'],byState().map(v=>[states[v.state],fmt(v.orders),v.late,pct(v.late/v.orders),(v.transit/v.orders).toFixed(1),v.flagged,v.caught]))}</article>`;
}
function showState(){
 document.querySelectorAll('[data-state]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.state===selectedState)));
 const d=DATA.destinations.find(x=>x.state===selectedState);
 $('#stateResult').innerHTML=`<b>${states[selectedState]} · ${pct(d.late/d.orders)} late</b><br>${d.late} of ${fmt(d.orders)} orders arrived late. Average delivery took ${(d.transit/d.orders).toFixed(1)} days. ${d.orders<50?'Small sample.':''}`;
}
function risk(){
 const out=$('#riskResult');
 if(!$('#riskForm').checkValidity()){out.textContent='Check the numeric values and their allowed ranges.';return}
 const v=id=>$('#'+id).value;
 const {group:g}=rank({origin:v('origin'),dest:v('dest'),price:+v('price'),freight:+v('freight'),grams:+v('grams'),promise:+v('promise'),units:+v('units'),weekend:$('#weekend').checked});
 out.innerHTML=`<b>Priority group ${g.band} of 10 · ${pct(g.late_rate)} late</b><br>${g.late} of ${fmt(g.orders)} orders in this group arrived late. Group 1 has the highest scores.`;
}
function merchants(){
 return DATA.merchants.filter(r=>(!filter||r.origin===filter)&&r.seller.toLowerCase().includes(query.toLowerCase())).sort((a,b)=>sort==='orders'?b.orders-a.orders:sort==='late'?b.late/b.orders-a.late/a.orders:b.missed/(b.tracked||1)-a.missed/(a.tracked||1));
}
function sellers(){
 const opts=[...new Set(DATA.merchants.map(r=>r.origin))].sort().map(k=>[k,states[k]]);
 return `<div class="card"><div class="row"><h2>Seller scorecard</h2><div class="actions"><input class="field" style="width:132px" aria-label="Seller ID" id="q" maxlength="6" placeholder="Search ID">${field('region',[['','All origins'],...opts],filter,'Origin')+field('sort',[['orders','Order volume'],['late','Late delivery rate'],['miss','Handoff miss rate']],sort,'Sort sellers')}</div></div>
 <p class="small pad">Sellers with at least 10 test orders. IDs are pseudonyms. A late arrival may involve carriers or other factors beyond a seller’s control.</p><div id="merch"></div></div>
 <div class="card text"><h2>What to investigate</h2><p class="pad">For frequent handoff misses, check picking and packing capacity before the dispatch deadline. When handoffs are timely but deliveries are late, inspect carrier routes and the checkout promise. Check volume before comparing percentages.</p></div>`;
}
function list(){
 const a=merchants(),start=pageNo*12;
 $('#merch').innerHTML=table(['Seller','Origin','Orders','Late arrivals','Late share','Handoff misses','Avg. days','Item value'],a.slice(start,start+12).map(r=>[r.seller,r.origin,r.orders,r.late,pct(r.late/r.orders),r.missed+' / '+r.tracked,(r.transit/r.orders).toFixed(1),money(r.value)]))+
 `<div class="row pad"><span class="small">${a.length?start+1+'–'+Math.min(start+12,a.length)+' of '+a.length+' sellers':'No matching sellers'}</span><div class="group">${start?'<button data-page="-1">Previous</button>':''}${a.length>start+12?'<button data-page="1">Next</button>':''}</div></div>`;
}
function models(){
 return `<div class="pair"><article class="card stack"><h2>Forecast benchmark</h2><p class="small">Weighted absolute percentage error across category-weeks. Lower is better.</p>
 ${table(['Model','Validation','Test'],DATA.models.map(m=>[m.selected?'<b>'+m.model+'</b>':m.model,pct(m.validation),pct(m.test)]))}
 <p class="text">Ridge regression won on the 12 validation weeks. Each forecast uses only prior weeks. Forecasts are updated one week at a time for 12 test weeks. The previous-week baseline is particularly sensitive to short promotions.</p>
 <p class="explain">The last week fell to 780 units against a forecast of 1,314. The data ends soon after this week. Check coverage and promotions before treating the drop as a change in demand.</p></article>
 <article class="card"><h2>Observed late rate by priority</h2><p class="small">Orders are ranked using the checkout model. Group 1 ranks highest.</p>
 <div class="hist">${DATA.risk_deciles.map(g=>`<div><span>#${g.band}</span><span><i style="--fill:${g.band===1?'#df772d':'#316ad3'};--size:${pct(g.late_rate/.1)}"></i></span><b>${pct(g.late_rate)}</b></div>`).join('')}</div></article></div>
 <article class="card stack"><h2>Delivery model audit</h2>
 <p class="text">The logistic model trained on ${fmt(M.train)} earlier single-seller orders. Test ROC AUC was ${M.auc.toFixed(3)}. Checking the highest-scoring 10% found ${M.found} of ${M.late} delays (${pct(M.found/M.late)}). The model is useful for prioritising checks, with many delays still outside the shortlist.</p>
 <p class="explain">Predicted late rate ${pct(M.mean)} · Observed ${pct(M.late/M.tested)}. The Brier score of ${M.brier.toFixed(4)} was worse than the historical-rate baseline of ${M.baseBrier.toFixed(4)}. Recalibrate on current data before using scores as probabilities.</p></article>`;
}
function notes(){
 modal('Data & methods',`<div class="stack text">
 <div><h3>Olist · Brazil</h3><p><a href="https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce" target="_blank" rel="noopener">Brazilian E-Commerce Public Dataset by Olist</a> · 99,441 orders and 112,650 items. Independent educational analysis. Data adaptations under <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/" target="_blank" rel="noopener">CC BY-NC-SA 4.0</a>.</p></div>
 <div><h3>Demand & coverage</h3><p>One recorded order item counts as a unit of requested demand, including later cancellations. The 12 categories were selected before validation. The historical backtest ends 26 August 2018. The next forecast anchors the hypothetical plan.</p></div>
 <div><h3>Stock and cost</h3><p>Starting stock, replenishment intervals, margins and excess costs are assumptions. Demand scenarios use 24 recent forecast errors. The inventory planner minimises estimated cost in each category. No actual financial saving was measured.</p></div>
 <div><h3>Shipping & sellers</h3><p>Delivery analysis covers all categories of delivered, single-seller orders in the test period. Late means after the estimated calendar date. Handoffs use the earliest shipping deadline. The tile map is schematic. Scores support triage only.</p></div>
 <a href="https://github.com/sumitchauhan3371-coder/olist-supply-chain" target="_blank" rel="noopener">Source code and model documentation</a></div>`);
}
function download(){
 const data=page==='stock'?plans().map(({demand,...r})=>({...r,...conf,stock:r.stock,stock_percent:conf.stock})):page==='truck'?byState():page==='shop'?merchants():DATA.models;
 if(!data.length)return;
 const keys=Object.keys(data[0]);
 const csv=[keys,...data.map(r=>keys.map(k=>r[k]))].map(row=>row.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(',')).join('\r\n');
 const el=document.createElement('a');el.download='Relay-'+page+'.csv';el.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));document.body.append(el);el.click();el.remove();setTimeout(()=>URL.revokeObjectURL(el.href),1000);
}
function render(){
 page=Object.hasOwn(labels,location.hash.slice(1))?location.hash.slice(1):'stock';
 $('#nav').innerHTML=Object.entries(labels).map(([k,v])=>`<button data-nav="${k}" ${page===k?'aria-current="page"':''}>${icon(k)}${v}</button>`).join('');
 $('#notes').innerHTML=icon('info')+' Data & methods';
 $('#headline').innerHTML=`<div><div class="eyebrow">Olist &nbsp; / &nbsp; Brazil &nbsp; / &nbsp; 2018</div><h1>${titles[page]}</h1></div>
 <div class="actions">${page==='stock'?field('category',[[-1,'All 12 categories'],...DATA.plans.map((p,i)=>[i,p.category])],cat,'Category'):''}<button id="export" class="btn">${icon('download')}Export CSV</button></div>`;
 $('#workspace').innerHTML=({stock:planning,truck:delivery,shop:sellers,analytics:models})[page]();
 if(page==='stock'){
   updatePlan();plot();$('#category').onchange=e=>{cat=+e.target.value;render()};
   document.querySelectorAll('[data-k]').forEach(inp=>inp.oninput=()=>{conf[inp.dataset.k]=+inp.value;updatePlan()});
 }
 if(page==='truck'){showState();risk();$('#riskForm').oninput=risk;$('#riskForm').onsubmit=e=>e.preventDefault()}
 if(page==='shop'){
   $('#q').value=query;list();
   $('#q').oninput=e=>{query=e.target.value.trim();pageNo=0;list()};
   $('#region').onchange=e=>{filter=e.target.value;pageNo=0;list()};
   $('#sort').onchange=e=>{sort=e.target.value;pageNo=0;list()};
 }
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;const d=b.dataset;
 if(d.nav)location.hash=d.nav;
 if('comp' in d){compare=Boolean(+d.comp);render()}
 if(d.state){selectedState=d.state;showState()}
 if(d.page){pageNo+=+d.page;list()}
 if('detail' in d)detail(+d.detail);
 if('focus' in d){cat=+d.focus;$('#modal').close();render();window.scrollTo(0,0)}
 if(b.id==='reset'){reset();render()}
 if(b.id==='logic')logic();
 if(b.id==='notes'||b.id==='about')notes();
 if(b.id==='export')download();
});
window.addEventListener('hashchange',()=>{render();window.scrollTo(0,0)});
window.addEventListener('resize',plot);render();
