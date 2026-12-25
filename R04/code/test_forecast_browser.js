const fs=require('fs'),path=require('path'),{runForecast,fstr}=require('../docs/forecast_solver.js');
const root=path.join(__dirname,'..'),csv=process.argv[2]||'forecast_decisions.csv';
const lines=fs.readFileSync(path.join(root,'results',csv),'utf8').trim().split(/\r?\n/),fields=lines.shift().split(',');
let files={},n=0,checks=0;for(const line of lines){
 const a=line.split(','),r=Object.fromEntries(fields.map((k,i)=>[k,a[i]]));const k=r.origin+'_to_'+r.target;
 if(!files[k]){const d=require('../docs/forecast_'+k+'.json');files[k]={m:d.metadata,w:Object.fromEntries(d.weeks.map(w=>[w.week,w]))}}
 const d=files[k],v=runForecast(d.w[r.week],d.m,r.method,r.nominal,r.threshold);
 const checksHere=[[String(+v.admitted),r.admitted],[fstr(v.iv[0]),r.lo],[fstr(v.iv[1]),r.hi],[v.decision,r.decision],[v.actual,r.actual],[String(+v.covered),r.covered],[String(+v.error),r.error],[v.totalCovered===null?'':String(+v.totalCovered),r.total_in_band]];
 if (r.critical!=='') {checksHere.push([fstr(v.critical.q),r.critical],[String(+v.critical.attained),r.critical_attained])}else if(v.critical?.kind==='finite')throw Error('Unexpected finite critical radius');
 for(const [x,y]of checksHere){if(x!==y)throw Error(JSON.stringify({r,x,y}));checks++}n++;
}
console.log('Verified rows:',n,'exact JS/Python field matches:',checks);
