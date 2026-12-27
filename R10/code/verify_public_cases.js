"use strict";
const fs=require('fs'),path=require('path'),assert=require('assert');
const base=path.resolve(__dirname,'..');
const solver=process.argv[2]||path.join(base,'../docs/frontier.js');
const input=process.argv[3]||path.join(base,'results','r10_cases.json');
const {certificate}=require(path.resolve(solver));const d=JSON.parse(fs.readFileSync(input));
let n=0,err=0;
for(const c of d.cases){
 for(const s of [...c.stages,c.fixed_after_query]){
  const r=certificate(s.lower,s.upper,s.total,1,s.known_prefix_ratios,c.target_index,c.threshold);
  assert.equal(r.decision,s.action);let e=Math.max(Math.abs(r.lower-s.interval[0]),Math.abs(r.upper-s.interval[1]));assert(e<1e-10);err=Math.max(err,e);n+=2;
 }
 assert(Math.abs(c.actual_target/c.actual_total-c.actual_share)<1e-12);
 assert(c.stages[1].interval[0]<=c.actual_share&&c.actual_share<=c.stages[1].interval[1]);
}
console.log(JSON.stringify({cases:d.cases.length,public_javascript_endpoint_checks:n,max_endpoint_error:err},null,2));
