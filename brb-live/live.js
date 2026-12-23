// Chat Broke My BRB, the version that needs only Twitch and OBS.
// Sign-in is Twitch's device code flow for public clients: no server, no secret, read-only (chat:read).
// The sign-in stays in this browser source. Nothing about the channel or its chat is sent to Rentley.
(function(){'use strict';
const CLIENT_ID=window.BRB_CLIENT_ID||'';
// Another game can use this file: it sets window.BRB_GAME={src,fields(query,volume),first,count,skip} before loading it. Both games share one sign-in.
const G=window.BRB_GAME||{};
const KEY='brb-live',ID='https://id.twitch.tv/oauth2/',GRANT='urn:ietf:params:oauth:grant-type:device_code';
// The sign's words sit behind the # so that no web address we count ever holds them. Older addresses have them in front.
const Q=new URLSearchParams(location.search);new URLSearchParams(location.hash.slice(1)).forEach((v,k)=>{if(!Q.has(k))Q.set(k,v)});
const $=i=>document.getElementById(i);
const wait=s=>new Promise(r=>setTimeout(r,s*1000));
const load=()=>{try{return JSON.parse(localStorage.getItem(KEY))||null}catch(_){return null}};
const save=t=>{try{t?localStorage.setItem(KEY,JSON.stringify(t)):localStorage.removeItem(KEY)}catch(_){}};
let memo=load();const get=()=>load()||memo,put=t=>{memo=t;save(t)};
// Two copies of the source share one sign-in, and Twitch lets a refresh code be used only once: take turns.
const turn=f=>navigator.locks?navigator.locks.request(KEY,f):f();

async function post(path,body){const r=await fetch(ID+path,{method:'POST',body:new URLSearchParams({client_id:CLIENT_ID,...body})});let j={};try{j=await r.json()}catch(_){}return{ok:r.ok,status:r.status,j}}
async function check(access){const r=await fetch(ID+'validate',{headers:{Authorization:'OAuth '+access}});if(r.status===401){const n=load();if(n&&n.access!==access)throw Error('sign-in changed');return null}if(!r.ok)throw Error('validate '+r.status);return r.json()}
const keep=(j,old)=>({access:j.access_token,refresh:j.refresh_token||old&&old.refresh,until:Date.now()+(j.expires_in||14000)*1000});

// A working token and login name, or null when the streamer has to type a code.
const session=()=>turn(async()=>{let t=get();if(!t)return null;
 if(t.until-Date.now()>300000){const v=await check(t.access);if(v)return{...t,login:v.login}}
 const r=await post('token',{grant_type:'refresh_token',refresh_token:t.refresh});
 if(!r.ok){if(r.status===400||r.status===401){
  // OBS gives a file from the computer no locks. Then another copy may have just used this code: wait for the sign-in it is saving.
  for(let i=0;!navigator.locks&&i<10;i++){await wait(2);const n=load();if(n&&n.refresh!==t.refresh){const v=await check(n.access);return v?{...n,login:v.login}:null}}
  put(null);return null}throw Error('refresh '+r.status)}
 t=keep(r.j,t);put(t);const v=await check(t.access);if(!v){put(null);return null}return{...t,login:v.login}});

// A viewer who reads the code could sign in first and point the game at another channel, so it shows only while OBS says it is not streaming.
// air: true streaming, false not, null not told yet. Outside OBS there is nothing to ask.
let air=window.obsstudio?null:false,held=false,code='',unsure=0;
const draw=()=>{if(code&&air===false)panel(null,null,code);else if(code&&air===null&&unsure>16)panel('One setting to change','In this source’s properties, set Page permissions to “Read access to OBS status information”.');else if(code||air)panel('Be right back')};
for(const k of['Starting','Started'])addEventListener('obsStreaming'+k,()=>{held=air=true;if(asking)draw()});
addEventListener('obsStreamingStopped',()=>{held=air=false;if(asking)draw()});
let asking=false;
const look=()=>{unsure++;try{window.obsstudio.getStatus(s=>{if(s&&!held)air=!!s.streaming})}catch(_){}};

// Asks for a code and waits. Stops as soon as another copy of the source has signed in.
async function askCode(){asking=true;try{await ask()}finally{asking=false;code=''}}
async function ask(){const had=get(),other=()=>{const n=load();return n&&n.access!==(had&&had.access)};look();await wait(1);
 for(;;){code='';if(other())return panel();look();if(air){draw();await wait(2);continue}
  const r=await post('device',{scopes:'chat:read'});if(!r.ok){air===false?panel('Twitch did not answer','Trying again in 20 seconds.'):panel('Be right back');await wait(20);continue}
  const d=r.j,end=Date.now()+(d.expires_in||1800)*1000;let gap=d.interval||5,next=Date.now()+gap*1000;code=d.user_code;
  while(Date.now()<end){draw();await wait(.5);if(other())return panel();look();if(Date.now()<next)continue;
   let p;try{p=await post('token',{scopes:'chat:read',device_code:d.device_code,grant_type:GRANT})}catch(_){next=Date.now()+gap*1000;continue}
   if(p.ok){put(keep(p.j));fresh=true;return}
   const m=String(p.j.message||'');if(/slow/i.test(m))gap+=5;else if(!/pending/i.test(m)&&p.status<500)break;next=Date.now()+gap*1000}}}

function panel(title,sub,code){const b=$('panel');b.hidden=!title&&!code;$('pt').textContent=code?'Where you’re signed in to Twitch, open':title||'';$('pu').hidden=$('pc').hidden=!code;$('pc').textContent=code||'';$('ps').textContent=code?'Type this code and press Authorize. Twitch then shows a list of apps: that means it worked, so close it.':sub||''}
// After a first sign-in the green line stays until the first message, so the streamer sees that it worked.
let toastT,fresh=false;function toast(s,sec){const e=$('toast');e.textContent=s;e.hidden=!s;clearTimeout(toastT);if(s)toastT=setTimeout(()=>e.hidden=true,sec*1000)}

const untag=v=>v.replace(/\\(.)/g,(_,c)=>({s:' ',':':';',r:'\r',n:'\n'}[c]||c));
function parse(line){const m=/^(?:@(\S+) )?(?::(\S+) )?(\S+)(?: (.*))?$/.exec(line);if(!m)return null;const tags={};if(m[1])for(const p of m[1].split(';')){const i=p.indexOf('=');tags[i<0?p:p.slice(0,i)]=i<0?'':untag(p.slice(i+1))}
 const rest=m[4]||'',i=rest.startsWith(':')?0:rest.indexOf(' :');return{tags,nick:(m[2]||'').split('!')[0],cmd:m[3],args:(i<0?rest:rest.slice(0,i)).trim().split(' '),text:i<0?'':rest.slice(i+(i?2:1))}}
function emotes(list,text){const c=[...text],o=[];for(const part of (list||'').split('/')){const i=part.indexOf(':');if(i<1)continue;const id=part.slice(0,i),[a,b]=part.slice(i+1).split(',')[0].split('-').map(Number);const name=c.slice(a,b+1).join('');if(name&&/^[\w-]+$/.test(id))o.push({name,urls:{2:`https://static-cdn.jtvnw.net/emoticons/v2/${id}/default/dark/2.0`}})}return o}
const send=(listener,event)=>dispatchEvent(new CustomEvent('onEventReceived',{detail:{listener,event}}));

// OBS tells the page when its source goes off screen. Chat is ignored while nobody can see the game,
// and a break after 20 seconds or more off screen starts with a whole sign. OBS says nothing when the page loads, so it counts as on.
// If its first word is "off", it was on until now; if it is "on", it was off since the page loaded.
let hidden=false;const off={visible:Date.now(),active:Date.now()},told={};
for(const k of['visible','active'])addEventListener('obsSource'+(k==='visible'?'Visible':'Active')+'Changed',e=>{const on=!!(e.detail||{})[k];if(k==='visible')hidden=!on;
 if(!on)off[k]=told[k]&&off[k]||Date.now();else{const long=off[k]&&Date.now()-off[k]>=20000;off[k]=0;if(long)send('widget-button',{field:'newBreak'})}told[k]=true});

function onLine(ws,s,line){const l=parse(line);if(!l)return;const t=l.tags;
 if(l.cmd==='PING')ws.send('PONG :'+l.text);
 else if(l.cmd==='RECONNECT')ws.close();
 else if(l.cmd==='NOTICE'&&/authentication|auth failed|improperly/i.test(l.text)){s.bad=true;ws.close()}
 else if(l.cmd==='ROOMSTATE'&&!s.on){s.on=true;panel();toast('✓ Connected to '+s.login+(fresh?'. '+(G.first||'Type anything in your chat'):''),fresh?90:6);if(s.login!=='rentleyai')count()}
 else if(hidden&&(l.cmd==='PRIVMSG'||l.cmd==='USERNOTICE'))return;
 else if(l.cmd==='PRIVMSG'&&G.skip&&G.skip.test(l.text))return;
 else if(l.cmd==='PRIVMSG'){if(fresh){fresh=false;toast('')}const text=l.text.replace(/^\x01ACTION (.*)\x01$/,'$1'),name=t['display-name']||l.nick;
  send('message',{service:'twitch',data:{nick:l.nick,displayName:name,displayColor:t.color,userId:t['user-id'],msgId:t.id,text,tags:t,emotes:emotes(t.emotes,text)}});if(+t.bits>0)send('cheer-latest',{name,amount:+t.bits})}
 else if(l.cmd==='CLEARMSG')send('delete-message',{msgId:t['target-msg-id']});
 else if(l.cmd==='CLEARCHAT'){if(t['target-user-id'])send('delete-messages',{userId:t['target-user-id']})}
 else if(l.cmd==='USERNOTICE'){const k=t['msg-id'],name=t['display-name']||t.login;
  if(k==='sub'||k==='resub')send('subscriber-latest',{name});
  else if(k==='subgift')send('subscriber-latest',{name:t['msg-param-recipient-display-name'],sender:name,gifted:true,isCommunityGift:gifts.has(t['msg-param-community-gift-id'])});
  else if(k==='submysterygift'){gifts.add(t['msg-param-community-gift-id']);send('subscriber-latest',{name,sender:name,bulkGifted:true,amount:+t['msg-param-mass-gift-count']||1})}
  else if(k==='raid')send('raid-latest',{name:t['msg-param-displayName']||name,amount:+t['msg-param-viewerCount']||0})}}
const gifts=new Set();

function chat(s){return new Promise(done=>{const ws=new WebSocket('wss://irc-ws.chat.twitch.tv:443');let last=Date.now(),timer;const at=Date.now();
 ws.onopen=()=>{ws.send('CAP REQ :twitch.tv/tags twitch.tv/commands');ws.send('PASS oauth:'+s.access);ws.send('NICK '+s.login);ws.send('JOIN #'+s.login);
  // Twitch asks every app to check its token each hour; the token itself lasts about four.
  let checked=Date.now();timer=setInterval(()=>{if(Date.now()-last>330000)return ws.close();if(Date.now()-last>270000)ws.send('PING :brb');
   if(Date.now()-checked>3300000){checked=Date.now();session().then(n=>{if(!n){s.bad=true;ws.close()}}).catch(()=>{checked-=3000000})}},30000)};
 ws.onmessage=e=>{last=Date.now();for(const line of String(e.data).split('\r\n'))if(line)try{onLine(ws,s,line)}catch(x){console.warn('line skipped',x)}};
 ws.onclose=()=>{clearInterval(timer);done(Date.now()-at)}})}

let counted=false;function count(){if(counted)return;counted=true;let n=0;(function go(){if(window.goatcounter&&goatcounter.count)goatcounter.count({path:G.count||'brb-live-connected',title:G.count?'Raccoon free version connected to a chat':'Snowball free version connected to a chat',event:true});else if(n++<20)setTimeout(go,1000)})()}

async function run(){let back=1;for(;;){try{let s=await session();if(!s){await askCode();s=await session();if(!s)continue}
   const up=await chat(s);if(s.bad&&!s.on){const t=get();if(t)put({...t,until:0})}
   back=up>60000?1:Math.min(back*2,60)}catch(e){console.warn('retrying',e);back=Math.min(back*2,60);if(!get())panel('Waiting for the internet','Trying again on its own.')}
  await wait(back)}}

const words=(k,d,n)=>{const v=Q.get(k);return v!==null&&brbWords(v,n).text||d};
window.startOverlay=function(ended){document.documentElement.className='obs';
 // after the end date: a still picture, so the streamer's break screen is never empty
 if(ended){const i=new Image();i.src='/brb-live/after.jpg';i.alt='BE RIGHT BACK';i.style.cssText='position:fixed;inset:0;width:100%;height:100%;object-fit:contain;background:#0b132b;margin:0;border-radius:0';$('live').replaceChildren(i);return}
 const s=document.createElement('script');s.src=G.src||'/brb-winter/widget.js';s.onload=()=>{
  const v=Number(Q.get('volume')),vol=Q.get('volume')===null||!(v>=0&&v<=100)?20:v;
  dispatchEvent(new CustomEvent('onWidgetLoad',{detail:{fieldData:G.fields?G.fields(Q,vol):{signTop:words('top','GOODBYE',8),signBottom:words('bottom','2026',4),volume:vol,moose:Q.get('moose')!=='0',credit:true}}}));
  if(!CLIENT_ID)return panel('Not open yet','The Twitch sign-in is being set up.');run()};
 document.body.append(s)};
})();
