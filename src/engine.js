'use strict';
function relayEngine(data){
  const sum=(a,f)=>a.reduce((t,v)=>t+f(v),0);
  function plan(p,{weeks=1,shock=0,margin=25,carry=5,stock=p.stock}={}){
    if(![weeks,shock,margin,carry,stock].every(Number.isInteger)||weeks<1||weeks>4||shock< -40||shock>80||margin<1||margin>80||carry<1||carry>30||stock<0||stock>10000) throw Error('Scenario outside supported bounds');
    const blocks=p.errors.slice(weeks-1).map((_,j)=>sum(p.errors.slice(j,j+weeks),v=>v));
    const center=sum(blocks,v=>v)/blocks.length;
    const demand=blocks.map(e=>Math.max(0,Math.round((p.forecast*weeks+e-center)*(1+shock/100)))).sort((a,b)=>a-b);
    const target=Math.max(stock,demand[Math.ceil(margin/(margin+carry)*demand.length)-1]);
    function cost(n){
      const short=sum(demand,v=>Math.max(0,v-n))/demand.length;
      const excess=sum(demand,v=>Math.max(0,n-v))/demand.length;
      return {risk:demand.filter(x=>x>n).length/demand.length,loss:short*p.price*margin/100,cost:(short*margin+excess*carry)*p.price/100};
    }
    const a=cost(stock),b=cost(target);
    return {category:p.category,units:p.forecast*weeks*(1+shock/100),stock,target,order:target-stock,
      stockout:a.risk,residual:b.risk,cost:a.cost,lost_margin:a.loss,after:b.cost,saving:a.cost-b.cost,demand};
  }
  function rank(o){
    const f={local:+(o.origin===o.dest),promise:o.promise/10,short:Math.min(o.promise-10,0)/10,
      long:Math.max(o.promise-25,0)/10,value:Math.log1p(o.price),weight:Math.log1p(o.grams/1000),
      freight:Math.log1p(o.freight),units:Math.log1p(o.units),weekend:+o.weekend};
    const c=data.model.coef;
    if(!('origin='+o.origin in c)||!('dest='+o.dest in c)) throw Error('Unknown route');
    const logit=data.model.intercept+c['origin='+o.origin]+c['dest='+o.dest]+sum(Object.entries(f),([k,v])=>c[k]*v);
    const raw=1/(1+Math.exp(-logit));
    const group=data.risk_deciles.find(g=>raw+1e-12>=g.threshold)||data.risk_deciles.at(-1);
    return {raw,group};
  }
  function series(cat){
    const rows=data.demand.filter(r=>!cat||r.category===cat);
    const weeks=[...new Set(rows.map(x=>x.week))].map(week=>{
      const a=rows.filter(r=>r.week===week);
      return {week,actual:sum(a,r=>r.actual),forecast:sum(a,r=>r.forecast),naive:sum(a,r=>r.naive)};
    });
    const total=sum(rows,r=>r.actual);
    return {weeks,total,wape:sum(rows,r=>r.error)/total,naive:sum(rows,r=>Math.abs(r.actual-r.naive))/total};
  }
  return {plan,rank,series,sum};
}
if(typeof module!=='undefined')module.exports=relayEngine;
