(function(root){
  const margin=1e-7;
  function classify(lo,hi,t){if(lo===null||hi===null)return 'defer';if(lo>=t+margin)return 'above';if(hi<t-margin)return 'below';return 'defer';}
  function evaluate(truth,values,t,c){
    let issued=0,wrong=0,covered=0,feasible=0,width=0,mae=0;let records=[];
    for(let i=0;i<truth.length;i++){let [point,lo,hi]=values[i],p=truth[i],decision=classify(lo,hi,t),actual=p>=t?'above':'below';
      if(decision!=='defer'){issued++;if(decision!==actual)wrong++;}
      if(lo!==null&&hi!==null){feasible++;if(lo<=p+margin&&hi>=p-margin)covered++;width+=hi-lo;}
      mae+=Math.abs(point-p);records.push({point,lo,hi,truth:p,decision,actual,wrong:decision!=='defer'&&decision!==actual});}
    let n=truth.length;return {n,issued,wrong,covered,feasible,cost:(wrong+c*(n-issued))/n,width:feasible?width/feasible:null,mae:mae/n,risk:issued?wrong/issued:null,records};
  }
  const api={classify,evaluate};if(typeof module!=='undefined')module.exports=api;else root.R06=api;
})(globalThis);
