'use strict';
const assert=require('node:assert/strict');
const data=require('../outputs/study.json');
const {plan,series,rank}=require('../src/engine')(data);
let tested=0;
for(const [i,p] of data.plans.entries()){
 const actual=plan(p);
 for(const [k,x] of Object.entries(data.inventory[i])){
   if(typeof x==='number' && k!=='coverage')assert(Math.abs(x-actual[k])<1e-8,k);
 }
 for(let weeks=1;weeks<=4;weeks++)for(let shock of [-40,0,80])for(let ratio of [0,1,2])for(let [margin,carry] of [[1,30],[25,5],[80,1]]){
   const stock=ratio*p.stock;
   const r=plan(p,{stock,weeks,shock,margin,carry});
   assert.equal(r.demand.length,25-weeks);
   assert.equal(r.order+stock,r.target);
   assert(r.stockout>=r.residual && r.saving>=-1e-7);
   // Exhaustive check through maximum possible demand. Extra stock beyond this can only add cost.
   let best=Infinity;
   for(let v=stock;v<=Math.max(stock,...r.demand);v++){
     let z=0;
     for(const d of r.demand)z+=d>v?(d-v)*margin:(v-d)*carry;
     best=Math.min(best,z);
   }
   assert(Math.abs(best*p.price/(100*r.demand.length)-r.after)<1e-6);
   tested++;
 }
 assert.equal(series(p.category).weeks.length,12);
}
assert.throws(()=>plan(data.plans[0],{weeks:0}));
assert.throws(()=>plan(data.plans[0],{stock:-1}));
assert.equal(series().total,14301);
assert(Math.abs(series().wape-data.models.find(m=>m.selected).test)<1e-10);
if(process.argv.includes('--orders')){
 const samples=JSON.parse(require('fs').readFileSync(0,'utf8'));
 for(const x of samples){
    const result=rank(x);
    assert(Math.abs(result.raw-x.risk)<1e-10);
    assert.equal(result.group.band===1,Boolean(x.flag));
 }
 console.log('Verified',samples.length,'browser risk scores against the fitted Python model.');
}
console.log('Verified',tested,'inventory scenarios by exhaustive search.');
