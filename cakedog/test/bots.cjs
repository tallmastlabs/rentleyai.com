const S=require('../sim.js');
// each bot returns a finger target; the finger itself moves at a human speed and a human delay
const bots={
 hold:()=>(s,t)=>({x:0,z:1}),
 slow:(R)=>(s,t)=>({x:Math.sin(t*1.5)*1.5,z:.8+Math.cos(t*1.5)}),
 frantic:(R)=>{let p={x:0,z:1},n=0;return(s,t)=>{if(t>n){n=t+.12+R()*.2;p={x:(R()*2-1)*2,z:-1.2+R()*3.9}}return p}},
 updown:(R)=>(s,t)=>({x:0,z:(t%1.1)<.5?-1.2:2.5}),
 aimer:(R)=>{let ph=0,t0=0,g=null;return(s,t)=>{const c=s.car,d=s.dog;if(ph===0){g=s.guests.filter(g=>!g.ruined).sort((a,b)=>Math.abs(a.x-c.x)-Math.abs(b.x-c.x))[0]||s.guests[0];ph=1;t0=t}
   const tx=g.x*.75;if(ph===1){if((c.z>1.2&&d.z>1.2)||t-t0>.8){ph=2;t0=t}return{x:tx*.5+(R()-.5)*.1,z:2.6}}
   if(ph===2){if(d.z<-.55||t-t0>.7){ph=3;t0=t}return{x:tx+(R()-.5)*.2,z:-1.1}}
   if(t-t0>.45){ph=0}return{x:tx*.6,z:2.5}}},
 swinger:(R)=>{return(s,t)=>{const a=t*7;return{x:Math.sin(a)*1.5,z:.6+Math.cos(a)*1.5}}}
};
function run(bot,n,seed,rec){const s=S.create(S.plan(seed,n)),R=S.rng(bot+seed+n),b=bots[bot](R);let f={x:.1,z:1.1},t=0;while(!s.over||t<s.lim){const w=b(s,t);const dx=w.x-f.x,dz=w.z-f.z,d=Math.hypot(dx,dz),m=14*S.DT;if(d>m){f.x+=dx/d*m;f.z+=dz/d*m}else{f=w}S.touch(s,f.x,f.z);S.step(s);t+=S.DT;if(s.over)break}
 for(let i=0;i<60;i++)S.step(s);return Object.assign(S.result(s),{ev:s.ev})}
if(require.main===module){for(const n of [1,3,5,8,12,18]){console.log('take',n,'need',S.plan('a0',n).need);for(const b in bots){const r=[];for(let i=0;i<120;i++)r.push(run(b,n,'a'+i));const avg=k=>(r.reduce((a,x)=>a+x[k],0)/r.length).toFixed(2);console.log('  ',b.padEnd(8),'ruined',avg('n'),'pass%',Math.round(r.filter(x=>x.ok).length/1.2),'six%',Math.round(r.filter(x=>x.n===6).length/1.2),'best swing',avg('best'),'swings',avg('swings'),'left',avg('tiersLeft'))}}}
module.exports={run,bots};
