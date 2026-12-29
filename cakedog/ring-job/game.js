/* The Ring Job • original hand-inked character animation.
   Each entry point draws in local coordinates about a ground contact point.
   Only reusable, static Path2D objects are cached. */
window.Cast = (() => {
  'use strict';
  const ink = '#222134', white = '#fffcf1', gold = '#ffc641', peach = '#ff8750',
    ruby = '#ed3043', red = '#ae2040', teal = '#43dfd0', blue = '#385878',
    night = '#24283e', fur = '#ffb737', tan = '#db681d', blush = '#ff8a6e',
    cream = '#ffebae', dark = '#131a2e', silk = '#bdd4e0', paths = new Map();
  const {sin, cos, abs, PI} = Math, tau = PI * 2;
  let g;
  function stage(c,x,y,k=1) {
    g=c; g.save(); g.translate(x,y); g.scale(k,k);
    g.lineJoin='round'; g.lineCap='round';
  }
  function end() {g.restore()}
  function at(x,y,a=0,w=1,h=1){
    g.save(); g.translate(x,y); if(a)g.rotate(a); if(w!==1||h!==1)g.scale(w,h);
  }
  function shape(d) {
    let p = paths.get(d);
    if(!p) paths.set(d,p=new Path2D(d));
    return p;
  }
  function p(d,color,b=0,stroke=ink){
    let path=shape(d);
    if(color){g.fillStyle=color;g.fill(path)}
    if(b){g.strokeStyle=stroke;g.lineWidth=b;g.stroke(path)}
  }
  function line(d,color=ink,b=1.5){p(d,null,b,color)}
  function oval(x,y,rx,ry,color,b=0,stroke=ink,a=0){
    g.beginPath();g.ellipse(x,y,rx,ry,a,0,tau);
    if(color){g.fillStyle=color;g.fill()}
    if(b){g.strokeStyle=stroke;g.lineWidth=b;g.stroke()}
  }
  function dot(x,y,r,f,b=0,s=ink){oval(x,y,r,r,f,b,s)}
  function shadow(x,y,rx,ry,soft=false){
    oval(x,y,rx,ry,soft?'#201b4136':'#25173148');
    if(!soft)oval(x+1,y,rx*.69,ry*.72,'#3610322c');
  }
  function sparkle(x,y,s,f=white){
    at(x,y,0,s,s);p('M0 -1 Q.12 -.11 .8 0 Q.12 .1 0 1 Q-.13 .1 -.8 0 Q-.12 -.13 0 -1Z',f);end();
  }
  function daze(t,w,y) {
    oval(0,y,w,w*.23,null,1.2,'#fff3bf');
    for(let i=0;i<3;i++){
      let q=t*5+i*tau/3;
      at(w*sin(q),y+w*.24*cos(q),q*1.4,.93,.93);
      p('M0 -5 L1.6 -2 L4.9 -1.5 L2.5 1 L3.2 4.1 L0 2.8 L-3.1 4.1 L-2.5 1 L-4.9 -1.5 L-1.6 -2Z',gold,1);
      end();
    }
  }
  function eye(x,y,blink=false,k=1){
    at(x,y,0,k,k);
    if(blink)line('M-2.9 0 Q0 -3.3 2.6 0',ink,2);
    else {
      oval(0,0,3.35,4.5,white,1.2);
      oval(.75,.05,2.6,3.84,dark);
      dot(1.5,-1.55,1.08,white);
    }
    end();
  }
  // Golden retriever. Staggered diagonal paws and an independent head,
  // silk, ear and tail cycle keep the silhouette alive at walking speed.
  function paw(x,y,arc,stretch,far) {
    at(x,y,arc,1,stretch);
    p('M-3 -1 C-5 2 -3 8 -3 11 Q-3 15 2 14 L5 14 C9 14 7 9 3 9 L2 0Z',far?'#d47a25':fur,1.9);
    p('M-2.1 9 Q-.2 11 2.9 9.8 Q6.5 10.2 6.4 12.3 Q5.5 13.6 -.1 13 Q-2.3 13 -2.1 9',far?'#e5a656':cream);
    line('M3.6 11.9 l.5 1.7','#77331a',.9);end();
  }
  function plume(a){
    at(-15,-5,a);
    p('M0 1 Q-11 -1 -14 -9 L-15 -6 Q-21 -13 -16 -21 Q-16 -17 -12 -16 L-12 -19 Q-5 -16 -6 -11 Q-4 -6 1 -7Z',fur,2);
    p('M-16 -18 Q-15 -15 -11 -14 L-11 -17 Q-7 -15 -7 -11 L-11 -12 L-11 -9 L-13 -12 L-15 -10 Q-17 -14 -16 -18',cream);
    p('M-12 -9 Q-6 -3 0 -5 L-1 -1 Q-9 -2 -12 -9',tan);end();
  }
  const silks=[[ruby,red,'#ff9673'],['#26d6c5','#0e717d','#a5fff0'],['#9871fa','#573b9b','#ffbaff']];
  function scarf(t,s,skin) {
    let [f,d,l]=silks[skin] || silks[0];
    at(1,-10,-.05+.1*sin(t*10));
    at(0,0,.1+.22*s);
    p('M2 0 C-5 3 -10 -4 -20 1 L-16 3 L-20 6 C-13 4 -8 10 0 6Z',d,1.55);end();
    at(-1,0,.15*sin(12*t)*s);
    p('M3 0 C-6 1 -12 -9 -24 -5 L-20 -1 L-23 2 Q-16 -1 -10 3 Q-4 7 1 4Z',f,1.7);
    line('M-20 -4 Q-15 -5 -11 -3',l,1.25);end();
    p('M-1 -3 L17 0 L15 14 L9 10 L8 7 Q2 6 -3 2Z',f,1.9);
    p('M4 2 L14 4 L14 11 L11 5Z',d);
    dot(-.4,1,3.5,f,1.4);
    line('M-2 1 L-1 -.5',l,1.2);end();
  }
  function flop(x,y,a,mirror=1){
    at(x,y,a,mirror,1);
    p('M3 -3 C-3 -7 -9 -5 -12 3 Q-14 8 -17 7 C-17 12 -13 16 -9 16 Q-1 16 1 8 L0 10 Q4 4 3 -3Z','#d9731d',1.9);
    p('M1 -2 Q-4 -6 -9 1 Q-11 6 -14 8 Q-9 12 -4 8 Q-1 5 1 -2','#ff9d24');
    line('M-8 2 Q-6 -2 -3 -2','#ffcc65',1.5);end();
  }
  function tongue(t,s){
    at(0,0,.09*sin(t*9),1,.94+.1*sin(t*13)+s*.19);
    p('M-4 -2 Q-3 0 -4 3 C-5 10 4 9 4 4 L4 -2Z','#ff6381',1.5);
    line('M0 0 L-.5 4','#b8284b',1.1);end();
  }
  function nose(x,y){
    at(x,y);
    p('M-4 -1 Q-4 -4 0 -4 Q4 -4 4 -2 Q4 1 1 3 Q-3 3 -4 -1Z',dark,.9);
    oval(-1.1,-2,1.64,.82,'#8591ac',0,ink,-.23);end();
  }
  function profile(t,s,b,blink){
    p('M-14 1 C-15 -11 -4 -15 1 -14 L0 -16 Q6 -15 8 -12 Q14 -10 15 -2 Q23 -3 23 2 Q22 9 17 9 Q13 15 6 14 L-4 12 L-13 6Z',fur,2.15);
    p('M-10 1 Q-3 -4 5 1 Q9 3 14 -1 Q22 -1 22 2 Q21 8 16 8 Q13 14 6 13 L-4 11Z',cream);
    p('M-4 -11 Q1 -15 8 -11 Q2 -11 -2 -7Z','#ffda73');
    p('M0 4 Q7 8 16 6 Q14 14 7 12 Q2 11 0 4Z',ink,1.3);
    at(9,10,-.1+.17*s);tongue(t,s);end();
    eye(8,-4,blink,1.05);line('M4 -10 Q6 -12 8 -10','#9d451b',1.4);
    oval(.8,1,2.5,1.6,blush);
    line('M-1 4 Q1 3 2 4 M16 6 Q18 7 19 5');
    nose(20,0);dot(12,2,.72,'#b77933');dot(14.5,3,.65,'#b77933');
    flop(-8,-8,.09+.67*s+.22*b);
  }
  function facing(t,s,b,blink,away){
    let flap=.24+.49*s+.18*b;
    if(!away){flop(-9,-6,flap);flop(9,-6,-flap,-1)}
    p('M-14 0 Q-15 -11 -5 -13 L-7 -16 Q-1 -16 2 -13 L3 -15 Q7 -14 8 -11 Q15 -8 14 1 L16 4 L14 4 Q14 13 1 13 Q-13 14 -14 5 L-16 5Z',fur,2.1);
    if(away){
      p('M-9 3 Q-4 10 0 6 Q4 11 10 3 L11 9 Q4 15 -9 10Z',tan);
      line('M-5 -10 Q-1 -12 2 -10','#ffdb71',2.4);
      flop(-10,-6,flap*.6);flop(10,-6,-flap*.6,-1);return;
    }
    eye(-7,-2,blink,.95);eye(7,-2,blink,.95);
    line('M-10 -8 L-7 -9 M6 -9 L9 -8','#8e471e',1.3);
    oval(0,6,11.5,7,cream);oval(0,8,6,4,ink);
    at(0,9);tongue(t,s);end();
    p('M-9 6 Q-6 10 0 6 Q6 10 9 6 L8 3 L-8 3Z',cream);line('M-9 6 Q-6 10 0 6 Q6 10 9 6');
    nose(0,3);
  }
  function vertical(t,s,b,blink,away,skin) {
    let [f,d,l]=silks[skin]||silks[0];
    // Straight up or down, the legs run in foreshortening.
    if(!away) {
      at(28,-12,.02);plume(.89+.38*sin(t*8));end();
    }
    for(let side of [-1,1]){
      at(0,0,0,side,1);
      paw(8,-4-.5*b*side,-.065+.04*b*side,.95+.27*b*side,true);
      paw(7,1+b*side,-.09,1-.23*b*side,false);
      end();
    }
    p('M-11 -19 C-15 -15 -20 -2 -13 4 Q-9 8 0 5 Q8 8 13 4 C20 -2 15 -15 11 -19Z',fur,2);
    if(away) {
      at(0,-22+sin(t*5)*.65+b*.4,.04*b);facing(t,s,b,blink,true);end();
      p('M-12 -15 Q0 -9 12 -15 L14 -9 Q0 -3 -14 -9Z',f,1.8);
      line('M-9 -12 Q-1 -9 8 -12',l,1.3);
      at(10,-11,-.5+.18*sin(t*10));
      p('M0 2 Q7 0 13 6 L10 7 L12 10 Q6 6 0 7Z',d,1.5);
      p('M-1 0 Q8 -4 15 1 L11 2 L14 5 Q7 3 0 5Z',f,1.5);
      dot(.5,2,3,f,1.3);end();
      line('M-11 0 Q-8 3 -5 2 M6 2 Q9 3 11 0','#e47e19',1.5);
      at(0,-2,-.21+.68*sin(t*8)+.16*b);
      p('M-3 3 Q-13 -4 -8 -14 Q-8 -11 -6 -10 Q-8 -17 1 -20 Q0 -17 3 -14 L4 -16 Q11 -10 4 0 Q2 5 -3 3Z',fur,1.9);
      p('M-5 -8 Q-6 -15 -1 -17 Q0 -14 3 -12 L4 -13 Q7 -10 5 -6 L1 -10 L0 -7 L-2 -10Z',cream);
      line('M-5 -6 Q-6 -3 -3 0','#d76923',1.4);end();
    } else {
      p('M-10 -8 Q-12 3 -5 5 L-5 3 L-1 7 L2 4 L3 6 Q10 3 11 -7Z',cream);
      at(0,3,.045*b);
      p('M-12 -14 L-8 -5 L1 0 L11 -7 L12 -14Z',f,1.75);
      p('M-10 -10 L-8 -6 L0 -2 L7 -8Z',d);
      dot(2,-1,2.7,gold,1.3);end();
      at(0,-17+sin(t*4)*.72+b*.4,.043*b);
      facing(t,s,b,blink,false);end();
    }
  }
  function dog(c,x,y,t,dx,dy,speed,skin=0) {
    let s=Math.min(1,speed/200), q=t*18.5, b=sin(q)*s, v=abs(dy)>.78, away=v&&dy<0;
    let blink=(t%3.8)>3.69, hop=(b*b*4.6+Math.max(0,speed-245)*.01);
    stage(c,x,y,.96);
    shadow(0,0,24-hop*.48,5.6);
    at(0,-15-hop,0,!v&&dx<0?-1:1,1);
    if(v){vertical(t,s,b,blink,away,skin);end();end();return}
    plume(.27+.46*sin(t*9)+b*.23);
    paw(-12,-3,-b*.95+.1,1-.17*s,true);paw(7,-3,b*.73,.99-.12*s,true);
    paw(-16,.5,b*.74+.1,1,false);paw(4,1,-b*.96-.05,1,false);
    p('M-21 -1 C-25 -11 -14 -14 -7 -11 L1 -11 L11 -17 Q26 -4 12 2 Q7 8 -7 3 L-9 1 Q-9 6 -15 6',fur,2.1);
    p('M-13 -2 Q-5 0 3 -3 L8 1 Q3 5 -7 2 L-10 0Z',tan);
    p('M5 -11 Q21 -11 16 -1 L13 3 L12 1 L11 5 L8 3 L7 6 L3 1Z',cream);
    line('M-18 -6 Q-15 -10 -10 -9','#ffda72',2.1);
    scarf(t,s,skin);
    at(12,-16+sin(t*4)*.8+cos(2*q)*s,-.04+.05*b+.23*dy,1,1+.03*b);
    profile(t,s,b,blink);
    end();end();end();
  }

  function rose(x,y,k) {
    at(x,y,0,k,k);
    p('M-2 0 L-9 -3 Q-9 2 -2 2 M2 0 L8 -5 Q9 1 2 2','#39aa80',1.1);
    dot(0,0,4.3,ruby,1.15,'#952443');dot(.3,-.5,2.6,'#ff91a6');
    line('M-2 1 Q0 2 1 0 L0 -1','#db244e',1.3);
    end();
  }
  function couple(){
    // Sugar figurines, bow tie and a veil.
    p('M0 0 L5 -12 Q10 -13 12 -3 L15 -1 L9 0Z',silk,1.15);
    p('M-8 1 L-9 -9 L-4 -11 L-1 -9 L-1 1Z',night,1.2);
    p('M-6 -9 L-2 -9 L-4 -4Z',white);
    p('M1 -10 L7 -10 L9 -6 L11 1 L-1 1Z',white,1.3);
    dot(4,-12,3.8,'#c17650',1.3);dot(7,-14,2.35,night,1);
    p('M2 -16 Q8 -17 7 -11 L5 -11Z',ink);
    dot(-4,-12,3.7,'#ffca99',1.2);
    p('M-9 -14 L-8 -18 L-2 -18 L-1 -14 L1 -13 L-10 -13Z',ink);
    rose(1,-6,.66);
  }
  function tier(r,damaged,i){
    at(0,0,0,r/24,1);
    p('M-24 -11 L24 -11 L24 -2 Q24 3 0 3 Q-24 3 -24 -2Z','#ffccbe',1.8);
    p('M-23 -8 L23 -8 L23 -3 Q-9 1 -23 -3Z',white);
    p('M14 -7 L23 -8 L23 -2 Q21 .8 12 .9Z','#ef9b9f');
    p('M-24 -6 C-28 -7 -27 -12 -22 -13 Q0 -16 22 -13 C28 -12 27 -6 23 -6 Q19 -1 14 -5 Q8 -1 4 -5 Q0 -1 -5 -5 Q-11 -1 -15 -5 Q-21 -2 -24 -6Z',white,1.4);
    oval(0,-11.6,23,2.5,'#ffefd9');
    p('M-24 -4 Q-1 0 24 -4 L24 -1 Q3 3 -24 -1Z','#f14b70');
    line('M-19 -3 L-10 -2','#ffdf8d',1.1);
    if(damaged){
      p('M5 -13 L-3 -7 L7 -7 L2 0 L15 -8 L4 -8 L11 -13Z','#bd5941');
      dot(-17,-6,2.1,'#f5aa65');
    }
    end();
    if(!damaged){
      let off=i%2===0?-1:1;
      rose(off*r*.55,-5,.95-i*.073);
      if(i===0)rose(12,-4,.83);
    }
  }
  function cart(c,x,y,t,vx,vy,hp) {
    const s=Math.min(1,Math.hypot(vx,vy)/215), wobble=sin(t*8)*s+.2*sin(t*3);
    stage(c,x,y);
    shadow(0,0,27,5);
    for(let i of [-17,17]){
      at(i,-4.5,t*15*s);
      dot(0,0,5,night,1.6);dot(0,0,3,'#daa047');
      line('M0 -2 L0 2 M-2 0 L2 0','#fff0b5',1.1);end();
    }
    at(0,-12+.65*s*sin(26*t),.025*wobble);
    p('M-27 -4 Q-31 -4 -29 0 L-25 5 Q0 10 25 5 L29 0 Q31 -4 27 -4Z','#da7021',2.2);
    p('M-27 -1 Q-3 4 27 -1 L25 3 Q1 8 -25 3Z',gold);
    oval(0,-3,27,4,'#fff29d',1.6);dot(0,4,1.6,white);
    let lean=Math.max(-.06, Math.min(.06,-vx*.00026));
    g.translate(0,-3);
    for(let i=0;i<4;i++){
      let broken=hp<.34&&i===2||hp<.67&&i===1;
      g.rotate(lean*.75+wobble*.025+(broken?.085:0));
      tier(24-i*4.25,broken,i);
      g.translate(0,-10.5);
    }
    g.rotate(.14*sin(t*6)*s);
    couple();
    end();
    if(hp>.66) sparkle(-20,-38,2.3+2*sin(t*4));
    end();
  }

  // Ring and faceted stone. The foreground lower hoop catches the light.
  function jewel(){
    p('M-8 -10 L-4 -15 L4 -15 L8 -10 L0 -2Z','#1cc1d3',1.9);
    p('M-7 -10 L-3 -14 L3 -14 L7 -10Z','#b8fff4');
    p('M-3 -10 L0 -14 L4 -10 L0 -4Z','#64f3f2');
    line('M-7 -10 L7 -10 M-3 -10 L0 -14 L4 -10 L0 -4','#fffefd',1.05);
  }
  function ring() {
    oval(0,4,10,10.6,null,7.5,ink);
    oval(0,4,10,10.6,null,4.6,'#f18821');
    oval(-.2,3.3,10,10.2,null,3.2,gold);
    line('M-10 3 Q-10 -3 -6 -5 M0 14 Q4 14 6 12',white,2.1);
    jewel();
  }
  function wing(t,k,far){
    at(0,0,t,.96*k,k);
    p('M-3 2 Q-21 2 -31 -26 C-29 -25 -25 -22 -23 -22 Q-25 -24 -25 -27 L-19 -24 L-18 -28 Q-15 -23 -13 -22 L-12 -25 Q-9 -20 -7 -18 L-6 -20 Q0 -16 3 -3Z',far?'#32314b':dark,2);
    p('M-25 -19 Q-14 -9 -4 -13 Q3 -6 -3 0 Q-14 -1 -25 -19',far?blue:'#116f84');
    if(!far){
      p('M-18 -12 Q-10 -9 -5 -13 Q-11 -6 -14 -9 Q-3 -5 -2 -10 Q1 -7 1 -5 Q-7 -1 -18 -12',teal);
      line('M-26 -21 L-17 -14 M-20 -21 L-13 -15',blue,1.3);
      p('M-10 -3 Q-3 -7 -4 -12 Q3 -9 3 -4 Q0 2 -10 -3Z',white);
    }
    end();
  }
  function bird(c,x,y,t,dir,boss,stun) {
    let k=boss?1.6:.94, q=t*12, b=sin(q), hop=stun?0:7+sin(t*4)*3.7+b*1.4;
    stage(c,x,y,k);
    shadow(0,0,17-hop*.25,4.4,true);
    at(0,-19-hop,stun?.19:.048*b,dir<0?-1:1,1);
    at(-6,3,.12*sin(t*6));
    p('M-3 -6 L-31 6 Q-29 9 -24 9 L-30 12 Q-14 14 0 5Z','#135a74',2);
    line('M-23 5 L-8 1',teal,1.3);end();
    at(4,-6,0,-1,1);
    wing(stun?-.9:.42*b+.54,.74,true);end();
    line('M-8 5 L-10 14 L-13 14 M-2 6 L-1 13 L-4 14',ink,2.9);
    p('M-15 2 Q-15 -3 -6 -10 C-3 -28 21 -25 22 -10 L21 -6 L18 -1 Q16 10 2 12 Q-8 13 -15 2Z',night,2.2);
    p('M-11 5 Q1 -5 9 -5 L17 -2 Q14 10 2 11 Q-6 11 -11 5Z',white);
    p('M-2 -5 L6 8 L8 -4Z',blue);
    p('M-5 -12 Q0 -23 15 -20 Q4 -20 2 -14Z','#20607e');
    p('M4 -7 Q12 -6 17 -2 Q9 1 4 -7Z',white);
    at(16,-7,.14*sin(t*7),.55,.55);
    g.translate(12,20);ring();end();
    p('M17 -10 Q25 -11 30 -6 L18 -5 L23 -3 L17 -2Z','#ffac29',1.65);
    if(stun)line('M10 -15 L16 -9 M16 -15 L10 -9',white,1.9);
    else {
      p('M6 -16 Q13 -14 17 -11 Q16 -6 11 -8 Q7 -9 6 -16Z',white);
      dot(13,-11,2.4,dark);dot(13.8,-11.8,.75,white);
      line('M6 -16 L17 -12',dark,1.65);
    }
    at(7,-20,.21-.05*b);
    p('M-7 -1 L-9 -11 L7 -11 L6 -1Z',night,1.9);
    p('M-7 -6 L6 -6 L6 -2 L-7 -2Z',ruby);
    line('M-11 -1 L10 -1',ink,3);
    line('M-6 -9 L-3 -9',blue,1.3);end();
    at(-6,0);wing(stun?-1.18:.97*b+.1,.84,false);end();
    p('M9 0 L4 -2 L4 5 L9 3 L14 5 L14 -2Z',ruby,1.3);
    dot(9,1,1.8,peach,1.2);
    end();
    if(stun)daze(t,15,-55);
    end();
  }
  function shoe(x,a){
    at(x,0,a);
    p('M-4 0 L-3 18 Q1 21 5 18 L4 0Z',blue,2);
    p('M-4 16 L4 16 Q12 17 10 21 L-3 21Z',ink,1);
    line('M4 17 L7 18','#9aa9b9',1.3);
    end();
  }
  function guard(c,x,y,t,dir,stun) {
    let stride=stun?0:sin(11*t), bounce=stride*stride*2.5;
    stage(c,x,y);
    shadow(1,0,18,4.7);
    at(0,-22-bounce,stun?.13:-.04,dir<0?-1:1,1);
    shoe(-5,.5*stride); shoe(4,-.5*stride);
    p('M-9 -23 Q-15 -21 -18 -8 L-14 -1 L-5 -5Z',white,2);
    at(-14,-3,.13*stride);
    p('M0 -3 Q6 -6 9 -4 Q13 0 6 2 L8 12 L-2 16Z',silk,1.65);
    p('M0 1 L3 10 L1 13Z',white);
    dot(-1,-3,3.7,'#e99167',1.5);
    end();
    p('M-10 -25 Q-3 -30 7 -26 Q16 -21 13 0 Q3 5 -11 2Z',white,2);
    p('M-9 -18 L-8 1 L12 0 L12 -4 L-3 -5Z',silk);
    p('M-10 -2 L13 -4 L13 1 L-10 3Z',red,1.2);
    p('M-7 -26 L2 -9 L7 -25Z',blue,1.2);
    dot(4,-8,1.2,ink);dot(-1,-8,1.2,ink);
    p('M6 -18 Q8 -24 15 -20 L20 -26 L26 -24 Q26 -8 17 -9 Q12 -8 6 -15Z',white,2);
    dot(23,-26,4.7,'#e99167',1.6);
    at(25,-29,stun?.29:.058*stride,.93,1);
    for(let i=0;i<4;i++){
      at(0,-3*i);
      p('M-11 -3 Q0 -5 11 -3 L8 0 L-8 0Z',white,1.3);end();
    }
    oval(0,-12,10,1.35,silk,1.2);end();

    at(0,-37,.04*stride);
    p('M-10 -5 Q-9 -15 4 -13 Q13 -12 13 -3 L12 6 Q12 14 1 13 Q-10 12 -10 3Z','#f5ab70',2);
    p('M-10 5 Q-10 11 -1 12 Q10 14 12 6 Q7 12 -10 5Z','#b15945');
    p('M-9 3 C-17 -4 -13 -15 -8 -15 Q-9 -20 0 -18 C6 -22 16 -17 15 -12 Q15 -7 5 -9 L-4 -12 Q-2 -7 -5 -6 L-6 2Z',night,1.7);
    line('M-8 -14 Q-3 -17 2 -16 M4 -16 Q10 -18 11 -14',blue,1.8);
    dot(-9,2,3.6,'#f5ad74',1.5);
    if(stun)line('M-3 -5 L2 -1 M2 -5 L-3 -1 M7 -5 L11 -1 M11 -5 L7 -1',ink,1.7);
    else {eye(9,-2,false,.84);eye(1,-2,false,.94)}
    oval(5,8,2.6,3.25,ink);
    p('M5 3 C-1 1 -1 7 -6 4 Q-3 10 5 6 Q13 9 15 4 Q10 6 9 3Z',night,1.1);
    oval(6,2,4,2.9,'#ff9265',1.4);
    end();
    p('M1 -23 L-6 -26 L-6 -18 L1 -20 L7 -18 L7 -26Z',ruby,1.5);
    dot(1,-22,2,peach,1.3);
    end();
    if(stun)daze(t,15,-85);
    end();
  }

  function bone(){
    at(0,0,-.54);
    p('M-9 -4 C-10 -12 -21 -8 -16 0 C-21 8 -10 12 -9 4 L9 4 C10 12 21 8 16 0 C21 -8 10 -12 9 -4Z',gold,2.25);
    p('M-16 3 Q-12 5 -10 1 L10 1 Q12 5 16 3 Q16 10 10 6 L9 3 L-10 3 Q-15 11 -16 3Z','#ed8f1c');
    line('M-14 -4 Q-13 -6 -12 -5 M-9 -1.7 L8 -1.7 M11 -3 Q13 -6 14 -4',white,2.1);
    end();
  }
  function key(){
    at(0,0,-.73);
    p('M-3 -2 L3 -2 L3 3 L8 3 L8 8 L4 8 L4 10 L9 10 L9 16 L-3 16Z','#efa128',2.1);
    line('M0 2 L0 13 L6 13','#fff19d',2.3);
    dot(0,-8,7.3,null,7.3);dot(0,-8,7.3,null,3.85,gold);
    line('M-8 -7 Q-8 -15 -1 -16',white,2.25);
    end();
  }
  function heart(){
    p('M0 15 C-5 10 -19 1 -15 -9 Q-10 -18 0 -9 Q10 -18 15 -9 C19 1 5 10 0 15Z',ruby,2.2);
    p('M-13 0 Q0 9 14 -4 Q11 4 0 13Z','#b92651');
    line('M-12 -5 Q-11 -10 -7 -9','#ffe7c9',2.6);
    p('M-2 -6 L2 -6 L2 -2 L6 -2 L6 2 L2 2 L2 6 L-2 6 L-2 2 L-6 2 L-6 -2 L-2 -2Z',white);
  }
  function feather(){
    at(0,0,.54);
    p('M-1 10 Q-10 8 -9 -1 L-5 1 L-9 -5 Q-8 -16 5 -19 Q9 -12 7 -7 L3 -2 L7 -4 Q6 7 -1 10Z','#105273',2.2);
    p('M0 -1 Q2 -15 4 -17 Q-5 -13 -6 -6 L-2 2 L-7 1 Q-7 5 -2 8Z',teal);
    p('M2 -1 L5 -2 Q5 5 0 8Z','#83ebee');
    line('M-3 16 Q-2 4 3 -13',ink,3.45);
    line('M-3 16 Q-2 4 3 -13',white,1.45);end();
  }
  function bell(){
    p('M-15 6 L15 6 L17 12 Q1 15 -17 12Z',red,2);
    dot(0,-11,3.9,gold,2);
    p('M-15 7 L-13 3 C-13 -13 13 -13 13 3 L15 7Z',gold,2);
    p('M-11 3 Q8 4 6 -6 Q12 -3 12 4 L13 6 L-13 6Z','#e68d23');
    line('M-9 1 Q-9 -4 -3 -5',white,2.65);
    line('M-14 -13 L-10 -9 M14 -13 L10 -9',white,2.3);
  }
  function camera(){
    p('M-16 -9 L-11 -9 L-10 -14 L2 -14 L6 -9 L14 -9 L16 -7 L16 10 L13 12 L-14 12 L-16 9Z',silk,2.1);
    p('M-15 -3 L15 -3 L15 8 L-15 8Z',blue,1.1);
    dot(-2,1,9.6,white,2);dot(-2,1,6.8,blue,1.8);dot(-2,1,4.9,night);
    dot(-4,-1,2.2,teal);dot(-.5,3,1.25,white);dot(10,-5,2.15,ruby,1.1);
    line('M-7 -11 L0 -11',ink,2);
  }
  const pickups={bone,ring,heart,key,feather,bell,camera};
  function item(c,x,y,t,type){
    let q=t*3.4+x*.043+y*.02, h=sin(q)*2.8;
    stage(c,x,y);
    shadow(0,0,11+h*.5,3.1,true);
    at(0,-19+h,.09*cos(q));
    (pickups[type]||bone)();
    const flash=sin(1.5*q);
    if(flash>0){
      sparkle(12,-10,5.2*flash);
      sparkle(-13,8,2.8*flash);
    }
    end();end();
  }
  return Object.freeze({dog,cart,bird,guard,item});
})();

;
/* Cake Dog · The Ring Job
   Painted scenery. Everything in this file is drawn from paths and shapes.
   World units refer to the centre of each obstacle's ground footprint. */
window.SetArt=(()=>{
  'use strict';
  const PI=Math.PI, TAU=2*PI, {sin,cos,abs,sqrt,max,min,round,floor}=Math;
  const ink='#282640', umber='#60364a', gold='#ffcb58', ivory='#fff3cd';
  function rng(n){
    let s=n|0;
    return ()=>((s=Math.imul(1664525,s)+1013904223|0)>>>0)/4294967296;
  }
  const choose=(r,a)=>a[floor(r()*a.length)];
  function gradient(c,x,y,X,Y,...v){
    const a=c.createLinearGradient(x,y,X,Y);
    v.forEach((s,i)=>a.addColorStop(i/(v.length-1),s));
    return a;
  }
  function glow(c,x,y,r,color,fade='#fff2af00'){
    const g=c.createRadialGradient(x,y,0,x,y,r);
    g.addColorStop(0,color);g.addColorStop(1,fade);
    box(c,x-r,y-r,2*r,2*r,g);
  }
  function finish(c,f,s,d=1){
    if(f){c.fillStyle=f;c.fill()}
    if(s){c.lineWidth=d;c.strokeStyle=s;c.stroke()}
  }
  function oval(c,x,y,w,h,f,s,d,a=0){
    c.beginPath();c.ellipse(x,y,abs(w),abs(h),a,0,TAU);
    finish(c,f,s,d);
  }
  function box(c,x,y,w,h,f,s,d,r){
    if(!s&&!r){c.fillStyle=f;c.fillRect(x,y,w,h);return}
    c.beginPath();
    if(r)c.roundRect(x,y,w,h,r);else c.rect(x,y,w,h);
    finish(c,f,s,d);
  }
  function poly(c,p,f,s,d){
    c.beginPath();c.moveTo(p[0],p[1]);
    for(let i=2;i<p.length;i+=2)c.lineTo(p[i],p[i+1]);
    c.closePath();finish(c,f,s,d);
  }
  function line(c,p,s,d=1){
    c.beginPath();c.moveTo(p[0],p[1]);
    for(let i=2;i<p.length;i+=2)c.lineTo(p[i],p[i+1]);
    finish(c,null,s,d);
  }
  function quad(c,x,y,u,v,X,Y,f,d=1){
    c.beginPath();c.moveTo(x,y);c.quadraticCurveTo(u,v,X,Y);finish(c,null,f,d);
  }
  function arc(c,x,y,w,h,start,end,s,d=1){
    c.beginPath();c.ellipse(x,y,abs(w),abs(h),0,start,end);finish(c,null,s,d);
  }
  function sparkle(c,x,y,r,f){
    poly(c,[x-r*.66,y,x-r*.15,y-r*.16,x,y-r,x+r*.15,y-r*.16,x+r*.66,y,x+r*.15,y+r*.16,x,y+r,x-r*.15,y+r*.16],f);
  }
  function leaf(c,x,y,r,a,f,s){
    // Pointed almond with a hooked tip and a folded central vein.
    const u=cos(a)*r,v=sin(a)*r;
    c.beginPath();c.moveTo(x,y);
    c.quadraticCurveTo(x+.48*u-.42*v,y+.48*v+.42*u,x+u,y+v);
    c.quadraticCurveTo(x+.58*u+.48*v,y+.58*v-.48*u,x,y);
    finish(c,f,s,1);
    line(c,[x,y,x+.79*u,y+.79*v],'#fff8c54f',.8);
  }
  const roses=[
    ['#ab3050','#ec4768','#ff9390','#ffe1af'],
    ['#ad536d','#ff92ae','#ffd1cd','#fff3d5'],
    ['#b67449','#ffe2a0','#fff7cd','#fffefa'],
    ['#ba5142','#ff813f','#ffbf67','#fff5ae'],
    ['#6d426c','#b575d3','#f1adfb','#fff0f6']
  ];
  function rose(c,x,y,r,k=0){
    const pal=roses[k];
    oval(c,x,y+.6*r,r,r*.8,'#33204144');
    oval(c,x,y,r,r*.91,pal[1],pal[0],max(.8,r*.19));
    arc(c,x-.03*r,y-.09*r,.77*r,.67*r,3.25,5.44,pal[3],r*.28);
    arc(c,x+.05*r,y-.08*r,.49*r,.46*r,4.41,9,pal[0],r*.26);
    arc(c,x+.04*r,y+.11*r,.78*r,.65*r,.6,2.55,pal[2],r*.32);
    oval(c,x-r*.14,y-r*.11,.23*r,.19*r,pal[2]);
  }
  function spray(c,x,y,r,a,k){
    for(let j=-2;j<=2;j++)leaf(c,x,y,r*(1.97+.49*(j&1)),a+j*1.46,['#5aaa56','#147058','#82b650'][j+2>2?1:j+2], '#21443f');
    rose(c,x+cos(a)*r*.97,y+sin(a)*r*.97,r*.68,k===2?0:2);
    rose(c,x,y,r,k);
  }
  function wire(c,x,y,w,dip,lamps=9,tone='#ffe17e'){
    quad(c,x,y,x+w/2,y+dip*2,x+w,y,ink,2.6);
    quad(c,x,y-1,x+w/2,y+dip*2-1,x+w,y-1,'#fee6ac88',.7);
    for(let j=0;j<lamps;j++){
      const t=(j+.5)/lamps, xx=x+w*t, yy=y+4*t*(1-t)*dip;
      box(c,xx-2,yy-1,4,6,ink);
      glow(c,xx,yy+7,18,'#ffbd5980');
      oval(c,xx,yy+6.6,3.1,4,tone,'#815242',.9);
      oval(c,xx-.45,yy+5.85,1.75,2.6,'#ffffda');
    }
  }
  function garland(c,x,y,w,dip,night){
    quad(c,x,y,x+w/2,y+2*dip,x+w,y,ink,6);
    for(let i=0;i<w/5;i++){
      const a=i*5/w, px=x+a*w,py=y+dip*4*a*(1-a);
      leaf(c,px,py,11,i%2?.58:2.01,night?'#438587':i%3?'#408654':'#96ba51','#1c4a4c');
      if(i%4===0)rose(c,px,py+1,3.8,(i/4)%3);
    }
    spray(c,x,y,7,.5,0);
  }
  function starSeal(c,x,y,r,n,s,style){
    c.save();c.translate(x,y);c.scale(1,.72);
    for(const k of [1,.963,.805,.78,.27,.23])oval(c,0,0,k*r,k*r,null,s,k===.963?3:1.6);
    for(let i=0;i<n;i++){
      c.save();c.rotate(i*TAU/n);
      const top=-r*(i%2?.57:.75);
      if(style===1){
        poly(c,[0,top,r*.105,-r*.45,0,-r*.26,-r*.105,-r*.45],null,s,2);
        line(c,[0,top,0,-r*.4],s,1.5);
      }else{
        poly(c,[0,top,r*.068,-r*.21,0,-r*.24],s);
        line(c,[0,top,-r*.068,-r*.21,0,-r*.24],s,1.5);
      }
      poly(c,[0,-r*.956,r*.046,-r*.88,0,-r*.81,-r*.046,-r*.88],s);
      for(const j of [.27,.52,.77]){
        const a=TAU/n*j;
        oval(c,sin(a)*r*.879,-cos(a)*r*.879,r*.012,r*.012,s);
      }
      c.restore();
    }
    if(style===3){
      for(let i=0;i<6;i++){
        c.rotate(PI/3);
        quad(c,0,-r*.23,r*.18,-r*.13,0,0,s,3);
        quad(c,0,-r*.23,-r*.18,-r*.13,0,0,s,3);
      }
    }else{
      // Two interlocked rings in the ballroom floor.
      for(const j of [-1,1])oval(c,j*r*.061,0,r*.111,r*.111,null,s,r*.025);
    }
    c.restore();
  }
  function terrace(c,w,h,theme,r){
    const night=theme===3;
    const pal=night?
      ['#6774a2','#8091b5','#838eb1','#7788aa','#7484a9']:
      ['#e29f7a','#eab28a','#f1ba91','#e8aa82','#f4bf9a'];
    const sw=100, sh=69;
    box(c,0,0,w,h,night?'#414970':'#9e6558');
    if(night){
      // Bevelled blue slate. Tiny brass pins catch the reflection of the bulbs.
      for(let j=-8;j<=8;j++)for(let i=-7;i<=7;i++){
        const x=w*.5+i*104,y=h*.5+j*71;
        const tile=[x-51,y-24,x-35,y-35,x+35,y-35,x+51,y-24,x+51,y+24,x+35,y+35,x-35,y+35,x-51,y+24];
        const f=choose(r,pal);
        poly(c,tile,gradient(c,x-51,y-35,x+40,y+30,f,'#707eaa'));
        line(c,tile.slice(0,8),'#b8c9fa55',2.5);
        line(c,tile.slice(8),'#49377450',2.5);
        const u=x-52,v=y-35.5;
        poly(c,[u-14,v,u,v-10,u+14,v,u,v+10],'#9a8bb8');
        poly(c,[u-10,v,u,v-7,u+10,v,u,v+7],'#514974');
        oval(c,u,v,3.7,2.6,'#f9cd8ea0');
      }
    }else for(let j=-17;j<=17;j++){
      for(let i=-8;i<=8;i++){
        const x=w*.5+sw*(i+(j&1)*.5),y=h*.5+j*sh*.5;
        if(x<-sw||x>w+sw||y<-sh||y>h+sh)continue;
        const f=choose(r,pal);
        poly(c,[x-sw*.5+1,y,x,y-sh*.5+.6,x+sw*.5-1,y,x,y+sh*.5-.6],f);
        line(c,[x-sw*.5+2,y,x,y-sh*.5+1.8,x+sw*.5-2,y],'#fff9da92',1.6);
        if(r()<.2)line(c,[x-15,y-7,x-8,y-11,x-4,y-11,x+1,y-15],'#30213f18',1.4);
        if(i%2===0&&j%4===0){
          const sx=x-sw*.5;
          poly(c,[sx-12,y,sx,y-8,sx+12,y,sx,y+8],'#b87466');
          poly(c,[sx-8,y,sx,y-5,sx+8,y,sx,y+5],'#ffdfafbf');
        }
      }
    }
    for(let i=0;i<4100;i++){
      const x=r()*w,y=r()*h;
      oval(c,x,y,r()*2+.3,r()+.2,r()<.45?'#301b470e':'#fff8cd1e');
    }
    // Inlaid edge and medallion.
    const trim=night?'#ffd98b6a':'#884b4c55';
    for(let i=0;i<3;i++){
      const m=77+8*i;
      box(c,m,m+15,w-2*m,h-2*m-15,null,i===1?'#fff1ba90':trim,i===1?3:2,6);
    }
    const cx=w/2,cy=h/2+9;
    oval(c,cx,cy,215,155,night?'#2b2d668a':'#ffeca62e');
    starSeal(c,cx,cy,209,night?12:16,trim,theme);
    if(night){
      // Pools of blue light, warm window reflections at the perimeter.
      box(c,0,0,w,h,gradient(c,0,0,w,h,'#28245baa','#4161a328','#51429550','#28204a9a'));
      glow(c,w*.43,h*.55,w*.5,'#b1e2ff46','#89faff00');
      poly(c,[w*.59,53,w*.655,53,w*.55,h,w*.31,h],'#c3f9ff0c');
      poly(c,[w*.665,53,w*.687,53,w*.644,h,w*.57,h],'#c3f9ff0e');
      for(let i=0;i<8;i++)glow(c,(i+.5)*w/8,58,150,'#ffb04642');
    }else{
      box(c,0,0,w,h,gradient(c,0,h*.3,w,h,'#8537544b','#ffed964a','#9b526e5a'));
      for(let i=0;i<9;i++){
        const x=144+i*163;
        poly(c,[x,60,x+54,60,x-260,h,x-396,h],'#9836580a');
      }
      glow(c,w*.66,h*.11,w*.37,'#fffada55');
    }
  }
  function floorboards(c,w,h,r){
    // The hall's v-shaped parquet is laid board by board.
    const palettes=['#b9634f','#b65747','#b75e45','#c27353','#bb644e','#c86d4d','#bc634a'];
    box(c,0,0,w,h,'#6a333b');
    c.save();c.translate(w*.5,h*.5);c.scale(1,.78);
    const stride=87, pitch=21;
    for(let col=-10;col<=9;col++){
      const fall=col&1?52:-52;
      for(let j=-35;j<=35;j++){
        const x=col*stride,y=j*pitch-fall/2;
        c.save();c.translate(x,y);c.transform(1,fall/stride,0,1,0,0);
        box(c,0,0,stride-1,pitch-1,choose(r,palettes));
        box(c,0,.6,stride-2,1.15,'#ffd99866');
        box(c,.5,2,1,pitch-4,'#ffeea130');
        for(let i=0;i<4;i++){
          const ox=r()*36,oy=r()*14+4;
          quad(c,ox,oy,ox+17,oy+r()*5-2,ox+20+r()*24,oy,r()<.5?'#7e394526':'#ffe1ab1e',1);
        }
        c.restore();
      }
    }
    c.restore();
    const edge='#67314888',brass='#ffd37fa0';
    for(const m of [76,86,109,114]){
      box(c,m,m+24,w-2*m,h-2*m-24,null,m===86?edge:brass,m===86?7:2,6);
    }
    box(c,97,121,w-194,h-218,null,edge,14,6);
    for(const side of [0,1]){
      const y=side?h-97:121;
      for(let i=0;i<32;i++){
        const x=97+(w-194)/32*(i+.5);
        poly(c,[x-15,y,x,y-4,x+15,y,x,y+4],brass);
      }
      for(let i=0;i<21;i++){
        const x=side?w-97:97,yy=121+(h-218)/21*(i+.5);
        poly(c,[x-4,yy,x,yy-15,x+4,yy,x,yy+15],brass);
      }
    }
    const cx=w*.5,cy=h*.5+12;
    oval(c,cx,cy,259,186,'#81324d3b',edge,4);
    starSeal(c,cx,cy,250,20,'#ffcf7868',1);
    // Gold corner fans.
    for(const [x,y,dx,dy] of [[116,140,1,1],[w-116,140,-1,1],[116,h-116,1,-1],[w-116,h-116,-1,-1]]){
      c.save();c.translate(x,y);c.scale(dx,dy);
      for(let i=0;i<8;i++){
        const a=i*PI/16;
        poly(c,[0,0,cos(a)*110,sin(a)*81,cos(a+.1)*135,sin(a+.1)*100,cos(a+.19)*110,sin(a+.19)*81],i%2?'#592c4342':'#ffdd9938');
      }
      for(const k of [31,117,124])arc(c,0,0,k,k*.74,0,PI/2,brass,1.8);
      c.restore();
    }
    box(c,0,0,w,h,gradient(c,0,0,w,h,'#41133692','#5721432b','#ffbd6c24','#480e3a7a'));
    for(let i=0;i<5;i++){
      const x=160+i*(w-300)/4;
      poly(c,[x-39,30,x+60,30,x+310,h,x+83,h],'#fff29907');
      glow(c,x,78,195,'#ffcf8166');
      glow(c,x,h,180,'#ffac4a59');
    }
  }
  function lawn(c,w,h,r){
    box(c,0,0,w,h,gradient(c,0,0,0,h,'#539063','#89ba62','#8abe69','#619956'));
    // Mower stripes across a sunlit lawn.
    for(let i=-3;i<22;i++){
      const x=i*143;
      poly(c,[x,0,x+71,0,x-429,h,x-500,h],'#faff9e15');
    }
    for(let i=0;i<1120;i++){
      const x=r()*w,y=r()*h,d=4+r()*24;
      oval(c,x,y,d,d*.5,r()<.5?'#1944470a':'#fbff900e');
    }
    for(let i=0;i<2100;i++){
      const x=r()*w,y=r()*h,l=2+r()*5;
      oval(c,x,y,l*1.2,l*.34,'#20694922');
      if(i%3===0){
        poly(c,[x-l*.5,y,x-l,y-l*.7,x,y-1,x+l*.45,y-l,x+l*.16,y],r()<.5?'#20544759':'#f4faab81');
        if(i%12===0)oval(c,x+l*.45,y-l,1.65,1.32,'#fff9cfcb');
      }else oval(c,x-l*.32,y-.8,l*.75,l*.22,'#fcffb136');
    }
    function walks(delta,color){
      c.beginPath();c.moveTo(-10,h*.42);
      c.bezierCurveTo(w*.25,h*.14,w*.58,h*.93,w+12,h*.51);
      c.moveTo(w*.61,-10);c.bezierCurveTo(w*.48,h*.34,w*.56,h*.68,w*.24,h+12);
      finish(c,null,color,delta);
    }
    walks(140,'#366b466b');walks(135,'#ddd89a');walks(113,'#a8a46c');walks(109,'#dac986');
    c.save();c.setLineDash([2,22]);walks(134,'#83754f5e');c.restore();walks(108,'#d2c687');
    const cx=w*.5,cy=h*.55;
    for(const [k,f] of [[204,'#749559'],[201,'#eee0a3'],[190,'#a69664'],[187,'#d5c88b']])oval(c,cx,cy,k,k*.72,f);
    for(let i=0;i<28;i++){
      const a=i*TAU/28;
      line(c,[cx+cos(a)*189,cy+sin(a)*136,cx+cos(a)*201,cy+sin(a)*145],'#b1a467',1.5);
    }
    starSeal(c,cx,cy,148,16,'#9e8e5961',1);
    for(let i=0;i<1650;i++){
      const x=r()*w,y=r()*h;
      oval(c,x,y,r()*2+.2,r()*1.5+.2,r()<.4?'#53364522':'#fffbb83b');
    }
    box(c,0,0,w,h,gradient(c,0,0,w,h*.6,'#0e555553','#d5fe760d','#dfff930a','#15595d55'));
    glow(c,w*.48,h*.32,h*.67,'#fffdb628');
  }
  function coast(c,w,h,theme,r){
    const day=theme===0,sky=theme===3;
    box(c,0,0,w,88,sky?gradient(c,0,0,0,80,'#171839','#42387d','#b975a7'):
      day?gradient(c,0,0,0,80,'#74dfee','#fff8ce','#4bc7c1'):gradient(c,0,0,0,80,'#d86476','#ffd199','#ff8c63'));
    if(sky){
      for(let i=0;i<220;i++)oval(c,r()*w,r()*55,.8,.8,'#fff9bfc5');
    }else{
      for(let i=0;i<25;i++){
        const x=r()*w,y=r()*29;
        oval(c,x,y,r()*60,1+r()*3,'#fff8e355');
      }
    }
    const sx=w*(sky?.637:.372);
    glow(c,sx,28,99,sky?'#aaf5ffbb':'#ffe580dd');
    oval(c,sx,28,20,20,sky?'#d3f5ff':'#fffccd');
    if(sky)for(let i=0;i<6;i++)oval(c,sx+r()*17-11,27+r()*23-10,r()*4+2,4,'#afd6ec55');
    if(!sky){
      for(let k=0;k<2;k++){
        const p=[0,45];
        for(let i=0;i<=w+60;i+=45)p.push(i,23+k*7+sin(i*.018)*6+sin(i*.031)*4+r()*6);
        p.push(w+60,45);
        poly(c,p,day?['#8dbbb1','#729f9d'][k]:['#b16c82','#965072'][k]);
      }
      box(c,0,42,w,47,day?gradient(c,0,42,0,87,'#2d919d','#71d7cc'):
                    gradient(c,0,42,0,87,'#a75974','#516594'));
      for(let i=0;i<450;i++){
        const x=r()*w,y=42+r()*33;
        box(c,x,y,3+r()*22,.5+r(),abs(x-sx)<66?'#ffdf8a97':day?'#fffadc77':'#fcada35e');
      }
    }
    let x=-12;
    while(x<w){
      const bw=sky?13+r()*42:8+r()*18;
      if(abs(x-sx)>85&&(sky||sin(.018*x)>-.3)){
        const hh=sky?21+r()*45:6+r()*12, base=sky?78:42;
        const top=base-hh;
        const color=sky?choose(r,['#221f48','#332858','#212046','#2e3470']):day?
          choose(r,['#f8c39c','#ffdbb6','#ebdfa4']):choose(r,['#603c67','#8d4e68','#e08c75']);
        box(c,x,top,bw,hh,color);
        if(sky){
          box(c,x+1,top-3,bw*.72,4,color);
          box(c,x+2,top-3,1,hh*.8,'#d479c566');
          if(r()<.25){
            box(c,x+bw/2,top-11,1.5,12,color);
            oval(c,x+bw/2,top-11,1.4,1.4,'#ffb866');
          }
        }else poly(c,[x-1,top+1,x+bw*.5,top-5,x+bw+1,top+1],day?'#b45d44':'#713850');
        for(let i=x+3;i<x+bw-3;i+=6){
          for(let j=top+3;j<base-3;j+=8){
            if(r()<.55)box(c,i,j,sky?3:2,sky?4:3,sky?choose(r,['#ffd393','#7397cd','#d98c89','#9e96cd']):day?'#855458':'#ffd987');
          }
        }
      }
      x+=bw+1;
    }
    if(!sky)for(let i=0;i<6;i++){
      const x=(i+.5)*w/6+r()*64-32,y=53+r()*8,k=.54+r()*.52;
      c.save();c.translate(x,y);c.scale(k,k);
      line(c,[0,1,0,-30],umber,1.3);
      poly(c,[-15,-3,-2,-26,-2,-4],ivory,umber,.6);
      poly(c,[2,-22,12,-3,2,-3],'#ffeade',umber,.6);
      poly(c,[-17,-2,19,-2,12,3,-12,3],ink);
      oval(c,0,6,16,1.8,'#30214861');
      c.restore();
    }
    // Carved limestone balustrade.
    const stone=sky?['#343260','#746798','#aba3d4']:day?['#a27666','#ecbf8b','#fff3c6']:['#78374e','#c67362','#ffc486'];
    box(c,0,74,w,10,stone[0],ink,2);
    for(let x=2;x<w;x+=22){
      box(c,x,59,9,18,stone[1],ink,1);
      oval(c,x+4.5,68,6,7,stone[1],ink,1);
      box(c,x+2,60,2,14,stone[2]);
    }
    box(c,0,56,w,6,stone[1],ink,2);
    box(c,0,54,w,3,stone[2],ink,1);
    const bw=w/8;
    for(let i=0;i<8;i++){
      const x=i*bw;
      box(c,x-12,49,24,34,stone[1],ink,2,2);
      box(c,x-9,51,6,30,stone[2]);
      box(c,x-16,43,32,8,stone[2],ink,2,2);
      oval(c,x,35,8,8,stone[2],ink,1.7);
      if(!sky)garland(c,x,48,bw,18,false);
      wire(c,x,sky?8:0,bw,sky?24:21,8);
    }
  }
  function sconces(c,w,h,r){
    box(c,0,0,w,83,'#703749');
    const width=w/8;
    for(let j=0;j<8;j++){
      const x=j*width;
      box(c,x,0,width,80,gradient(c,x,0,x+width,0,'#482446','#aa484d','#4d2545'),ink,2);
      for(let z=1;z<5;z++){
        const xx=x+z*width/5;
        box(c,xx-14,3,28,72,'#312647',gold,1.7,13);
        box(c,xx-11,9,22,63,gradient(c,0,0,0,76,'#373757','#cf7576','#ffc17a'),null,0,12);
        box(c,xx,7,2,64,ink);
        box(c,xx-13,38,26,2,ink);
        box(c,xx-13,56,26,2,ink);
      }
      box(c,x-15,-4,30,83,'#f2be7f',ink,2);
      for(let k=0;k<3;k++)box(c,x-10+k*7,0,4,70,'#b9624c');
      box(c,x-19,63,38,17,'#ffcf80',ink,2,4);
      for(let k=0;k<3;k++){
        const y=-5*k,ht=84-k*11;
        c.beginPath();c.moveTo(x,y);c.quadraticCurveTo(x+width/2,ht,x+width,y);c.lineTo(x+width,-12);c.lineTo(x,-12);c.closePath();
        finish(c,k===0?'#531735':k===1?'#9e2541':'#cb3a45',k===0?gold:'#681d38',2.5);
      }
      const u=x+width/2;
      line(c,[u,0,u,52],ink,3.5);
      glow(c,u,40,65,'#ffbd66ad');
      quad(c,u-30,43,u,72,u+30,43,ink,7);
      quad(c,u-30,43,u,72,u+30,43,gold,3);
      for(const i of [-2,-1,0,1,2]){
        const px=u+i*14,py=51-abs(i)*3;
        box(c,px-2,py-10,4,12,ivory,ink,.9);
        glow(c,px,py-13,16,'#ffe155af');
        oval(c,px,py-13,2.5,5,'#fff9dc');
        poly(c,[px,py+3,px+2,py+9,px,py+13,px-2,py+9],ivory);
      }
      spray(c,x,16,9,1.8,2);
    }
    box(c,0,76,w,8,'#8d4347',ink,1.8);
    box(c,0,77,w,2,gold);
  }
  function hedgeTrim(c,len,depth,r,theme){
    const night=theme===3;
    if(theme===1){
      box(c,0,0,len,depth,'#6d233c',ink,2);
      for(let x=0;x<len;x+=100){
        for(let j=0;j<6;j++){
          box(c,x+j*17,-10,17,depth+4+r()*5,gradient(c,x+j*17,0,x+j*17+17,0,'#801934','#e3454c','#841d43'),umber,1,5);
        }
        quad(c,x,depth-13,x+52,depth+10,x+100,depth-13,ink,6);
        quad(c,x,depth-13,x+52,depth+10,x+100,depth-13,gold,3);
        spray(c,x,depth-8,8,PI/3,0);
      }
      return;
    }
    box(c,0,0,len,depth-8,night?'#37325a':'#8b5b48',ink,2);
    for(let x=0;x<len;x+=20){
      const y=depth-23+r()*8;
      oval(c,x,y,21,17,night?'#19465b':'#215344',ink,2);
    }
    for(let x=0;x<len;x+=7){
      const y=depth-26+r()*12;
      for(let j=0;j<3;j++){
        const col=night?choose(r,['#266770','#477e89','#6c7d95','#309885']):
        choose(r,['#21796a','#468557','#83ac4c','#4f9b54']);
        leaf(c,x,y,13+r()*12,PI*(j*.41+.08)+r()*.3,col,night?'#1c3449':'#244e48');
      }
      if(r()<.43)rose(c,x,y+r()*12,4+r()*4,choose(r,night?[4,2,1]:[0,1,2,0,3]));
    }
    for(let x=0;x<len;x+=150){
      if(theme!==0){
        wire(c,x,4,150,14,7);
        spray(c,x,8,8,PI/2,night?4:0);
      }else{
        for(let i=0;i<14;i++)leaf(c,x,3,23+r()*25,PI*(i/14)+.03,
          choose(r,['#3b7950','#478f4e','#84ac49','#387b58']),'#20443c');
        spray(c,x,12,9,.5,0);
      }
    }
  }
  function ground(c,w,h,theme=0,seed=19){
    const r=rng(17249+416*theme+(seed|0));
    c.save();c.lineJoin='round';c.lineCap='round';
    if(theme===0)lawn(c,w,h,r);
    else if(theme===1)floorboards(c,w,h,r);
    else terrace(c,w,h,theme,r);
    for(let i=0;i<212;i++){
      const x=r()*w,y=r()*h;
      const color=choose(r,['#fffbe2b0','#ff739486','#ef587684','#fff4ccb6','#ffdf7dab']);
      if(theme===3&&r()<.5)sparkle(c,x,y,1+r()*3,'#fff9d499');
      else oval(c,x,y,r()*2.8+1.1,r()*1.35+.65,color,null,1,r()*PI);
    }
    // Ambient occlusion and cast shadows stay outside the playfield.
    for(const [x,y,a,len,d] of [[0,0,0,w,83],[w,0,PI/2,h,54],[w,h,PI,w,50],[0,h,-PI/2,h,54]]){
      c.save();c.translate(x,y);c.rotate(a);
      box(c,0,0,len,d+59,gradient(c,0,d-14,0,d+59,'#231b4080','#331b4226','#27153800'));
      c.restore();
    }
    if(theme===1)sconces(c,w,h,r);
    else coast(c,w,h,theme,r);
    for(const [x,y,a,len] of [[w,h,PI,w],[0,h,-PI/2,h],[w,0,PI/2,h]]){
      c.save();c.translate(x,y);c.rotate(a);hedgeTrim(c,len,46,r,theme);c.restore();
    }
    c.restore();
  }
  function bush(c,w,h,planter,k,r){
    const x=-w*.5,y=-h*.5,d=planter?13:19,f=planter?'#c96b51':'#295848';
    box(c,x,y-d,w,h+d,f,ink,2.8,9);
    if(planter){
      box(c,x+3,y,w*.08,h-4,'#ed9771',null,0,3);
      box(c,x+1,y+h-8,w-2,6,'#a14246',null,0,4);
      for(let i=x+10;i<-x-5;i+=18)poly(c,[i-4,-y-8,i,-y-12,i+4,-y-8,i,-y-4],'#ffba76');
      box(c,x-3,y-d,w+6,h+3,'#ffba7f',ink,2.4,8);
      box(c,x+2,y-d+1,w-4,h-4,'#753e42',umber,1,6);
    }else{
      for(let i=x+5;i<-x-2;i+=9)leaf(c,i,-y-17,8+r()*6,r()+1,'#337055');
      box(c,x,y-d-1,w,h,'#579c52',ink,2,9);
    }
    const l=max(1,round((w-7)/13)),v=max(1,round((h-7)/12));
    for(let j=0;j<v;j++){
      for(let i=0;i<l;i++){
        const u=x+3+(i+.5)*(w-6)/l+r()*5-2.5;
        const a=y-d+2+(j+.5)*(h-5)/v+r()*5-2.5;
        if(planter){
          for(let n=0;n<4;n++)leaf(c,u,a,10+r()*7,n*1.63+r()*.52,
             choose(r,['#348969','#489050','#92b748','#447457']),'#244b46');
        }else{
          oval(c,u,a,10,8.5,choose(r,['#458650','#51914f','#67a555','#559749']));
          arc(c,u,a,9,7,3.45,5.25,j?'#acd85988':'#cfed6ec7',2.3);
          if(r()>.35)leaf(c,u,a,6+r()*5,PI+r()*PI,choose(r,['#aac850','#457948','#a6c95a']));
        }
        if(r()<(planter?.55:.115))rose(c,u,a-2,planter?5+r()*3:3+r()*2.5,
          choose(r,k===3?[4,2,4,0]:[0,2,1,0,3]));
      }
    }
    if(planter)spray(c,x*.35,y-d+6,7,-2.2,0);
  }
  function present(c,w,h){
    c.scale(w/56,h/50);
    const red=gradient(c,-26,0,25,0,'#aa1e40','#ec3551','#ca2446','#901738');
    box(c,-25,-28,50,52,red,ink,2.9,4);
    box(c,-23,-1,4,20,'#ff7c6b',null,0,2);
    box(c,-19,19,39,2,'#ff7488');
    for(let j=0;j<3;j++)for(let i=0;i<5;i++)oval(c,-18+i*9,1+j*7,1.1,1.1,'#ffb990a1');
    box(c,-6,-13,12,36,gradient(c,-6,0,6,0,'#ffe96f','#ffbc37','#f18620'),umber,1.2);
    box(c,-27,-36,54,35,'#d82b50',ink,2.6,5);
    box(c,-27,-38,54,28,gradient(c,0,-37,0,-10,'#ff7584','#ff3b60'),ink,2.4,5);
    box(c,-6,-37,12,35,gold,umber,1.1);
    box(c,-26,-29,52,10,'#ffe873',umber,1.1);
    line(c,[-25,-27,25,-27],'#fff7a7',1.5);
    line(c,[-4,-11,-4,-3],'#fff584',2);
    for(const z of [-1,1]){
      c.save();c.scale(z,1);
      poly(c,[0,-27,15,-20,22,-12,14,-14,12,-9,3,-19],'#ffb52e',umber,1.4);
      oval(c,10,-33,13,7,gold,ink,2.3,-.53);
      oval(c,11,-32,7,3.5,'#d67022',umber,1,-.52);
      quad(c,1,-32,12,-48,19,-40,'#fff6ac',2.8);
      c.restore();
    }
    box(c,-6,-35,12,12,'#ffcd42',umber,1.7,4);
    box(c,-4,-33,5,3,'#fff6c5',null,0,1);
    sparkle(c,-22,-12,6,'#fff9dd');
  }
  function urn(c,w,h,k){
    const d=k===3?'#b0b1d9':'#ffddac',shade=k===3?'#736598':'#be7e70';
    c.scale(w/60,h/55);
    box(c,-29,-10,58,37,shade,ink,2.5,5);
    box(c,-29,-14,58,34,d,ink,2.7,5);
    oval(c,0,-1,25,15,'#9e6464',umber,2);
    box(c,-20,-42,40,44,gradient(c,-20,0,20,0,ivory,d,shade),ink,2.5);
    oval(c,0,0,20,10,d,ink,2);
    box(c,-19,-16,38,17,d);
    for(let i=-14;i<19;i+=7)line(c,[i,-36,i,3-abs(i)*.4],shade,3);
    oval(c,0,-36,27,16,shade,ink,2.3);
    oval(c,0,-41,27,15,d,ink,2.3);
    oval(c,0,-41,22,11,'#754c54',umber,1.2);
    for(let i=0;i<15;i++){
      const a=TAU*i/15;
      leaf(c,0,-43,20+sin(i*6)*8,a,'#4e9e60','#194742');
      if(i%2===0)rose(c,cos(a)*17,sin(a)*9-44,6,i%3);
    }
    spray(c,-5,-51,8.3,-2.34,0);
  }
  function gate(c,w,h){
    const m=w*.5-10;
    for(let i=0;i<3;i++){
      const y=-29+i*7;
      quad(c,-m,y,0,y+27,m,y,ink,8);
      quad(c,-m,y,0,y+27,m,y,i%2?'#ffbb49':'#c21e44',5);
      quad(c,-m,y-1,0,y+26,m,y-1,i%2?'#fff9ba':'#ff8883',1.8);
    }
    for(const i of [-m,m]){
      oval(c,i,4,13,h*.36,'#b25935',ink,2.4);
      oval(c,i,1,12,h*.29,'#ffd866',ink,2);
      box(c,i-5,-30,10,33,'#df8f36',ink,2.1,3);
      box(c,i-3,-29,3,30,'#ffdf79');
      oval(c,i,-32,9,9,gold,ink,2);
      oval(c,i-2,-35,3.5,3,'#fffecc');
      spray(c,i,-21,5.5,-.3,0);
    }
  }
  function banquet(c,w,h,k){
    const X=w*.5,Y=h*.5,u=-19;
    const pale=k===3?'#cec7ee':'#fff3d5', body=k===3?'#9d88c4':'#e99791',fold=k===3?'#67609d':'#b65a6a';
    oval(c,0,0,X,Y,fold,ink,2.6);
    box(c,-X,u,w,-u,body);
    line(c,[-X,u,-X,0],ink,2.6);line(c,[X,u,X,0],ink,2.6);
    for(let i=0;i<13;i++){
      const a=PI*i/13,b=PI*(i+1)/13,m=.5*(a+b);
      const x1=X*cos(a),y1=Y*sin(a),x2=X*cos(b),y2=Y*sin(b);
      c.beginPath();c.moveTo(x1,y1+u);c.lineTo(x1,y1-5);c.quadraticCurveTo(X*cos(m),Y*sin(m)+6,x2,y2-5);c.lineTo(x2,y2+u);c.closePath();
      finish(c,i%2?body:pale,fold,1.2);
      quad(c,x1,y1-7,X*cos(m),Y*sin(m)+3,x2,y2-7,gold,1.5);
    }
    oval(c,0,u,X,Y,pale,ink,2.5);
    oval(c,0,u,X-3,Y-3,null,'#dc9a74',1.8);
    oval(c,0,u,X*.92,Y*.88,null,'#f7ce7b',1.1);
    const n=w>=119?8:6, size=min(1.47,w/134,h/87);
    for(let i=0;i<n;i++){
      const a=TAU*i/n+PI/n;
      c.save();c.translate(X*.65*cos(a),Y*.65*sin(a)+u);c.scale(size,size);
      oval(c,1,2,10,7,'#4f233f44');
      oval(c,0,0,10,7,'#fffef7','#93504b',1.2);
      oval(c,0,0,7,4.6,'#e4dfdb','#e0ab52',1.3);
      poly(c,[-5,3,2,-4,4,3],i%2?'#dd4163':'#347e87',umber,.7);
      if(i%2){
        const q=sin(a)>.1?-10:10;
        oval(c,q,-4,3.2,1.9,'#ffe9ae',umber,.8);
        line(c,[q,-4,q,-10],umber,1);
        oval(c,q,-12,3,4,'#ffb64f',umber,1);
        oval(c,q-1,-13,1.3,1.5,'#fffbcc');
      }
      c.restore();
    }
    c.save();c.translate(0,u+size*5);c.scale(size,size);
    oval(c,0,1,15,7,'#47304554');
    oval(c,0,-3,9,7,'#de822d',ink,1.8);
    box(c,-6,-18,12,13,gold,umber,1.2,3);
    for(let j=0;j<8;j++)leaf(c,0,-12,18+cos(j*3)*5,TAU*j/8,'#539a57','#2c523f');
    for(let j=0;j<6;j++)rose(c,cos(j*PI/3)*10,-15+sin(j*PI/3)*6,5.4,j%3);
    rose(c,-3,-18,6,0);
    c.restore();
  }
  function basin(c,w,h){
    c.scale(w/130,h/90);
    const rock=gradient(c,-60,0,60,0,'#fecd8c','#fff4c0','#cc8270','#844967');
    oval(c,0,3,64,42,rock,ink,2.7);
    arc(c,0,-3,64,42,0,PI,'#c07b62',3);
    oval(c,0,-10,65,42,'#ffda99',ink,2.7);
    oval(c,0,-10,61,39,null,'#fff7cc',2.5);
    oval(c,0,-10,55,35,gradient(c,0,-41,0,25,'#135d74','#33afc5','#7be9d7'),ink,2);
    for(let j=0;j<16;j++){
      const a=TAU*j/16;
      line(c,[cos(a)*56,sin(a)*36-10,cos(a)*63,sin(a)*41-10],'#ac6660',1.5);
      if(j<=8)line(c,[cos(a)*64,sin(a)*42-10,cos(a)*63,sin(a)*42+2],'#904e5b',1.5);
    }
    oval(c,0,-7,49,28,null,'#9cf7ea',1.1);
    oval(c,0,-5,22,14,rock,ink,2);
    oval(c,0,-10,22,13,'#ffdd99',ink,2);
    poly(c,[-11,-33,-7,-20,-12,-11,0,-5,12,-11,7,-20,11,-33],rock,ink,2);
    oval(c,0,-36,28,18,rock,ink,2.3);
    oval(c,0,-42,29,15,'#ffdf98',ink,2.3);
    oval(c,0,-43,24,11,'#3bc3d0',ink,1.8);
    oval(c,0,-46,8,5,'#ffca63',ink,1.8);
    poly(c,[-5,-47,-3,-56,0,-68,4,-56,5,-47],'#ffb93f',ink,1.8);
    oval(c,0,-62,7,7,gold,ink,2);
    oval(c,-2,-64,3,2,ivory);
  }
  function flow(c,w,h,t){
    c.scale(w/130,h/90);
    for(let i=0;i<5;i++){
      const a=.06+i*(PI-.12)/4,x=cos(a)*24,y=sin(a)*10-43;
      const xx=cos(a)*42,yy=sin(a)*22-5;
      const mid=xx+cos(a)*5;
      quad(c,x,y,mid,y-9,xx,yy,'#247b98',6);
      quad(c,x,y,mid,y-9,xx,yy,'#73f1ef',4.7);
      quad(c,x-1,y,mid-1,y-10,xx-1,yy,'#e6ffff',1.5);
      const k=(t*1.8+i*.31)%1;
      oval(c,xx,yy,3+k*8,2+k*4,null,'#effffe',1.5-k);
      for(let j=0;j<3;j++){
        const u=(k+j*.33)%1,v=1-u;
        oval(c,v*v*x+2*u*v*mid+u*u*xx,v*v*y+2*u*v*(y-9)+u*u*yy,1.7,2.1,'#f2ffff');
        oval(c,xx+sin(j*2.2)*u*10,yy-28*u*v,1.7-u,1.9-u,'#ffffff');
      }
    }
    sparkle(c,-4,-66,4+1.8*sin(t*4),'#ffffe9');
  }
  function sculpture(c,w,h,kind,k,r){
    c.save();c.lineJoin='round';c.lineCap='round';
    const wall=kind==='hedge'||kind==='planter'||kind==='crate';
    if(wall){
      box(c,-w/2+4,-h/2+2,w+7,h+8,'#281e3a52',null,0,10);
      box(c,-w/2+2,-h/2,w+3,h+4,'#1f193333',null,0,9);
    }else if(kind!=='gate'){
      oval(c,6,7,w/2+7,h/2+4,'#2315364f');
      oval(c,2,3,w/2+4,h/2+2,'#23153641');
    }
    switch(kind){
      case 'hedge':case 'planter':bush(c,w,h,kind==='planter',k,r);break;
      case 'crate':present(c,w,h);break;
      case 'column':urn(c,w,h,k);break;
      case 'table':banquet(c,w,h,k);break;
      case 'gate':gate(c,w,h);break;
      case 'fountain':basin(c,w,h);break;
    }
    c.restore();
  }
  // Cache only the still paint, never the animated jets. Limit backing store
  // per page so replaying a campaign can't accumulate unbounded texture data.
  const sprites=new Map();
  let pixels=0;
  function prop(c,x,y,w,h,kind,theme=0,t=0){
    const seed=((abs(x)*39+abs(y)*53)|0)%3;
    const key=[w,h,kind,theme,kind==='hedge'||kind==='planter'?seed:0].join('/');
    let img=sprites.get(key);
    if(!img&&typeof document!=='undefined'){
      const dx=Math.ceil(w*.5+25),dy=Math.ceil(h*.5+max(60,h*.5));
      const canvas=document.createElement('canvas'),p=canvas.getContext('2d');
      canvas.width=dx*3;canvas.height=dy*3;
      p.scale(1.5,1.5);p.translate(dx,dy);
      sculpture(p,w,h,kind,theme,rng(seed+385));
      const area=canvas.width*canvas.height;
      while(pixels+area>4400000&&sprites.size){
        const old=sprites.keys().next().value;
        pixels-=sprites.get(old).area;sprites.delete(old);
      }
      img={canvas,dx,dy,area};sprites.set(key,img);pixels+=area;
    }
    if(img)c.drawImage(img.canvas,x-img.dx,y-img.dy,img.dx*2,img.dy*2);
    else{
      c.save();c.translate(x,y);sculpture(c,w,h,kind,theme,rng(seed+385));c.restore();
    }
    if(kind==='fountain'){
      c.save();c.translate(x,y);c.lineCap='round';flow(c,w,h,t);c.restore();
    }
  }
  return {ground,prop};
})();

;
/* Cake Dog • The Ring Job | deterministic campaign simulation. Coordinates in pixels. */
(()=>{
'use strict'
const W=1460,H=1000,R=18, TAU=Math.PI*2
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
const dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y)
const at=(x,y,type,extra)=>({x,y,type,...extra})
const against=(a,b,r)=>Math.abs(a.x-b.x)<b.w*.5+r && Math.abs(a.y-b.y)<b.h*.5+r
const scripts=[
 {title:"Grand theft bridal",location:"Rose garden",time:"4:37 PM",par:43,action:"Grab three blue feathers. Dash through gifts. Find all three bones for a bonus star.",
 story:"The ring bearer has four paws. The thief has wings. Follow Vesper's trail before the couple says “I do.”",start:[176,753],
 set:[['hedge',365,712,74,308],['hedge',471,341,376,74],['hedge',913,205,80,216],['hedge',1057,677,420,75],['fountain',720,512,170,119],['planter',530,861,193,52],['planter',1290,350,188,65]],
 gifts:[[365,522],[365,464],[715,341],[967,363],[688,707],[747,707],[806,707],[1344,677],[1285,677],[1100,493]],
 bones:[[166,174],[715,796],[1243,846]],heals:[[825,230],[501,626]],
 patrols:[[436,461,575,808,96],[970,462,1316,571,113]],
 targets:[[174,430],[647,196],[992,566]],perch:[1185,190]},
 {title:"Service, please!",location:"The ballroom",time:"6:08 PM",par:49,action:"Bark at each glowing bell, then collect the brass key. A bark also stuns waiters.",
 story:"Vesper flew out through the dumbwaiter. The maître d' has locked the terrace. Ring for service, loudly.",start:[198,533],
 set:[['table',359,313,214,132],['table',493,720,201,129],['table',943,304,194,127],['table',1054,694,220,146],['column',737,176,66,52],['column',738,858,66,52],['planter',737,601,94,196],['column',1247,503,65,53],['gate',1323,827,127,37]],
 gifts:[[359,431],[420,431],[492,819],[736,351],[736,412],[736,473],[1007,414],[1283,298],[1300,718]],
 bones:[[500,157],[636,645],[1320,411]],heals:[[328,854],[962,523]],
 patrols:[[560,258,560,588,145],[239,588,624,506,117],[1151,226,1164,572,147],[846,852,863,207,161],[1102,567,1323,664,145]],
 targets:[[332,546],[1112,151],[751,762]],key:[164,159],exit:[1325,865]},
 {title:"The last crossing",location:"Marina terrace",time:"8:15 PM",par:62,action:"Tow the cake onto each striped dock scale. Keep it there for one second. Bark to black out searchlights.",
 story:"A water taxi can beat a bird to the rooftop. Its boarding ramp needs a counterweight. Six tiers ought to do it.",start:[220,815],
 set:[['planter',391,656,325,65],['planter',402,269,80,231],['planter',779,832,76,163],['planter',784,459,234,68],['planter',1086,302,76,266],['table',489,457,124,89],['table',1007,694,160,109],['column',1266,509,62,58],['gate',1313,222,122,42]],
 gifts:[[230,493],[290,493],[622,654],[682,654],[742,654],[802,654],[779,709],[1043,487],[1102,487],[1161,487],[1219,725]],
 bones:[[189,557],[835,321],[1283,666]],heals:[[645,836],[925,596]],
 patrols:[[198,390,204,112,125],[603,344,982,346,149],[1262,829,1245,600,102]],
 lights:[[165,565,602,564,1.35],[646,178,655,832,.94],[882,552,1337,561,1.31],[984,174,920,420,1.47]],
 targets:[[234,184],[1088,853]],exit:[1313,170]},
 {title:"A bird in the hand",location:"Midnight rooftop",time:"11:56 PM",par:58,action:"Bark near Vesper to stun him, then dash into him. Dodge the ink and the red flight path. Land three hits.",
 story:"One magpie. One very shiny ring. And four minutes until the last dance. Bring the ring home.",start:[300,755],
 set:[['planter',311,300,215,66],['planter',1160,715,203,68],['column',482,614,73,56],['column',982,383,73,56],['fountain',730,500,120,85]],
 gifts:[[360,497],[417,497],[1013,566],[1070,566],[742,207],[664,816]],
 bones:[[178,189],[1317,815],[717,638]],heals:[[163,507],[1326,397],[560,275]],
 patrols:[],perch:[1045,268],exit:[737,844]}
]
const perks=[
 {title:'Thunder bark',desc:'A wider bark that recharges faster.',icon:'bark'},
 {title:'Racing paws',desc:'Quicker dashes with a shorter wait.',icon:'dash'},
 {title:'Royal icing',desc:'Two extra layers of protection.',icon:'heart'}
]
class Chase{
 constructor(i=0,gear=[],hard=false){
  const s=this.s=scripts[i];this.i=i;this.hard=hard;this.gear=[...gear];this.t=0;this.events=[];this.progress=0;this.phase=0;this.status='live'
  this.taps=0;this.hits=0;this.bones=0;this.smashed=0;this.chain=0;this.chainT=0;this.bestChain=0;this.points=0
  this.hp=this.max=(hard?4:5)+(gear.includes(2)?2:0)
  this.limit=hard?Math.ceil(s.par*1.55):0
  this.d=at(...s.start,'dog',{vx:0,vy:0,dx:i===0?0:1,dy:i===0?-1:0,boost:0,cd:0,woof:0,inv:0,knock:0})
  this.cart=at(s.start[0]-(i===0?0:83),s.start[1]+(i===0?85:0),'cart',{vx:0,vy:0})
  this.radius=gear.includes(0)?210:151;this.barkGap=gear.includes(0)?1.25:1.84;this.dashGap=gear.includes(1)?.64:1.07
  this.set=s.set.map(([kind,x,y,w,h])=>({kind,x,y,w,h}))
  for(let [x,y] of s.gifts)this.set.push({kind:'crate',x,y,w:51,h:47})
  this.pick=[...s.bones.map(p=>at(...p,'bone')),...s.heals.map(p=>at(...p,'heart'))]
  this.targets=(s.targets||[]).map(p=>at(...p,['feather','bell','scale'][i],{fill:0}))
  this.guards=s.patrols.map(([x,y,X,Y,speed],k)=>at(x,y,'guard',{x0:x,y0:y,X,Y,v:speed*(hard?1.26:1),u:k*.24%1,sign:1,stun:0}))
  this.lights=(s.lights||[]).map(([x,y,X,Y,v],j)=>at(x,y,'light',{x0:x,y0:y,X,Y,v:v*(hard?1.3:1),off:0,offset:j*1.5}))
  this.bird=s.perch?at(...s.perch,'bird',{state:'hover',stun:0,hits:0,timer:2.6,shot:1.2,dir:-1}):null
  if(s.key)this.key=at(...s.key,'key')
  if(s.exit)this.exit=at(...s.exit,'exit')
  this.ink=[];this.msgT=0
 }
 emit(kind,p=this.d,extra={}){this.events.push({kind,x:p.x,y:p.y,...extra})}
 note(msg,dur=2){this.msg=msg;this.msgT=dur}
 add(n,p){this.chain=this.chainT>0?Math.min(this.chain+1,5):1;this.bestChain=Math.max(this.bestChain,this.chain);this.chainT=3.3;this.points+=n*this.chain;this.emit('points',p,{label:'+'+n*this.chain})}
 damage(p){
  let d=this.d;if(d.inv>0||d.boost>0||this.status!=='live')return
  d.inv=1.78;d.knock=.14;this.hp--;this.hits++;this.chainT=0;this.chain=0
  let n=dist(d,p)||1;d.vx=(d.x-p.x)/n*285;d.vy=(d.y-p.y)/n*285
  this.emit('damage',this.cart)
  if(!this.hp)this.end(false)
 }
 end(ok){
  if(this.status!=='live')return
  this.status=ok?'won':'lost'
  this.stars=ok?(1+(this.bones===3)+(this.t<=this.s.par)):0
  this.score=this.points+this.hp*100+Math.round(Math.max(0,this.s.par-this.t)*10)+(this.hits===0?500:0)
  this.emit(ok?'win':'lose')
 }
 objective(){
  const n=this.progress
  if(this.i===0)return n<3?'Follow the feathers  '+n+'/3':'Bark at the magpie'
  if(this.i===1)return n<3?'Bark at bell '+(n+1)+' of 3':this.phase?'Head to the open gate':'Grab the brass key'
  if(this.i===2)return n<2?'Park the cake on scales  '+n+'/2':'Board the water taxi'
  if(this.phase===2)return 'Bring the ring to the altar'
  if(this.phase===1)return 'Grab the wedding ring!'
  return (this.bird.stun>0?'Dash into Vesper!':'Bark near Vesper')+'  '+this.bird.hits+'/3'
 }
 goal(){
  if(this.i===0)return this.targets.find(a=>!a.done)||this.bird
  if(this.i===1)return this.targets[this.progress]||(this.phase?this.exit:this.key)
  if(this.i===2)return this.targets.filter(a=>!a.done).sort((a,b)=>dist(a,this.d)-dist(b,this.d))[0]||this.exit
  return this.phase===2?this.exit:this.phase===1?this.ring:this.bird
 }
 unlock(){this.set=this.set.filter(a=>a.kind!=='gate');this.emit('unlock',this.exit);this.note('Gate open! Follow the arrow.')}
 place(body,r){
  const d=this.d
  for(let pass=0;pass<2;pass++){
   body.x=clamp(body.x,60+r,W-60-r);body.y=clamp(body.y,85+r,H-55-r)
   for(let p of this.set){
    if(p.broken||!against(body,p,r)) continue
    if(p.kind==='crate'&&(d.boost>0||(body===this.cart&&Math.hypot(body.vx,body.vy)>292))){
     p.broken=true;this.smashed++;this.emit('smash',p);this.add(40,p);continue
    }
    let x=body.x-p.x,y=body.y-p.y,ox=p.w/2+r-Math.abs(x),oy=p.h/2+r-Math.abs(y)
    if(ox<oy){body.x+=Math.sign(x||1)*ox;body.vx=0}
    else{body.y+=Math.sign(y||1)*oy;body.vy=0}
    if(body===d&&p.kind==='crate'&&this.msgT<=0)this.note('Dash to smash gifts!',1.2)
   }
  }
 }
 bark(){
  let {d,bird:b}=this;if(d.woof>0)return
  d.woof=this.barkGap;this.emit('bark',d,{radius:this.radius})
  for(let a of this.guards)if(dist(a,d)<this.radius+16)a.stun=3.4
  for(let a of this.lights)if(dist(a,d)<this.radius+58)a.off=3.75
  this.ink=this.ink.filter(p=>{if(dist(p,d)<this.radius){this.emit('puff',p);return false}return true})
  if(this.i===0&&this.progress===3&&dist(b,d)<this.radius+20){this.end(true);return}
  if(this.i===1&&this.progress<3){
   let bell=this.targets[this.progress]
   if(dist(bell,d)<this.radius+15){
    bell.done=true;this.progress++;this.emit('bell',bell);this.add(180,bell)
    if(this.progress===3)this.note('There’s the key!')
   }
  }
  if(this.i===3&&!this.phase&&dist(b,d)<this.radius+22&&b.stun<=0){
   b.state='stun';b.stun=this.hard?1.55:2.45;this.emit('stun',b);this.note('Dash into Vesper!',b.stun)
  }
 }
 boss(dt){
  const b=this.bird,d=this.d
  if(this.phase===1){
   if(dist(this.ring,d)<47){this.phase=2;this.add(400,d);this.emit('pickup',d);this.note('To the altar!')}
   return
  }
  if(this.phase===2){if(dist(this.exit,d)<68)this.end(true);return}
  if(b.stun>0){
   b.stun=Math.max(0,b.stun-dt)
   if(d.boost>0&&dist(b,d)<70){
    this.emit('smash',b);this.add(320,b);b.stun=0;b.hits++;this.msgT=0;this.ink=[];d.inv=1.15
    if(b.hits===3){this.phase=1;this.ring=at(b.x,b.y,'ring',{vx:0,vy:0});this.place(this.ring,12);this.emit('unlock',b);return}
    b.state='escape';b.timer=.68;b.toX=b.x<W/2?1170:250;b.toY=b.y<H/2?820:177;b.fromX=b.x;b.fromY=b.y;b.shot=1.3;this.note(b.hits===2?'Last hit!':'Two more hits!',1.3)
   }else if(!b.stun){b.state='hover';b.timer=1;b.shot=.8}
   return
  }
  b.timer-=dt;b.dir=d.x>b.x?1:-1
  if(b.state==='escape'){
   const u=Math.min(1,1-b.timer/.68);b.x=b.fromX+u*(b.toX-b.fromX);b.y=b.fromY+u*(b.toY-b.fromY)
   if(b.timer<=0){b.state='hover';b.timer=2}
   return
  }
  if(b.state==='hover'){
   let v=78+15*b.hits, theta=Math.atan2(d.y-b.y,d.x-b.x)
   b.x+=dt*(Math.cos(theta)*v+Math.sin(this.t*2)*65);b.y+=dt*(Math.sin(theta)*v+Math.cos(this.t*3)*49)
   b.shot-=dt
   if(b.shot<=0){
    const n=b.hits+(this.hard?1:0)
    for(let j=-n;j<=n;j++){let a=theta+j*.35,s=167+b.hits*22;this.ink.push(at(b.x,b.y,'ink',{vx:Math.cos(a)*s,vy:Math.sin(a)*s,life:4.8}))}
    b.shot=this.hard?.97:1.48;this.emit('shot',b)
   }
   if(b.timer<=0){b.state='warn';b.timer=this.hard?.55:.91;b.tx=clamp(d.x+Math.cos(theta)*85,112,W-112);b.ty=clamp(d.y+Math.sin(theta)*85,143,H-100)}
  }else if(b.state==='warn'&&b.timer<=0){b.state='dive';this.emit('dash',b)}
  else if(b.state==='dive'){
   const m=Math.hypot(b.tx-b.x,b.ty-b.y)||.1,v=(475+45*b.hits)*dt
   b.x+=(b.tx-b.x)*Math.min(1,v/m);b.y+=(b.ty-b.y)*Math.min(1,v/m)
   if(dist(b,d)<49)this.damage(b)
   if(m<=v){b.state='hover';b.timer=2.5;b.shot=.99}
  }
  b.x=clamp(b.x,103,W-103);b.y=clamp(b.y,140,H-87)
 }
 tick(dt,u={}){
  if(this.status!=='live')return
  this.t+=dt;if(this.limit&&this.t>=this.limit){this.end(false);return}
  this.chainT=Math.max(0,this.chainT-dt);if(!this.chainT)this.chain=0
  this.msgT-=dt
  const {d,cart:c}=this, speed=this.gear.includes(1)?243:220
  for(let n of ['inv','boost','woof','cd','knock']) d[n]=Math.max(0,d[n]-dt)
  let x=u.x||0,y=u.y||0,l=Math.hypot(x,y)
  if(l>0&&d.boost<=0){d.dx=x/l;d.dy=y/l}
  if(u.bark)this.bark()
  if(this.status!=='live')return
  if(u.dash&&d.cd<=0){
   d.boost=.204;d.cd=this.dashGap;d.knock=0;this.emit('dash',d)
   if(this.i===3&&!this.phase&&this.bird.stun>0&&dist(this.bird,d)<182){
    const m=dist(this.bird,d)||1;d.dx=(this.bird.x-d.x)/m;d.dy=(this.bird.y-d.y)/m
   }
  }
  if(d.boost>0){d.vx=588*d.dx;d.vy=588*d.dy}
  else if(!d.knock){let f=1-Math.exp(-dt*20);d.vx+=(x*speed/Math.max(1,l)-d.vx)*f;d.vy+=(y*speed/Math.max(1,l)-d.vy)*f}
  d.x+=d.vx*dt;d.y+=d.vy*dt;this.place(d,R)
  let m=dist(d,c)||1,ax=(d.x-c.x)/m,ay=(d.y-c.y)/m
  // A damped spring keeps the cart's own momentum. Slack lets it swing around corners.
  const a=(m-79)*(m<79?24:87)
  c.vx+=dt*(a*ax-7*c.vx);c.vy+=dt*(a*ay-7*c.vy)
  c.x+=c.vx*dt;c.y+=c.vy*dt;this.place(c,16)
  if(dist(c,d)>168){ // wind the lead back in around a corner
   const v=Math.hypot(d.vx,d.vy)||1
   c.x=d.x-(v>2?d.vx/v:d.dx)*56;c.y=d.y-(v>2?d.vy/v:d.dy)*56
   c.vx=0;c.vy=0;this.place(c,16)
  }
  for(let a of this.guards){
   a.stun=Math.max(0,a.stun-dt);if(a.stun)continue
   const v=a.v/Math.hypot(a.X-a.x0,a.Y-a.y0)
   a.u=clamp(a.u+dt*v*a.sign,0,1);if(!a.u||a.u===1)a.sign*=-1
   a.x=a.x0+(a.X-a.x0)*a.u;a.y=a.y0+(a.Y-a.y0)*a.u
   if(dist(a,d)<38||dist(a,c)<36){
    if(d.boost>0){a.stun=2;this.emit('stun',a);this.add(65,a)}
    else this.damage(a)
   }
  }
  for(let a of this.lights){
   a.off=Math.max(0,a.off-dt)
   let f=.5+.5*Math.sin(this.t*a.v+a.offset)
   a.x=a.x0+(a.X-a.x0)*f;a.y=a.y0+(a.Y-a.y0)*f
   if(!a.off&&(dist(a,d)<58||dist(a,c)<54))this.damage(a)
  }
  if(this.status!=='live')return
  for(let a of this.pick){
   if(a.done||Math.min(dist(a,d),dist(a,c))>42)continue
   if(a.type==='heart'){if(this.hp>=this.max)continue;this.hp++}
   else{this.bones++;this.add(100,a)}
   a.done=true;this.emit('pickup',a)
  }
  if(this.i===0){
   for(let a of this.targets)if(!a.done&&dist(a,d)<48){
    a.done=true;this.progress++;this.add(150,a);this.emit('pickup',a)
    this.note(['','One down! Smash the gifts.','One more feather!','Bark to flush him out!'][this.progress],1.55)
   }
  }else if(this.i===1){
   if(this.progress===3&&!this.phase&&dist(this.key,d)<47){this.phase=1;this.unlock();this.add(260,d)}
   if(this.phase&&dist(this.exit,d)<63)this.end(true)
  }else if(this.i===2){
   for(let a of this.targets){
    if(a.done)continue
    if(dist(a,c)<73){
     a.fill=Math.min(1,a.fill+dt)
     if(a.fill>=1){a.done=true;this.progress++;this.emit('bell',a);this.add(320,a);if(this.progress===2)this.unlock();else this.note('Ramp halfway down!')}
    }else{
     a.fill=Math.max(0,a.fill-dt*.8)
     if(dist(a,d)<70&&this.msgT<=0)this.note('Walk a little past the scale.',1.5)
    }
   }
   if(this.progress===2&&dist(d,this.exit)<61)this.end(true)
  }else{
   this.boss(dt)
   for(let p of this.ink){
    p.x+=p.vx*dt;p.y+=p.vy*dt;p.life-=dt
    if(dist(p,d)<28||dist(p,c)<25){this.damage(p);p.life=0}
   }
   this.ink=this.ink.filter(p=>p.life>0)
  }
 }
}
Object.assign(globalThis,{Chase,acts:scripts,perks,worldW:W,worldH:H})
})()

;
/* Small vector and typography library for the stage and playbill. */
(()=>{
const navy='#10213c',ink='#1C2440',white='#fff9df',gold='#ffcb50',red='#f34a52',teal='#3fe1c6',blue='#234667'
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n))
const clock=s=>Math.floor(s/60)+':'+String(Math.floor(s)%60).padStart(2,'0')
function path(c,fill,stroke,line=2){
 if(fill){c.fillStyle=fill;c.fill()}
 if(stroke){c.lineWidth=line;c.strokeStyle=stroke;c.stroke()}
}
function rect(c,x,y,w,h,r,fill,stroke,line){
 c.beginPath();c.roundRect(x,y,w,h,r);path(c,fill,stroke,line)
}
function poly(c,p,fill,stroke,line){
 c.beginPath();c.moveTo(...p[0]);for(let i=1;i<p.length;i++)c.lineTo(...p[i]);c.closePath();path(c,fill,stroke,line)
}
function dot(c,x,y,r,fill,stroke,line){
 c.beginPath();c.arc(x,y,r,0,Math.PI*2);path(c,fill,stroke,line)
}
function text(c,s,x,y,size,color=white,align='center',family='lil',stroke=null,line=3,max=Infinity){
 c.font=size+'px '+family+', sans-serif';c.textAlign=align;c.textBaseline='middle';c.lineJoin='round'
 const args=[s,x,y];if(isFinite(max))args.push(max)
 if(stroke){c.lineWidth=line;c.strokeStyle=stroke;c.strokeText(...args)}
 c.fillStyle=color;c.fillText(...args)
}
function lines(c,s,x,y,size,width,lead,color=ink,fam='nun',align='center'){
 c.font=size+'px '+fam+', sans-serif'
 let row='',a=[]
 for(let word of s.split(' ')){
  if(c.measureText(row+' '+word).width>width&&row){a.push(row);row=''}
  row+=(row?' ':'')+word
 }
 if(row)a.push(row)
 a.forEach((line,i)=>text(c,line,x,y+(i-(a.length-1)*.5)*lead,size,color,align,fam))
 return a.length
}
function star(c,x,y,r,fill=gold,stroke=navy,n=5){
 let pts=[]
 for(let i=0;i<2*n;i++){
  let a=Math.PI*i/n,v=i%2?r*(n===4?.27:.52):r;pts.push([x+Math.sin(a)*v,y-Math.cos(a)*v])
 }
 poly(c,pts,fill,stroke,r*.14)
}
function icon(c,id,x,y,s,color=white){
 c.save();c.translate(x,y);c.scale(s/24,s/24);c.lineCap='round';c.lineJoin='round'
 const line=(a,w=2.5)=>{c.beginPath();c.moveTo(...a[0]);for(let i=1;i<a.length;i++)c.lineTo(...a[i]);path(c,null,color,w)}
 if(id==='pause'){rect(c,-8,-9,6,18,2,color);rect(c,2,-9,6,18,2,color)}
 if(id==='back'){line([[-1,-8],[-10,0],[-1,8]],3);line([[-9,0],[10,0]],3)}
 if(id==='play'){poly(c,[[-6,-9],[9,0],[-6,9]],color,color,3)}
 if(id==='lock'){rect(c,-8,-1,16,11,2,color);c.beginPath();c.arc(0,-1,6,Math.PI,2*Math.PI);path(c,null,color,3)}
 if(id==='dash'){for(let p of [-7,4])poly(c,[[p-4,-8],[p+1,-8],[p+6,0],[p,8],[p-5,8],[p,0]],color,color,1)}
 if(id==='sound'||id==='mute'||id==='bark'){
  poly(c,[[-11,-3],[-6,-3],[0,-9],[0,9],[-6,3],[-11,3]],color,color,2)
  if(id==='mute'){line([[5,4],[12,-4]]);line([[5,-4],[12,4]])}
  else if(id==='bark'){line([[4,-4],[8,-9]]);line([[6,0],[12,0]]);line([[4,4],[8,9]])}
  else for(let r of [6,11]){c.beginPath();c.arc(-1,0,r,-.8,.8);path(c,null,color,2.4)}
 }
 if(id==='heart'){c.beginPath();c.moveTo(0,9);c.bezierCurveTo(-20,-4,-6,-14,0,-6);c.bezierCurveTo(6,-14,20,-4,0,9);path(c,color,color,1.5)}
 if(id==='map'){for(let a of [-7,0,7]){let v=a?-2:2;poly(c,[[a-2,-8+v],[a+2,-8-v],[a+2,8-v],[a-2,8+v]],color,color,1)}}
 if(id==='repeat'){c.beginPath();c.arc(0,0,8,-1.4,Math.PI*1.14);path(c,null,color,3);poly(c,[[-12,-2],[-6,-9],[-3,0]],color)}
 if(id==='close'){line([[-7,-7],[7,7]],3);line([[-7,7],[7,-7]],3)}
 if(id==='ok')line([[-8,0],[-2,6],[8,-6]],4)
 if(id==='info'){dot(c,0,-7,2.3,color);line([[0,-1],[0,8]],3.5)}
 c.restore()
}
window.Ink={navy,ink,white,gold,red,teal,blue,rect,poly,dot,path,text,lines,star,icon,clamp,clock}
})()

;
/* Encore records anonymous local positions at 10 Hz, with a hard length cap.
   No names, no input stream and no writes until the player finishes the act. */
(()=>{
'use strict'
class Pace {
 constructor(g,data){
  this.trace=[];this.past=null
  if(Array.isArray(data)&&data.length>=4&&data.length<=5000&&data.length%2===0&&data.every((v,i)=>Number.isInteger(v)&&v>=0&&v<=(i%2?worldH:worldW)))this.past=data
  this.capture(g)
 }
 capture(g){
  if(this.trace.length>=5000)return
  if(this.trace.length<=Math.floor(g.t*10)*2)this.trace.push(Math.round(g.d.x),Math.round(g.d.y))
 }
 render(c,g){
  if(!this.past)return
  let f=g.t*10,n=Math.floor(f),a=this.past,l=n*2
  if(l+3>=a.length)return
  let dx=a[l+2]-a[l],dy=a[l+3]-a[l+1],x=a[l]+(f-n)*dx,y=a[l+1]+(f-n)*dy
  if(Math.hypot(g.d.x-x,g.d.y-y)<65)return
  const m=Math.hypot(dx,dy)||1
  c.save();c.globalAlpha=.36
  Cast.dog(c,x,y,g.t,dx/m,dy/m,10*m,1)
  c.globalAlpha=.88
  Ink.text(c,'BEST',x,y-69,12,Ink.teal,'center','lil',Ink.navy,3)
  c.restore()
 }
}
window.Pace=Pace
})()

;
/* Camera, particles, depth sorting and in-world instructions. */
(()=>{
'use strict'
const {navy,ink,white,gold,red,teal,blue,rect,poly,dot,path,text,star,icon,clamp,clock}=Ink
const TAU=Math.PI*2,W=worldW,H=worldH
function ring(c,x,y,r,fill,stroke,l=3,end=1){
 c.beginPath();c.arc(x,y,r,-Math.PI*.5,TAU*end-Math.PI*.5);path(c,fill,stroke,l)
}
function pill(c,x,y,s,color=white,width=130){
 rect(c,x-width/2,y-13,width,26,13,navy,color,1.6)
 text(c,s,x,y+1,15,color,'center','lil',null,0,width-13)
}
class Stage{
 constructor(g){
  this.g=g;this.dust=[];this.shake=0;this.flash=0;this.x=g.d.x;this.y=g.d.y
  this.bg=document.createElement('canvas');this.bg.width=W;this.bg.height=H
  SetArt.ground(this.bg.getContext('2d'),W,H,g.i,622+g.i*41)
 }
 effects(events){
  for(let e of events){
   let {kind,x,y}=e
   if(kind==='points'){
    let near=this.dust.find(p=>p.kind==='points'&&p.t<.35&&Math.hypot(x-p.x,y-p.y)<73)
    if(near){near.label='+'+(Number(near.label)+Number(e.label));near.t=0;continue}
   }
   if(kind==='damage'){this.shake=10;this.flash=.34}
   if(kind==='smash')this.shake=5
   if(['points','bark','bell','stun','unlock'].includes(kind))this.dust.push({...e,t:0,life:kind==='points'?.82:.48})
   if(['pickup','smash','damage','dash','puff','bell','stun','unlock','win'].includes(kind)){
    let n=kind==='smash'?24:kind==='win'?75:13
    for(let j=0;j<n;j++){
     let a=Math.random()*TAU,v=55+Math.random()*160
     this.dust.push({x,y:y-14,vx:Math.cos(a)*v,vy:Math.sin(a)*v-88,t:0,life:.34+Math.random()*.38,size:2+Math.random()*5,kind:'bit',
      color:(kind==='damage'?[red,white,'#ffa7ad']:kind==='dash'?[white,'#fff0cd']:kind==='smash'?[red,white,gold]:[gold,white,teal])[j%3]})
    }
   }
  }
 }
 draw(c,w,h,dt,motion,touch,playing){
  let g=this.g,d=g.d,cart=g.cart,t=g.t,goal=g.goal()
  const tall=h>w*1.12, z=tall?Math.min(w/467,h/730):Math.min(w/1030,h/603),vw=w/z,vh=h/z
  if(!playing)dt=0
  const mx=clamp((d.x+cart.x*.12)/1.12+d.vx*.12,vw*.5,W-vw*.5)
  const my=clamp((d.y+cart.y*.12)/1.12+d.vy*.088+(touch?30:0),vh*.5,H-vh*.5)
  const ease=1-Math.exp(-dt*9)
  this.x+=(mx-this.x)*ease;this.y+=(my-this.y)*ease
  let bx=vw>W?(vw-W)/2:-clamp(this.x-vw/2,0,W-vw)
  let by=vh>H?(vh-H)/2:-clamp(this.y-vh/2,0,H-vh)
  const followX=clamp(d.x+bx,Math.min(114,vw*.32),vw-Math.min(114,vw*.32))
  const followY=clamp(d.y+by,tall?172:138,vh-(touch?156:95))
  bx+=followX-(d.x+bx);by+=followY-(d.y+by)
  this.shake=Math.max(0,this.shake-dt*33);this.flash=Math.max(0,this.flash-dt)
  if(motion&&this.shake){bx+=this.shake*(Math.random()-.5);by+=this.shake*(Math.random()-.5)}
  c.save();c.fillStyle=['#335941','#733b36','#534560','#142844'][g.i];c.fillRect(0,0,w,h)
  c.scale(z,z);c.translate(bx,by);c.lineJoin='round';c.lineCap='round'
  c.drawImage(this.bg,0,0)
  for(let a of g.lights){
   c.save();c.globalAlpha=a.off?.18:.94
   const gra=c.createLinearGradient(a.x,a.y-240,a.x,a.y)
   gra.addColorStop(0,'#fffae800');gra.addColorStop(1,'#ffe28475')
   poly(c,[[a.x-103,a.y-238],[a.x-89,a.y-238],[a.x+58,a.y],[a.x-58,a.y]],gra)
   dot(c,a.x,a.y,57,'#fff28973',red,3);ring(c,a.x,a.y,50,null,white,1.6)
   icon(c,'close',a.x,a.y,24,red);c.restore()
  }
  if(g.i===2){
   for(let a of g.targets){
    const col=a.done?teal:gold
    c.save();c.translate(a.x,a.y)
    dot(c,0,0,73,ink,col,3);dot(c,0,0,63,'#2b4056',white,2)
    c.save();c.beginPath();c.arc(0,0,60,0,TAU);c.clip()
    for(let k=-90;k<100;k+=21)poly(c,[[k-38,63],[k-29,63],[k+44,-63],[k+35,-63]],'#ffffff17')
    c.restore()
    if(a.fill>0)ring(c,0,0,68,null,teal,8,a.fill)
    if(a.done)icon(c,'ok',0,0,45,teal)
    else {text(c,'CAKE',0,-7,21,white);text(c,'HERE',0,13,18,gold)}
    c.restore()
   }
  }
  if(goal===g.exit){
   let {x,y}=goal
   dot(c,x,y,56+Math.sin(t*4)*5,'#1defb88c',white,3)
   for(let i=0;i<3;i++)ring(c,x,y,20+(t*28+i*13)%39,null,teal,3)
   icon(c,'ok',x,y,31)
  }
  let bird=g.bird
  if(bird&&bird.state==='warn'){
   c.beginPath();c.moveTo(bird.x,bird.y);c.lineTo(bird.tx,bird.ty);path(c,null,'#ee264877',45);path(c,null,red,4)
   dot(c,bird.tx,bird.ty,40,'#ff294455',white,3);icon(c,'close',bird.tx,bird.ty,33)
  }
  for(let a of g.guards)if(!a.stun){
   dot(c,a.x,a.y,30,'#94284826','#e54c48',2)
  }
  if(goal&&goal!==g.exit&&goal.type!=='scale'){
   let r=goal.type==='bird'?54:36
   dot(c,goal.x,goal.y,r,'#fff3af6b',white,2)
   ring(c,goal.x,goal.y,r+4+Math.sin(t*4)*5,null,gold,3)
  }
  if((goal.type==='bell'||goal.type==='bird')&&Math.hypot(goal.x-d.x,goal.y-d.y)<g.radius+20&&d.woof<=0){
   c.save();c.setLineDash([5,10]);ring(c,d.x,d.y,g.radius,'#2ae3ba17',white,2);c.restore()
  }
  if(g.i===3&&d.boost>0&&motion)dot(c,d.x,d.y,34,'#ffffff40',teal,2)
  if(g.pace)g.pace.render(c,g)
  const sorted=g.set.filter(p=>!p.broken).concat(g.pick.filter(p=>!p.done),g.guards,d,cart)
  if(g.i<=1)sorted.push(...g.targets.filter(p=>!p.done))
  if(goal===g.key||goal===g.ring)sorted.push(goal)
  sorted.sort((a,b)=>a.y-b.y)
  // Draw the silk tether just under the two characters.
  const low=Math.min(cart.y,d.y)
  let tether=true
  for(let p of sorted){
   if(tether&&p.y>=low){
    c.beginPath();c.moveTo(d.x+Math.sign(d.dx)*6,d.y-23);c.quadraticCurveTo((d.x+cart.x)/2,(d.y+cart.y)/2-7,cart.x,cart.y-10)
    path(c,null,ink,5.7);path(c,null,'#f43247',3.5);tether=false
   }
   let {x,y}=p
   if(x+bx<-(p.w||90)||x+bx>vw+(p.w||90)||y+by<-120||y+by>vh+200)continue
   if(p.kind)SetArt.prop(c,x,y,p.w,p.h,p.kind,g.i,t)
   else if(p===cart){c.save();if(d.inv&&Math.sin(t*28)>0)c.globalAlpha=.53;Cast.cart(c,x,y,t,p.vx,p.vy,g.hp/g.max);c.restore()}
   else if(p===d){
    if(p.boost>0){
     for(let i=0;i<4;i++){
      let a=p.x-p.dx*(i*10+28)+p.dy*(i*7-16),b=p.y-20-p.dy*(i*10+28)-p.dx*(i*7-16)
      c.beginPath();c.moveTo(a,b);c.lineTo(a-p.dx*29,b-p.dy*29);path(c,null,white,3)
     }
    }
    Cast.dog(c,x,y,t,p.dx,p.dy,Math.hypot(p.vx,p.vy),g.hard?2:g.gear.length===3?1:0)
   }
   else if(p.type==='guard')Cast.guard(c,x,y,t,(p.X-p.x0)*p.sign<0?-1:1,!!p.stun)
   else{
    c.save();if(p.type==='bell'&&p!==goal)c.globalAlpha=.48
    Cast.item(c,x,y,t,p.type);c.restore()
   }
  }
  if(bird&&!g.phase)Cast.bird(c,bird.x,bird.y-(bird.state==='escape'?85*Math.sin(bird.timer/.68*Math.PI):0),t,bird.dir,g.i===3,!!bird.stun)
  for(let a of g.ink){dot(c,a.x,a.y-6,14,ink,red,3);dot(c,a.x-3,a.y-11,3,white)}
  // Active objective tag and direction marker stay within the safe area.
  let gx=goal.x,gy=goal.y-(goal.type==='bird'?(g.i===3?119:84):goal.type==='scale'?97:66)+Math.sin(t*3)*3
  let label={bird:goal.stun?'DASH!':'BARK',bell:'BARK',exit:g.i===3?'ALTAR':'EXIT',feather:'TRAIL',key:'KEY',ring:'RING',scale:'PARK'}[goal.type]
  const range=Math.hypot(gx-d.x,goal.y-d.y)
  const safeY=(tall?121:82)/z
  const off=gx+bx<41||gx+bx>vw-41||gy+by<safeY||goal.y+by>vh-(touch?127:70)/z
  if(!off){
   const tagWidth=label.length*10+19
   pill(c,gx,gy,label,gold,tagWidth)
   poly(c,[[gx-6,gy+12],[gx+6,gy+12],[gx,gy+20]],gold)
  }else{
   const vx=gx-d.x,vy=goal.y-d.y
   const l=Math.min(1,((vx>0?vw-40:40)-bx-d.x)/(vx||.001),((vy>0?vh-(touch?143:73)/z:safeY+12)-by-d.y)/(vy||.001))
   let xx=clamp(d.x+bx+vx*(l>0?l:1),40,vw-40)-bx,yy=clamp(d.y+by+vy*(l>0?l:1),safeY+10,vh-(touch?141:68)/z)-by
   if(range>54){
    c.save();c.translate(xx,yy);c.rotate(Math.atan2(vy,vx))
    dot(c,0,0,20,navy,gold,2.5)
    poly(c,[[29,0],[16,-7],[16,7]],gold)
    poly(c,[[10,0],[-7,-9],[-4,0],[-7,9]],white);c.restore()
   }
  }
  for(let p of this.dust){
   p.t+=dt;let u=p.t/p.life
   if(u>=1)continue
   c.save();c.globalAlpha=1-u*u
   if(p.kind==='bit'){
    p.x+=p.vx*dt;p.y+=p.vy*dt;p.vy+=dt*374
    star(c,p.x,p.y,p.size,p.color,null,4)
   }else if(p.kind==='points')text(c,p.label,p.x,p.y-54-u*53,21,gold,'center','lil',navy,5)
   else{
    ring(c,p.x,p.y-7,(p.radius||87)*Math.sqrt(u),null,p.kind==='bark'?white:teal,6*(1-u)+1)
    if(p.kind==='bark')text(c,'WOOF!',p.x,p.y-61-u*46,28,white,'center','lil',ink,6)
   }
   c.restore()
  }
  this.dust=this.dust.filter(p=>p.t<p.life)
  c.restore()
  if(this.flash&&motion){c.fillStyle='rgba(255,35,60,'+this.flash*.64+')';c.fillRect(0,0,w,h)}
 }
}
window.Stage=Stage
})()

;
/* All screens share the same controls, programmatic button targets and key bindings. */
(()=>{
'use strict'
const {navy,ink,white,gold,red,teal,blue,rect,poly,dot,path,text,lines,star,icon,clamp,clock}=Ink
const TAU=Math.PI*2
class Playbill{
 constructor(c,poster){this.c=c;this.poster=poster;this.buttons=[];this.hot='';this.down=''}
 draw(a,dt){
  const {c}=this, {w,h,t,mode,g,stage,touch}=a
  this.buttons=[]
  const portrait=h>w*1.12
  const scale=portrait?Math.min(h/704,w/390):Math.min(w/896,h/600)
  const W=this.W=w/scale,H=this.H=h/scale
  this.scale=scale;this.portrait=portrait;this.t=t
  c.save();c.scale(scale,scale);c.lineCap='round';c.lineJoin='round'
  if(mode==='home'||mode==='map'||mode==='help'||mode==='kit'||mode==='classic')this.backdrop(t,mode==='home',a.motion)
  else if(stage)stage.draw(c,W,H,dt,a.motion,touch,mode==='play')
  if(mode==='home')this.home(a)
  else if(mode==='play')this.hud(a)
  else if(mode!=='classic'){
   c.fillStyle=mode==='map'?'#071528ba':'#0d1937a8';c.fillRect(0,0,W,H)
   if(mode==='map')this.map(a)
   else this.sheet(a)
  }
  c.restore()
 }
 hit(x,y){return this.buttons.find(b=>Math.abs(b.x-x/this.scale)<=b.w/2&&Math.abs(b.y-y/this.scale)<=b.h/2)}
 control(id,label,x,y,w,h){this.buttons.push({id,label,x,y,w,h});return id===this.hot||id===this.down}
 button(id,label,x,y,w=235,h=52,variant='navy',symbol=''){
  const c=this.c, active=this.control(id,label,x,y,w,h),p=this.down===id?4:0
  let col=({red,navy,gold,teal,white})[variant],fg=['white','teal','gold'].includes(variant)?navy:white
  c.save();c.translate(x,y+p);if(active)c.scale(1.032,1.032)
  rect(c,-w/2,5-h/2,w,h,15,navy,navy,3)
  rect(c,-w/2,-h/2,w,h,15,col,active?white:navy,3)
  rect(c,3-w/2,3-h/2,w-6,h-6,12,null,variant==='navy'?'#607890':'#ffffff77',1.5)
  if(symbol)icon(c,symbol,22-w/2,0,Math.min(h*.45,23),fg)
  text(c,label,symbol?10:0,1,h*.432,fg,'center','lil',null,0,w-(symbol?55:22))
  c.restore()
 }
 circle(id,label,sym,x,y,r=21){
  const c=this.c,active=this.control(id,label,x,y,r*2+6,r*2+6)
  dot(c,x,y+3,r,navy);dot(c,x,y,r,active?blue:navy,active?gold:white,1.7);icon(c,sym,x,y,r*1.05,white)
 }
 backdrop(t,lit,motion){
  const {W,H,c,poster:p,portrait}=this
  c.fillStyle='#091e39';c.fillRect(0,0,W,H)
  if(p?.width){
   let pw=portrait?Math.max(W,H*.54*p.width/p.height):Math.max(W,H*p.width/p.height)
   let ph=pw*p.height/p.width,px=portrait?Math.max((W-pw)*.74,25-pw*.34):(W-pw)*.53,py=portrait?0:(H-ph)*.45
   c.drawImage(p,px,py,pw,ph)
   const bg=portrait?c.createLinearGradient(0,ph*.38,0,ph):c.createLinearGradient(0,0,W*.57,0)
   if(portrait){bg.addColorStop(0,'#081d3900');bg.addColorStop(.48,'#091e3977');bg.addColorStop(.95,'#091e39')}
   else{bg.addColorStop(0,'#061d30b3');bg.addColorStop(.52,'#041d3470');bg.addColorStop(1,'#051b3600')}
   c.fillStyle=bg;c.fillRect(0,0,W,H)
  }
  if(motion&&lit)for(let i=0;i<29;i++){
   let x=(W*(.05+i*.178)+t*8+Math.sin(i+t*.9)*23)%W,y=(H*1.03-(i*67+t*(6+i%8))%(H*1.04))
   c.save();c.globalAlpha=.58+.28*Math.sin(i+t*2);star(c,x,y,(i%4+1)*1.23,i%3?gold:white,null,4);c.restore()
  }
 }
 home(a){
  const {W,H,c,portrait:p}=this
  const x=p?W/2:Math.min(W*.231,Math.max(191,W*.198)), y=p?H-322:H*.37
  c.save();c.translate(x,y);c.rotate(-.087);let k=p?.73:Math.min(1.01,W/1040)
  c.scale(k,k)
  for(let [s,y0,size,hi,lo] of [['CAKE',-76,132,'#fffde9','#ffda8c'],['DOG',31,153,'#ffcf55','#ff772f']]){
   const fill=c.createLinearGradient(0,y0-49,0,y0+56);fill.addColorStop(0,hi);fill.addColorStop(1,lo)
   text(c,s,0,y0+9,size,navy,'center','lil',navy,22)
   text(c,s,0,y0+6,size,'#d53a3e','center','lil','#d53a3e',6)
   text(c,s,0,y0,size,fill,'center','lil',white,3)
  }
  for(let dir of [-1,1]){
   poly(c,[[125*dir,97],[179*dir,94],[160*dir,117],[176*dir,137],[112*dir,138],[113*dir,114]],'#bc243c',navy,4)
   star(c,dir*152,dir===1?-120:25,18,white,navy,4)
  }
  rect(c,-136,81,272,49,4,red,navy,5)
  text(c,'THE RING JOB',0,108,33,white,'center','lil',navy,2)
  c.restore()
  let yy=p?H-149:y+211*k
  this.button('start',a.record.next?'CONTINUE':'START THE CHASE',x,yy,279,59,'gold','play')
  this.button('map','Chapters',x-73,yy+69,139,44,'navy','map')
  this.button('booth','Photo booth',x+73,yy+69,139,44,'navy')
  this.circle('sound',a.sound?'Mute effects':'Enable effects',a.sound?'sound':'mute',W-35,36)
  this.circle('help','How to play','info',W-89,36)
  text(c,'A RENTLEY GAME   /   MADE WITH AI',x,H-21,12,'#ffefd5','center','lil',navy,2)
 }
 frame(x,y,w,h){
  let c=this.c
  rect(c,x-w/2,y-h/2+7,w,h,26,navy,navy,4)
  rect(c,x-w/2,y-h/2,w,h,26,'#fff4d8',navy,4)
  rect(c,x-w/2+8,y-h/2+8,w-16,h-16,19,null,'#e5b478',1.6)
  for(let dx of [-1,1])for(let dy of [-1,1])star(c,x+dx*(w/2-23),y+dy*(h/2-23),6,'#dd9e5f',null,4)
 }
 map(a){
  const {c,W,H,portrait:p}=this,x=W/2,y=H/2
  this.circle('home','Main menu','back',35,36)
  text(c,'THE WEDDING PARTY',x,y-(p?268:214),p?33:48,white,'center','lil',navy,6)
  let r=a.record
  text(c,(a.hard?'ENCORE    /    RACE THE CLOCK':'STORY MODE')+'    •    '+r.stars.reduce((v,n)=>v+n,0)+' / 12 STARS',x,y-(p?228:168),16,gold)
  for(let i=0;i<4;i++){
   const active=r.next>=i,X=p?x:x-309+206*i,Y=p?y-145+107*i:y-9
   const w=p?342:189,h=p?94:252
   let hover=active&&this.control('level'+i,'Act '+(i+1)+' · '+acts[i].location,X,Y,w,h)
   c.save();c.translate(X,Y);c.rotate((i%2?1:-1)*(p?.013:.036))
   if(hover)c.scale(1.04,1.04)
   this.frame(0,0,w,h)
   if(!active)c.globalAlpha=.6
   let cx=p?-115:0,cy=p?20:-10
   if(!active)icon(c,'lock',cx,cy-21,39,blue)
   else if(i===0)Cast.dog(c,cx,cy,this.t,1,0,0,0)
   else if(i===1)Cast.guard(c,cx,cy+15,this.t,-1,false)
   else if(i===2)Cast.cart(c,cx,cy+15,this.t,0,0,1)
   else Cast.bird(c,cx,cy+14,this.t,-1,!p,false)
   let xx=p?23:0
   text(c,'ACT 0'+(i+1)+'   /   '+acts[i].time,xx,p?-24:-96,14,'#9d3640')
   text(c,acts[i].location,xx,p?-1:27,23,navy,'center','lil',null,0,p?205:166)
   for(let j=0;j<3;j++)star(c,xx+(j-1)*24,p?22:60,10,r.stars[i]>j?gold:'#e9d7b1',r.stars[i]>j?ink:'#baa47a')
   if(!p)text(c,r.best[i]?'Best   '+r.best[i].toFixed(1)+'s':active?'Play':'Locked',0,94,17,blue)
   if(p&&active)icon(c,'play',138,0,20,red)
   c.restore()
  }
  const cleared=a.data.story.next>=4
  if(cleared)this.button('hard',a.hard?'Back to story':'Play Encore',x,y+(p?271:186),224,47,'gold','repeat')
  else text(c,'Finish Act 4 to unlock Encore',x,y+(p?265:183),17,white)
 }
 sheet(a){
  const {W,H,c,portrait:p}=this,{mode:m,g,t,touch}=a,x=W/2,y=H/2,w=p?360:495
  let opt=m==='help'||m==='kit',s=g?.s,final=m==='won'&&g.i===3,paused=m==='pause'
  const h=m==='kit'?495:paused?440:m==='lost'?411:m==='help'?535:499
  this.frame(x,y,w,h)
  const head=(k,title)=>{
   text(c,k,x,y-h/2+42,16,'#ae343f','center','lil',null,0,w-53)
   text(c,title,x,y-h/2+82,p?32:40,navy,'center','lil',null,0,w-42)
  }
  if(m==='intro'){
   head('ACT 0'+(g.i+1)+'    /    '+s.location.toUpperCase()+'    /    '+s.par+'s STAR',s.title)
   let cy=y-68
   if(!g.i){Cast.dog(c,x-45,cy+23,t,1,0,200,0);Cast.bird(c,x+47,cy+25,t,-1,false,false)}
   if(g.i===1){Cast.guard(c,x-35,cy+31,t,1,false);Cast.item(c,x+30,cy+16,t,'bell')}
   if(g.i===2){Cast.cart(c,x,cy+28,t,0,0,1)}
   if(g.i===3){Cast.bird(c,x,cy+47,t,-1,true,false)}
   lines(c,s.story,x,y+11,17,w-52,20)
   rect(c,x-w/2+21,y+57,w-42,83,14,'#ffdfac')
   lines(c,s.action,x,y+99,17,w-66,19,navy,'lil')
   this.button('go',g.i===0?'Let’s go!':'Start act '+(g.i+1),x,y+184,218,51,'red','play')
   this.circle('map','Chapters','back',x-w/2+12,y-h/2+14)
   text(c,g.hard?(g.pace?.past?'RACE YOUR GHOST':'ENCORE')+'    /    '+g.limit+'s TIME LIMIT':touch?'DRAG TO MOVE   •   TAP TO DASH OR BARK':'WASD / ARROWS     •     SPACE  DASH     •     E  BARK',x,y+226,12,blue)
  }else if(m==='kit'){
   head('NEXT STOP    /    '+acts[a.pending].location.toUpperCase(),'Pick an upgrade')
   text(c,'It stays with you for the rest of the chase.',x,y-117,16,blue)
   for(let j=0;j<3;j++){
    let yy=y-44+89*j,locked=a.record.gear.includes(j)
    let hover=!locked&&this.control('perk'+j,perks[j].title,x,yy,w-48,76)
    rect(c,x-w/2+24,yy-38,w-48,76,14,locked?'#e5dbbf':hover?gold:navy)
    let fg=locked||hover?navy:white
    icon(c,locked?'ok':perks[j].icon,x-w/2+53,yy,26,locked?blue:hover?navy:gold)
    text(c,perks[j].title+(locked?'   •   equipped':''),x-w/2+79,yy-11,19,fg,'left')
    text(c,perks[j].desc,x-w/2+79,yy+13,14,fg,'left','nun',null,0,w-114)
   }
   this.button('map','Chapters',x,y+204,150,37,'white')
  }else if(m==='won'){
   head(final?'SPECIAL EDITION    /    THE RIVIERA POST':'ACT 0'+(g.i+1)+'    /    COMPLETE',final?'Dog saves wedding!':['Hot on his tail!','Room service!','All aboard!'][g.i])
   for(let i=0;i<3;i++)star(c,x+(i-1)*69,y-84+(i===1?-9:0),i===1?36:29,i<g.stars?gold:'#e1cdb0',i<g.stars?navy:'#b19678')
   text(c,g.score.toLocaleString('en-US')+' POINTS',x,y-19,27,navy)
   text(c,g.t.toFixed(1)+'s  /  '+s.par+'s     •     '+g.bones+'/3 bones     •     ×'+g.bestChain+' combo',x,y+16,17,blue)
   lines(c,final?(a.hard?'Encore complete. The cake made it to midnight.':'The ring is back. The cake is slightly shorter. Encore mode is open!'):'Earn a star for finishing, another for all three bones and one for beating the clock.',x,y+78,16,w-64,21)
   this.button('next',final?'Wedding edition':'Next act',x,y+151,239,48,'red','play')
   this.button('retry','Replay',x-81,y+207,138,36,'white','repeat');this.button('map','Chapters',x+76,y+207,143,36,'white','map')
  }else if(m==='paper'){
   head('SUNDAY SPECIAL    /    THE RIVIERA POST','Till crumbs do us part')
   c.save();c.translate(x,y-66);c.rotate(-.045)
   rect(c,-131,-63,262,130,3,'#84c7c4',ink,3)
   for(let j=0;j<17;j++)star(c,Math.sin(j*4.7+2)*106,-45+Math.cos(j*1.3)*10,5,white,null,4)
   Cast.cart(c,-63,45,t,20,0,1);Cast.dog(c,14,43,t,1,0,0,a.hard?2:1);Cast.item(c,73,16,t,'ring');c.restore()
   lines(c,'Witnesses say the couple exchanged vows at midnight. Vesper stayed for a slice. The ring bearer ate the evidence.',x,y+68,17,w-63,21)
   this.button('souvenir','Save front page',x,y+146,225,48,'red')
   this.button('map','Chapters',x-77,y+203,148,40,'navy','map');this.button('booth','Photo booth',x+77,y+203,143,40,'white')
  }else if(m==='lost'){
   head(s.location.toUpperCase(),g.hp===0?'Cake down!':'Out of time!')
   Cast.cart(c,x,y-5,t,95,0,.1)
   lines(c,["Dash to smash a gift. Bark to keep the waiters away from the cake.","Bark near the bells. The same bark buys a few seconds to slip past a waiter.","Bark when a spotlight gets close. Pull the dog a step past each scale and wait.","Bark to clear ink and stop a dive. Dash while Vesper is stunned to hit him."][g.i],x,y+49,16,w-60,20)
   this.button('retry','Try again',x,y+115,224,49,'red','repeat');this.button('map','Chapters',x,y+165,164,36,'white')
  }else if(paused){
   head('INTERMISSION    /    ACT 0'+(g.i+1),'Paws for a moment')
   lines(c,g.objective(),x,y-82,20,w-54,21,'#9a3941','lil')
   lines(c,s.action,x,y-18,16,w-60,20)
   this.button('go','Resume',x,y+65,235,52,'red','play')
   this.button('retry','Restart',x-79,y+128,146,43,'white','repeat');this.button('home','Main menu',x+79,y+128,146,43,'white')
   this.button('sound',a.sound?'Sound on':'Sound off',x-79,y+178,146,35,'navy',a.sound?'sound':'mute')
   this.button('motion',a.motion?'Motion on':'Motion off',x+79,y+178,146,35)
  }else if(m==='help'){
   head('A RENTLEY GAME    /    MADE WITH AI','How to play')
   let copy=[['Move','Use WASD or the arrow keys. On a touchscreen, drag on the left side.'],['Dash','Space or Shift smashes gifts and dodges a hit. Tap Dash on touchscreens.'],['Bark','Press E or tap Bark to stun waiters, ring bells and scare the magpie.'],['Protect the cake','Steer clear of red circles. Hearts repair icing. Find three bones and beat the time for extra stars.']]
   for(let j=0;j<4;j++){
    let yy=y-138+81*j; text(c,copy[j][0],x,yy,19,'#ac3442');lines(c,copy[j][1],x,yy+35,15,w-54,17)
   }
   this.button('home','Got it',x,y+202,183,45,'red')
   text(c,a.local?'Progress saves in this browser':'Progress lasts for this session',x,y+243,13,blue)
  }
 }
 hud(a){
  const {W,H,c,portrait:p}=this,{g,touch}=a,{d}=g
  const pad='#0d2344ed'
  const ww=p?144:177
  rect(c,12,13,ww,48,16,pad,white,1.6)
  for(let i=0;i<g.max;i++)icon(c,'heart',23+(i+.5)*(ww-22)/g.max,37,Math.min((ww-22)/g.max,26),i<g.hp?'#ff5663':'#697386')
  const x=p?W-122:W-153
  rect(c,x-(p?53:78),13,p?109:165,48,16,pad,white,1.6)
  c.save();c.translate(x-(p?33:54),52);c.scale(.78,.78);Cast.item(c,0,0,0,'bone');c.restore()
  text(c,g.bones+'/3',x-(p?10:23),38,p?15:18,white)
  text(c,clock(g.limit?Math.ceil(g.limit-g.t):g.t),x+(p?28:42),38,p?15:20,g.limit?gold:white)
  this.circle('pause','Pause','pause',W-35,36,22)
  const y=p?91:37,width=p?Math.min(348,W-36):Math.min(384,W-472)
  rect(c,W/2-width/2,y-21,width,43,18,pad,gold,2.4)
  text(c,g.objective(),W/2,y+1,p?20:22,white,'center','lil',null,0,width-21)
  if(g.msgT>0){
   text(c,g.msg,W/2,y+43,19,white,'center','lil',navy,5,Math.min(W-28,419))
  }
  if(g.chain>1)text(c,'×'+g.chain+' COMBO',p?W/2:96,p?H-35:89,19,gold,'center','lil',navy,5)
  const tap=touch||p
  if(tap){
   let j=a.stick,xx=j?j.x:81,yy=j?j.y:H-88
   this.control('stick','Drag to move',xx,yy,121,121)
   c.save();c.globalAlpha=j?.86:.65
   dot(c,xx,yy,54,navy,white,2.5);dot(c,xx,yy,36,null,'#d2edff91',1)
   dot(c,xx+(j?j.vx*31:0),yy+(j?j.vy*31:0),22,white,navy,2)
   c.restore()
  }else{
   rect(c,15,H-64,218,47,14,pad,white,1.6)
   text(c,'WASD  /  ARROWS    Move',124,H-39,17,white)
   text(c,(g.points||0).toLocaleString('en-US')+' pts',W/2,H-32,17,white,'center','lil',navy,4)
  }
  for(let j=0;j<2;j++){
   const b=j===1, k=b?'bark':'dash',l=b?'Bark':'Dash',u=b?d.woof/g.barkGap:d.cd/g.dashGap
   const xx=W-(tap?(b?55:137):(b?79:226)),yy=H-(tap?(b?107:64):41)
   let fg=b?teal:gold
   if(tap){
    this.control(k,l,xx,yy,79,79)
    dot(c,xx,yy+4,37,navy);dot(c,xx,yy,37,u?blue:fg,navy,3);dot(c,xx,yy,33,null,white,1.5)
    if(u){c.beginPath();c.arc(xx,yy,34,-1.57,(1-u)*TAU-1.57);path(c,null,fg,5)}
    icon(c,k,xx,yy-8,26,u?white:navy);text(c,l,xx,yy+15,16,u?white:navy)
   }else{
    const hover=this.control(k,l,xx,yy,133,47)
    rect(c,xx-66,yy-23,133,47,14,pad,hover?gold:white,1.6)
    icon(c,k,xx-44,yy,22,u?'#9ba7bb':fg)
    text(c,b?'E   Bark':'Space   Dash',xx+13,yy+1,16,white)
    if(u)rect(c,xx-51,yy+16,102*(1-u)+.1,3,1,fg)
   }
  }
 }
}
window.Playbill=Playbill
})()

;
/* A private front page from the player's best times. No identifiers or uploads. */
(()=>{
const {navy,ink,white,gold,red,teal,blue,rect,poly,dot,path,text,lines,star,icon,clamp,clock}=Ink
function souvenir(record,hard){
 const page=document.createElement('canvas');page.width=1080;page.height=1350
 const c=page.getContext('2d');c.scale(2,2);c.lineJoin='round'
 c.fillStyle='#fbefd4';c.fillRect(0,0,540,675)
 rect(c,13,13,514,649,3,null,navy,2);rect(c,18,18,504,639,3,null,navy,1)
 const rule=(y,n=1)=>rect(c,31,y,478,n,0,navy)
 text(c,'THE RIVIERA POST',270,63,48,navy,'center','abr',null,0,475)
 rule(98,3);rule(103)
 text(c,'SUNDAY SPECIAL',35,119,12,navy,'left')
 text(c,hard?'ENCORE EDITION':'WEDDING EDITION',270,119,12,'#ab283c')
 text(c,'ONE BISCUIT',505,119,12,navy,'right')
 rule(133)
 text(c,'DOG SAVES WEDDING!',270,173,48,navy,'center','lil',null,0,471)
 let sky=c.createLinearGradient(0,210,0,405);sky.addColorStop(0,'#183356');sky.addColorStop(.57,'#696598');sky.addColorStop(1,'#f49777')
 rect(c,32,208,476,204,0,sky,navy,2)
 dot(c,426,260,28,'#fff2b7')
 for(let i=0;i<31;i++){
  const x=32+i*15.3,h=26+Math.sin(i*4.7)*12+(i%4)*7
  rect(c,x,381-h,16,h,0,navy)
  for(let j=0;j<3;j++)if((i+j)%3!==1)rect(c,x+5,387-h+j*7,4,4,0,gold)
 }
 rect(c,33,375,474,36,0,'#d98768')
 for(let j=0;j<45;j++)star(c,54+(j*177.3)%427,223+(j*71.9)%135,2+j%4,[gold,teal,white][j%3],null,4)
 c.save();c.translate(156,392);c.scale(2.16,2.16);Cast.cart(c,0,0,1,17,0,1);c.restore()
 c.save();c.translate(310,390);c.scale(2.63,2.63);Cast.dog(c,0,0,2,1,0,0,hard?2:0);c.restore()
 c.save();c.translate(429,361);c.scale(1.32,1.32);Cast.item(c,0,0,1,'ring');c.restore()
 lines(c,'Witnesses confirm the ring is back. The six-tier cake was last seen making a sharp left into the ballroom.',270,444,16,456,20)
 rule(478);text(c,'THE CHASE IN NUMBERS',270,499,15,'#a12a41')
 for(let i=0;i<4;i++){
  const x=48+(i%2)*230,y=529+Math.floor(i/2)*39
  text(c,acts[i].location,x,y,14,navy,'left')
  text(c,record.best[i].toFixed(1)+'s',x+199,y,15,navy,'right')
  for(let j=0;j<3;j++)star(c,x+118+j*13,y,6,j<record.stars[i]?gold:'#ded2b8',ink)
 }
 rule(592,2);text(c,'Personal bests   /   '+record.stars.reduce((v,n)=>v+n,0)+' of 12 stars',270,611,16,navy)
 text(c,'CAKE DOG   •   THE RING JOB    /    A RENTLEY GAME MADE WITH AI',270,638,11,blue)
 return page
}
window.souvenir=souvenir
})()

;
/* Procedural sound effects only. No score, samples, remote audio or loops. */
(()=>{
let ac,noise,master
function unlock(){
 try{
  if(!ac){
   const Audio=window.AudioContext||window.webkitAudioContext;if(!Audio)return
   ac=new Audio();master=ac.createGain();master.gain.value=.48;master.connect(ac.destination)
   noise=ac.createBuffer(1,ac.sampleRate*.85,ac.sampleRate)
   let a=noise.getChannelData(0)
   for(let i=0;i<a.length;i++)a[i]=Math.random()*2-1
  }
  if(ac.state==='suspended')ac.resume().catch(()=>{})
 }catch{}
}
function fx(k){
 if(!ac||ac.state!=='running')return
 function one(type,start,end,duration,vol,wait=0,Q=.8){
  const t=ac.currentTime+wait,env=ac.createGain(),f=ac.createBiquadFilter()
  let src=type==='air'?ac.createBufferSource():ac.createOscillator()
  let pitch
  if(type==='air'){src.buffer=noise;f.type='bandpass';f.Q.value=Q;pitch=f.frequency}
  else {src.type=type;f.frequency.value=2200;pitch=src.frequency}
  pitch.setValueAtTime(start,t);pitch.exponentialRampToValueAtTime(end,t+duration)
  env.gain.setValueAtTime(.0001,t);env.gain.exponentialRampToValueAtTime(vol,t+.009);env.gain.exponentialRampToValueAtTime(.0001,t+duration+.01)
  src.connect(f);f.connect(env);env.connect(master);src.start(t);src.stop(t+duration+.025)
 }
 if(k==='bark'){
  one('air',950,180,.21,.82,0,2);one('sawtooth',314,91,.165,.22);one('triangle',570,143,.144,.23,.018)
 }else if(k==='dash'||k==='shot'){one('air',2900,270,.284,.7);one('air',350,1110,.143,.38)}
 else if(k==='smash'||k==='damage'||k==='lose'){
  one('air',1630,51,.31,.96);one('sine',167,34,.235,.63);one('air',3550,120,.28,.56,.066)
 }else if(k==='bell'){
  one('sine',1411,1410,.51,.22);one('sine',3156,3089,.34,.11)
 }else if(k==='win'||k==='unlock'){
  for(let i=0;i<23;i++)one('air',2200+Math.random()*1800,410,.085,.56,i*.033)
  one('air',610,2570,.7,.31)
 }else if(k==='pickup'||k==='stun'){one('sine',513,1362,.122,.34);one('air',1680,4111,.212,.24)}
 else if(k==='tap'){one('air',1400,750,.085,.44);one('sine',355,123,.088,.21)}
}
window.Foley={unlock,fx}
})()

;
(()=>{
'use strict'
const $=s=>document.getElementById(s),board=$('board'),ctx=board.getContext('2d',{alpha:false}),menu=$('menu')
const cover=new Image(),ui=new Playbill(ctx,cover),key='rentley.ringjob.v1',empty=()=>({next:0,gear:[],stars:[0,0,0,0],best:[0,0,0,0]})
let frame,keys={},joystick=null,pressed=null,menuState='',input={},last=0,bank=0,dirty=true,coarse=matchMedia('(pointer:coarse)').matches
const a={w:0,h:0,t:0,data:{story:empty(),encore:empty()},sound:true,motion:!matchMedia('(prefers-reduced-motion:reduce)').matches,hard:false,touch:coarse,local:true,
 mode:'home',pending:0,get record(){return this.hard?this.data.encore:this.data.story}}
try{
 let saved=JSON.parse(localStorage.getItem(key))
 if(saved){
  for(const k of ['story','encore']){
   const s=saved[k]
   if(s&&Number.isInteger(s.next)&&s.next>=0&&s.next<=4&&['stars','best','gear'].every(p=>Array.isArray(s[p])&&s[p].every(n=>Number.isFinite(n)&&n>=0))&&s.stars.length===4&&s.stars.every(n=>Number.isInteger(n)&&n<=3)&&s.best.length===4&&s.gear.length<=Math.min(3,s.next)&&s.gear.every(n=>[0,1,2].includes(n))&&new Set(s.gear).size===s.gear.length)a.data[k]=s
  }
  a.sound=saved.sound!==false;if(typeof saved.motion==='boolean')a.motion=saved.motion
 }
}catch{a.local=false}
/* Limit links to known campaign tags. Shared photo details stay inside the game. */
const q=new URLSearchParams(location.search),shared=new URLSearchParams()
for(const k of ['w','take','r','f'])if(q.has(k))shared.set(k,q.get(k).slice(0,32))
const photoEntry=q.get('utm_source')==='photo'||q.has('take')||q.has('f')
if(q.has('f')||q.has('r')||q.has('take')||q.has('w')){
 const clean=new URL(location.href)
 for(const k of ['w','take','r','f'])clean.searchParams.delete(k)
 try{history.replaceState(null,'',clean)}catch{}
}
window.goatcounter=window.goatcounter||{}
window.goatcounter.referrer=function(url){try{return new URL(url).origin}catch{return ''}}
function count(action){
 try{window.goatcounter.count?.({path:'cakedog-'+action,title:'Cake Dog · '+action,event:true})}catch{}
}
const dialog=$('review'),form=$('review-form'),button=$('send-note'),receipt=$('receipt')
let screenName='',sending=false,received=false
function extras(){
 let active=['home','pause','won','lost','paper'].includes(a.mode)
 $('to-player').hidden=!active
 $('games').hidden=a.mode!=='home'
 const success=a.mode==='won'||a.mode==='paper'
 $('after').hidden=!success
 const line=$('nextgame')
 if(line)line.hidden=!(success&&a.mode==='won'&&a.g.i%2===0)
 $('other').hidden=Boolean(line&&!line.hidden)
 $('report').textContent=a.mode==='lost'?'Where did you get stuck?':a.mode==='won'?'How was this act?':'Give feedback'
}
$('report').addEventListener('click',()=>{
 if(sending||dialog.open||a.mode==='play'||a.mode==='classic')return
 if(received){form.reset();received=false;receipt.textContent='';button.disabled=false;button.textContent='Send feedback'}
 screenName=({home:'Title screen',paper:'The Riviera Post'})[a.mode]||('Act '+(a.g.i+1)+' / '+a.g.s.location+' / '+a.mode)
 $('where').textContent='CAKE DOG  /  '+screenName
 $('email').hidden=true
 dialog.showModal()
 count('feedback-open')
})
$('close-review').addEventListener('click',()=>dialog.close())
form.addEventListener('submit',async e=>{
 e.preventDefault()
 if(sending||received)return
 const choice=$('reaction').value,note=$('thoughts').value.trim()
 if(!choice&&!note){receipt.textContent='Choose a reaction or add a note first.';return}
 const payload={product:'rentleyai.com',kind:choice==='Something broke'?'bug':'other',
 message:['Cake Dog — The Ring Job',screenName,choice,note].filter(Boolean).join('\n'),
 rating:'',contact:'',page:'/cakedog/',channel:'website'}
 sending=true;button.disabled=true;receipt.textContent='Sending…';$('email').hidden=true
 const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),10000)
 try{
  const r=await fetch('https://rentley-pdf-mcp.rentleyai.workers.dev/feedback',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),credentials:'omit',referrerPolicy:'no-referrer',signal:abort.signal})
  if(!r.ok)throw Error()
  const res=await r.json().catch(()=>null)
  if(res?.ok!==true||res?.error)throw Error()
  received=true;form.reset();button.textContent='Sent';receipt.textContent='Thanks for helping shape Cake Dog!'
  count('feedback-sent')
 }catch{
  button.disabled=false;receipt.textContent='Couldn’t confirm delivery. Your note is still here.'
  $('email').href='mailto:tallmastlabs+feedback@gmail.com?subject=Cake%20Dog%20feedback&body='+encodeURIComponent(payload.message)
  $('email').hidden=false
 }finally{clearTimeout(timer);sending=false}
})

function save(){
 try{localStorage.setItem(key,JSON.stringify({...a.data,sound:a.sound,motion:a.motion}));a.local=true}catch{a.local=false}
}
function size(){
 const r=board.getBoundingClientRect();a.w=Math.max(1,r.width);a.h=Math.max(1,r.height)
 const dpr=Math.min(window.devicePixelRatio||1,2,2150/Math.max(a.w,a.h))
 board.width=Math.round(a.w*dpr);board.height=Math.round(a.h*dpr)
 ctx.setTransform(board.width/a.w,0,0,board.height/a.h,0,0);dirty=true
}
function reset(){
 keys={};pressed=null;input={};ui.hot=ui.down='';joystick=null;a.stick=null;bank=0
}
function screen(mode){
 a.mode=mode;extras();reset();menuState='';dirty=true
}
function load(i,restart=false){
 if(i>a.record.next||i>3||i<0)return
 if(a.record.gear.length<i){a.pending=i;screen('kit');return}
 a.g=new Chase(i,a.record.gear.slice(0,i),a.hard);if(a.hard)a.g.pace=new Pace(a.g,a.record.paces?.[i]);a.stage=new Stage(a.g);screen(restart?'play':'intro')
}
function finish(){
 const g=a.g,r=a.record,i=g.i
 if(g.status==='won'){
  r.stars[i]=Math.max(g.stars,r.stars[i]);r.next=Math.max(i+1,r.next)
  if(g.pace&&(!r.best[i]||g.t<r.best[i])){
   if(!Array.isArray(r.paces))r.paces=[null,null,null,null]
   r.paces[i]=g.pace.trace
  }
  r.best[i]=Math.min(g.t,r.best[i]||Infinity);save()
 }
 count('ring-'+g.status+'-'+(i+1));screen(g.status)
}
function booth(deep=false){
 if(frame)return
 screen('classic');menu.hidden=true
 frame=document.createElement('iframe');frame.title='Cake Dog • 3D photo booth'
 const params=deep?shared:new URLSearchParams()
 params.set('muted',String(!a.sound))
 frame.src='ring-job/booth.html#'+params.toString()
 count('ring-booth')
 document.body.appendChild(frame);frame.focus()
}
function leave(){
 if(!frame)return
 frame.remove();frame=null;menu.hidden=false;screen('home');size()
}
window.addEventListener('message',ev=>{if(frame&&ev.source===frame.contentWindow&&ev.data?.type==='cake-exit'){if(typeof ev.data.sound==='boolean'){a.sound=ev.data.sound;save()}leave()}})
function trigger(id){
 if(id==='sound'){a.sound=!a.sound;save();dirty=true}
 if(a.sound){Foley.unlock();if(!['dash','bark'].includes(id))Foley.fx('tap')}
 if(id==='start')a.record.next===4?screen('map'):load(a.record.next)
 if(id==='home'||id==='map'||id==='help')screen(id)
 if(id==='hard'){a.hard=!a.hard;screen('map')}
 if(id.startsWith('level'))load(Number(id.slice(5)))
 if(id==='go'){if(a.mode==='intro'){count('start');count('ring-act-'+(a.g.i+1))}screen('play')}
 if(id==='retry')load(a.g.i,true)
 if(id==='next'){if(a.g.i===3)screen('paper');else load(a.g.i+1)}
 if(id.startsWith('perk')){
  const n=Number(id.slice(4))
  if(a.record.gear.length<a.pending&&!a.record.gear.includes(n)){a.record.gear.push(n);save();load(a.pending)}
 }
 if(id==='booth')booth()
 if(id==='souvenir'&&a.mode==='paper'){
  const file=document.createElement('a');file.href=souvenir(a.record,a.hard).toDataURL('image/png')
  file.download='Cake-Dog-Riviera-Post.png';document.body.appendChild(file);file.click();file.remove()
 }
 if(id==='pause'&&a.mode==='play')screen('pause')
 if(id==='motion'){a.motion=!a.motion;save();dirty=true}
 if(a.mode==='play'&&(id==='dash'||id==='bark'))input[id]=true
}
function pos(e){
 const r=board.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]
}
function drag(x,y){
 let s=a.stick;if(!s)return
 let dx=x/ui.scale-s.x,dy=y/ui.scale-s.y,n=Math.max(36,Math.hypot(dx,dy))
 s.vx=dx/n;s.vy=dy/n
}
board.addEventListener('pointerdown',e=>{
 e.preventDefault()
 if(e.button!==0)return
 const [x,y]=pos(e),b=ui.hit(x,y)
 if(a.sound)Foley.unlock()
 if(e.pointerType!=='mouse')a.touch=true
 try{board.setPointerCapture(e.pointerId)}catch{}
 if(a.mode==='play'&&(!b||b.id==='stick')&&joystick===null){
  joystick=e.pointerId
  a.stick={x:b?b.x:x/ui.scale,y:b?b.y:y/ui.scale,vx:0,vy:0}
  drag(x,y);return
 }
 if(!b)return
 if(['bark','dash'].includes(b.id)){trigger(b.id);return}
 pressed=e.pointerId;ui.down=b.id;dirty=true
})
board.addEventListener('pointermove',e=>{
 let [x,y]=pos(e)
 if(e.pointerId===joystick){drag(x,y);return}
 if(e.pointerType==='mouse'){let b=ui.hit(x,y);ui.hot=b?.id||'';board.style.cursor=b?'pointer':a.mode==='play'?'crosshair':'default';dirty=true}
})
function release(e){
 if(joystick===e.pointerId){a.stick=null;joystick=null}
 if(pressed===e.pointerId){
  let id=ui.down;ui.down='';pressed=null;dirty=true
  if(e.type==='pointerup'&&ui.hit(...pos(e))?.id===id)trigger(id)
 }
}
for(let k of ['pointerup','pointercancel','lostpointercapture'])board.addEventListener(k,release)
board.addEventListener('contextmenu',e=>e.preventDefault())
window.addEventListener('keydown',e=>{
 if(e.altKey||e.ctrlKey||e.metaKey||frame||document.querySelector('dialog[open]'))return
 const k=e.code
 if(k==='Tab'||((k==='Space'||k==='Enter')&&e.target?.closest?.('#to-player,#after')&&a.mode!=='play'))return
 if((k==='Enter'||k==='Space')&&document.activeElement?.tagName==='BUTTON'&&a.mode!=='play')return
 if(!/^(Arrow\w+|Space|Enter|Escape|ShiftLeft|ShiftRight|Key[AWSDPEMR])$/.test(k))return
 e.preventDefault();keys[k]=1;if(e.repeat)return
 if(a.sound)Foley.unlock()
 if(k==='KeyM')trigger('sound')
 else if(k==='Escape'||k==='KeyP'){
  if(a.mode==='play')trigger('pause')
  else if(a.mode==='pause')trigger('go')
  else if(a.mode!=='home')trigger('home')
 }else if(a.mode==='play'){
  if(k==='Space'||k.startsWith('Shift'))trigger('dash')
  if(k==='KeyE')trigger('bark')
 }else if(k==='Enter'||k==='Space'){
  const id=({home:'start',intro:'go',pause:'go',won:'next',lost:'retry',paper:'map',help:'home'})[a.mode]
  if(id)trigger(id)
 }
})
window.addEventListener('keyup',e=>{keys[e.code]=0})
function pause(){if(a.mode==='play')screen('pause');else reset()}
window.addEventListener('blur',pause)
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause();last=0})
window.addEventListener('resize',()=>{size();reset()})
function access(){
 const id=a.mode+ui.buttons.map(b=>b.label).join('|')
 if(id!==menuState){
  menuState=id;menu.replaceChildren()
  for(let b of ui.buttons){
   if(b.id==='stick')continue
   let bt=document.createElement('button');bt.textContent=b.label
   bt.addEventListener('focus',()=>{ui.hot=b.id;dirty=true})
   bt.addEventListener('click',()=>trigger(b.id));menu.appendChild(bt)
  }
 }
 const say=a.mode==='play'?a.g.objective():a.mode==='intro'?a.g.s.title+'. '+a.g.s.action:a.mode==='home'?'Cake Dog. The Ring Job.':a.mode
 if($('read').textContent!==say)$('read').textContent=say
}
function loop(now){
 const dt=last?Math.max(0,Math.min(.077,(now-last)/1000)):0;last=now
 if(!frame){
  a.t+=a.motion?dt:0
  if(a.mode==='play'){
   const g=a.g
   let x=(keys.ArrowRight||keys.KeyD||0)-(keys.ArrowLeft||keys.KeyA||0)+(a.stick?.vx||0)
   let y=(keys.ArrowDown||keys.KeyS||0)-(keys.ArrowUp||keys.KeyW||0)+(a.stick?.vy||0)
   bank+=dt
   while(bank>=1/90&&g.status==='live'){
    g.tick(1/90,{x,y,...input});if(g.pace)g.pace.capture(g);input={};bank-=1/90
   }
   if(g.events.length){
    a.stage.effects(g.events)
    if(a.sound)for(let e of g.events)Foley.fx(e.kind)
    g.events.length=0
   }
   if(g.status!=='live')finish()
  }
  if(dirty||a.mode==='play'||a.motion&&['home','map','intro','paper','lost'].includes(a.mode)){
   ui.draw(a,dt);access();dirty=false
  }
 }
 requestAnimationFrame(loop)
}
async function start(){
 size();save()
 cover.src='ring-job/cover.jpg'
 await Promise.allSettled([cover.decode(),document.fonts.load('24px lil'),document.fonts.load('17px nun'),document.fonts.load('24px abr')])
 $('load').remove();extras();if(photoEntry)booth(true);requestAnimationFrame(loop)
}
start()
})()
