/* FFLS Information Sufficiency Frontier v1.0.0 — CC0 original code. */
"use strict";
(function(root){
const sum=x=>x.reduce((a,b)=>a+b,0),finite=Number.isFinite;
function certificate(L,U,T,W,obs,h,t,margin=1e-7){
 const n=L.length;
 if(!n||U.length!==n||T.length!==2||!Number.isInteger(h)||h<0||h>=n)throw Error("Invalid class arrays, total band or target index");
 let a=T[0],b=T[1],lo=L.slice(),hi=U.slice(),k={};
 if(![...lo,...hi,a,b,W,t,margin].every(finite)||lo.concat(hi).some(v=>v<0)||!(a>0&&a<=b&&W>=0&&t>=0&&t<=1&&margin>=0&&margin<.5)||lo.some((v,j)=>v>hi[j]))throw Error("Finite nonnegative class bounds, positive ordered total band, threshold in [0,1] required");
 for(const [key,v] of Object.entries(obs)){
   const j=Number(key);if(!Number.isInteger(j)||j<0||j>=n||!finite(v)||v<0)throw Error("Invalid observed index or amount");k[j]=v;
 }
 const s=Math.max(b,W,...hi,...Object.values(k));lo=lo.map(v=>v/s);hi=hi.map(v=>v/s);a/=s;b/=s;W/=s;for(const j in k)k[j]/=s;
 const empty=reason=>({lower:null,upper:null,decision:"infeasible",reason}),tol=1e-12;
 a=Math.max(a,W);if(a>b)return empty("prefix total exceeds total upper bound");
 let r=W-sum(Object.values(k));if(r< -tol)return empty("observed prefix exceeds its total");r=Math.max(0,r);
 for(const j in k)lo[j]=Math.max(lo[j],k[j]);if(lo.some((v,j)=>v>hi[j]+tol))return empty("observed class exceeds its upper bound");lo=lo.map((v,j)=>Math.min(v,hi[j]));
 const hidden=lo.map((_,j)=>j).filter(j=>!(j in k));if(r>sum(hidden.map(j=>hi[j]))+tol)return empty("unallocated prefix exceeds hidden capacity");
 let l1,u1,l2,u2;
 if(h in k){
   const other=lo.map((_,j)=>j).filter(j=>j!==h);
   l2=sum(other.filter(j=>j in k).map(j=>lo[j]))+Math.max(r,sum(hidden.map(j=>lo[j])));u2=sum(other.map(j=>hi[j]));l1=lo[h];u1=hi[h];
 }else{
   const rest=hidden.filter(j=>j!==h), known=Object.keys(k).map(Number),other=known.concat(rest);
   a=Math.max(a,sum(known.map(j=>lo[j]))+r);l1=Math.max(lo[h],r-sum(rest.map(j=>hi[j])));u1=hi[h];l2=sum(other.map(j=>lo[j]));u2=sum(other.map(j=>hi[j]));
 }
 if(l1>u1+tol||l2>u2+tol)return empty("class capacity contradiction");
 l1=Math.min(l1,u1);l2=Math.min(l2,u2);
 let aa=Math.max(a,l1+l2),bb=Math.min(b,u1+u2);if(aa>bb+tol||aa<=0)return empty("no positive feasible total");aa=Math.min(aa,bb);if(aa<=0)return empty("positive normalized total below numerical range");
 const clamp=v=>Math.min(bb,Math.max(aa,v)),smin=clamp(l1+u2),smax=clamp(u1+l2);
 let l=Math.max(0,Math.min(1,Math.max(l1/smin,1-u2/smin))),u=Math.max(0,Math.min(1,Math.min(u1/smax,1-l2/smax)));
 if(l>u+1e-9)return empty("numerical inconsistency");if(l>u)[l,u]=[u,l];
 return {lower:l,upper:u,decision:l>t+margin?"above":u<t-margin?"below":"defer",reason:"conditional on feasible support"};
}
function trace(c){
 const {lower:L,upper:U,total:T,prefix_total:W,prefix,query_order:order,target:h,threshold:t}=c;
 if(!Array.isArray(L)||!Array.isArray(U)||!Array.isArray(T)||!Array.isArray(prefix)||!Array.isArray(order)||prefix.length!==L.length||prefix.some(v=>!finite(v)||v<0))throw Error("Prefix array must be finite, nonnegative and match classes");
 const ps=sum(prefix);if(Math.abs(ps-W)>1e-10*Math.max(1e-100,Math.abs(W),Math.abs(ps)))throw Error("Full example prefix must sum to prefix_total");
 if(new Set(order).size!==order.length||order.some(j=>!Number.isInteger(j)||j<0||j>=L.length))throw Error("Query order must have distinct valid indices");
 const obs={},queried=[],rows=[];
 for(let stage=0;stage<=order.length;stage++){
   if(stage){const j=order[stage-1];queried.push(j);obs[j]=prefix[j]}
   rows.push({stage,queried:queried.slice(),observed:{...obs},...certificate(L,U,T,W,obs,h,t)});
 }
 return rows;
}
const api={certificate,trace};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.FFLSFrontier=api;
})(typeof window!=="undefined"?window:this);
