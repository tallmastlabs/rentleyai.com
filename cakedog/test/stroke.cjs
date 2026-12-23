// memorised strokes: same finger path on every take, no looking. worst case search then honest holdout
const S=require('../sim.js'),part=+process.argv[2]||0,V=process.env.V;for(const kv of (process.argv[3]||'').split(',').filter(Boolean)){const[k,v]=kv.split('=');S.C[k]=+v}
const R=S.rng('st'+part);
function run(pl,fn){const s=S.create(pl);let f={x:s.dog.x,z:s.dog.z},t=0;while(!s.over){const w=fn(t);const dx=w.x-f.x,dz=w.z-f.z,d=Math.hypot(dx,dz),m=7*S.DT;if(d>m){f.x+=dx/d*m;f.z+=dz/d*m}else f=w;S.touch(s,f.x,f.z);S.step(s);t+=S.DT}for(let i=0;i<60;i++)S.step(s);return S.result(s)}
const path=p=>t=>{const q=Math.sin(p.w*t+p.a),r=Math.sin(p.w*p.k*t+p.b);return{x:p.cx+p.ax*r,z:p.cz+p.az*q}};
const gen=()=>({w:3+R()*5,a:R()*6.28,k:[1,1,.5,2][Math.floor(R()*4)],b:R()*6.28,cx:(R()-.5)*.8,ax:V?0:R()*1.7,cz:.4+R()*1.2,az:.6+R()*1.5});
let c=[];for(let i=0;i<260;i++){const p=gen();let m=0;for(let n=1;n<=12;n++)m+=run(S.plan('A',n),path(p)).ok;c.push([m,p])}c.sort((a,b)=>b[0]-a[0]);c=c.slice(0,15).map(([m,p])=>{let e=0;for(let n=1;n<=12;n++)for(let i=0;i<4;i++)e+=run(S.plan('B'+i,n),path(p)).ok;return[e/48,p,m]}).sort((a,b)=>b[0]-a[0]);
const p=c[0][1];let h=[0,0],row=[];for(let n=1;n<=12;n++){let q=0;for(let i=0;i<20;i++)q+=run(S.plan('H'+i,n),path(p)).ok;h[n>4?1:0]+=q;row.push(q*5)}console.log((process.argv[3]||'now'),'best fixed path, fresh layouts: takes1-4',(h[0]/.8).toFixed(0)+'%','takes5-12',(h[1]/1.6).toFixed(0)+'%',row.join(' '),JSON.stringify(p,(k,v)=>typeof v=='number'?+v.toFixed(2):v))
