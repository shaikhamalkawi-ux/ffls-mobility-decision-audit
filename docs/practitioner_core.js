/* R11 practitioner input / evidence report — original project code, CC0. */
(function(root){
"use strict";
const solver=typeof module!=="undefined"&&module.exports?require("./frontier.js"):root.FFLSFrontier;
function number(value,label){
 if((typeof value==="string"&&value.trim()==="")||value===null||value===undefined||typeof value==="boolean")throw Error(label+" is required.");
 const x=Number(value);if(!Number.isFinite(x)||x<0)throw Error(label+" must be a finite non-negative number.");return x;
}
function calculate(input){
 if(!input||!Array.isArray(input.rows)||input.rows.length<1||input.rows.length>100)throw Error("Use between 1 and 100 classes.");
 const unit=String(input.unit??"").trim();if(!unit||unit.length>60)throw Error("Enter a common unit (e.g. MWh, rides, kg).");
 const W=number(input.prefixTotal,"Known partial total"),a=number(input.totalMin,"Full-period minimum"),b=number(input.totalMax,"Full-period maximum");
 if(!(a>0&&a<=b))throw Error("Full-period total bounds must be ordered, with a strictly positive minimum.");
 const threshold=number(input.thresholdPercent,"Threshold");if(threshold>100)throw Error("Threshold must be between 0 and 100%.");
 const target=Number(input.target);
 if(!Number.isInteger(target)||target<0||target>=input.rows.length)throw Error("Choose a target class.");
 const seen=new Set(),L=[],U=[],known={},rows=[];
 for(const [j,r] of input.rows.entries()){
  const name=String(r.name??"").trim();if(!name||name.length>80||seen.has(name))throw Error("Enter distinct, non-empty class names (maximum 80 characters).");seen.add(name);
  const l=number(r.lower,name+" minimum"),u=number(r.upper,name+" maximum");if(l>u)throw Error(name+": minimum must not exceed maximum.");
  let obs=null;if(r.observed!==""&&r.observed!==null&&r.observed!==undefined){obs=number(r.observed,name+" observed mass");known[j]=obs;}
  L.push(l);U.push(u);rows.push({name,lower:l,upper:u,observed:obs});
 }
 const cert=solver.certificate(L,U,[a,b],W,known,target,threshold/100);
 return {caseLabel:String(input.caseLabel??"User-entered case"),unit,prefixTotal:W,totalMin:a,totalMax:b,thresholdPercent:threshold,target,rows,...cert};
}
const pct=x=>(100*x).toFixed(1)+"%";
function displayBounds(r){return r.lower===null?"No feasible interval":(Math.floor(r.lower*1000+1e-10)/10).toFixed(1)+"% – "+(Math.ceil(r.upper*1000-1e-10)/10).toFixed(1)+"%"}
function fromStage(c,s){
 const W=c.prefix_total;
 return {caseLabel:c.id+" "+c.start_date+" (stage "+s.query_count+")",unit:c.unit,prefixTotal:W,totalMin:s.total[0]*W,totalMax:s.total[1]*W,thresholdPercent:c.threshold*100,target:c.target_index,rows:c.classes.map((name,j)=>({name,lower:s.lower[j]*W,upper:s.upper[j]*W,observed:Object.hasOwn(s.known_prefix_ratios,String(j))?s.known_prefix_ratios[String(j)]*W:""}))};
}
function csv(report){
 const esc=v=>{let s=v===null||v===undefined?"":String(v);if(typeof v==="string"&&/^\s*[=+\-@]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'};
 const lines=[
 ["FFLS decision report","R11"],["Case",report.caseLabel],["Unit",report.unit],
 ["Prefix total",report.prefixTotal],["Full period total minimum",report.totalMin],["Full period total maximum",report.totalMax],
 ["Target class",report.rows[report.target].name],["Threshold percent",report.thresholdPercent],
 ["Decision",report.decision],["Lower share (fraction)",report.lower],["Upper share (fraction)",report.upper],["Reason",report.reason],
 ["Interpretation","Conditional on supplied feasible support; not a calibrated forecast or unconditional guarantee."],[],
 ["Class","Full period minimum","Full period maximum","Observed partial class mass (blank = unknown)","Target"],
 ...report.rows.map((r,i)=>[r.name,r.lower,r.upper,r.observed,i===report.target?"yes":"no"])
 ];
 return "\uFEFF"+lines.map(r=>r.map(esc).join(",")).join("\r\n")+"\r\n";
}
const api={calculate,fromStage,displayBounds,pct,csv};if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.FFLSPractitioner=api;
})(typeof window!=="undefined"?window:this);
