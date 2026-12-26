(function(root){
const ACTIONS=['Defer','Negative','Positive'];
function loss(p,d){return [d,p,1-p]}
function regret(l,u,d){return [Math.max(0,d-l,d+u-1),Math.max(0,2*u-1,u-d),Math.max(0,1-2*l,1-l-d)]}
function worst(l,u,d){return [d,u,1-l]}
function choose(v){let m=Math.min(...v);return ACTIONS[v.findIndex(x=>x<=m+1e-12)]}
function certificate(l,u,d){if(![l,u,d].every(Number.isFinite)||l<0||u>1||l>u||d<0||d>1)return null;let r=regret(l,u,d),w=worst(l,u,d);return {action:choose(r),regret:r,worst:w,maxRegret:Math.min(...r),worstAction:choose(w)}}
const api={ACTIONS,loss,regret,worst,choose,certificate};if(typeof module!=='undefined')module.exports=api;else root.R07=api;
})(globalThis);
