const fs=require('fs'),path=require('path'),readline=require('readline');
const {baseR03,bandR03,queryR03}=require('../docs/solver.js');const root=path.join(__dirname,'..');
(async()=>{const rl=readline.createInterface({input:fs.createReadStream(path.join(root,'results','decision_audit.csv')),crlfDelay:Infinity});let header,n=0,rows=0,data,pair='',systemKey='',bandKey='',base,band;
for await(const line of rl){if(!header){header=line.split(',');continue}if(!line.trim())continue;
 let r=Object.fromEntries(line.split(',').map((v,i)=>[header[i],v]));if(pair!==r.pair){pair=r.pair;data=require('../docs/'+pair+'.json');systemKey=''}
 let k=[r.pair,r.week,r.coefficient_scale,r.rhs_stress].join('|');if(k!==systemKey){systemKey=k;bandKey='';base=baseR03(data,data.weeks.find(w=>w.week===r.week),r.coefficient_scale,r.rhs_stress)}
 if(bandKey!==r.total_band){bandKey=r.total_band;band=bandR03(base,r.total_band)}
 const v=queryR03(band,r.threshold);for(const [a,b]of [['core','core'],['actual','actual'],['gate','gate'],['massgate','massgate'],['bandgate','bandgate'],['b1','band1'],['b4','band4'],['bandTruth','band_truth'],['joint','joint_admissible']]){if(String(typeof v[a]==='boolean'?+v[a]:v[a])!==r[b])throw Error('Mismatch '+a+' '+JSON.stringify(r));n++}rows++;
}
console.log('Verified rows:',rows,'exact Python/JS categorical comparisons:',n)
})().catch(e=>{console.error(e);process.exit(1)});
