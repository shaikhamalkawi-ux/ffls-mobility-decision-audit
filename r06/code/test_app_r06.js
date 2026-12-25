const fs=require('fs'),path=require('path'),assert=require('assert'),root=path.resolve(__dirname,'..'),api=require('../docs/r06_metrics.js');
const csv=f=>{let [head,...rows]=fs.readFileSync(f,'utf8').trim().split(/\r?\n/).map(x=>x.split(','));return rows.map(r=>Object.fromEntries(head.map((h,i)=>[h,r[i]])))};
let checks=0,records=0;const appdir=path.join(root,'docs/r06_data');let index=JSON.parse(fs.readFileSync(path.join(appdir,'index.json')));
for(const row of [...csv(path.join(root,'results/r06_summary.csv')).map(r=>({...r,contract:'Aggregate'})),...csv(path.join(root,'results/r06_labelled_summary.csv'))]){
 const file=index.find(x=>x.case===row.case&&x.contract===row.contract);assert(file);const d=JSON.parse(fs.readFileSync(path.join(appdir,file.file)));let r=api.evaluate(d.truth,d.levels[row.level][row.method],+row.threshold,.25);
 for(const k of ['n','issued','wrong','covered','feasible']){assert.strictEqual(r[k],+row[k],JSON.stringify([row.case,row.contract,row.method,k,row[k],r[k]]));checks++}
 for(const [k,v] of [['mae_pp',r.mae*100],['cost_0.25',r.cost],['avg_width',r.width]]){if(v!==null&&row[k]!==''){assert(Math.abs(v-(+row[k]))<1e-8);checks++}}
 records++;
}
const res={summary_rows:records,field_matches:checks,app_files:index.length};console.log(res);fs.writeFileSync(path.join(root,'results/r06_app_parity.json'),JSON.stringify(res,null,2)+'\n');
