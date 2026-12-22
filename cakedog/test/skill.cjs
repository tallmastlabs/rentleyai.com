// a reactive player: line up behind the cake, run at a clean guest, pull away. searches its own habits, then reports pass rate per take
const S=require('../sim.js');const part=+process.argv[2]||0;for(const kv of (process.argv[3]||'').split(',').filter(Boolean)){const[k,v]=kv.split('=');S.C[k]=+v}
function game(pl,h,R,sl=.12){const s=S.create(pl);let f={x:s.dog.x,z:s.dog.z},t=0,ph=0,t0=0,g=null,q=[],side=1;const tgt=()=>{const c=s.car,d=s.dog;if(!ph){const o=s.guests.filter(g=>!g.ruined&&!s.fly.some(f=>!f.dead&&f.want===g.id));if(!o.length)return{x:0,z:1};g=o.sort((a,b)=>Math.abs(a.x-c.x)-Math.abs(b.x-c.x))[0];side=g.x>c.x?1:-1;ph=1;t0=t}
  if(ph===1){const bx=g.x*h.bx,bz=h.bz;if((Math.abs(c.x-bx)<.45&&c.z>h.bz-.75)||t-t0>h.w1){ph=2;t0=t}return{x:bx*1.05,z:bz}}
  if(ph===2){if(d.z<h.tz||t-t0>.7){ph=3;t0=t}return{x:g.x*h.fx,z:-1.2}}
  if(t-t0>h.w3)ph=0;return{x:d.x+side*h.sx,z:d.z+h.sz}};
 while(!s.over){q.push(tgt());const w=q.length>Math.round(sl/S.DT)?q.shift():q[0];const wx=w.x+(R()-.5)*h.j,wz=w.z+(R()-.5)*h.j;const dx=wx-f.x,dz=wz-f.z,d=Math.hypot(dx,dz),m=9*S.DT;if(d>m){f.x+=dx/d*m;f.z+=dz/d*m}else f={x:wx,z:wz};S.touch(s,f.x,f.z);S.step(s);t+=S.DT}for(let i=0;i<60;i++)S.step(s);return S.result(s)}
const R=S.rng('h'+part),H=()=>({bx:.2+R()*.8,bz:1+R()*1.4,w1:.3+R()*.5,tz:-.9+R()*1,fx:.4+R()*.7,w3:.15+R()*.4,sx:(R()-.5)*3,sz:R()*2,j:.1});
let best=null;for(let k=0;k<160;k++){const h=H();let m=0;for(let i=0;i<14;i++)m+=game(S.plan('h'+i,1+i%8),h,R).n;if(!best||m>best[0])best=[m,h]}
const o=[];for(const n of [1,2,3,4,5,6,8,10,12,15]){let p=0,m=0,six=0;for(let i=0;i<40;i++){const r=game(S.plan('t'+i,n),best[1],R);p+=r.ok;m+=r.n;six+=r.n===6}o.push(`t${n}:${(m/40).toFixed(1)}/${S.plan('t0',n).need}→${(p/.4).toFixed(0)}%${six?' six'+six:''}`)}console.log('habit mean',(best[0]/14).toFixed(2),o.join('  '))
module.exports={game}
