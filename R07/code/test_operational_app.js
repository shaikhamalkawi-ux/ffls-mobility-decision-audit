const fs=require('fs'),path=require('path'),assert=require('assert');
const root=path.resolve(__dirname,'..'),A=require(path.join(root,'docs/r07_metrics.js')),data=JSON.parse(fs.readFileSync(path.join(root,'docs/r07_data.json'),'utf8'));
let tests=0;for(let i=0;i<=50;i++)for(let j=i;j<=50;j+=5)for(let d of [.1,.25,.5,.9]){
 const l=i/50,u=j/50,cert=A.certificate(l,u,d);
 const grid=Array.from({length:101},(_,k)=>l+(u-l)*k/100);
 let direct=[0,0,0],w=[0,0,0];
 for(let p of grid){let v=A.loss(p,d),m=Math.min(...v);for(let t=0;t<3;t++){direct[t]=Math.max(direct[t],v[t]-m);w[t]=Math.max(w[t],v[t]);}}
 for(let t=0;t<3;t++){assert(Math.abs(direct[t]-cert.regret[t])<1e-10);assert(Math.abs(w[t]-cert.worst[t])<1e-10);tests+=2}
 assert(cert.maxRegret<=Math.min(...direct)+1e-12);
}
assert.strictEqual(A.certificate(.8,.2,.25),null);assert.strictEqual(A.certificate(0,1,-1),null);
let rows=0,keys=new Set;for(let c of data.cases){assert(c.rows.length);for(let r of c.rows){let key=[c.source,c.target,c.test,...r.slice(0,5)].join('|');assert(!keys.has(key),key);keys.add(key);assert(r[5]>0&&r[6]<=r[5]&&r[7]<=r[6]&&r[8]<=r[5]);assert(r[9]>=0&&r[9]<=1&&r[10]>=0&&r[10]<=1);rows++}}
console.log(JSON.stringify({cases:data.cases.length,summary_rows:rows,calculator_checks:tests,invalid_input_checks:2}));
