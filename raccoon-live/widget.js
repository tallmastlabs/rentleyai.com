/*
  Chat Stole My BRB • Rentley • r6 • release 1.1.3 • 2026-12-23 • JS tab, no imports.
  StreamElements official docs read 17 Dec 2026
  https://docs.streamelements.com/overlays/events  (onWidgetLoad, onEventReceived, message and widget-button)
  https://docs.streamelements.com/overlays/widget-structure  (FIELDS, detail.fieldData, sandbox)
  https://docs.streamelements.com/overlays/first-custom-widget
  https://docs.streamelements.com/overlays/custom-widget  (SE_API.store.get/set, getOverlayStatus)
*/
(() => {
  'use strict';
  const FEEDBACK_URL = "https://rentley-pdf-mcp.rentleyai.workers.dev/feedback";
  function init(){
  // One JS paste on a fresh widget. Preserve the existing HTML/CSS path for custom installs.
  let screen=document.getElementById('brb-film'),caption=document.getElementById('brb-caption');
  if(!screen){
    screen=document.createElement('canvas');
    screen.id='brb-film';screen.width=1920;screen.height=1080;screen.tabIndex=0;
    screen.setAttribute('role','application');
    screen.style.cssText='position:fixed;inset:0;width:100%;height:100%;display:block;object-fit:contain;touch-action:manipulation;background:#090f21';
    const mount=()=>document.body.appendChild(screen);
    if(document.body)mount();else document.addEventListener('DOMContentLoaded',mount,{once:true})
  }
  if(!caption)caption=document.createElement('span');
  if(!screen.closest?.('#brb-sample')){
    // 1.1.1: StreamElements makes a pasted Custom Widget 290 x 180. Say so in the box itself.
    const note=document.createElement('div');
    note.id='brb-size';
    note.style.cssText='position:fixed;inset:0;z-index:2000;display:none;flex-direction:column;align-items:center;justify-content:center;text-align:center;background:#090f21;color:#fff2c6;font:800 min(8.6vw,14vh)/1.12 "Segoe UI",Roboto,Arial,sans-serif';
    for(const [line,css] of [['This box is too small','font-size:.72em;color:#93ffdf'],['Width 1920',''],['Height 1080',''],
      ['Set it under Position, size and style','font-size:.58em;font-weight:600;margin-top:.5em;color:#ffc361']]){
      const row=document.createElement('div');row.textContent=line;row.style.cssText=css;note.appendChild(row)
    }
    // Too small only counts once the frame knows its size and has stayed small for 1.5 s.
    // StreamElements runs the widget in a frame of its own process: its script can start while the
    // frame still reports 0 x 0, and the first real size then arrives with no resize event.
    // So 0 x 0 means "not told yet", and the size is read again four times a second.
    let smallAt=0,shown=false;
    const fit=()=>{
      const small=innerWidth>0&&innerHeight>0&&(innerWidth<480||innerHeight<270);
      if(!small)smallAt=0;else if(!smallAt)smallAt=performance.now();
      const show=small&&performance.now()-smallAt>=1500;
      if(show!==shown){shown=show;note.style.display=show?'flex':'none'}
    };
    const ready=()=>{
      // The browser itself keeps the notice off a box that is big enough (or has no size yet),
      // whatever the timers and resize events do.
      const guard=document.createElement('style');
      guard.textContent='@media (min-width:480px) and (min-height:270px), (width:0px), (height:0px){#brb-size{display:none!important}}';
      document.body.append(guard,note);fit();
      // 1.1.1: with the CSS tab left out, size the game the same way the JS-only install does.
      if(getComputedStyle(screen).objectFit!=='contain'){
        document.body.style.margin='0';
        screen.style.cssText='position:fixed;inset:0;width:100%;height:100%;display:block;object-fit:contain;touch-action:manipulation;background:#090f21'
      }
    };
    if(document.body)ready();else document.addEventListener('DOMContentLoaded',ready,{once:true});
    addEventListener('resize',fit);
    setInterval(fit,250)
  }
  const out = screen.getContext('2d', { alpha:false });
  const W=1920, H=1080, letters='BERIGHTBACK', count=letters.length, all=(1<<count)-1;
  const pos=i=>280+124*i+(i>1?60:0)+(i>6?60:0);
  const clamp=(n,a=0,b=1)=>Math.max(a,Math.min(b,n)), mix=(a,b,t)=>a+(b-a)*t;
  const smooth=x=>{const t=clamp(x);return t*t*(3-2*t)};
  const {sin,cos,PI,abs,exp,pow}=Math;
  const tau=2*PI, ink='#091321', cream='#fff2c6', amber='#ffc361', mint='#93ffdf';
  const px=n=>String(n).padStart(2,'0');
  let seed=332;
  function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}
  let c=out;
  // Bake scenery, glyph faces and character poses once. All live movement is time-based.
  function plate(w,h,draw) {
    const p=document.createElement('canvas'); p.width=w;p.height=h;
    const old=c; c=p.getContext('2d'); c.lineJoin=c.lineCap='round';draw();c=old;return p;
  }
  function grad(x,y,xx,yy,...colors){
    const g=c.createLinearGradient(x,y,xx,yy);
    colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g;
  }
  const v=(y,h,...a)=>grad(0,y,0,y+h,...a);
  function rect(x,y,w,h,f){c.fillStyle=f;c.fillRect(x,y,w,h)}
  function draw(fill,stroke,width=1){
    if(fill){c.fillStyle=fill;c.fill()}
    if(stroke){c.lineWidth=width;c.strokeStyle=stroke;c.stroke()}
  }
  function box(x,y,w,h,r,...args){c.beginPath();c.roundRect(x,y,w,h,r);draw(...args)}
  function oval(x,y,rx,ry,f,s,w,a=0){c.beginPath();c.ellipse(x,y,rx,ry,a,0,tau);draw(f,s,w)}
  function path(d,f,s,w=1){
    const p=new Path2D(d);
    if(f){c.fillStyle=f;c.fill(p)}
    if(s){c.lineWidth=w;c.strokeStyle=s;c.stroke(p)}
  }
  function line(x,y,X,Y,col,width=2){c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);draw(null,col,width)}
  function halo(x,y,r,color){
    const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,color);g.addColorStop(1,'rgba(0,0,0,0)');
    rect(x-r,y-r,r*2,r*2,g)
  }
  function star(x,y,r,col,n=4){
    c.beginPath();
    for(let j=0;j<2*n;j++){const d=j%2?r*.32:r,a=PI*j/n;c.lineTo(x+sin(a)*d,y-cos(a)*d)}
    c.closePath();draw(col);
  }
  function txt(s,x,y,h,color,weight=800,align='center',w=1800,font='Arial,"DejaVu Sans",sans-serif'){
    c.font=(weight>600?'bold':weight)+' '+h+'px '+font;c.fillStyle=color;c.textAlign=align;c.textBaseline='middle';c.fillText(s,x,y,w)
  }
  function local(x,y,rot=0,sx=1,sy=sx){c.save();c.translate(x,y);c.rotate(rot);c.scale(sx,sy)}
  function noise(x,y,w,h,intensity=14){
    const im=c.getImageData(x,y,w,h),d=im.data;
    for(let i=0;i<d.length;i+=4){const r=(rand()-.5)*intensity;d[i]+=r;d[i+1]+=r;d[i+2]+=r}
    c.putImageData(im,x,y)
  }
  function lamp(x,y,r=8){
    oval(x,y+1,r*1.35,r*1.35,'#431b24','#ba5e2a',2);
    halo(x,y,r*4,'#ff8b1799');oval(x,y,r,r,'#ffcb5c');oval(x,y-1,r*.76,r*.76,'#fffdd6');
  }
  // Continue the night street into the extra camera space. Keep the artwork
  // and its anchors at original scale, including the centre of the crest.
  const side=176,sky=144,wide=W+2*side,high=H+sky+80;
  function paintStreet(){
    c.translate(side,sky);
    rect(-side,-sky,wide,high,v(-sky,865+sky,'#111731','#4d507c','#c07d7a','#1c314b','#121935'));
    halo(1460,81,414,'#799aff50');
    for(let i=0;i<99;i++)star(rand()*wide-side,rand()*218-58,1+rand()*2,'#fff3d58d');
    for(const dir of [1,-1]){
      local(dir>0?0:W,0,0,dir,1);
      // Continue the existing window rows past the old crop.
      for(let j=-2;j<6;j++){
        const x=j*75-60,y=j<0?78+j*28:35+rand()*143;
        rect(x,y,88,810-y,v(y,640,'#202440','#293855','#0d1625'));
        rect(x-1,y,90,6,'#0c1329');rect(x+25,y-20,24,26,'#202440');
        for(let k=0;k<13;k++)for(let u=0;u<2;u++)
          rect(x+13+u*32,y+22+k*50,18,27,(j<0?(k+u+j)%3===0:rand()<.4)?'#daa06987':'#0b152d');
      }
      rect(225,-20,160,825,v(0,800,'#262a49','#47384e','#101d38'));
      for(let j=0;j<4;j++){rect(234+36*j,-20,6,830,'#56455d');rect(239+36*j,-20,6,825,'#141d33')}
      path('M-176 -42 Q-65 -38 0 16 Q160 164 478 -12 M-176 4 Q-88 19 0 64 Q260 190 520 -5',null,'#090e22',5);
      rect(36,417,9,410,'#0b1325');box(8,407,66,101,18,'#111622','#42416a',4);
      box(16,414,49,73,16,v(418,66,'#fff5cc','#ffab53'),'#be5340',3);
      halo(36,453,143,'#ffad546b');
      c.restore()
    }
    // Recessed ticket hall, brass doors and two screen-printed posters.
    rect(375,-36,1170,846,v(0,820,'#212339','#502735','#161c32'));
    for(let j=0;j<28;j++)rect(400+j*41,-36,11,216,grad(400+j*41,0,411+j*41,0,'#141531','#684450'));
    rect(370,-41,1180,9,'#101529');rect(370,-41,1180,2,'#47435a');
    for(let j=0;j<3;j++){
      const x=960;
      box(x-295+j*35,125-j*25,590-j*70,114,18,'#14243a','#8b5140',6)
    }
    c.shadowBlur=16;c.shadowColor='#65fee9';
    for(let j=0;j<3;j++)for(const i of [-1,1])line(960+i*88,91+16*j,960+i*(200+29*j),91+16*j,'#90ffe0',5);
    c.shadowColor='#ff8935';
    for(let j=-5;j<=5;j++)line(960+sin(j*.235)*35,137-cos(j*.235)*35,960+sin(j*.235)*(j%2?95:117),137-cos(j*.235)*(j%2?95:117),'#ffca69',5);
    c.shadowBlur=0;star(960,111,34,cream);
    rect(165,497,1590,324,v(500,321,'#ffb051','#ae4b35','#462332','#201932'));
    for(let j=0;j<16;j++){
      const x=177+j*98;
      rect(x,570,89,236,v(570,236,'#c44e33','#712535','#1b2132'));
      box(x+8,605,74,152,4,v(605,152,'#fda548','#672e39','#1f1c2e'),'#f9ae5c',2);
      rect(x+18,646,6,103,'#eea26355'); rect(x+65,712,6,38,'#f5bf75')
    }
    for(let x of [138,525,1395,1782]){
      rect(x-31,504,62,325,grad(x-31,0,x+31,0,'#311729','#935136','#3b1826','#160f21'));
      rect(x-18,524,3,274,'#ffca70');rect(x+16,524,3,274,'#ef7952')
    }
    for(const x of [347,1573]){
      box(x-79,596,158,215,4,'#0d1b31','#d08847',5);rect(x-68,605,136,192,v(607,190,'#244265','#4a978d','#eba666'));
      oval(x,710,51,51,'#ffde8a');
      for(let j=0;j<6;j++){let h=20+rand()*60;rect(x-68+j*22,798-h,24,h,'#1d263c')}
      star(x+38,670,13,cream);
    }
    for(let j=0;j<4;j++)rect(112-j*23,792+j*12,1696+j*46,12,v(792+j*12,12,'#a16b65','#212038','#111c2f'));
    rect(-side,839,wide,321,v(839,241,'#151d35','#344259','#0a0e1d'));
    for(let j=0;j<2450;j++){
      const x=rand()*W,y=840+rand()*225;
      rect(x,y,rand()*52,1+rand()*3,cos(x*.022)>0?'#ec88623b':'#6a94bc39')
    }
    for(const x of [185,740,1230,1760])halo(x,792,189,'#ff832a33');
    rect(-side,-sky,wide,high,grad(-side,0,W+side,0,'#08082369','#10173200','#1d1a2800','#08082369'));
    c.setTransform(1,0,0,1,0,0);noise(0,0,wide,high,13);
  }
  function paintSign(){
    // Local bounds 1740 x 420 at (90,132).
    const wine=v(0,420,'#f87844','#9d2431','#3b1228','#ab3030','#451225');
    const gold=v(0,420,'#fff0a8','#df8a3b','#ffdfa1','#ffb056','#853124');
    box(6,20,1728,373,46,wine,gold,6);
    for(let j=0;j<4;j++){
      box(1,65+j*83,1738,52,10,wine,gold,2);rect(2,85+j*83,1735,6,'#ffe5a9');
    }
    box(33,5,1674,390,39,'#431529','#f2ad55',5);
    box(43,13,1654,373,29,wine,'#f06639',4);
    box(85,59,1570,281,12,'#591c26','#ffca63',6);
    box(95,68,1550,263,6,v(68,263,'#c8763d','#ffd889','#fff7be','#ffea9e','#e79d48'),'#200e20',4);
    for(let j=0;j<11;j++)halo(pos(j)-90,197,170,'#fffddd86');
    for(let j=0;j<3;j++){
      rect(98,108+j*96,1544,2,'#8e44252b');rect(98,110+j*96,1544,2,'#fffde65e')
    }
    for(let j=0;j<39;j++)for(const y of [35,362])lamp(91+41*j,y,11);
    for(let j=0;j<7;j++)for(const x of [65,1675])lamp(x,75+41*j,10);
    for(let j=0;j<3;j++)box(70+j*42,385+j*10,1600-j*84,10,4,j===0?'#ffbd5c':'#76232c','#f37d3c',2);
    for(let j=0;j<29;j++)lamp(170+j*50,408,5);
    noise(0,0,1740,419,11)
  }
  function glyph(ch){
    return plate(128,208,()=>{
      const p=document.createElement('canvas').getContext('2d');
      p.font='bold 178px Arial,"DejaVu Sans",sans-serif';c.font=p.font;
      const m=p.measureText(ch);let k=(ch==='I'?50:99)/(m.actualBoundingBoxLeft+m.actualBoundingBoxRight);
      c.save();c.translate(61,177);c.scale(k,158/m.actualBoundingBoxAscent);
      const x=(m.actualBoundingBoxLeft-m.actualBoundingBoxRight)/2;
      function layer(d,f,col,w){c.lineWidth=w;c.strokeStyle=col;c.strokeText(ch,x+d,-3+d);c.fillStyle=f;c.fillText(ch,x+d,-3+d)}
      c.shadowBlur=9;c.shadowColor='#7d271d80';c.shadowOffsetY=7;
      layer(7,'#70182a','#872837',8);c.shadowBlur=0;c.shadowOffsetY=0;
      layer(4,'#ac3c23','#812827',8);
      layer(0,v(-145,150,'#ff6842','#ec3925','#b91829','#8a1426'),'#581325',8);
      c.lineWidth=1.7;c.strokeStyle='#ffc67b';c.strokeText(ch,x,-4);
      c.restore();noise(0,0,128,208,10)
    })
  }
  // All character planes share a paw anchor at (160,220) in a 320 x 240 cell.
  function raccoon(pose,f){
    return plate(320,240,()=>{
      const phase=f/8*tau, saw=pose==='saw', falling=pose==='fall',run=pose==='run', tired=pose==='idle';

      const dark='#17192a', frost='#fff1d1';
      c.translate(160,220);
      local(-36,-46,.17*sin(phase)+(falling?-.25:0));
      const tail='M12 32 C-56 55 -145 -16 -97 -78 C-83 -92 -46 -79 -49 -55 C-41 -11 -17 -15 12 2 Z';
      path(tail,'#8998a9',dark,6);c.save();c.clip(new Path2D(tail));
      for(let j=0;j<4;j++){
        local([-84,-86,-61,-25][j],[-68,-38,-6,14][j],[.28,-.3,-.75,-1.21][j]);
        oval(0,0,43,12,dark);c.restore()
      }
      rect(-120,-100,92,150,v(-100,140,'#ffce863a','#a4cefb0a','#132639a0'));
      c.restore();c.restore();
      local(0,0,0,1,tired? .98+cos(phase)*.02:1);
      for(const i of [-1,1]){
        local(i*(28+(run?sin(phase)*21:0)),-15-(run?12+i*cos(phase)*12:0),i*.22);
        oval(0,0,26,16,dark,ink,4);line(4,9,9,5,'#9695a4',3);c.restore()
      }
      oval(0,-55,57,53,v(-98,97,'#47536c','#657789','#323853'),dark,6);
      oval(5,-51,35,35,v(-83,67,'#fff2d5','#c99778'));
      // Scarlet scarf, trailing in the wind.
      local(-26,-79,.18*sin(phase));
      path('M0 0 Q-34 -37 -83 -19 L-61 -7 L-70 10 Q-33 -5 -10 17 Z','#d53224','#661923',4);c.restore();
      oval(0,-83,63,20,v(-103,37,'#ffb053','#fb4927','#ac2232'),dark,5);
      local(6+(saw?8*sin(phase):0),-129+(saw?4*cos(phase):tired?0:5),saw? .14+.08*cos(phase):falling?-.2:-.06);
      for(const i of [-1,1]){
        local(45*i,-25,i*.25,i,1);
        path('M-30 0 Q-4 -70 22 -51 Q42 -36 23 21 Z','#9da7ae',dark,6);
        path('M-8 -12 Q16 -60 23 -35 L19 -8 Z','#422d38');
        path('M2 -14 Q15 -38 17 -30 L15 -10 Z','#ed9673');c.restore()
      }
      path('M-70 -10 Q-50 -64 -3 -58 L7 -66 L5 -56 Q55 -57 69 -12 L81 15 L70 12 L80 30 Q44 53 0 54 Q-54 52 -82 24 L-71 19 L-82 10Z',
        v(-58,114,'#e2e4db','#919ba7','#59647a','#dcac91'),dark,6);
      path('M-76 16 Q-46 25 -22 14 Q0 -6 23 14 Q47 25 76 16 Q64 44 8 51 Q-36 54 -76 16',frost);
      for(const i of [-1,1]){
        local(0,0,0,i,1);
        path('M2 9 Q15 -30 48 -22 Q60 -20 70 5 L77 11 L65 12 L68 21 Q30 44 2 9',v(-30,64,'#283348','#101322'));
        const blink=tired&&f===6;
        if(blink)path('M18 3 Q27 10 40 1',null,frost,4);
        else{
          oval(28,2,falling?18:14,19,frost);oval(29+(saw?1:3),6,10,14,'#301e26');
          oval(33,1,4.5,5,'white');oval(25,12,2,2,'#ffae50')
        }
        oval(48,19,9,4,'#fc897a98');
        line(20,-20+(saw?5:0),39,-25,frost,5);
        c.restore()
      }
      oval(1,23,21,15,frost);
      if(falling)oval(1,34,7,8,dark);
      else path('M1 20 Q7 35 15 25',null,dark,3);
      path('M-12 14 Q1 7 14 15 Q7 29 1 26 Q-8 24 -12 14',dark);oval(3,15,5,2,'#818595');
      // Soft ochre watch cap, stitched brim.
      path('M-42 -46 Q-28 -90 9 -80 Q35 -76 42 -40Z',v(-82,42,'#fff3a1','#ffac1e','#ae441f'),dark,4);
      box(-48,-57,96,21,10,v(-57,21,'#ffdb62','#e66822'),'#582636',4);
      for(let j=-37;j<=40;j+=8)line(j,-52,j-2,-41,'#9e441488',2);
      c.restore();c.restore();
      if(saw||tired){
        local(10+sin(phase)*(saw?21:3),-22,saw? .23:.12);
        path('M-16 -8 L106 -7 L120 7 L-15 17Z',v(-9,23,'#fcfbed','#7891a1','#ecedcf'),ink,3);
        for(let j=0;j<10;j++)path('M'+(j*10-2)+' '+(15-j*.82)+' l6 7 5 -8Z','#f9ecd9',ink,1.5);
        box(-41,-20,34,41,6,'#e86029',ink,5);box(-33,-10,15,20,4,'#371a2d');
        c.restore()
      }
      for(const i of [-1,1]){
        local(i*(30+(falling?34:0))+(saw?17*sin(phase):0),falling?-56+9*sin(phase)*i:-26+(run?12*sin(phase)*i:0),i*.3);
        oval(0,0,18,15,'#242332',ink,3);
        for(let j=-7;j<=7;j+=7)line(j,5,j+2,9,'#92939e',2);
        c.restore()
      }
    })
  }
  function truck(){
    return plate(520,236,()=>{
      const turquoise=v(48,157,'#b9fce8','#4fa598','#19717a','#10404f');
      const enamel=v(55,153,'#fffce2','#fde6aa','#c88c54');
      path('M23 175 L476 169 477 207 32 207Z',ink);
      path('M310 184 L311 36 Q313 14 334 13 L402 13 Q425 14 434 38 L450 94 Q492 94 497 119 L499 180 Q494 195 455 195 L310 192Z',turquoise,ink,8);
      box(310,12,115,21,10,enamel,ink,5);
      path('M334 39 L407 39 Q416 39 420 51 L432 94 333 94Z',v(39,55,'#395476','#142238'),'#dfe5ba',4);
      path('M333 42 L391 42 348 90 334 90Z','#87fbe544');
      line(404,44,421,91,cream,5);box(324,109,30,8,4,'#fdd375',ink,2);
      box(474,123,30,30,12,cream,'#ab613b',4);halo(488,136,55,'#ffda7699');
      box(18,89,304,108,14,turquoise,ink,6);
      box(30,111,281,56,4,enamel,'#145565',4);
      // A folded shirt and bubbles read equally well in either direction.
      path('M145 121 l14 -4 q9 12 18 0 l14 4 12 11 -9 10 -8 -6 v24 h-36 v-24 l-8 6 -9 -10Z','#187576',ink,2);
      for(const x of [109,218]){oval(x,141,9,9,'#94f3da','#25716d',3);oval(x+9,127,4,4,'#297770')}
      for(let i of [71,269])star(i,135,14,'#c04c38');
      box(12,84,317,21,8,enamel,ink,4);
      for(let x of [85,405]){
        oval(x,194,47,42,'#0d1420','#0a1521',4);oval(x,195,29,28,'#eeeecc','#152431',5);
        oval(x,195,19,19,turquoise,ink,3);oval(x,193,9,9,'#ffd990','#ce7246',3);
        path('M'+(x-58)+' 186 q8 -55 56 -55 q51 0 60 55 l-15 0 q-19 -73 -89 0Z','#326776',ink,4)
      }
      box(467,171,47,18,7,enamel,ink,4);box(11,150,15,22,5,'#f4412b',ink,3);
      noise(0,0,520,236,9)
    })
  }
  const street=plate(wide,high,paintStreet), sign=plate(1740,420,paintSign);
  const sprites={truck:truck()}, alphabet=[...new Set(letters)];
  alphabet.forEach(k=>sprites['glyph'+k]=glyph(k));
  const poses=['idle','saw','run','fall'];
  for(const p of poses)sprites[p]=Array.from({length:8},(_,i)=>raccoon(p,i));
  const sparkle=plate(100,100,()=>{halo(50,50,50,'#ffc053d5');star(50,50,23,'#fffcc8')});
  const awning=plate(1720,150,()=>{
    rect(14,0,1692,34,'#161322');
    for(let i=0;i<26;i++){
      local(28+i*64,10);
      const a=i%2===0;
      path('M0 0 H64 L66 74 V90 Q32 123 -2 90 V74Z',
          a?v(0,104,'#942633','#e5402a','#f26b3b','#9d2030'):v(0,104,'#bf855b','#fde4aa','#ffe5ac','#c16e4d'),'#3a1629',2);
      line(2,73,63,73,a?'#ff9271':'#fff5c9',3);c.restore()
    }
    box(20,0,1680,10,4,'#7d3127','#401621',2);
    noise(0,0,1720,148,8)
  });
  const roadShadow=plate(660,62,()=>{
    for(let j=0;j<8;j++)oval(330,31,308-13*j,30-j*2,'#030c1e35')
  });
  // Composite once per background change, not once per frame. Keep the awning
  // separate for independent foreground animation.
  const backdrop=document.createElement('canvas');
  backdrop.width=wide;backdrop.height=high;
  const bg=backdrop.getContext('2d',{alpha:false});
  function scenery(){
    bg.drawImage(street,0,0);
    if(media.street){
      // Extend only the perimeter of a supplied 1920 x 1080 plate.
      const photo=media.street,w=photo.naturalWidth,h=photo.naturalHeight;
      bg.drawImage(photo,0,0,w,1,side,0,W,sky);
      bg.drawImage(photo,side,sky,W,H);
      bg.drawImage(photo,0,h-1,w,1,side,sky+H,W,80);
      const night=bg.createLinearGradient(0,0,0,sky);
      night.addColorStop(0,'#10162d');night.addColorStop(.46,'#10162d');night.addColorStop(1,'#10162d00');
      bg.fillStyle=night;bg.fillRect(side,0,W,sky);
      for(const x of [side,side+W]){
        bg.save();bg.translate(x,0);bg.scale(-1,1);
        const sx=x===side?side:W,dx=x===side?0:-side;
        bg.drawImage(backdrop,sx,0,side,high,dx,0,side,high);bg.restore()
      }
    }
    bg.drawImage(media.marquee||sign,side+90,sky+132,1740,420);composeView()
  }
  // Optional art and audio. The default stage requires no external assets.
  const files={street:'art/street-night.jpg',marquee:'art/marquee.png',truck:'art/truck.png',
    music:'audio/caper-loop.mp3',metal:'audio/crash-metal.mp3',cloth:'audio/crash-cloth.mp3'};
  for(const k of alphabet) files['glyph'+k]='art/letters/'+k+'.png';
  for(const k of poses) files[k]='art/raccoon-'+k+'.png';
  let media={}, audio={}, volume=0, audioCtx, generation=0;
  // Use two little earcons even when no optional sound files are installed.
  function cueSound(caught){
    if(!volume||!window.AudioContext)return;
    try{
      const ac=audioCtx||(audioCtx=new AudioContext());
      if(ac.state==='suspended')ac.resume()?.catch?.(()=>{});
      const notes=caught?[659,988]:[294,147];
      notes.forEach((hz,j)=>{
        const o=ac.createOscillator(),g=ac.createGain(),t=ac.currentTime+j*(caught?.075:.041);
        o.type=caught?'sine':'triangle';o.frequency.setValueAtTime(hz,t);
        g.gain.setValueAtTime(.001,t);g.gain.linearRampToValueAtTime(volume*.38,t+.008);
        g.gain.exponentialRampToValueAtTime(.0001,t+(caught?.26:.105));
        o.connect(g);g.connect(ac.destination);o.start(t);o.stop(t+.31)
      })
    }catch(_){}
  }
  function playClip(name){
    if(!volume)return;
    const a=audio[name];
    if(a && !a.error){
      a.volume=volume*(name==='music'? .42:.77);if(name!=='music')a.currentTime=0;
      a.play()?.catch(()=>{}); return;
    }
    if(name==='music'||!window.AudioContext)return;
    // Brief wooden clack / slide-whistle if sound is enabled without the MP3s.
    try{
      const ctx=audioCtx||(audioCtx=new AudioContext());
      if(ctx.state!=='running')return;
      const b=ctx.currentTime,soft=name==='cloth';
      for(let i=0;i<3;i++){
        const o=ctx.createOscillator(),g=ctx.createGain(),t=b+i*.071;
        o.type=i===0?'triangle':'sine';o.frequency.setValueAtTime((soft?420:188)*(1+i*.77),t);
        o.frequency.exponentialRampToValueAtTime((soft?260:41)*(1+i*.83),t+.21);
        g.gain.setValueAtTime(volume*.19,t);g.gain.exponentialRampToValueAtTime(.0001,t+.34);
        o.connect(g);g.connect(ctx.destination);o.start(t);o.stop(t+.35)
      }
    }catch(_){}
  }
  function sound(n){
    volume=clamp(n/100)||0;
    if(!volume){Object.values(audio).forEach(a=>a.pause());return}
    if(window.AudioContext&&!audioCtx&&(!audio.metal||!audio.cloth)){
      try{audioCtx=new AudioContext()}catch(_){}
    }
    if(audioCtx?.state==='suspended')audioCtx.resume().catch(()=>{});
    playClip('music')
  }
  function loadMedia(f){
    const token=++generation;
    sound(0);media={};audio={};scenery();
    const base=String(f.assetBase||'').trim().replace(/\/+$/,'');
    const safe=u=>/^https:\/\/[^/]/i.test(u);
    for(const [k,file] of Object.entries(files)){
      const override=f['media'+k[0].toUpperCase()+k.slice(1)];
      const url=typeof override==='string' && safe(override)?override:
        safe(base)||base==='.'?base+'/'+file:'';
      if(!url)continue;
      if(file.endsWith('.mp3')){
        const a=new Audio();a.loop=k==='music';a.preload='none';a.src=url;audio[k]=a;
      }else{
        const image=new Image();
        image.onload=()=>{
          const ratio=poses.includes(k)?(320*8/240):({street:16/9,marquee:1740/420,truck:520/236}[k]||128/208);
          if(generation===token&&abs(image.naturalWidth/image.naturalHeight/ratio-1)<.01){
            media[k]=image;
            if(k==='street'||k==='marquee')scenery()
          }
        };
        image.src=url;
      }
    }
    sound(f.volume||0)
  }

  // One model for SE and the sample. Times are seconds on a monotonic clock.
  const baseCommands={cut:'!cut',catch:'!catch',swap:'!swap',back:'!back',ping:'!brbtest'};
  let cfg, state, lastFrame=0, lastNotice='', demoPaused=0, offset=0;
  const now=()=> (demoPaused||performance.now())/1000-offset;
  function configure(f){
    const read=(k,d,a,b)=>clamp(f[k]!==''&&Number.isFinite(+f[k])?+f[k]:d,a,b);
    const commands={},seen=new Set();
    let bad=false;
    for(const [k,d] of Object.entries(baseCommands)){
      const q=String(f[k+'Cmd']??d).trim().toLowerCase();
      if(!/^[^\s<>&]{1,12}$/u.test(q)||q==='!feedback'||seen.has(q))bad=true;
      commands[k]=q;seen.add(q);
    }
    const key=String(f.returnKey||'R').trim().toLowerCase();
    cfg={highlight:f.highlightThief!==false&&f.highlightThief!=='false',cmd:bad?baseCommands:commands,bad, key:/^[a-z0-9]$/.test(key)?key:'r',
      cut:read('cutSeconds',8,1,20),fall:read('fallSeconds',2.7,1.9,5),rest:read('settleSeconds',1.12,.8,4),
      idle:read('idleSeconds',10,4,45),replay:read('replaySeconds',6,3,12),encore:read('encoreSeconds',4,1,90),
      check:read('checkSeconds',5,2,15), cooldown:read('cooldownMs',350,0,3000)/1000,
      shake:read('shake',80,0,100)/100, diag:f.diagnostics===true||f.diagnostics==='true'};
  }
  const sample=!!screen.closest?.('#brb-sample');
  const cleanName=value=>typeof value==='string'?Array.from(value.normalize('NFC')
    .replace(/[^\p{L}\p{M}\p{N}_.-]/gu,'')).slice(0,24).join(''):'';
  const natural=n=>Number.isSafeInteger(n)&&n>=0?n:0;
  const cleanId=x=>(typeof x==='string'||typeof x==='number')?String(x).slice(0,128):'';
  const badge=v=>v?.name?'@'+v.name:'';
  // Stable, scoped key for a platform ID, with login as fallback. This is a
  // grouping identifier, not an authentication token or an anonymity guarantee.
  function token(str){
    let a=2166136261,b=1779033703;
    for(let i=0;i<str.length;i++){
      a=Math.imul(a^str.charCodeAt(i),16777619);
      b=Math.imul(b^str.charCodeAt(i),2246822507)
    }
    return (a>>>0).toString(36)+'z'+(b>>>0).toString(36)
  }
  function player(d){
    const name=cleanName(d.nick)||cleanName(d.displayName)||cleanName(d.username)||
      cleanName(d.authorDetails?.displayName)||cleanName(d.tags?.['display-name']);
    if(!name)return null;
    const user=cleanId(d.userId||d.tags?.['user-id']||d.authorDetails?.channelId);
    return {name,key:token(user?'id'+user:'login'+name.toLowerCase()),user,
      msg:cleanId(d.msgId||d.id||d.tags?.id)}
  }
  // Prefer the loaded channel and the sender's login. A conflicting display label
  // must not overrule a real login or an explicit non-owner flag.
  const handle=x=>typeof x==='string'?x.trim().replace(/^[@#]/,'').toLowerCase():'';
  const room=x=>handle(x?.username)||handle(x?.login)||handle(x?.name)||handle(x)||handle(x?.displayName);
  let channelName='';
  function fromHost(d){
    if(d.authorDetails?.isChatOwner===true||/(^|,)broadcaster\/1(,|$)/.test(d.tags?.badges||'')||
       (Array.isArray(d.badges)&&d.badges.some(b=>b?.type==='broadcaster')))return true;
    if(d.authorDetails?.isChatOwner===false)return false;
    const channel=channelName||room(d.channel);
    const sender=handle(d.nick)||handle(d.username)||handle(d.login)||handle(d.author?.login)||
      handle(d.displayName)||handle(d.tags?.['display-name']);
    return !!channel&&sender===channel
  }
  // A run snapshots its equipment. The wallet can only change at checkout
  // after replay. Demo records never enter the StreamElements account.
  const rides=[
    {name:'Hot-air balloon',hold:'basket',speed:760,ratio:1,rim:706,radius:87},
    {name:'Pickup truck',hold:'bed',speed:1020,ratio:.845,rim:695,radius:79},
    {name:'Rocket ship',hold:'claw',speed:1350,ratio:.71,rim:722,radius:68}
  ];
  const skins=['Original','Bluebird','Cherry stripe'],themes=['Night street','Autumn lights','Snow night'];
  const demoKey='RentleyBRBDemo6';
  let book,storage='session',store=null,storeKey='',generationBook=0,waiting=false,deadline=0,waitingChat=[];
  let revision=0,notice='',messageUntil=0,hot='',panel='credits';
  function fresh(){
    return {v:6,streak:0,peak:0,champ:null,best:0,total:0,caught:0,record:0,wallet:0,rounds:0,ride:0,motor:0,
      skin:0,theme:0,paint:1,scenes:1,players:[]}
  }
  function decode(raw,legacy=false){
    if(raw==null||typeof raw==='object'&&!Array.isArray(raw)&&!Object.keys(raw).length)return fresh();
    if(!raw||typeof raw!=='object'||raw.v!==(legacy?1:6))throw Error('Unexpected record');
    const b=fresh();
    const integer=(k,max=Number.MAX_SAFE_INTEGER)=>{
      if(!Number.isSafeInteger(raw[k])||raw[k]<0||raw[k]>max)throw Error('Invalid '+k);
      return raw[k]
    };
    b.best=integer('best');
    if(legacy){
      b.wallet=integer('loot');
      b.total=sample?integer('total'):Math.max(b.best,(raw.players||[]).reduce((a,p)=>a+natural(p.n),0));
      if(sample&&b.total)b.players=[{key:token('loginmoonpaws'),name:'MoonPaws',n:b.total}]
    }else{
      for(const k of ['total','caught','record','wallet','rounds','streak','peak'])b[k]=integer(k);
      for(const k of ['ride','motor','skin','theme'])b[k]=integer(k,2);
      if(raw.champ!=null){
        const {key,name,n}=raw.champ;
        if(typeof key!=='string'||!/^[a-z0-9]{1,32}$/.test(key)||!cleanName(name)||!natural(n)||n>count)throw Error('Invalid trophy');
        b.champ={key,name:cleanName(name),n}
      }
      b.paint=integer('paint',7);b.scenes=integer('scenes',7);
      if(!(b.paint&1)||!(b.scenes&1)||!(b.paint&(1<<b.skin))||!(b.scenes&(1<<b.theme)))throw Error('Missing finish')
    }
    if(!legacy||!sample){
      if(!Array.isArray(raw.players))throw Error('Missing ranks');
      b.players=raw.players.map(p=>{
        if(typeof p?.key!=='string'||!/^[a-z0-9]{1,32}$/.test(p.key)||!cleanName(p.name)||!natural(p.n))throw Error('Unreadable rank');
        return {key:p.key,name:cleanName(p.name),n:p.n}
      })
    }
    return b
  }
  // 1.1.2: two open copies of this overlay (the same overlay in two Browser sources, or a browser
  // tab beside OBS) hear the same chat, and each used to write its whole record over the other's.
  // A save now reads the stored record first and writes the two joined: counts keep the higher
  // number, items bought in either copy stay bought, the board keeps each viewer's higher count.
  // Each copy takes the items and high scores from the stored record, but keeps counting its own
  // cuts, catches, breaks, points earned and board: both copies hear the same chat, so taking the
  // other copy's count and then adding to it would count one cut twice.
  // This is a safety net, not a lock: the store cannot refuse a write made from an old read.
  // One open copy is the supported setup.
  // paid(): the price of everything a record owns. Same prices as items().
  const paid=b=>[0,300,1300][b.ride]+[0,120,400][b.motor]+
    [0,1,2].reduce((a,i)=>a+(b.paint>>i&1)*[0,60,120][i]+(b.scenes>>i&1)*[0,90,180][i],0);
  // Viewers whose name a moderator removed in this copy: for them this copy's record is kept.
  const moderated=new Set();
  // seen: the finish, theme and streak as last read or written; a value this copy changed since wins.
  // saveDebt: points this copy still owes for an item bought in the other copy before this
  // copy's own break paid out. It comes off the next payout, so an item is never free.
  let seen={skin:0,theme:0,streak:0},saving=false,saveAgain=false,saveTimer=0,saveDebt=0;
  function join(mine,theirs){
    const out={...mine};
    for(const k of ['total','caught','record','best','peak','rounds','ride','motor'])out[k]=Math.max(mine[k],theirs[k]);
    out.paint=mine.paint|theirs.paint;out.scenes=mine.scenes|theirs.scenes;
    out.wallet=Math.max(0,mine.wallet-(paid(out)-paid(mine))-saveDebt,theirs.wallet-(paid(out)-paid(theirs)));
    for(const k of ['skin','theme','streak'])out[k]=mine[k]!==seen[k]?mine[k]:theirs[k];
    const a=mine.champ,b=theirs.champ;
    out.champ=!b||moderated.has(b.key)||a&&a.n>=b.n?a:b;
    const map=new Map(mine.players.map(p=>[p.key,{...p}]));
    for(const p of theirs.players){
      if(moderated.has(p.key))continue;
      const q=map.get(p.key);
      if(!q)map.set(p.key,{...p});else if(p.n>q.n)q.n=p.n
    }
    out.players=[...map.values()].sort((x,y)=>y.n-x.n);
    return out
  }
  const canon=b=>JSON.stringify([b.total,b.caught,b.record,b.best,b.peak,b.rounds,b.ride,b.motor,b.paint,b.scenes,
    b.wallet,b.skin,b.theme,b.streak,b.champ&&[b.champ.key,b.champ.name,b.champ.n],
    b.players.map(p=>p.key+' '+p.n+' '+p.name).sort()]);
  function persist(tail){
    if(waiting||!store)return;
    const id=generationBook,api=store;
    const fail=()=>{if(id===generationBook){store=null;storage='session';revision++}};
    if(sample){try{store.setItem(demoKey,JSON.stringify(book))}catch(_){fail()}return}
    if(saving){if(tail!==true)saveAgain=true;return}
    saving=true;
    // One save at a time, in order. The write is waited for, however long it takes.
    (async()=>{
      try{
        // The read is given 250 ms. If it fails or is slow, this copy's record is written
        // as it is, the way release 1.1.1 saved: a save never depends on the read.
        let theirs=null,read=false;
        try{
          const value=await Promise.race([api.get(storeKey),new Promise((_,no)=>setTimeout(no,250))]);
          read=true;
          if(value!=null&&(typeof value!=='object'||Array.isArray(value)||Object.keys(value).length))theirs=decode(value)
        }catch(_){}
        if(id!==generationBook||store!==api||tail===true&&!read)return;
        let out=book;
        if(theirs){
          out=join(book,theirs);
          const wallet=book.wallet-(paid(out)-paid(book))-saveDebt;
          saveDebt=Math.max(0,-wallet);
          Object.assign(book,{ride:out.ride,motor:out.motor,paint:out.paint,scenes:out.scenes,skin:out.skin,theme:out.theme,
            record:out.record,best:out.best,peak:out.peak,wallet:Math.max(0,wallet)});
          revision++
        }
        seen={skin:book.skin,theme:book.theme,streak:book.streak};
        // The second look (tail) only repairs: without a read it writes nothing.
        if(theirs?canon(out)!==canon(theirs):read||tail!==true)
          await api.set(storeKey,{...out,players:out.players.map(p=>({...p}))})
      }catch(_){fail()}
      finally{
        saving=false;
        if(saveAgain){saveAgain=false;persist()}
        else if(tail!==true&&id===generationBook&&store===api){
          // One more look two to four seconds later. If another copy wrote in between from an
          // older read, whatever this copy has on top is written again. It does not repeat.
          clearTimeout(saveTimer);saveTimer=setTimeout(persist,2000+Math.random()*2000,true)
        }
      }
    })()
  }
  function loaded(id,record,status,api){
    if(id!==generationBook)return;
    waiting=false;storage=status;book=record;store=api;
    seen={skin:record.skin,theme:record.theme,streak:record.streak};saveDebt=0;
    const t=now();reset(t);
    const list=waitingChat;waitingChat=[];
    for(const d of list)onMessage(d,t)
  }
  function readBook(detail){
    if(saving){setTimeout(readBook,25,detail);return}
    const id=++generationBook;
    waiting=false;waitingChat=[];store=null;book=fresh();storage='session';reset(now());
    if(!detail)return;
    if(sample){
      try{
        const local=window.localStorage;
        const data=local.getItem(demoKey);
        const prev=data===null?local.getItem('RentleyBRBDemo4'):null;
        loaded(id,decode(JSON.parse(data??prev??'null'),prev!==null),'browser',local)
      }catch(_){loaded(id,fresh(),'session',null)}
      return
    }
    const api=typeof SE_API==='undefined'?window.SE_API:SE_API;
    if(typeof api?.store?.get!=='function'||typeof api.store.set!=='function')return;
    const suffix=token(channelName||'default');
    storeKey='RentleyBRB6'+suffix;
    storage='loading';waiting=true;deadline=now()+6;
    (async()=>{
      try{
        const [value,flags]=await Promise.all([api.store.get(storeKey),api.getOverlayStatus?.()]);
        if(id!==generationBook)return;
        const empty=value==null||typeof value==='object'&&!Array.isArray(value)&&!Object.keys(value).length;
        const raw=empty?await api.store.get('RentleyBRB4'+suffix):value;
        const editor=flags?.isEditorMode===true||detail.isEditorMode===true;editorMode=editor;
        loaded(id,decode(raw,empty),editor?'editor':'store',editor?null:api.store)
      }catch(_){loaded(id,fresh(),'session',null)}
    })()
  }
  function rank(rows,key,base=[]){
    const map=new Map(base.map(v=>[v.key,{...v}]));
    for(const row of rows){
      const who=row[key];if(!who?.name)continue;
      map.set(who.key,{key:who.key,name:who.name,n:(map.get(who.key)?.n||0)+1})
    }
    return [...map.values()].sort((a,b)=>b.n-a.n)
  }
  function trophy(){
    const p=book.champ;
    return p?badge(p)+' reached '+p.n+(p.n===1?' catch':' catches'):'Nobody yet'
  }
  function records(s){
    book.players=rank(s.rows,'by',s.priorRanks);
    const top=rank(s.rows,'by')[0],saved=rank(s.rows,'saveBy')[0];
    if(s.final)book.champ=saved&&saved.n>(s.priorChamp?.n||0)?saved:s.priorChamp;
    const worst=s.rows.reduce((a,b)=>b.kind==='crash'&&(!a||b.score>a.score)?b:a,null);
    s.credits=[['Top thief',badge(top),top?top.n+' cut':''],
      ['Best crash',badge(worst?.by),worst?.by?.name?letters[worst.i]+' fell':''],
      ['Saved it',badge(saved),saved?saved.n+' saved':'']];
    s.leaders=book.players.slice(0,5).map(p=>[badge(p),p.n]);
    revision++
  }
  function withdraw(ev,bulk){
    const d=ev.data||ev,id=cleanId(bulk?d.userId:d.msgId);
    if(!id||waiting)return;
    const s=state,key=bulk?'user':'msg';let changed=false;
    function hide(p){if(p?.[key]===id&&p.name){p.name='';changed=true;moderated.add(p.key)}}
    for(const p of [s.shot?.by,s.shot?.pilot,s.best?.by,s.best?.pilot,s.pilot])hide(p);
    for(const row of s.rows){hide(row.by);hide(row.saveBy)}
    if(bulk){
      moderated.add(token('id'+id));
      if(s.priorChamp?.key===token('id'+id)){s.priorChamp=null;book.champ=null;changed=true}
      const prev=s.priorRanks.length;
      s.priorRanks=s.priorRanks.filter(p=>p.key!==token('id'+id));
      if(prev!==s.priorRanks.length)changed=true
    }
    if(changed){records(s);persist()}
  }
  function items(){
    const next=book.ride+1,locked=book.ride!==state.level;
    const result=[
      {id:'ride',title:locked?rides[book.ride].name:next<3?rides[next].name:'Rocket ship',sub:locked?'Level '+(book.ride+1)+' equipped':next<3?'Level '+(next+1)+' · '+rides[next].speed+' px/s':'Top level',
       price:[0,300,1000][next]||0,disabled:next>=3||locked,flag:locked?'Next break':next>=3?'Max':''},
      {id:'motor',title:'Faster motor',sub:book.motor===2?'Already at +44%':'Base speed +'+(book.motor+1)*22+'%',
       price:[120,280,0][book.motor],disabled:book.motor===2,flag:book.motor===2?'Max':''}
    ];
    for(const [key,owned,list,cost] of [['skin','paint',skins,[0,60,120]],['theme','scenes',themes,[0,90,180]]]){
      list.forEach((title,i)=>{
        const has=!!(book[owned]&(1<<i)),active=book[key]===i;
        result.push({id:key+i,title,sub:key==='skin'?'Vehicle finish':'Street theme',price:has?0:cost[i],
          disabled:active,flag:active?'Selected':has?'Use':'',key,owned,i})
      })
    }
    return result.map(a=>({...a,can:!a.disabled&&a.price<=book.wallet,
      label:a.flag||(a.price>book.wallet?'Need '+(a.price-book.wallet)+' more':a.price+' pts')}))
  }
  function buy(id,t){
    if(waiting||state.mode!=='back'||!state.awarded||panel!=='shop')return false;
    const item=items().find(x=>x.id===id);if(!item?.can)return false;
    book.wallet-=item.price;
    if(id==='ride')book.ride++;
    else if(id==='motor')book.motor++;
    else{book[item.owned]|=1<<item.i;book[item.key]=item.i}
    say((id==='motor'?'Motor +'+book.motor*22+'%':item.title)+' · next break',t);
    revision++;persist();return true
  }
  function equipment(){
    const ride=rides[book.ride],tier=Math.min(book.rounds,5),pace=[1,.94,.89,.84,.79,.74][tier];
    return {tier,final:tier===5,reach:Math.round(ride.radius*(1-.043*tier)),level:book.ride,motor:book.motor,theme:book.theme,skin:book.skin,
      flight:cfg.fall*ride.ratio*pace,speed:ride.speed*(1+.22*book.motor),round:book.rounds+1}
  }

  const zoom=.87,offsetX=(1-zoom)*W/2,offsetY=106;
  const toWorld=u=>(u-offsetX)/zoom;
  const ground=842;
  const hostClicks=()=>sample?player({nick:'MoonPaws'}):null;
  function say(line,t=now(),hold=2.6){notice=line;messageUntil=t+hold;revision++}
  // 1.1.1: the results stay up for the streamer first. After this many quiet seconds any
  // chatter's cut command starts the next break; the streamer's does at once.
  const resultsHold=20;
  let chatFrom=0,chatOpen=false;
  // 1.1.3: viewers see a stream several seconds late, so their right answer can land after the
  // letter. When it does, the next cuts take that much longer, up to 16 seconds. A setting that
  // is already above 16 is left alone. Nothing is saved: a reload starts from the setting again.
  // state.lost = the last letter of this break that nobody caught: its lane, its landing time,
  // and whether the time was already lengthened for it.
  const moreTime=x=>{cfg.cut=Math.max(cfg.cut,Math.min(16,cfg.cut+x))};
  function reset(t){
    state={...equipment(),mode:'ready',since:t,began:t,i:0,mask:0,loot:0,saves:0,cargo:[],rows:[],
      earned:0,awarded:false,shot:null,best:null,wantsBack:false,priorChamp:book.champ,priorRanks:book.players.map(p=>({...p})),
      route:plan(496,0,496,t,1),pilot:null,ids:new Set(),cool:{},hits:0,receipt:0,hop:t-1,from:pos(0),aim:null};
    panel='credits';hot='';notice='';messageUntil=0;records(state)
  }
  // A route is a short list of constant-acceleration segments. Re-aiming samples
  // the PREVIOUS route first. No teleport or velocity reset on a reversal.
  function plan(x,v,target,time,cap){
    target=clamp(target,225,1695);
    const result={time,start:x,target,parts:[]},a=cap/.115;
    function add(seconds,acc){
      if(seconds<1e-9)return;
      result.parts.push({time,x,v,acc,end:time+seconds});
      x+=seconds*(v+.5*seconds*acc);v+=seconds*acc;time+=seconds
    }
    const delta=target-x;
    if(v*delta<0||v*v>2*a*abs(delta)){
      add(abs(v)/a,-Math.sign(v)*a);v=0
    }
    const dir=Math.sign(target-x)||1,d=abs(target-x),start=dir*v;
    const peak=Math.min(cap,Math.sqrt(Math.max(0,a*d+start*start/2)));
    add((peak-start)/a,dir*a);
    if(peak>0)add((d-(2*peak*peak-start*start)/(2*a))/peak,0);
    add(peak/a,-dir*a);
    result.end=time;return result
  }
  function at(route,t){
    if(t<route.time)return {x:route.start,v:0};
    for(const k of route.parts)if(t<=k.end){
      const d=t-k.time;return {x:k.x+d*(k.v+.5*d*k.acc),v:k.v+d*k.acc}
    }
    return {x:route.target,v:0}
  }
  function replayRide(q,t){
    for(let i=q.tracks.length-1;i>=0;i--)if(t>=q.tracks[i].time||!i)return at(q.tracks[i],t)
  }
  function nextIndex(s){
    for(let j=1;j<=count;j++){const i=(s.i+j)%count;if(!(s.mask&1<<i))return i}
    return 0
  }
  function raccoonX(s,t){return mix(s.from,pos(s.i),smooth((t-s.hop)/.36))}
  function moveActor(s,i,t){s.from=raccoonX(s,t);s.hop=t;s.i=i}
  function live(s){return s.mode==='saw'||s.mode==='drop'}
  // Wind moves the real tile to another numbered lane. The gold marker
  // always predicts its destination. Translucent tiles are scenery only.
  function forecast(s,q){
    const i=q.i,k=s.tier;
    let d=k<2?0:k===2?1:k===3?2:k===4?1+(i+s.round)%2:1+(i+s.loot+s.round)%3;
    if((i+s.round+s.loot)%2)d=-d;
    if(i+d<0||i+d>=count)d=-d;
    q.lane=i+d;
    q.ghost=k>=4?(q.lane+4+(i%3))%count:-1
  }
  function cut(i,by,t,chat=false){
    const s=state;
    if(waiting||s.mode!=='ready'||!Number.isInteger(i)||i<0||i>=count||s.mask&1<<i)return;
    moveActor(s,i,t);
    const release=t+(chat?cfg.cut:.17),land=release+s.flight;
    s.shot={i,by,saveBy:null,pilot:null,mask:s.mask,cargo:s.cargo.slice(),release,land,
      tracks:[s.route],kind:'pending',score:0};
    forecast(s,s.shot);s.pilot=null;s.aim=null;s.mode='saw';s.since=t;notice='';cueSound(false);revision++
  }
  function drive(x,by,t){
    const s=state,q=s.shot;
    if(!live(s)||!Number.isFinite(x)||t>=q.land||q.tracks.length>=96)return;
    // Duplicate votes for the very same lane cannot poach a saved-it credit.
    if(s.pilot&&s.aim===clamp(x,225,1695))return;
    const p=at(s.route,t);
    s.route=plan(p.x,p.v,x,t,s.speed/zoom);q.tracks.push(s.route);
    s.aim=s.route.target;s.pilot=by;revision++
  }
  function swap(t){
    const s=state;if(!['ready','saw'].includes(s.mode)||s.loot>=10)return;
    moveActor(s,nextIndex(s),t);
    if(s.mode==='saw'){s.shot.i=s.i;forecast(s,s.shot)}
    revision++
  }
  function judge(s){
    const q=s.shot,ride=rides[s.level];
    // Test at the rim-crossing instant, even if the browser skipped that frame.
    // An order alone, a destination or a late arrival can never cause a save.
    const dx=pos(q.lane)-at(s.route,q.land).x;
    const caught=abs(dx)<=s.reach;
    // 1.1.3: aimed right but the ride was still on its way: more time for the next cuts.
    const aimed=!caught&&s.aim!==null&&abs(s.aim-pos(q.lane))<=s.reach;
    if(aimed)moreTime(2.5);
    s.lost=caught?null:{lane:q.lane,land:q.land,adjusted:aimed};
    q.dx=dx;q.kind=caught?'save':'crash';q.saveBy=caught?s.pilot:null;
    q.score=caught?10+q.i:1000+abs(dx)+q.i;
    q.hit=caught?q.land:q.release+s.flight*Math.sqrt((ground-40-332)/(ride.rim-46-332));
    s.mode='landing';s.since=q.land;s.aim=null;revision++
  }
  function impact(s,t){
    const q=s.shot,ok=q.kind==='save';
    s.loot++;s.mask|=1<<q.i;
    if(ok){s.cargo.push(q.i);s.saves++;cueSound(true)}
    playClip(ok?'cloth':'metal');
    s.rows.push({by:q.by,saveBy:q.saveBy,i:q.i,kind:q.kind,score:q.score});
    if(!s.best||q.score>s.best.score)s.best=q;
    book.streak=ok?book.streak+1:0;
    book.peak=Math.max(book.peak,book.streak);
    book.total++;book.caught+=Number(ok);
    book.best=Math.max(book.best,s.loot);book.record=Math.max(book.record,s.saves);
    s.mode='result';s.since=t;
    records(s);persist()
  }
  function returnHost(t){
    const s=state;
    if(waiting||demoPaused||s.mode==='back'||s.mode==='replay')return;
    if(live(s)||s.mode==='landing'||s.mode==='result'&&t-s.since<.48){
      s.wantsBack=true;revision++;return
    }
    s.shot=s.best;s.mode='replay';s.since=t;s.wantsBack=false;s.clink=false;
    s.replayTime=s.best?cfg.replay:Math.min(1.4,cfg.replay);
    // 1.1.2: the break's points are added and saved here, when the host is back. They used to
    // wait for the end of the replay, so a source that closed during the replay lost them.
    s.earned=10*s.saves;
    if(s.loot){const credit=Math.min(saveDebt,s.earned);saveDebt-=credit;book.wallet+=s.earned-credit;book.rounds++;persist()}
    revision++
  }
  function settle(t){
    const s=state;
    if(s.mode!=='replay'||s.awarded)return;
    s.mode='back';s.since=t;s.awarded=true;panel='credits';
    chatFrom=t+resultsHold;chatOpen=false;
    if(audio.music)audio.music.pause();revision++
  }
  function endAction(action,t){
    if(action==='skip'){settle(t);return}
    if(state.mode!=='back'||waiting)return;
    if(action==='next'){
      // 1.1.1: keep the seen-message list, so one chat message cannot both start a break and cut.
      const ids=state.ids;
      reset(t);
      if(!sample)state.ids=ids;
      sound(volume*100);return
    }
    if(action==='shop'||action==='credits'){
      chatFrom=t+resultsHold;chatOpen=false;
      panel=action;notice='';revision++;return
    }
    if(buy(action,t)){
      chatFrom=t+resultsHold;chatOpen=false
    }
  }
  function tick(t){
    if(waiting&&t>=deadline)loaded(++generationBook,fresh(),'session',null);
    if(notice&&t>=messageUntil){notice='';revision++}
    const s=state;
    if(!sample&&s.mode==='back'&&!chatOpen&&t>=chatFrom){chatOpen=true;revision++}
    if(s.mode==='saw'&&t>=s.shot.release){s.mode='drop';s.since=s.shot.release;revision++}
    if(s.mode==='drop'&&t>=s.shot.land)judge(s);
    if(s.mode==='landing'&&t>=s.shot.hit)impact(s,t);
    if(s.mode==='result'){
      const u=t-s.since;
      if(s.wantsBack&&u>=.48)returnHost(t);
      else if(u>=cfg.rest){
        s.mode=s.mask===all?'won':'ready';s.since=t;
        if(s.mode==='ready'){s.shot=null;moveActor(s,nextIndex(s),t)}
        revision++
      }
    }
    if(s.mode==='won'&&t-s.since>=cfg.encore)returnHost(t);
    if(s.mode==='replay'){
      const p=(t-s.since)/s.replayTime;
      if(s.shot&&!s.clink&&p>=.7){s.clink=true;playClip(s.shot.kind==='save'?'cloth':'metal')}
      if(p>=1)settle(t)
    }
  }
  function onMessage(d,t){
    const s=state;
    const raw=d?.text??d?.snippet?.textMessageDetails?.messageText??d?.snippet?.displayMessage;
    if(typeof raw!=='string')return;
    if(waiting){if(waitingChat.length<12)waitingChat.push(d);return}
    const id=d.msgId||d.id||d.tags?.id;
    if(id&&s.ids.has(id))return;
    if(id){s.ids.add(id);if(s.ids.size>128)s.ids.delete(s.ids.values().next().value)}
    s.hits++;
    const words=raw.trim().split(/\s+/),command=words.shift().toLowerCase();
    if(command==='!feedback'){
      // 1.1.1: no feedback from chat in the widget. Only the practice game answers.
      if(sample)say('Use the feedback row after the replay.',t);
      return
    }
    const name=Object.keys(cfg.cmd).find(k=>command===cfg.cmd[k]);if(!name)return;
    if(name==='back'){if(!words.length&&fromHost(d))returnHost(t);return}
    if(name==='ping'){if(!words.length){s.receipt=t+cfg.check;revision++}return}
    if(words.length>1||words.length&&!/^(?:[1-9]|10|11)$/.test(words[0]))return;
    const i=words.length?Number(words[0])-1:null;
    if(name==='cut'&&s.mode==='back'){
      // 1.1.1: from the results screen a cut command starts the next break. This check sits
      // ahead of the shared cooldown so a viewer's early try cannot hold up the streamer's.
      if(sample)return;
      if(fromHost(d)||t>=chatFrom){endAction('next',t);return}
      if(t-(s.cool.cut??-100)<cfg.cooldown)return;
      say('Next break opens for chat in '+Math.ceil(chatFrom-t)+' s',t,Math.min(1.6,chatFrom-t));
      s.cool.cut=t;
      return
    }
    // 1.1.3: the lane of the letter that was just missed, typed after it landed. The next cuts
    // wait that much longer. It is counted once per missed letter, and while the next letter is
    // in play it never steers the ride (unless it is also the new letter's lane).
    const lost=s.lost;
    if(name==='catch'&&lost&&i===lost.lane&&t>=lost.land&&t-lost.land<15&&
       s.mode!=='replay'&&s.mode!=='back'&&(!live(s)||i!==s.shot.lane)){
      if(lost.adjusted)return;
      lost.adjusted=true;
      const before=cfg.cut;
      moreTime(t-lost.land+2.5);
      if(!live(s))say(cfg.cut>before?'Right lane, a bit late. More time on later cuts':'Right lane, a bit late.',t,3);
      return
    }
    if(t-(s.cool[name]??-100)<cfg.cooldown)return;
    if(name==='cut'&&s.mode==='ready'){cut(i??s.i,player(d),t,true);s.cool.cut=t}
    else if(name==='catch'&&live(s)){
      if(i===null){say('Pick a lane  ·  '+cfg.cmd.catch+' 1–11',t,1.4);return}
      drive(pos(i),player(d),t);s.cool.catch=t
    }else if(name==='swap'&&i===null){swap(t);s.cool.swap=t}
  }

  function actor(pose,x,y,angle,scale,flip,time){
    const f=Math.floor(time*(pose==='idle'?4:13))%8;
    local(x,y,angle,flip*scale,scale);
    if(media[pose]){
      const src=media[pose],w=src.naturalWidth/8;
      c.drawImage(src,f*w,0,w,src.naturalHeight,-160,-220,320,240)
    }else c.drawImage(sprites[pose][f],-160,-220);
    c.restore()
  }
  function letter(i,x,y,ang,scale=1){
    const k='glyph'+letters[i];
    local(x,y,ang,scale);c.drawImage(media[k]||sprites[k],-64,-104,128,208);c.restore()
  }
  const balloon=plate(410,460,()=>{
    c.translate(205,446);
    for(const i of [-1,1]){
      line(i*126,-263,i*101,-98,'#261d2a',9);line(i*126,-263,i*101,-98,'#f9c66f',4);
      line(i*69,-211,i*67,-92,'#f8ce95',4)
    }
    const envelope='M0 -435 C230 -435 234 -244 61 -190 L-61 -190 C-234 -244 -230 -435 0 -435Z';
    path(envelope,v(-438,252,'#ffd497','#f54832','#a11737','#49192f'),ink,8);
    for(const i of [1,-1]){
      local(0,0,0,i,1);
      path('M12 -433 C125 -432 189 -321 47 -193 L21 -193 C103 -342 72 -420 12 -433',
        v(-429,236,'#fff7ca','#ffce73','#cd622e'),'#9f2e2b',3);
      path('M0 -276 Q70 -231 163 -290',null,'#ffd38a',6);
      c.restore()
    }
    star(0,-328,49,cream);star(0,-328,28,'#ffc653');
    box(-62,-204,124,26,10,'#712239','#ffb34f',6);
    halo(0,-174,66,'#ff9827aa');
    path('M-111 -119 H111 L89 -14 Q0 6 -89 -14Z',v(-119,119,'#c58b3d','#9f4621','#542335'),ink,7);
    for(let j=0;j<4;j++)line(-101+j*4,-100+j*22,101-j*4,-100+j*22,'#f6a94c',5);
    for(const i of [-1,1])line(i*68,-115,i*58,-11,'#502034',13);
    box(-122,-132,244,26,12,'#ffe09b',ink,5);oval(0,-65,40,40,'#142d3b','#f8cb72',4);
    star(0,-65,26,cream);c.setTransform(1,0,0,1,0,0);noise(0,0,410,460,8)
  });
  const rocket=plate(516,248,()=>{
    c.translate(196,220);
    const body='M-116 -190 Q108 -232 291 -114 Q133 -4 -116 -33 Q-74 -108 -116 -190Z';
    path('M-65 -165 Q-127 -245 -169 -198 L-128 -128 M-68 -57 Q-132 23 -166 0 L-128 -79',
      '#e94328',ink,8);
    path('M-101 -142 L-167 -157 L-167 -65 L-96 -81Z',v(-160,95,'#9af5e8','#266383','#09233c'),ink,7);
    path(body,v(-211,184,'#ffdf90','#fff6d8','#ffd287','#b26649','#583451'),ink,8);
    path('M192 -164 Q254 -141 291 -114 Q229 -72 192 -68 Q213 -111 192 -164Z','#d33729',ink,6);
    oval(104,-122,48,48,'#256281',ink,6);oval(104,-122,37,37,v(-158,72,'#9fffe9','#227999','#0e1534'),cream,4);
    oval(91,-137,14,8,'#fffbea',null,1,-.6);
    path('M-25 -97 L-150 -43 L-86 -104 L-27 -122Z','#ac263a',ink,5);
    star(2,-123,32,'#a5252c');star(2,-123,18,'#fff1ad');c.setTransform(1,0,0,1,0,0);noise(0,0,516,248,7)
  });
  function sock(x,y,angle){
    local(x,y,angle);
    path('M-12 -28 H13 V4 Q40 13 26 24 Q-8 28 -12 12 Z',cream,ink,4);
    line(-11,-20,11,-20,'#e7422b',7);line(-10,-10,11,-10,'#e7422b',4);c.restore()
  }
  function season(look,t){
    c.save();
    c.globalCompositeOperation='source-atop';
    rect(-side,-sky,wide,high,look===1?'#ef6f142e':'#2b88d943');
    c.restore();
    // Seasonal bulb caps and scattered leaves or snow.
    for(let k=0;k<39;k++){
      const color=look===1?['#ff6738','#ffcd5b','#ffefaf']:['#ebfcff','#81dfff','#bad5ff'];
      for(const y of [167,494])oval(181+k*41,y,9,9,color[k%3])
    }
    for(let k=0;k<42;k++){
      const y=(t*(36+k%4*9)+k*87)%869;
      const x=(k*179)%1920+24*sin(t+k);
      if(look===1)oval(x,y,4,11,k%2?'#ef7125':'#eda443',null,1,t*2+k);
      else oval(x,y,3+k%3,3+k%3,'#f0faffcb')
    }
  }
  function seasonalGag(look,x,y,t){
    local(x,y,0);
    if(look===1){
      // Windblown maple leaf glued to the thief's nose.
      local(10,-110,.35*sin(4*t));star(0,0,43,'#df4818',7);
      line(0,-13,0,47,'#ffc740',4);c.restore()
    }else{
      // The snowy cap has acquired a second, smaller passenger.
      oval(8,-207,32,23,'#ddefff',ink,3);oval(8,-236,23,22,'#fff',ink,3);
      for(const x of [-1,16])oval(x,-240,3,4,ink);
      path('M8 -236 L39 -230 L8 -226Z','#ef7526');
      line(-15,-215,32,-215,'#f84234',7)
    }
    c.restore()
  }
  // A level name tag stays attached to the moving letter, even during the spin.
  function tag(person,x,y){
    if(!person?.name)return;
    const label=badge(person),w=clamp(58+label.length*26,162,416);
    local(clamp(x,65+w/2,W-65-w/2),y,0);
    box(-w/2,-32,w,64,18,'#102032','#ffcd70',4);
    txt(label,0,0,43,cream,850,'center',w-26);c.restore()
  }
  function passenger(level,kind,t){
    const a=t*[2.45,3.05,4][kind];
    const ox=[-81,1,-182][kind], oy=[-171,-136,-112][kind];
    const dx=[96,205,79][kind],dy=[115,108,90][kind];
    local(ox+dx*sin(a),oy+dy*cos(a),.2*sin(a),kind===1?1.5:1.2);
    if(level===1)sock(0,0,a);
    if(level===2){
      path('M-36 -6 Q-9 13 13 -9 Q36 -19 32 5 Q29 31 -11 25 Q-34 23 -36 -6Z','#ffc32e',ink,4);
      oval(12,-15,19,18,'#ffe456',ink,4);
      oval(20,-18,3.7,4,ink);
      path('M24 -11 L43 -13 Q40 -2 27 -3 Z','#ff6a23',ink,3);
      oval(-10,10,13,7,'#f99929',null,1,-.24)
    }
    if(level===3){
      for(const i of [-1,1]){
        line(12*i,16,22*i,31,ink,7);
        oval(20*i,-23,16,10,'#e94039',ink,4,i*.64)
      }
      oval(0,0,29,29,'#c63231',ink,4);oval(0,0,22,22,cream,ink,3);
      line(0,0,0,-15,ink,5);line(0,0,12,5,ink,5);
      oval(0,0,4,4,'#ee3b31')
    }
    c.restore()
  }
  function plume(x,y,p,n,cloth=false){
    if(p<0||p>=1)return;
    c.save();c.globalAlpha=1-p;
    for(let j=0;j<n;j++){
      const dx=sin(j*5.81)*p*(100+11*(j%9)),dy=210*p*p-(110+(j*47)%175)*p;
      if(j%3===0)star(x+dx,y+dy,5+15*p,j%2?'#fff4b9':'#ffd46f',5);
      else if(j%3===1){
        local(x+dx,y+dy,j+p*10);rect(-10,-4,22,8,cloth?'#f55136':'#ffbe4d');c.restore()
      }else oval(x+dx*1.3,y+dy*.78,9+24*p,7+16*p,'#ffe9ce82')
    }
    c.restore()
  }
  function sparks(x,y,t){
    for(let k=0;k<17;k++){
      const p=(t*2.1+k*.173)%1,dx=(k%2?1:-1)*(32+5*k);
      line(x+dx*p,y+145*p*p-56*p,x+dx*(p+.07),y+145*(p+.07)*(p+.07)-56*p, k%2?'#fff5bc':'#ff7e25',3)
    }
  }
  // All vehicle geometry is anchored to the centre of the actual opening.
  // Paint the back first, then the cargo, then the near edge and the count.
  const colors=[['#ffe29d','#179e9a','#112c43'],['#bcf4ff','#357aff','#172765'],['#ffeca6','#ea3b46','#771832']];
  function progressPaint(s,x,y,w,h){
    if(!s.skin)return;
    const a=colors[s.skin];
    box(x,y,w,h,8,a[1],a[2],4);
    for(let j=0;j<3;j++)line(x+12+j*12,y+5,x+20+j*12,y+h-5,a[0],5);
    star(x+w-20,y+h/2,12,a[0],5)
  }
  function drawBack(s,location,t,kick){
    const x=location.x,lev=s.level,shade=colors[s.skin],lip=rides[lev].rim;
    const speed=location.v*zoom/s.speed;
    c.drawImage(roadShadow,x-250,820,520,50);
    local(x,0);
    if(lev===0){
      const sway=sin(t*2.2)*4-speed*14;
      for(const sign of [-1,1]){
        line(sign*66+sway,630,sign*105,lip+8,ink,10);
        line(sign*66+sway,630,sign*105,lip+8,shade[0],4)
      }
      local(sway,515+sin(t*2)*4,.045*speed);
      c.drawImage(balloon,0,0,410,271,-145,0,290,186);
      if(s.skin){
        path('M0 9 C72 8 85 109 19 171 H-20 C-84 109 -72 8 0 9Z',v(10,160,shade[0],shade[1],shade[2]),shade[2],4);
        star(0,84,32,shade[0],5)
      }
      c.restore();
      // The duck flies alongside the balloon's burner.
      local(129,657,.08,.59);passenger(2,1,t);c.restore()
    }else if(lev===1){
      const y=619+kick;
      c.drawImage(media.truck||sprites.truck,-153,y,468,212);
      if(s.skin){
        box(123,y+10,113,20,8,shade[1],ink,4);
        progressPaint(s,144,y+92,137,43)
      }
      local(-111,778,0,.75);passenger(3,0,t);c.restore()
    }else{
      for(const sign of [-1,1]){
        line(sign*57,651,sign*92,lip+13,ink,18);
        line(sign*57,651,sign*92,lip+13,'#abd2d6',8);
        oval(sign*64,665,9,9,amber,ink,3)
      }
      local(0,606+4*sin(t*3),-.025*speed);
      const n=201+abs(speed)*45+8*sin(t*12);
      halo(-175,0,76,'#ff9b28a1');
      path('M-132 -28 Q-189 -17 -'+n+' 0 Q-184 24 -132 30Z','#ff6a22',ink,3);
      path('M-134 -14 L-184 0 L-134 13Z',cream);
      c.drawImage(rocket,-163,-91,374,180);
      progressPaint(s,-45,-48,78,89);
      local(-35,89,0,.8);passenger(1,2,t);c.restore();
      c.restore()
    }
    const w=rides[lev].radius+29;
    oval(0,lip+kick,w,23,shade[0],ink,7);
    oval(0,lip+kick,s.reach+8,14,'#261930');
    c.restore()
  }
  function cargoSlot(i,n){
    const width=n<=1?0:Math.min(124,(n-1)*51);
    return {x:n===1?0:-width/2+width*i/(n-1),a:n===1?0:.46*(i/(n-1)-.5)}
  }
  function enamel(i,x,y,a,scale){
    local(x,y,a,scale);
    box(-58,-94,116,188,26,'#fff3c8',ink,9);
    letter(i,0,0,0,.88);c.restore()
  }
  function drawCargo(s,x,list,kick,shift){
    const y=rides[s.level].rim+kick;
    for(let j=0;j<list.length;j++){
      const slot=cargoSlot(j,list.length),dest=cargoSlot(j,list.length+1);slot.x=mix(slot.x,dest.x,shift);slot.a=mix(slot.a,dest.a,shift);
      enamel(list[j],x+slot.x,y-24-6*(j%2),slot.a,.45)
    }
  }
  function drawFront(s,x,n,kick){
    const l=s.level,y=rides[l].rim,w=rides[l].radius+29;
    const shade=colors[s.skin],edge=shade[0];
    local(x,y+kick,0,1,1-kick/134);
    if(!l){
      path('M-116 0 L-92 114 Q0 131 92 114 L116 0Z',v(0,120,edge,s.skin?shade[1]:'#c87832',s.skin?shade[2]:'#7a361a'),ink,7);
      for(let j=0;j<4;j++)line(-108+j*4,26+j*23,108-j*4,26+j*23,'#ffde8c9c',5);
      for(const f of [-1,1])line(f*84,13,f*70,117,shade[2],10)
    }else if(l===1){
      box(-119,3,239,84,10,v(3,84,edge,shade[1],shade[2]),ink,5);
      for(const f of [-1,1])star(f*90,48,15,edge,5)
    }else{
      // Open underbelly cage. The grippers close around the captured tiles.
      path('M-97 1 L-79 85 Q0 130 79 85 L97 1Z','#142a41af','#9fcdd6',6);
      for(let j=-2;j<=2;j++){
        line(j*32-19,9,j*26+16,86,'#9fcdd6',4);
        line(j*32+19,9,j*26-16,86,'#9fcdd6',4)
      }
      for(const f of [-1,1]){
        local(0,0,0,f,1);
        path('M100 -12 L110 68 L67 106 L46 96 L86 57 L79 -12Z',v(0,100,'#e9ffff','#599cae','#1e4657'),ink,6);
        oval(98,58,10,10,amber,ink,4);c.restore()
      }
    }
    box(-w-5,-7,2*w+10,19,8,edge,ink,5);
    box(-s.reach,-6,s.reach*2,12,6,mint);
    const cy=l===1?47:61;
    box(-56,cy-37,112,75,21,'#091e30',n?mint:edge,5);
    txt(String(n),0,cy,61,n?mint:cream,950,'center',92);
    c.restore()
  }
  function road(t,s,q,active,display){
    rect(-96,829,2120,94,v(829,94,'#191d2f','#0e1929','#0b1525'));
    line(60,832,1860,832,'#adb0bc77',3);
    for(let j=0;j<count;j++){
      const x=pos(j),lit=active&&q.lane===j;
      if(lit){
        box(x-60,838,120,78,16,'#ffd169');
        for(const sign of [-1,1])line(x+sign*s.reach,821,x+sign*s.reach,775,'#ffdc87',6)
      }
      txt(String(j+1),x,879,lit?53:40,lit?ink:'#d7dcee',800);
      if(j!==count-1)line((x+pos(j+1))/2,858,(x+pos(j+1))/2,899,'#8b9ab95e',3)
    }
    if(active){
      const x=pos(q.lane);
      rect(x-s.reach,461,s.reach*2,367,v(461,367,'#ffce700c','#ffce7040'));
      for(let j=0;j<8;j++){
        const y=474+((t*122+44*j)%352);
        line(x,y,x,y+15,'#fff2b594',5)
      }
      const a=553+9*sin(t*6);
      path('M'+(x-38)+' '+a+' l38 27 38 -27',null,ink,17);
      path('M'+(x-38)+' '+a+' l38 27 38 -27',null,'#ffdd73',10)
    }
    // The driver's pin always shows the actual chosen X, even on a bad aim.
    if(display!=null){
      const x=display;
      path('M'+(x-19)+' 923 l19 -25 19 25Z',mint,ink,4)
    }
  }
  function dropY(q,s,time){
    const u=Math.max(0,(time-q.release)/s.flight);
    return 332+(rides[s.level].rim-46-332)*u*u
  }
  function drawFall(s,q,time,vehicleX){
    if(time<q.release)return;
    const p=clamp((time-q.release)/s.flight),age=time-q.hit;
    const x=mix(pos(q.i),pos(q.lane),smooth(p));
    if(q.ghost>=0&&p<.94){
      const u=clamp(p/.94),atX=pos(q.ghost);
      c.save();c.globalAlpha=.46*(1-smooth((u-.75)*4));
      local(atX,334+u*u*402,sin(p*9)*.14,1-.56*smooth(p));
      letter((q.i+3)%count,0,0,0);
      box(-61,-92,122,184,19,'#728bcf99','#e2faff',7);
      line(-49,-71,49,71,cream,12);line(49,-71,-49,71,cream,12);c.restore();c.restore()
    }
    if(!q.hit||time<q.hit){
      const y=dropY(q,s,time);
      halo(x,y,114,'#ff7a2457');
      const a=.115*sin(p*8)*(1-p),scale=1-.55*smooth(p);
      if(p>.27){
        const k=smooth((p-.27)/.4);
        local(x,y,a,scale);
        c.globalAlpha=k;
        box(-58,-94,116,188,26,'#fff3c8',ink,9);c.restore();
        letter(q.i,x,y,a,scale*(1-.12*k))
      }else letter(q.i,x,y,a,scale);
      tag(q.by,x,Math.min(509,y-127*scale-26));return
    }
    if(q.kind==='save'){
      const slot=cargoSlot(q.cargo.length,q.cargo.length+1);
      const k=smooth(age/.22);
      const hop=age>.13&&age<.42?sin((age-.13)/.29*PI)*24:0;
      const y=rides[s.level].rim+mix(-46,-24-6*(q.cargo.length%2),smooth(age/.13))-hop;
      enamel(q.i,vehicleX+mix(q.dx,slot.x,k),y,k*slot.a,.45);
      plume(vehicleX,rides[s.level].rim,age*1.65,17);
      return
    }
    // The tile rebounds off the road, splits into enamel fragments and fades.
    if(age<.63){
      const u=age/.63,k=q.i<5?1:-1;
      c.save();c.globalAlpha=1-smooth((age-.14)/.36);
      letter(q.i,x+u*75*k,ground-40-91*abs(sin(u*PI*1.7))*exp(-u*1.6),k*u*3,.44-.22*u);
      c.restore();
      for(let j=0;j<12;j++){
        const h=u*(1-u)*(165+57*(j%4));
        local(x+u*183*sin(j*13),ground-12-h,9*u+j);
        rect(-9,-7,21,15,j%3?'#fb5239':'#ffde88');c.restore()
      }
    }
    plume(x,ground-10,age*1.6,26,true)
  }

  // No resampling of the 2272px backdrop in the live loop.
  const view=document.createElement('canvas');
  view.width=W;view.height=H;
  function composeView(){
    const g=view.getContext('2d',{alpha:false});
    g.setTransform(zoom,0,0,zoom,offsetX,offsetY);
    g.drawImage(backdrop,-side,-sky);g.drawImage(awning,100,550)
  }
  let hover=-1,focusLane=-1;
  function scene(t,s){
    const replay=s.mode==='replay',q=s.shot,p=replay?(t-s.since)/s.replayTime:0;
    const film=replay&&q?p<.70?mix(q.release-.16,q.hit,p/.70):q.hit+(p-.70)*3.2:t;
    const i=q?q.i:s.i,mask=q?q.mask:s.mask;
    const active=q&&film<q.land,cut=active&&film<q.release;
    const age=q&&q.hit?film-q.hit:-1,ok=q?.kind==='save';
    const kick=age<0?0:sin(age*26)*exp(-age*7)*cfg.shake;
    const vehicle=replay&&q?replayRide(q,film):at(s.route,t);
    c.drawImage(view,0,0);
    local(offsetX,offsetY,0,zoom);
    if(s.theme)season(s.theme,t);
    for(let j=0;j<10;j++){
      const k=(j*4+Math.floor(t*8))%39;
      c.globalAlpha=.52*(1-abs((t*8)%1-.5));c.drawImage(sparkle,131+41*k,j%2?116:444,100,100)
    }
    c.globalAlpha=1;
    
    for(let j=0;j<count;j++){
      const u=pos(j),target=i===j;
      oval(u,221,8,7,'#753b28');
      if((mask&1<<j)||target&&q&&!cut)continue;
      const tilt=target?(cut?.11*sin(t*14):.035*sin(t*4)):.008*sin(j+t);
      local(u,221,tilt);
      line(0,0,0,45,'#52302d',8);line(1,0,1,36,'#c18b41',3);
      if((target&&cut)||(s.mode==='ready'&&(hover===j||focusLane===j))){
        halo(0,113,170,'#fc3935');box(-58,22,116,179,24,'#ff402a40',amber,6)
      }
      letter(j,0,111,0);
      oval(0,0,9,8,'#ecaf61','#5b2625',3);line(-4,2,4,-2,'#4d3040',3);
      if(target){
        c.drawImage(sparkle,-43,-45,86,86);
        const h=225+sin(t*5)*3;path('M-16 '+h+' l16 -15 16 15Z','#972234')
      }
      c.restore()
    }
    const x=replay?pos(i):raccoonX(s,t),jump=replay?0:sin(PI*clamp((t-s.hop)/.36));
    const bow=s.mode==='ready'?pow(Math.max(0,cos((t-s.began)*tau/cfg.idle)),20):0;
    const y=217+4*sin(t*3)-24*jump+bow*7;
    actor(jump>.25?'run':cut?'saw':'idle',x,y,.025*sin(t*4)-.09*bow,.97,x>960?-1:1,t);
    if(s.theme){
      local(x,y,0,.74);seasonalGag(s.theme,0,0,t);c.restore()
    }
    if(cut){sparks(pos(i),220,t);tag(q.by,pos(i),463)}
    road(t,s,q,!!active,active?(replay?lastTarget(q,film):s.aim):null);
    if(live(s)&&focusLane>=0)box(pos(focusLane)-57,838,114,76,14,null,mint,7);
    drawBack(s,vehicle,t,ok?kick*13:0);
    const old=q?q.cargo:s.cargo,add=ok&&age>=0;
    drawCargo(s,vehicle.x,old,ok?kick*13:0,add?smooth(age/.22):0);
    if(q&&(age<0||add))drawFall(s,q,film,vehicle.x);
    drawFront(s,vehicle.x,old.length+Number(add),ok?kick*13:0);
    if(q&&age>=0&&!ok)drawFall(s,q,film,vehicle.x);
    if(age>=0&&s.mode!=='won'){
      const who=badge(ok?q.saveBy:q.by);
      local(960,330,0,1+.09*kick);
      box(-332,-91,664,who?195:161,39,ink,ok?mint:'#ff927b',8);
      txt(ok?'Caught!':'Missed',0,who?-18:-5,116,ok?mint:'#ff927b',900);
      if(who)txt(who,0,67,45,cream,750,'center',592);
      c.restore()
    }
    c.restore();
    if(replay){
      const headerX=i<6?1505:415;
      box(headerX-260,27,520,80,38,ink,amber,3);
      txt(!q?'WELCOME BACK':ok?'REPLAY  /  SAVE':'REPLAY  /  CRASH',headerX,69,44,cream);
      rect(0,1064,W*clamp(p),10,amber)
    }
  }
  function lastTarget(q,t){
    for(let i=q.tracks.length-1;i>=1;i--)if(q.tracks[i].time<=t)return q.tracks[i].target;
    return null
  }
  function hint(s){
    if(waiting)return 'Loading scores…';
    if(s.mode==='back')return 'You’re back!  +'+s.earned+' points';
    if(s.mode==='replay')return s.shot?'Watch the replay':'Welcome back';
    if(s.mode==='won')return s.final&&s.saves===count?'The Impossible Level beaten!':'Sign cleared!  '+s.saves+' caught';
    if(s.mode==='result')return s.shot.kind==='save'?'Caught!  +10 at the end':'Missed.  Aim for gold';
    if(s.mode==='landing')return 'Out of reach…';
    const n=live(s)?s.shot.lane+1:s.i+1;
    if(live(s)){
      if(!sample)return cfg.cmd.catch+' '+n+'   to park under '+letters[s.i];
      return s.aim===null?'Tap the gold lane  '+n:
        abs(s.aim-pos(s.shot.lane))>s.reach?'Aim for lane '+n+'!':
        abs(at(s.route,now()).x-pos(s.shot.lane))<=s.reach?'Lined up!':'Heading to lane '+n
    }
    return sample?(s.loot?'Tap another letter':'Tap a letter to cut it'):'Type '+cfg.cmd.cut+' '+n+' to cut '+letters[s.i]+'   ·   Then aim for gold'
  }
  function hud(s,t){
    if(s.mode!=='replay'){
      for(const dir of [0,1]){
        const x=dir?1395:34;
        box(x,15,491,65,28,'#07172bf0','#b8c4e644',3);
        txt(dir?'STREAK   '+book.streak+'   /   BEST  '+book.peak:
          s.final?'The Impossible Level':'LV '+(s.level+1)+'   '+rides[s.level].name,x+245,49,43,dir?mint:cream,800,'center',443)
      }
    }
    rect(0,911,W,150,ink);
    if(live(s)){
      const left=clamp((s.shot.land-t)/(s.shot.land-s.since));
      rect(0,910,W*left,11,left<.26?'#fa8266':amber)
    }
    const h=notice||(t<s.receipt&&s.mode==='ready'?'Chat connected  ✓':hint(s));
    txt(h,960,sample?992:971,sample?77:64,notice?cream:amber,850,'center',1820);
    if(!sample){
      const status=cfg.diag?(cfg.bad?'Check command fields':s.hits?'Chat received  ·  '+s.hits:'Waiting for '+cfg.cmd.ping):
        s.saves+' caught  ·  '+s.loot+' cut  /  Best  '+book.record+' caught, '+book.best+' cut'+(s.leaders[0]?'     ★  '+s.leaders[0].join('  ·  '):'')+
        '     '+cfg.cmd.swap+' to switch     '+(storage==='session'?'Session only':'Break '+s.round);
      // Free version only: its own address, 8 seconds a minute, never while a letter is falling or with a message up.
      const site=!live(s)&&!notice&&!cfg.diag&&s.hits&&t%60>52&&window.BRB_GAME?.site;
      if(site)txt('Want this on your stream? It’s free: '+site,960,1041,37,cream,750,'center',1800);
      else txt(status,960,1041,37,'#c4d1e5',650,'center',1800)
    }
  }

  // All shop actions originate in the local overlay or demo. Chat cannot spend.
  let zones=[],drawn=-1,sent=-1;
  function ticket(id,x,y,w,h,title,active=true,sub='',cost=''){
    const accent=active&&id==='next',fill=accent?mint:active?'#204257':'#121e31',col=accent?ink:active?cream:'#a4afbb';
    box(x,y,w,h,24,fill,active?mint:'#394961',3);
    if(sub){
      txt(title,x+34,y+40,39,col,800,'left',w-306);
      txt(sub,x+34,y+89,30,active?mint:'#a8b7c9',600,'left',w-306);
      txt(cost,x+w-29,y+62,36,active?amber:col,800,'right',228)
    }else txt(title,x+w/2,y+h/2,45,col,800,'center',w-32);
    if(active)zones.push({x,y,w,h,id})
  }
  function board(s,t){
    zones=[];
    const shop=!sample&&panel==='shop';
    c.drawImage(backdrop,0,0,W,H);
    rect(0,0,W,H,'#071021d9');
    box(81,53,1758,967,49,'#101d31','#76523e',6);
    box(94,66,1732,941,37,null,'#efb65e',3);
    for(let j=0;j<18;j++)for(const x of [128,1792])lamp(x,106+50*j,8);
    txt(shop?'The garage':s.final&&s.saves===count?'Impossible beaten!':'You’re back!',189,164,91,cream,900,'left',822);
    txt(shop?book.wallet+' pts left':'+'+s.earned+' pts',1728,162,87,mint,900,'right',686);
    txt(shop?'For the next break   /   '+rides[book.ride].name+'   ·   '+Math.round(equipment().speed)+' px/s':
      s.loot+' cut     '+s.saves+' caught     '+(s.loot-s.saves)+' missed     /     Streak '+book.streak+'   ·   Best streak '+book.peak,
      194,260,44,amber,800,'left',1540);
    if(shop){
      items().forEach((item,i)=>ticket(item.id,186+787*(i%2),319+135*Math.floor(i/2),760,119,item.title,item.can,item.sub,item.label))
    }else{
      for(let j=0;j<3;j++){
        const [label,who,n]=s.credits[j],y=330+j*168,starred=!j&&cfg.highlight&&who;
        box(185,y,835,151,24,starred?'#482932':'#192c43',starred?amber:'#274360',4);
        txt((starred?'★  ':'')+label,217,y+40,36,starred?amber:mint,800,'left',471);
        txt(n,987,y+41,35,cream,600,'right',238);
        txt(who||'—',217,y+101,55,cream,850,'left',755)
      }
      txt('All-time thieves',1090,359,46,amber,800,'left',615);
      if(!s.leaders.length)txt('No cuts yet',1090,490,40,cream,650,'left');
      s.leaders.forEach(([who,n],j)=>{
        const y=429+j*58;
        txt(String(j+1),1093,y,36,mint,800,'left');
        txt(who,1150,y,38,cream,750,'left',418);
        txt(String(n),1723,y,38,mint,800,'right',133)
      })
    }
    if(!shop){
      txt('The Impossible Level',1090,734,37,amber,800,'left',633);
      txt(trophy(),1090,788,37,mint,700,'left',627)
    }
    if(!sample){
      ticket(shop?'credits':'shop',186,850,534,99,shop?'Credits':'Shop  ·  '+book.wallet+' pts');
      ticket('next',1229,850,507,99,'Next break');
      txt(notice||(chatOpen?'Type '+cfg.cmd.cut+' to start the next break':
        'Streamer: type '+cfg.cmd.cut+' for the next break   ·   Chat can start it in a moment'),960,977,30,cream,650,'center',1530)
    }else txt('10 points per catch',960,917,59,mint);
  }
  function report(t){
    if(sent===revision)return;
    sent=revision;
    const s=state,q=s.shot;
    const description=notice||hint(s);
    caption.textContent=description;
    screen.setAttribute('aria-label',description+' · '+s.saves+' caught · Use arrows to aim and Enter to tap.');
    screen.dispatchEvent(new CustomEvent('brb:status',{bubbles:true,detail:{
      mode:s.mode,letter:letters[s.i],lane:live(s)?q.lane+1:s.i+1,streak:book.streak,peak:book.peak,trophy:trophy(),tier:s.tier,level:s.level+1,ride:rides[s.level].name,round:s.round,
      speed:s.speed,flight:s.flight,wallet:book.wallet,earned:s.earned,loot:s.loot,saves:s.saves,mask:s.mask,
      best:book.best,record:book.record,total:book.total,caught:book.caught,credits:s.credits,leaders:s.leaders,
      storage,panel,items:s.mode==='back'?items():[],notice,kind:q?.kind||'',description,returning:s.wantsBack,
      nextRide:rides[book.ride].name,nextSpeed:Math.round(equipment().speed),nextFlight:equipment().flight
    }}));
    feedbackView(s.mode==='back')
  }
  function render(t){
    tick(t);
    const s=state;
    c=out;c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;
    if(s.mode==='back'){
      if(drawn!==revision){board(s,t);drawn=revision}
    }else{scene(t,s);hud(s,t)}
    report(t)
  }
  function frame(ms){
    if(!demoPaused&&ms-lastFrame>=1000/60-.6){
      lastFrame=ms-Math.max(0,ms-lastFrame-1000/60)%(1000/60);
      render(now())
    }
    requestAnimationFrame(frame)
  }

  // Only this function performs a feedback request. Never pass event objects,
  // channel data or scores to it. 1.1.1: nothing typed in chat reaches it.
  const smiles=['😍','🙂','😕'],scores=[5,3,1],kinds=['praise','bug','feature-request','other'];
  const done='Thanks, sent!',full='Thanks! Limit reached today.',retry='Couldn’t send. Try again later.';
  const privateInfo='Leave out names, handles and contact details.';
  let editorMode=false,editorBox,formReset,wasEnd=false;
  function privateText(text,identities=[]){
    const line=text.normalize('NFKC').replace(/[\p{Cf}\p{Cc}]/gu,'').toLowerCase();
    if(/[@#]|(?:https?:|www\.|discord\.gg|[a-z0-9-]+\.[a-z]{2,}\b)|(?:\d[\s()+.\-]*){7}|\b(?:my (?:name|handle|email|number|address|login)|contact me|dm me|call me|email me)\b/iu.test(line))return true;
    const tokens=new Set(line.split(/[^\p{L}\p{N}_.-]+/u));
    return [channelName,...identities,...book.players.map(p=>p.name)].some(v=>{
      if(!v||typeof v!=='string')return false;
      const a=v.normalize('NFKC').toLowerCase().replace(/^[@#]/,'');
      return !!a&&(tokens.has(a)||a.length>=4&&line.includes(a))
    })
  }
  async function sendOpinion(role,rating,kind,line,identities=[]){
    const text=line.replace(/\s+/gu,' ').trim();
    if(text.length>280)return 'Keep it to 280 characters.';
    if(privateText(text,identities))return privateInfo;
    if(!scores.includes(rating)||!kinds.includes(kind)||!['viewer','streamer'].includes(role))return retry;
    const message='[BRB r6 '+role+' '+(sample?'demo':'widget')+'] '+(text||'no comment');
    let timer;
    try{
      const abort=new AbortController();
      timer=setTimeout(()=>abort.abort(),8500);
      const r=await fetch(FEEDBACK_URL,{method:'POST',mode:'cors',credentials:'omit',redirect:'error',
        referrerPolicy:'no-referrer',headers:{'Content-Type':'application/json'},signal:abort.signal,
        body:JSON.stringify({product:'other',kind,rating,message,page:'brb-r6'})});
      return r.status>=200&&r.status<300?done:r.status===429?full:retry
    }catch(_){return retry}
    finally{if(timer)clearTimeout(timer)}
  }
  function addEl(parent,tag,text,css){
    const el=document.createElement(tag);
    if(text)el.textContent=text;
    if(css)el.style.cssText=css;
    parent.appendChild(el);return el
  }
  function opinionForm(root,host){
    const f=addEl(root,'form','', 'display:flex;align-items:center;flex-wrap:wrap;gap:8px;color:#fff2cf;font:600 15px/1.3 system-ui,sans-serif');
    const normal='min-height:44px;border:1px solid #52637c;border-radius:12px;padding:8px 12px;color:#fff6d9;background:#16283e;font:inherit;box-sizing:border-box;';
    const button=(p,name,css='')=>{
      const b=addEl(p,'button',name,normal+'cursor:pointer;'+css);
      b.type='button';return b
    };
    const row=addEl(f,'div','','display:flex;gap:6px;flex-wrap:wrap;align-items:center');
    let role=host?'streamer':'viewer',rating=null;
    function choose(list,choice){
      list.forEach(b=>{
        const active=b===choice;
        b.setAttribute('aria-pressed',String(active));
        b.style.background=active?'#9af9db':'#16283e';b.style.color=active?'#081927':'#fff6d9'
      })
    }
    const faces=smiles.map((s,i)=>{
      const b=button(row,s,'font-size:24px;line-height:1');
      b.setAttribute('aria-label',['Loved it, 5','Okay, 3','Needs work, 1'][i]);
      b.onclick=()=>{rating=scores[i];choose(faces,b);status.textContent=''};return b
    });
    if(!host){
      const roles=addEl(f,'div','','display:flex;gap:5px');
      const buttons=['Viewer','Streamer'].map(x=>{
        const b=button(roles,x);
        b.onclick=()=>{role=x.toLowerCase();choose(buttons,b)};return b
      });
      choose(buttons,buttons[0])
    }
    const kind=addEl(f,'select','',normal+'max-width:100%');
    kind.setAttribute('aria-label','Feedback type');
    ['Auto','Praise','Bug','Feature request','Other'].forEach((s,i)=>{addEl(kind,'option',s).value=kinds[i-1]||''});
    const input=addEl(f,'input','',normal+'flex:1 1 240px;min-width:0;width:100%;font-size:16px;');
    input.type='text';input.maxLength=280;input.autocomplete='off';input.placeholder='One line, optional';
    input.setAttribute('aria-label','Optional feedback, 280 characters maximum');
    const send=button(f,'Send','background:#ffd684;color:#0b192b;font-weight:800');
    send.type='submit';
    const status=addEl(f,'span','','color:#9af9db');
    status.setAttribute('role','status');
    addEl(f,'small','No names or contact details. Only feedback goes to Rentley.','flex-basis:100%;font-size:13px;color:#c0c9d5');
    let counter=0;
    formReset=()=>{counter++;send.disabled=false;input.value='';rating=null;kind.value='';choose(faces,null);status.textContent=''};
    f.onsubmit=async e=>{
      e.preventDefault();
      if(state.mode!=='back'||host&&!editorMode||send.disabled)return;
      if(!rating){status.textContent='Pick a face first.';return}
      const id=++counter;
      send.disabled=true;status.textContent='Sending…';
      const answer=await sendOpinion(role,rating,kind.value||(rating===5?'praise':'other'),input.value);
      if(id!==counter)return;
      status.textContent=answer;
      if(answer===done)input.value='';
      send.disabled=answer===done||answer===full
    }
  }
  function feedbackView(end){
    if(wasEnd&&!end)formReset?.();
    wasEnd=end;
    if(sample)return;
    // Only the editor gets a link and a composer. Never project a draft on stream.
    if(editorBox)editorBox.hidden=!end||!editorMode;
    if(!end||!editorMode||editorBox)return;
    editorBox=addEl(document.body,'div','','position:fixed;bottom:9%;left:50%;transform:translateX(-50%);max-width:90%;width:max-content;text-align:center;z-index:1000;background:#0a192c;padding:12px;border-radius:14px;max-height:74vh;overflow:auto');
    // 1.1.1: editor only. Using the feedback box keeps the results up, like any streamer click.
    for(const kind of ['click','input'])editorBox.addEventListener(kind,()=>{
      if(state.mode!=='back'||!editorMode)return;
      chatFrom=now()+resultsHold;chatOpen=false;notice='';messageUntil=0;revision++
    });
    const link=addEl(editorBox,'a','Streamer feedback','font:700 clamp(14px,1.7vw,32px) system-ui;color:#9af9db');
    link.href='#brb-streamer';
    const body=addEl(editorBox,'div','','width:min(640px,77vw);padding:12px');
    body.hidden=true;opinionForm(body,true);
    link.onclick=e=>{e.preventDefault();body.hidden=!body.hidden;link.textContent=body.hidden?'Streamer feedback':'Close feedback'}
  }

  function hit(e){
    const r=screen.getBoundingClientRect(),z=Math.min(r.width/W,r.height/H);
    if(!z)return null;
    const u=(e.clientX-r.left-r.width/2)/z+W/2,v=(e.clientY-r.top-r.height/2)/z+H/2;
    if(u<0||u>W||v<0||v>H||waiting)return null;
    const s=state;
    if(s.mode==='back')return sample?null:zones.find(b=>u>=b.x&&u<=b.x+b.w&&v>=b.y&&v<=b.y+b.h);
    const x=toWorld(u),y=(v-offsetY)/zoom;
    if(live(s)&&y>=484&&y<=942)return {x};
    if(s.mode==='ready'&&y>=192&&y<=470){
      let i=0;
      for(let j=1;j<count;j++)if(abs(pos(j)-x)<abs(pos(i)-x))i=j;
      if(abs(pos(i)-x)<91&&!(s.mask&1<<i))return {i}
    }
    return null
  }
  screen.addEventListener('pointermove',e=>{
    const b=hit(e);hover=b?.i??-1;
    screen.style.cursor=b?'pointer':'default'
  });
  screen.addEventListener('pointerleave',()=>{hover=-1});
  screen.addEventListener('blur',()=>{focusLane=-1});
  screen.addEventListener('pointerdown',e=>{
    if(demoPaused||e.isPrimary===false||e.button>0)return;
    const t=now();tick(t);
    const b=hit(e);if(!b)return;
    e.preventDefault?.();screen.focus?.({preventScroll:true});
    focusLane=-1;hover=-1;
    if(volume)sound(volume*100);
    if(b.id)endAction(b.id,t);
    else if(b.i!=null)cut(b.i,hostClicks(),t);
    else drive(b.x,hostClicks(),t)
  });
  screen.addEventListener('keydown',e=>{
    const s=state;
    if(waiting||demoPaused||e.repeat)return;
    const t=now();tick(t);
    if(s.mode==='back'&&!sample){
      if(e.key==='Tab'||e.key==='Escape')return;
      const op=e.key.toLowerCase();
      if(op==='n')endAction('next',t);
      if(op==='g')endAction(panel==='credits'?'shop':'credits',t);
      if(panel==='shop'&&/^[1-8]$/.test(op))endAction(items()[Number(op)-1].id,t);
      return
    }
    if(!live(s)&&s.mode!=='ready')return;
    if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
      e.preventDefault();focusLane=((focusLane<0?s.i:focusLane)+(e.key==='ArrowRight'?1:-1)+count)%count
    }else if(e.key==='Enter'||e.key===' '){
      e.preventDefault();
      const i=focusLane<0?s.i:focusLane;
      if(live(s))drive(pos(i),hostClicks(),t);else cut(i,hostClicks(),t);
      focusLane=-1
    }
  });
  function load(f,detail){
    editorMode=!sample&&detail?.isEditorMode===true;
    configure(f);loadMedia(f);readBook(detail)
  }
  window.addEventListener('onWidgetLoad',e=>{
    channelName=room(e.detail?.channel);load(e.detail?.fieldData||{},e.detail)
  });
  window.addEventListener('onEventReceived',e=>{
    const detail=e.detail||{},ev=detail.event||{},t=now();
    if(detail.listener==='kvstore:update')return;
    if(detail.listener==='delete-message'||detail.listener==='delete-messages'){
      withdraw(ev,detail.listener==='delete-messages');return
    }
    tick(t);
    if(detail.listener==='message')onMessage(ev.data||ev,t);
    if(detail.listener==='widget-button'){
      if(ev.field==='replayNow')returnHost(t);
      if(ev.field==='newBreak')endAction('next',t)
    }
  });
  window.addEventListener('keydown',e=>{
    if(e.repeat||e.altKey||e.ctrlKey||e.metaKey||e.target?.matches?.('input,textarea,select,button,[contenteditable]'))return;
    if(e.key.toLowerCase()===cfg.key){e.preventDefault();returnHost(now())}
  });
  if(sample){
    const root=document.getElementById('brb-feedback');
    if(root)opinionForm(root,false);
    screen.addEventListener('brb:control',e=>{
      const op=e.detail;
      if(op==='sound'){sound(volume?0:35);return}
      if(op==='pause'&&!demoPaused){demoPaused=performance.now();audio.music?.pause();return}
      if(op==='resume'&&demoPaused){offset+=(performance.now()-demoPaused)/1000;demoPaused=0;sound(volume*100);return}
      if(demoPaused)return;
      const t=now();tick(t);
      if(op==='return')returnHost(t);else endAction(op,t)
    })
  }
  load({});render(now());requestAnimationFrame(frame)

  }
  if(document.readyState==='loading'&&document.currentScript?.hasAttribute('data-demo'))document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
