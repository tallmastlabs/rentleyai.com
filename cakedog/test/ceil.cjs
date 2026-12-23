// ceiling: someone who has learned this layout. picks the swing that survives hand wobble best, tested on fresh wobble
const S=require('../sim.js'),n=+process.argv[2];for(const kv of (process.argv[3]||'').split(',').filter(Boolean)){const[k,v]=kv.split('=');S.C[k]=+v}
const R=S.rng('ce'+n);function run(pl,fn){const s=S.create(pl);let f={x:s.dog.x,z:s.dog.z},t=0;while(!s.over){const w=fn(t);const dx=w.x-f.x,dz=w.z-f.z,d=Math.hypot(dx,dz),m=7*S.DT;if(d>m){f.x+=dx/d*m;f.z+=dz/d*m}else f=w;S.touch(s,f.x,f.z);S.step(s);t+=S.DT}for(let i=0;i<60;i++)S.step(s);return S.result(s)}
const path=p=>t=>({x:p[0]+p[1]*Math.sin(p[4]*p[6]*t+p[5]),z:p[2]+p[3]*Math.sin(p[4]*t+p[7])});
const gen=()=>[(R()-.5)*1.2,R()*1.7,.3+R()*1.4,.5+R()*1.6,3+R()*7,R()*6.28,[1,1,.5][Math.floor(R()*3)],R()*6.28];
const wob=p=>p.map((v,i)=>i===6?v:v+(R()-.5)*[.14,.14,.14,.14,.4,.2,0,.2][i]);
const out=[];for(let L=0;L<5;L++){const pl=S.plan('L'+L,n);let c=[];for(let i=0;i<450;i++){const p=gen();c.push([run(pl,path(p)).n,p])}c.sort((a,b)=>b[0]-a[0]);c=c.slice(0,30).map(([m,p])=>{let q=0;for(let i=0;i<8;i++)q+=run(pl,path(wob(p))).n;return[q,p]}).sort((a,b)=>b[0]-a[0]);let ok=0,six=0,m=0;for(let i=0;i<30;i++){const r=run(pl,path(wob(c[0][1])));ok+=r.ok;m+=r.n;six+=r.n===6}out.push([ok/.3,m/30,six])}
console.log(`take ${n} need ${S.plan('L0',n).need}: pass ${(out.reduce((a,o)=>a+o[0],0)/5).toFixed(0)}% mean ${(out.reduce((a,o)=>a+o[1],0)/5).toFixed(1)} sixes ${out.reduce((a,o)=>a+o[2],0)}/150 per layout ${out.map(o=>o[0].toFixed(0)).join(' ')} ${process.argv[3]||''}`);
