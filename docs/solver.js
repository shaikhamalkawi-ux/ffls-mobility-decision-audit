/* Exact rational arithmetic for the two-convention audit. No network dependencies. */
const gcd=(a,b)=>b===0n?(a<0n?-a:a):gcd(b,a%b);
const F=(a,b=1n)=>{a=BigInt(a);b=BigInt(b);if(!b)throw Error('zero denominator');if(b<0n){a=-a;b=-b}let g=gcd(a,b);return [a/g,b/g]};
const parse=s=>{let x=String(s);if(x.includes('/'))return F(...x.split('/'));if(x.includes('.')){let [a,b]=x.split('.');return F(a+b,10n**BigInt(b.length))}return F(x)};
const add=(x,y)=>F(x[0]*y[1]+y[0]*x[1],x[1]*y[1]), neg=x=>F(-x[0],x[1]), sub=(x,y)=>add(x,neg(y)), times=(x,y)=>F(x[0]*y[0],x[1]*y[1]), div=(x,y)=>F(x[0]*y[1],x[1]*y[0]), num=x=>Number(x[0])/Number(x[1]), sum=v=>v.reduce(add,F(0)), ge=x=>x[0]>=0n;
const vsub=(x,y)=>x.map((v,i)=>sub(v,y[i])), vadd=(x,y)=>x.map((v,i)=>add(v,y[i])), sc=(x,v)=>v.map(y=>times(x,y)), mv=(A,v)=>A.map(r=>sum(r.map((x,i)=>times(x,v[i]))));
function inv(A,b){const [[a,c],[d,e]]=A,det=sub(times(a,e),times(c,d));return [div(sub(times(e,b[0]),times(c,b[1])),det),div(sub(times(a,b[1]),times(d,b[0])),det)]}
function candidate(A,M,N,b,h,k){const x=inv(A,b),y=inv(A,vsub(sc(F(k),h),mv(M,x))),z=inv(A,vsub(sc(F(k),h),mv(N,x))),L=vsub(x,y),U=vadd(x,z);return {x,y,z,L,U,valid:[...x,...y,...z,...L].every(ge)}}
function decision(c,t){if(!c.valid)return 'invalid';if(sum(c.L)[0]<=0n)return 'uncertain';let u=sub(F(1),t),lo=sub(times(u,c.L[1]),times(t,c.U[0])),hi=sub(times(u,c.U[1]),times(t,c.L[0]));return ge(lo)?'above':!ge(hi)?'below':'uncertain'}
function compute(data,week,s,e,t){const m=data.metadata,A=m.A.map(r=>r.map(parse)),M=m.M0.map(r=>sc(parse(s),r.map(parse))),N=m.N0.map(r=>sc(parse(s),r.map(parse))),b=week.b.map(parse),h=sc(parse(e),b),a=candidate(A,M,N,b,h,1),d=candidate(A,M,N,b,h,4),th=parse(t),da=decision(a,th),dd=decision(d,th),truth=div(parse(week.actual[1]),parse(week.actual[0]+week.actual[1])),core=a.valid&&d.valid?(a.y.every((v,i)=>sub(v,d.y[i])[0]===0n)&&a.z.every((v,i)=>sub(v,d.z[i])[0]===0n)?'shared':'identity_fragility'):a.valid!==d.valid?'admissibility_fragility':'all_invalid',gate=da===dd&&['above','below'].includes(da)?da:'defer';return {a,d,da,dd,truth,actual:ge(sub(truth,th))?'above':'below',core,gate}}

const maxF=(a,b)=>ge(sub(a,b))?a:b,minF=(a,b)=>ge(sub(a,b))?b:a;
function massBounds(c,T){
 if(!c.valid||T[0]<=0n)return null;
 const lo=maxF(c.L[1],sub(T,c.U[0])),hi=minF(c.U[1],sub(T,c.L[0]));
 if(!ge(sub(hi,lo)))throw Error('Empty mass slice');
 return [div(lo,T),div(hi,T)];
}
function intervalDecision(v,t,valid){
 if(!valid)return 'invalid';
 if(!v)return 'uncertain';
 return ge(sub(v[0],t))?'above':!ge(sub(v[1],t))?'below':'uncertain';
}
function inside(v,p){return !!v&&ge(sub(p,v[0]))&&ge(sub(v[1],p))}
function computeR02(data,week,s,e,t){
 const r=compute(data,week,s,e,t),T=parse(week.b.reduce((a,b)=>a+b,0)),th=parse(t);
 const m1=massBounds(r.a,T),m4=massBounds(r.d,T),q1=intervalDecision(m1,th,r.a.valid),q4=intervalDecision(m4,th,r.d.valid);
 const massgate=q1===q4&&['above','below'].includes(q1)?q1:'defer';
 return {...r,m1,m4,q1,q4,massgate,massTruth:r.a.valid&&r.d.valid&&inside(m4,r.truth),commonTruth:r.a.valid&&r.d.valid&&inside(m1,r.truth)};
}
if(typeof module!=='undefined')module.exports={compute,computeR02,num};

// R03 independent vertex-enumeration implementation of total-band share range.
const cmp=(a,b)=>ge(sub(a,b));
function bandVertices(c,a,b){
 if(!c.valid||a[0]<=0n||!cmp(b,a))return null;
 const L=c.L,U=c.U,ps=[];
 function put(q,r){let T=add(q,r);if(cmp(q,L[0])&&cmp(U[0],q)&&cmp(r,L[1])&&cmp(U[1],r)&&cmp(T,a)&&cmp(b,T))ps.push(div(r,T))}
 for(const q of [L[0],U[0]])for(const r of [L[1],U[1]])put(q,r);
 for(const t of [a,b]){for(const q of [L[0],U[0]])put(q,sub(t,q));for(const r of [L[1],U[1]])put(sub(t,r),r)}
 if(!ps.length)return null;
 return [ps.reduce(minF),ps.reduce(maxF)]
}
function baseR03(data,week,s,e){
 const m=data.metadata,chosen=m.mode==='monthly'?m.month_models[String(week.month)]:m;
 const r=computeR02({metadata:chosen},week,s,e,'0.75');
 return {...r,T:parse(week.b.reduce((a,b)=>a+b,0))};
}
function bandR03(r,delta){
 const d=parse(delta),a=times(sub(F(1),d),r.T),b=times(add(F(1),d),r.T);
 return {...r,lo:a,hi:b,v1:bandVertices(r.a,a,b),v4:bandVertices(r.d,a,b)}
}
function queryR03(r,t){
 const th=parse(t),da=decision(r.a,th),dd=decision(r.d,th),q1=intervalDecision(r.m1,th,r.a.valid),q4=intervalDecision(r.m4,th,r.d.valid),b1=intervalDecision(r.v1,th,r.a.valid),b4=intervalDecision(r.v4,th,r.d.valid);
 const g=(a,b)=>a===b&&['above','below'].includes(a)?a:'defer';
 return {...r,da,dd,q1,q4,b1,b4,gate:g(da,dd),massgate:g(q1,q4),bandgate:g(b1,b4),bandTruth:r.a.valid&&r.d.valid&&inside(r.v4,r.truth),joint:r.a.valid&&r.d.valid,actual:ge(sub(r.truth,th))?'above':'below'}
}
if(typeof module!=='undefined')module.exports={baseR03,bandR03,queryR03,num,bandVertices};
