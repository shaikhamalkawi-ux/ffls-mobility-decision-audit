const fs=require('fs'),path=require('path'),root=path.join(__dirname,'..'),{compute}=require('../docs/solver.js'),d=require('../docs/experiment.json');
const rows=fs.readFileSync(path.join(root,'results/decision_audit.csv'),'utf8').trim().split(/\r?\n/),h=rows.shift().split(',');let n=0;
for(const line of rows){let r=Object.fromEntries(line.split(',').map((a,i)=>[h[i],a])),w=d.weeks.find(w=>w.week===r.week),o=compute(d,w,r.coefficient_scale,r.rhs_stress,r.threshold);for(const [a,b]of [['da','M'],['dd','TA'],['gate','gate'],['core','core'],['actual','actual']]){if(o[a]!==r[b])throw Error('Mismatch '+a+' '+JSON.stringify(r));n++}}
console.log('Python/JS categorical checks:',n)
