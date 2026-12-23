/* A small WebGL2 renderer: ink outlines, two-tone sun and shade, soft shadow map, frosting that builds up on people, bloom and lens blur. */
(function (root) {
'use strict';
const V = {
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul: (a, s) => [a[0] * s, a[1] * s, a[2] * s],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len: a => Math.hypot(a[0], a[1], a[2]), norm: a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], mix: (a, b, t) => a.map((v, i) => v + (b[i] - v) * t)
};
// 4x4, column major
const M = {
  id: () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
  mul(a, b) { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; },
  t: (x, y, z) => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1],
  s: (x, y, z) => [x, 0, 0, 0, 0, y === undefined ? x : y, 0, 0, 0, 0, z === undefined ? x : z, 0, 0, 0, 0, 1],
  rx: a => { const c = Math.cos(a), s = Math.sin(a); return [1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]; },
  ry: a => { const c = Math.cos(a), s = Math.sin(a); return [c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]; },
  rz: a => { const c = Math.cos(a), s = Math.sin(a); return [c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; },
  chain: (...m) => m.reduce((a, b) => M.mul(a, b)),
  at: (_, x, y, z, m) => M.chain(M.t(x, y, z), m, M.t(-x, -y, -z)),   // rotate about a joint
  pt: (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]],
  look(e, t, u) { const z = V.norm(V.sub(e, t)), x = V.norm(V.cross(u, z)), y = V.cross(z, x); return [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -V.dot(x, e), -V.dot(y, e), -V.dot(z, e), 1]; },
  persp(fy, a, n, f, ox = 0, oy = 0) { const t = 1 / Math.tan(fy / 2); return [t / a, 0, 0, 0, 0, t, 0, 0, ox, oy, (f + n) / (n - f), -1, 0, 0, 2 * f * n / (n - f), 0]; },
  ortho(w, h, n, f) { return [1 / w, 0, 0, 0, 0, 1 / h, 0, 0, 0, 0, 2 / (n - f), 0, 0, 0, (f + n) / (n - f), 1]; },
  inv(m) { const a = m, b = []; const c = [a[0] * a[5] - a[1] * a[4], a[0] * a[6] - a[2] * a[4], a[0] * a[7] - a[3] * a[4], a[1] * a[6] - a[2] * a[5], a[1] * a[7] - a[3] * a[5], a[2] * a[7] - a[3] * a[6], a[8] * a[13] - a[9] * a[12], a[8] * a[14] - a[10] * a[12], a[8] * a[15] - a[11] * a[12], a[9] * a[14] - a[10] * a[13], a[9] * a[15] - a[11] * a[13], a[10] * a[15] - a[11] * a[14]]; const d = 1 / (c[0] * c[11] - c[1] * c[10] + c[2] * c[9] + c[3] * c[8] - c[4] * c[7] + c[5] * c[6]);
    b[0] = (a[5] * c[11] - a[6] * c[10] + a[7] * c[9]) * d; b[1] = (a[2] * c[10] - a[1] * c[11] - a[3] * c[9]) * d; b[2] = (a[13] * c[5] - a[14] * c[4] + a[15] * c[3]) * d; b[3] = (a[10] * c[4] - a[9] * c[5] - a[11] * c[3]) * d; b[4] = (a[6] * c[8] - a[4] * c[11] - a[7] * c[7]) * d; b[5] = (a[0] * c[11] - a[2] * c[8] + a[3] * c[7]) * d; b[6] = (a[14] * c[2] - a[12] * c[5] - a[15] * c[1]) * d; b[7] = (a[8] * c[5] - a[10] * c[2] + a[11] * c[1]) * d; b[8] = (a[4] * c[10] - a[5] * c[8] + a[7] * c[6]) * d; b[9] = (a[1] * c[8] - a[0] * c[10] - a[3] * c[6]) * d; b[10] = (a[12] * c[4] - a[13] * c[2] + a[15] * c[0]) * d; b[11] = (a[9] * c[2] - a[8] * c[4] - a[11] * c[0]) * d; b[12] = (a[5] * c[7] - a[4] * c[9] - a[6] * c[6]) * d; b[13] = (a[0] * c[9] - a[1] * c[7] + a[2] * c[6]) * d; b[14] = (a[13] * c[1] - a[12] * c[3] - a[14] * c[0]) * d; b[15] = (a[8] * c[3] - a[9] * c[1] + a[10] * c[0]) * d; return b; }
};
const BONES = 22, SPL = 12;
const HEAD = '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2DShadow;\n';
const SKIN = `
layout(location=0) in vec3 aP;layout(location=1) in vec4 aN;layout(location=2) in vec4 aC;layout(location=3) in vec4 aB;
layout(location=4) in vec4 iP;layout(location=5) in vec4 iC;layout(location=6) in vec4 iR;
uniform vec4 uB[${BONES * 3}];uniform int uMode;uniform float uT;uniform vec4 uS[${SPL}];uniform int uSn;
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float ns(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float splat(vec3 p){float s=0.;float n=ns(p*9.)*.6+ns(p*21.)*.4;for(int i=0;i<uSn;i++){vec4 q=uS[i];vec3 d=p-q.xyz;d.y*=d.y<0.?.62:1.1;float r=q.w*(.72+.62*n);s=max(s,1.-length(d)/max(r,.001));}return s;}
vec3 bone(int i,vec4 p){return vec3(dot(uB[i*3],p),dot(uB[i*3+1],p),dot(uB[i*3+2],p));}
void skin(out vec3 P,out vec3 N,out vec3 L){
 L=aP;vec3 n=aN.xyz;vec3 p=aP;
 if(uSn>0){float s=splat(p);p+=n*smoothstep(0.,.35,s)*.030;}
 if(uMode==2){ // instanced tumbling bits
  vec3 q=p*iP.w;float a=iR.w;vec3 k=normalize(iR.xyz+vec3(.001));q=q*cos(a)+cross(k,q)*sin(a)+k*dot(k,q)*(1.-cos(a));vec3 m=n*cos(a)+cross(k,n)*sin(a)+k*dot(k,n)*(1.-cos(a));P=q+iP.xyz;N=m;return;}
 if(uMode==3){ // grass and flowers, bending in the breeze
  float a=iR.x;vec3 q=vec3(p.x*cos(a)+p.z*sin(a),p.y,-p.x*sin(a)+p.z*cos(a))*iP.w;q.y*=iR.y;float b=p.y*p.y*(.10*sin(uT*1.7+iP.x*1.9+iP.z*1.3)+iR.z);q.x+=b;P=q+iP.xyz;N=normalize(vec3(0,1,0)+n*.35);return;}
 int i=int(aB.x),j=int(aB.y);float w=aB.z/255.;vec4 hp=vec4(p,1),hn=vec4(n,0);P=mix(bone(i,hp),bone(j,hp),w);N=mix(bone(i,hn),bone(j,hn),w);}
`;
const LIT = `
uniform vec3 uSun,uSunC,uSkyC,uGndC,uFogC,uEye;uniform float uFog;uniform sampler2DShadow uSh;uniform mat4 uSM;
float shade(vec3 P,vec3 N){vec4 s=uSM*vec4(P+N*.035,1);vec3 q=s.xyz/s.w*.5+.5;if(q.x<0.||q.y<0.||q.x>1.||q.y>1.||q.z>1.)return 1.;float r=0.;float px=1./float(textureSize(uSh,0).x);q.z-=.0012;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)r+=texture(uSh,vec3(q.xy+vec2(x,y)*px*1.15,q.z));return r/9.;}
vec3 light(vec3 alb,vec3 P,vec3 N,float gloss,float soft,float rimk){vec3 E=normalize(uEye-P);float nl=dot(N,uSun);float s=shade(P,N);float k=smoothstep(-.06-soft,.16+soft,nl)*s;
 float up=N.y*.5+.5;vec3 amb=mix(uGndC,uSkyC,up);vec3 c=alb*(amb+uSunC*k);
 c+=alb*alb*vec3(.34,.10,.03)*(1.-abs(k*2.-1.))*.35;           // warm edge where light turns to shade
 float rim=pow(1.-max(dot(N,E),0.),3.2)*rimk;c+=rim*mix(uSkyC,uSunC,.45)*(.25+.75*s)*.55*(alb*.6+.4);
 vec3 H=normalize(uSun+E);float sp=pow(max(dot(N,H),0.),mix(18.,150.,gloss));c+=smoothstep(.35,.60,sp)*gloss*s*uSunC*.42;return c;}
vec3 fog(vec3 c,vec3 P){float d=length(P-uEye);return mix(c,uFogC,1.-exp(-max(d-13.,0.)*uFog));}
`;
const VS = HEAD + SKIN + `uniform mat4 uVP;uniform float uW;uniform vec3 uEye;out vec3 P,N,L;out vec4 C;flat out vec4 Q;
void main(){skin(P,N,L);C=aC;Q=uMode>=2?iC:vec4(1);if(uW>0.){vec3 n=normalize(N);float d=length(uEye-P);P+=n*uW*d*(uMode==2?.55:1.);}gl_Position=uVP*vec4(P,1);}`;
const FS = HEAD + LIT + `in vec3 P,N,L;in vec4 C;flat in vec4 Q;out vec4 o;uniform vec4 uTint;uniform float uW,uT;uniform vec4 uS[${SPL}];uniform vec3 uSC;uniform int uSn;uniform sampler2D uFace;uniform vec4 uFR;uniform vec4 uFB;uniform vec3 uKey[4];uniform float uFlash;
float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float ns(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float splat(vec3 p){float s=0.;float n=ns(p*9.)*.6+ns(p*21.)*.4;for(int i=0;i<uSn;i++){vec4 q=uS[i];vec3 d=p-q.xyz;d.y*=d.y<0.?.62:1.1;float r=q.w*(.72+.62*n);s=max(s,1.-length(d)/max(r,.001));}return s;}
void main(){vec3 n=normalize(N);int m=int(C.a*255.+.5);vec3 a=C.rgb*C.rgb;                       // stored gamma 2
 if(m>=1&&m<=4)a=uKey[m-1]*(C.r*1.2);                                                     // recolourable cloth
 a*=Q.rgb;a*=uTint.rgb;float gloss=m==6?.9:m==7?.55:.12,soft=m==5?.25:.05;
 if(uFR.z>0.&&m==5){vec2 f=(L.xy-uFB.xy)/uFB.zw;if(L.z>uFR.w&&abs(f.x)<.5&&abs(f.y)<.5){vec4 t=texture(uFace,uFR.xy+(vec2(f.x,-f.y)+.5)*vec2(uFR.z,uFR.z*2.));a=mix(a,t.rgb*t.rgb/max(t.a*t.a,.001),t.a);}}
 if(uSn>0){float s=splat(L);float e=.012;if(s>0.){float k=smoothstep(.0,.05,s);vec3 g=vec3(ns(L*26.+3.),ns(L*26.+11.),ns(L*26.+29.))-.5;n=normalize(n+g*.55*k);a=mix(a,uSC*(.93+.1*ns(L*14.)),k);gloss=mix(gloss,.75,k);soft=mix(soft,.22,k);
   if(uFR.z>0.&&m==5&&L.z>uFR.w){vec2 f=(L.xy-uFB.xy)/uFB.zw;if(abs(f.x)<.42&&f.y>-.13&&f.y<.24){vec4 t=texture(uFace,uFR.xy+(vec2(f.x,-f.y)+.5)*vec2(uFR.z,uFR.z*2.));float q=smoothstep(.86,.98,t.a);a=mix(a,t.rgb*t.rgb,q);gloss=mix(gloss,.2,q);}}}}
 if(uW>0.){vec3 k=a*vec3(.20,.13,.17);o=vec4(fog(k+vec3(.012,.008,.02),P),1);return;}
 vec3 c=light(a,P,n,gloss,soft,m==8?0.:1.);if(m==9)c=a*2.2;c=mix(c,vec3(1),uFlash);o=vec4(fog(c,P),1);}`;
const SVS = HEAD + SKIN + `uniform mat4 uVP;void main(){vec3 P,N,L;skin(P,N,L);gl_Position=uVP*vec4(P,1);}`;
const SFS = HEAD + 'void main(){}';
const GVS = HEAD + `layout(location=0) in vec3 aP;uniform mat4 uVP;out vec3 P;void main(){P=aP;gl_Position=uVP*vec4(P,1);}`;
const GFS = HEAD + LIT + `in vec3 P;out vec4 o;uniform vec3 uG0,uG1;uniform vec4 uD[24];uniform int uDn;uniform float uT;uniform vec3 uSC;
float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n2(vec2 x){vec2 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
void main(){vec2 p=P.xz;float n=n2(p*2.3)*.5+n2(p*7.)*.3+n2(p*24.)*.2;float st=smoothstep(-.08,.08,sin(p.x*3.14159/1.03+.2*sin(p.y*.4)));vec3 a=mix(uG0,uG1,st*.55+n*.45);
 float bl=n2(vec2(p.x*60.,p.y*22.));a*=.86+.28*bl;vec3 N=normalize(vec3((n2(p*30.)-.5)*.25,1,(n2(p*30.+9.)-.5)*.25));float g=.05;
 for(int i=0;i<uDn;i++){vec4 d=uD[i];vec2 q=p-d.xy;float r=length(q)/d.z;float s=1.-r-(n2(q*11.+d.w)-.5)*.75;if(s>0.){float k=smoothstep(0.,.06,s);a=mix(a,uSC*.96,k);g=mix(g,.7,k);N=normalize(N+vec3(q.x,0,q.y)/d.z*(1.-smoothstep(0.,.3,s))*1.2*k);}}
 vec3 c=light(a,P,N,g,.1,.25);o=vec4(fog(c,P),1);}`;
const QVS = HEAD + `out vec2 U;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);U=p;gl_Position=vec4(p*2.-1.,1,1);}`;
const SKY = HEAD + `in vec2 U;out vec4 o;uniform mat4 uIVP;uniform vec3 uTop,uHor,uSun,uSunC,uEye;uniform float uT,uStars;
float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n2(vec2 x){vec2 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*n2(p);p=p*2.03+7.;a*=.5;}return s;}
void main(){vec4 w=uIVP*vec4(U*2.-1.,1,1);vec3 d=normalize(w.xyz/w.w-uEye);float h=clamp(d.y*2.6+.25,0.,1.);vec3 c=mix(uHor,uTop,pow(h,.8));
 vec2 q=d.xz/max(d.y+.30,.05)*1.1;float k=fb(q*1.5+uT*.012);float cl=smoothstep(.50,.60,k);c=mix(c,mix(uHor,vec3(1),.75)*(.92+.2*smoothstep(.5,.8,k)),cl*.75*(1.-uStars*.85));
 float s=max(dot(d,uSun),0.);c+=uSunC*(pow(s,18.)*.16+pow(s,300.)*.6);if(uStars>0.){vec2 g=floor(d.xy*220.);float r=h2(g);c+=uStars*step(.992,r)*(.5+.5*sin(uT*2.+r*900.));}o=vec4(c,1);}`;
const DOWN = HEAD + `in vec2 U;out vec4 o;uniform sampler2D uA;uniform vec2 uP;uniform float uK;void main(){vec3 c=vec3(0);for(int y=0;y<2;y++)for(int x=0;x<2;x++)c+=texture(uA,U+(vec2(x,y)-.5)*2.*uP).rgb;c*=.25;o=vec4(c,1);}`;
const BLUR = HEAD + `in vec2 U;out vec4 o;uniform sampler2D uA;uniform vec2 uP;void main(){vec3 c=texture(uA,U).rgb*.227;c+=(texture(uA,U+uP*1.385).rgb+texture(uA,U-uP*1.385).rgb)*.316;c+=(texture(uA,U+uP*3.231).rgb+texture(uA,U-uP*3.231).rgb)*.0703;o=vec4(c,1);}`;
const POST = HEAD + `in vec2 U;out vec4 o;uniform sampler2D uA,uB,uC,uZ;uniform vec2 uNF;uniform vec4 uF;uniform float uT,uV,uFl;uniform vec3 uGr;
float lin(float z){return 2.*uNF.x*uNF.y/(uNF.y+uNF.x-(z*2.-1.)*(uNF.y-uNF.x));}
vec3 tm(vec3 x){x*=.92;return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
float h2(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
void main(){vec3 c=texture(uA,U).rgb,b=texture(uB,U).rgb,g=texture(uC,U).rgb;float z=lin(texture(uZ,U).r);float k=smoothstep(uF.x,uF.y,z)*uF.z+smoothstep(uF.w,uF.w-3.,z)*uF.z;c=mix(c,b,clamp(k,0.,1.));
 c+=max(g-1.05,0.)*.40;c=tm(c);c=mix(vec3(dot(c,vec3(.3,.59,.11))),c,1.10);c*=mix(vec3(1),uGr,.5);vec2 q=U-.5;c*=1.-uV*smoothstep(.35,.95,length(q*vec2(.92,1.)));c+=(h2(U*vec2(1931.,1277.)+uT)-.5)*.018;c=pow(c,vec3(1./2.2));c=mix(c,vec3(1),uFl);o=vec4(c,1);}`;

function make(canvas) {
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }); if (!gl) return null;
  const prog = (v, f) => { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); } gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p)); const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i), nm = a.name.replace('[0]', ''); u[nm] = gl.getUniformLocation(p, a.name); } return { p, u }; };
  const P = { main: prog(VS, FS), sh: prog(SVS, SFS), gnd: prog(GVS, GFS), gsh: null, sky: prog(QVS, SKY), down: prog(QVS, DOWN), blur: prog(QVS, BLUR), post: prog(QVS, POST) };
  const hdr = !!gl.getExtension('EXT_color_buffer_float') || !!gl.getExtension('EXT_color_buffer_half_float'); const CF = hdr ? gl.RGBA16F : gl.RGBA8, CT = hdr ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE;
  const nil = gl.createVertexArray();
  function mesh(g) {         // g: {p,n,c,b,i}
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao); const nV = g.p.length / 3;
    const buf = (d, loc, sz, ty, nm) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, d, gl.STATIC_DRAW); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, sz, ty, nm, 0, 0); };
    buf(g.p instanceof Float32Array ? g.p : new Float32Array(g.p), 0, 3, gl.FLOAT, false);
    buf(g.n instanceof Int8Array ? g.n : Int8Array.from(g.n, v => Math.max(-127, Math.min(127, Math.round(v * 127)))), 1, 4, gl.BYTE, true);
    buf(g.c instanceof Uint8Array ? g.c : new Uint8Array(g.c), 2, 4, gl.UNSIGNED_BYTE, true);
    buf(g.b ? (g.b instanceof Uint8Array ? g.b : new Uint8Array(g.b)) : new Uint8Array(nV * 4), 3, 4, gl.UNSIGNED_BYTE, false);
    const ib = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); const big = nV > 65535; gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, big ? new Uint32Array(g.i) : new Uint16Array(g.i), gl.STATIC_DRAW);
    gl.vertexAttrib4f(4, 0, 0, 0, 1); gl.bindVertexArray(null); return { vao, n: g.i.length, ty: big ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, inst: null };
  }
  function instances(ms, max) { gl.bindVertexArray(ms.vao); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, max * 48, gl.DYNAMIC_DRAW); for (let k = 0; k < 3; k++) { gl.enableVertexAttribArray(4 + k); gl.vertexAttribPointer(4 + k, 4, gl.FLOAT, false, 48, k * 16); gl.vertexAttribDivisor(4 + k, 1); } gl.bindVertexArray(null); ms.inst = { b, data: new Float32Array(max * 12), n: 0, max }; return ms; }
  const upInst = ms => { gl.bindBuffer(gl.ARRAY_BUFFER, ms.inst.b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, ms.inst.data, 0, ms.inst.n * 12); };
  // shadow map
  const SZ = 2048, stex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, stex); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SZ, SZ); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const sfb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, sfb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, stex, 0); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  // face atlas
  const ftex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, ftex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const faces = cv => { gl.bindTexture(gl.TEXTURE_2D, ftex); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); };
  const gvao = gl.createVertexArray(); gl.bindVertexArray(gvao); { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-60, 0, 40, 60, 0, 40, -60, 0, -70, 60, 0, 40, 60, 0, -70, -60, 0, -70]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); gl.bindVertexArray(null); }
  let T = null, samples = 4; const targets = {};
  function target(w, h) {
    const key = w + 'x' + h + 'x' + samples; if (targets[key]) return targets[key]; const tex = (f, ty, a, ww, hh, fl) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, f, ww, hh); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, fl); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, fl); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; };
    const fb = () => gl.createFramebuffer(); const O = { w, h, key };
    O.ms = fb(); gl.bindFramebuffer(gl.FRAMEBUFFER, O.ms); O.rc = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, O.rc); const sm = Math.min(samples, gl.getParameter(gl.MAX_SAMPLES)); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, sm, CF, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, O.rc); O.rz = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, O.rz); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, sm, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, O.rz);
    O.col = tex(CF, CT, 0, w, h, gl.LINEAR); O.z = tex(gl.DEPTH_COMPONENT24, 0, 0, w, h, gl.NEAREST); O.rs = fb(); gl.bindFramebuffer(gl.FRAMEBUFFER, O.rs); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, O.col, 0); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, O.z, 0);
    const lvl = (s) => { const ww = Math.max(2, w >> s), hh = Math.max(2, h >> s), r = { w: ww, h: hh, t: [], f: [] }; for (let i = 0; i < 2; i++) { r.t[i] = tex(CF, CT, 0, ww, hh, gl.LINEAR); r.f[i] = fb(); gl.bindFramebuffer(gl.FRAMEBUFFER, r.f[i]); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, r.t[i], 0); } return r; }; O.a = lvl(1); O.b = lvl(3); return targets[key] = O;
  }
  function free(key) { const O = targets[key]; if (!O) return; [O.col, O.z, ...O.a.t, ...O.b.t].forEach(t => gl.deleteTexture(t)); [O.ms, O.rs, ...O.a.f, ...O.b.f].forEach(f => gl.deleteFramebuffer(f)); gl.deleteRenderbuffer(O.rc); gl.deleteRenderbuffer(O.rz); delete targets[key]; }
  const pal = new Float32Array(BONES * 12), spl = new Float32Array(SPL * 4), ONE = [M.id()];
  const bones = (u, bs) => { const n = Math.min(bs.length, BONES); for (let i = 0; i < n; i++) { const m = bs[i], o = i * 12; pal[o] = m[0]; pal[o + 1] = m[4]; pal[o + 2] = m[8]; pal[o + 3] = m[12]; pal[o + 4] = m[1]; pal[o + 5] = m[5]; pal[o + 6] = m[9]; pal[o + 7] = m[13]; pal[o + 8] = m[2]; pal[o + 9] = m[6]; pal[o + 10] = m[10]; pal[o + 11] = m[14]; } gl.uniform4fv(u.uB, pal.subarray(0, n * 12)); };
  const splats = (u, s) => { const n = s ? Math.min(s.length, SPL) : 0; gl.uniform1i(u.uSn, n); if (n) { for (let i = 0; i < n; i++) spl.set(s[s.length - n + i], i * 4); gl.uniform4fv(u.uS, spl.subarray(0, n * 4)); } };
  const draw = ms => { gl.bindVertexArray(ms.vao); if (ms.inst) { if (ms.inst.n) gl.drawElementsInstanced(gl.TRIANGLES, ms.n, ms.ty, 0, ms.inst.n); } else gl.drawElements(gl.TRIANGLES, ms.n, ms.ty, 0); };
  const K0 = new Float32Array(12).fill(.8);
  /* list items: {mesh, bones|mat, mode, tint, keys, splats, face:{x,y,s,zmin,box}, outline, noShadow} */
  function frame(list, L, cam, dst) {
    const w = dst.w, h = dst.h; T = target(w, h); gl.disable(gl.BLEND);
    // 1 shadows
    const sv = M.look(V.add(L.focus, V.mul(L.sun, 14)), L.focus, [0, 1, 0]), SM = M.mul(M.ortho(5.2, 5.2, 1, 30), sv);
    gl.bindFramebuffer(gl.FRAMEBUFFER, sfb); gl.viewport(0, 0, SZ, SZ); gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.clear(gl.DEPTH_BUFFER_BIT); gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1.5, 2);
    let u = P.sh.u; gl.useProgram(P.sh.p); gl.uniformMatrix4fv(u.uVP, false, SM); gl.uniform1f(u.uT, L.t);
    for (const d of list) { if (d.noShadow) continue; gl.uniform1i(u.uMode, d.mode || 0); bones(u, d.bones || (d.mat ? [d.mat] : ONE)); splats(u, null); if (d.two) gl.disable(gl.CULL_FACE); draw(d.mesh); if (d.two) gl.enable(gl.CULL_FACE); }
    gl.disable(gl.POLYGON_OFFSET_FILL);
    // 2 scene
    gl.bindFramebuffer(gl.FRAMEBUFFER, T.ms); gl.viewport(0, 0, w, h); gl.clear(gl.DEPTH_BUFFER_BIT);
    const VP = M.mul(cam.proj, cam.view); gl.disable(gl.DEPTH_TEST); gl.bindVertexArray(nil); gl.useProgram(P.sky.p); u = P.sky.u; gl.uniformMatrix4fv(u.uIVP, false, M.inv(VP)); gl.uniform3fv(u.uTop, L.top); gl.uniform3fv(u.uHor, L.hor); gl.uniform3fv(u.uSun, L.sun); gl.uniform3fv(u.uSunC, L.sunC); gl.uniform3fv(u.uEye, cam.eye); gl.uniform1f(u.uT, L.t); gl.uniform1f(u.uStars, L.stars || 0); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.enable(gl.DEPTH_TEST);
    const lit = u => { gl.uniform3fv(u.uSun, L.sun); gl.uniform3fv(u.uSunC, L.sunC); gl.uniform3fv(u.uSkyC, L.skyC); gl.uniform3fv(u.uGndC, L.gndC); gl.uniform3fv(u.uFogC, L.fogC); gl.uniform3fv(u.uEye, cam.eye); gl.uniform1f(u.uFog, L.fog); gl.uniformMatrix4fv(u.uSM, false, SM); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, stex); gl.uniform1i(u.uSh, 1); gl.uniformMatrix4fv(u.uVP, false, VP); gl.uniform1f(u.uT, L.t); gl.uniform3fv(u.uSC, L.cream); };
    gl.useProgram(P.gnd.p); u = P.gnd.u; lit(u); gl.uniform3fv(u.uG0, L.g0); gl.uniform3fv(u.uG1, L.g1); const nd = Math.min(24, L.decals.length); gl.uniform1i(u.uDn, nd); if (nd) gl.uniform4fv(u.uD, new Float32Array(L.decals.slice(-nd).flat())); gl.bindVertexArray(gvao); gl.disable(gl.CULL_FACE); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.enable(gl.CULL_FACE);
    gl.useProgram(P.main.p); u = P.main.u; lit(u); gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, ftex); gl.uniform1i(u.uFace, 2);
    for (const d of list) {
      gl.uniform1i(u.uMode, d.mode || 0); bones(u, d.bones || (d.mat ? [d.mat] : ONE)); splats(u, d.splats); gl.uniform4fv(u.uTint, d.tint || [1, 1, 1, 1]); gl.uniform3fv(u.uKey, d.keys || K0); gl.uniform1f(u.uFlash, d.flash || 0);
      if (d.face) { gl.uniform4f(u.uFR, d.face.x, d.face.y, d.face.s, d.face.zmin); gl.uniform4fv(u.uFB, d.face.box); } else gl.uniform4f(u.uFR, 0, 0, 0, 0);
      gl.uniform1f(u.uW, 0); if (d.two) gl.disable(gl.CULL_FACE); draw(d.mesh); if (d.two) gl.enable(gl.CULL_FACE);
      if (d.outline !== 0) { gl.cullFace(gl.FRONT); gl.uniform1f(u.uW, (d.outline || 1) * L.ink); draw(d.mesh); gl.cullFace(gl.BACK); }
    }
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, T.ms); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T.rs); gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT, gl.NEAREST);
    // 3 blur levels, then finish
    gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.bindVertexArray(nil); gl.activeTexture(gl.TEXTURE0);
    const pass = (p, src, f, ww, hh, px, py) => { gl.useProgram(p.p); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.viewport(0, 0, ww, hh); gl.bindTexture(gl.TEXTURE_2D, src); gl.uniform1i(p.u.uA, 0); gl.uniform2f(p.u.uP, px, py); gl.drawArrays(gl.TRIANGLES, 0, 3); };
    const A = T.a, B = T.b; pass(P.down, T.col, A.f[0], A.w, A.h, .5 / w, .5 / h); pass(P.blur, A.t[0], A.f[1], A.w, A.h, 1.5 / A.w, 0); pass(P.blur, A.t[1], A.f[0], A.w, A.h, 0, 1.5 / A.h); pass(P.down, A.t[0], B.f[0], B.w, B.h, 1 / A.w, 1 / A.h); pass(P.blur, B.t[0], B.f[1], B.w, B.h, 1.6 / B.w, 0); pass(P.blur, B.t[1], B.f[0], B.w, B.h, 0, 1.6 / B.h);
    gl.useProgram(P.post.p); u = P.post.u; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, w, h); [T.col, A.t[0], B.t[0], T.z].forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); }); gl.uniform1i(u.uA, 0); gl.uniform1i(u.uB, 1); gl.uniform1i(u.uC, 2); gl.uniform1i(u.uZ, 3); gl.uniform2f(u.uNF, cam.near, cam.far); gl.uniform4fv(u.uF, cam.dof); gl.uniform1f(u.uT, (L.t * 13.7) % 1); gl.uniform1f(u.uV, L.vig); gl.uniform1f(u.uFl, L.flash || 0); gl.uniform3fv(u.uGr, L.grade); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, null); gl.activeTexture(gl.TEXTURE3); gl.bindTexture(gl.TEXTURE_2D, null); gl.activeTexture(gl.TEXTURE0);
  }
  return { gl, mesh, instances, upInst, faces, frame, free, hdr, set samples(v) { samples = v; }, get samples() { return samples; }, targets };
}
/* Shapes built in code. Colours are 0-255, material ids: 0 matte, 1-4 recolourable, 5 skin, 6 glossy, 7 satin, 8 no rim, 9 glowing */
function Geo() { this.p = []; this.n = []; this.c = []; this.b = []; this.i = []; }
Geo.prototype = {
  v(p, n, c, m, b) { this.p.push(p[0], p[1], p[2]); this.n.push(n[0], n[1], n[2], 0); this.c.push(c[0], c[1], c[2], m || 0); this.b.push(b || 0, b || 0, 0, 0); return this.p.length / 3 - 1; },
  grid(nu, nv, fn, c, m, b, X, flip) { // fn(u,v)->point ; normals by differences
    const at = this.p.length / 3, e = 1e-3, tr = X || (p => p); for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { const u = i / nu, w = j / nv, p = tr(fn(u, w)); const du = V.sub(tr(fn(u + e, w)), tr(fn(u - e, w))); let dv = V.sub(tr(fn(u, Math.min(1, w + e))), tr(fn(u, Math.max(0, w - e)))); let n = V.cross(du, dv); if (V.len(n) < 1e-12) { const w2 = w < .5 ? w + .01 : w - .01; const d2 = V.sub(tr(fn(u + e, w2)), tr(fn(u - e, w2))), d3 = V.sub(tr(fn(u, w2 + e)), tr(fn(u, w2 - e))); n = V.cross(d2, d3); } n = V.norm(n); if (flip) n = V.mul(n, -1); this.v(p, n, typeof c === 'function' ? c(u, w, p) : c, m, b); }
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = at + j * (nu + 1) + i, d = a + nu + 1; if (flip) this.i.push(a, d, a + 1, a + 1, d, d + 1); else this.i.push(a, a + 1, d, a + 1, d + 1, d); } return this; },
  ball(x, y, z, rx, ry, rz, c, m, b, q = 14, X) { return this.grid(q, Math.max(4, q * .6 | 0), (u, v) => { const a = -u * Math.PI * 2, t = (v - .5) * Math.PI, k = Math.cos(t); return [x + Math.cos(a) * k * rx, y + Math.sin(t) * (ry === undefined ? rx : ry), z + Math.sin(a) * k * (rz === undefined ? rx : rz)]; }, c, m, b, X); },
  lathe(prof, c, m, b, q = 24, X) { const n = prof.length - 1; const f = v => { const t = Math.max(0, Math.min(.99999, v)) * n, i = t | 0, k = t - i; return [prof[i][0] + (prof[i + 1][0] - prof[i][0]) * k, prof[i][1] + (prof[i + 1][1] - prof[i][1]) * k]; }; return this.grid(q, n, (u, v) => { const r = f(v), a = -u * Math.PI * 2; return [Math.cos(a) * r[0], r[1], Math.sin(a) * r[0]]; }, c, m, b, X); },
  tube(a, bb, ra, rb, c, m, b, q = 10) { const d = V.norm(V.sub(bb, a)), s = V.norm(V.cross(Math.abs(d[1]) > .9 ? [1, 0, 0] : [0, 1, 0], d)), t = V.cross(d, s), L = V.len(V.sub(bb, a)); const R = 6; return this.grid(q, R * 2 + 1, (u, v) => { const k = v * (R * 2 + 1); let y, r; if (k <= R) { const e = (k / R - 1) * Math.PI / 2; y = Math.sin(e) * ra; r = Math.cos(e) * ra; } else { const e = Math.min(1, (k - R - 1) / R) * Math.PI / 2; const g = Math.max(0, Math.min(1, k - R)); if (k < R + 1) { y = L * g; r = ra + (rb - ra) * g; } else { y = L + Math.sin(e) * rb; r = Math.cos(e) * rb; } } const h = -u * Math.PI * 2; return [0, 1, 2].map(i => a[i] + d[i] * y + s[i] * Math.cos(h) * r + t[i] * Math.sin(h) * r); }, c, m, b, null, true); },
  box(x, y, z, sx, sy, sz, c, m, b, X) { const tr = X || (p => p); const f = [[[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[-1, 0, 0], [0, 1, 0], [0, 0, -1]], [[0, 1, 0], [0, 0, 1], [1, 0, 0]], [[0, -1, 0], [0, 0, 1], [-1, 0, 0]], [[0, 0, 1], [1, 0, 0], [0, 1, 0]], [[0, 0, -1], [-1, 0, 0], [0, 1, 0]]]; const o = tr([0, 0, 0]); for (const [n, s, t] of f) { const at = this.p.length / 3; for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const q = [x + (n[0] + s[0] * i + t[0] * j) * sx, y + (n[1] + s[1] * i + t[1] * j) * sy, z + (n[2] + s[2] * i + t[2] * j) * sz]; this.v(tr(q), V.norm(V.sub(tr(n), o)), c, m, b); } this.i.push(at, at + 1, at + 2, at, at + 2, at + 3); } return this; }
};
root.GFX = { V, M, make, Geo };
})(this);
