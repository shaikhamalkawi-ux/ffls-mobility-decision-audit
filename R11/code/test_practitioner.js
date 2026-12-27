/* Run from repository root with node R11/code/test_practitioner.js.
   Pass actual app directory as first argument when using the Drive archive. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const base=path.resolve(__dirname,".."),app=path.resolve(process.argv[2]||path.join(base,"../docs")),data=JSON.parse(fs.readFileSync(path.join(base,"results","r11_cases.json")));
const p=require(path.join(app,"practitioner_core.js"));let count=0,max=0;
for(const c of data.cases){
 for(const s of [...c.stages,{...c.fixed_after_query,query_count:"fixed"}]){
  const form=p.fromStage(c,s),r=p.calculate(form);
  assert.equal(r.decision,s.action,c.id);const err=Math.max(Math.abs(r.lower-s.interval[0]),Math.abs(r.upper-s.interval[1]));assert(err<1e-10);max=Math.max(max,err);count+=2;
  const csv=p.csv(r);assert(csv.includes('"Decision","'+r.decision+'"'));assert(csv.includes('"Observed partial class mass (blank = unknown)"'));assert(!csv.includes("undefined"));assert(csv.includes('"'+r.rows[r.target].name+'"'));
 }
}
const good={caseLabel:"synthetic",unit:"kg",prefixTotal:8,totalMin:10,totalMax:14,thresholdPercent:40,target:1,rows:[{name:"Other",lower:2,upper:9,observed:""},{name:"Target",lower:2,upper:9,observed:6},{name:"Residual",lower:0,upper:7,observed:""}]};
assert.equal(p.calculate(good).decision,"above");
const copy=()=>JSON.parse(JSON.stringify(good));
let t=copy();t.rows[1].observed="";assert.equal(p.calculate(t).decision,"defer");
t=copy();t.rows[1].observed=10;assert.equal(p.calculate(t).decision,"infeasible");
t=copy();t.rows[1].observed=0;assert.equal(p.calculate(t).rows[1].observed,0);assert.equal(p.calculate(t).rows[0].observed,null);
t=copy();t.rows[1].lower="";assert.throws(()=>p.calculate(t),/required/);
t=copy();t.rows[1].lower=10;assert.throws(()=>p.calculate(t),/minimum/);
t=copy();t.totalMin=0;assert.throws(()=>p.calculate(t),/strictly positive/);
t=copy();t.thresholdPercent=110;assert.throws(()=>p.calculate(t),/100/);
t=copy();t.rows[1].name=t.rows[0].name;assert.throws(()=>p.calculate(t),/distinct/);
t=copy();t.rows[1].name='=1+1';t.caseLabel='@invalid formula';let report=p.csv(p.calculate(t));assert(report.includes("'=1+1"));assert(report.includes("'@invalid formula"));
t=copy();t.rows[1].lower=NaN;assert.throws(()=>p.calculate(t),/finite/);
console.log(JSON.stringify({historical_cases:data.cases.length,certificates:count/2,endpoint_comparisons:count,max_endpoint_error:max,validation_and_csv_checks:11,passed:true},null,2));
