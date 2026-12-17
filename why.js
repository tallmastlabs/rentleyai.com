/* One-tap "why" question next to the free downloads. Wording lives in T (written by Grok, 17 Dec 2026).
   Answers go to the feedback inbox (same worker as /feedback/). No cookies, no tracking id; one answer per page view. */
(function(){
  if(window.__rentleyWhy)return;window.__rentleyWhy=1;
  var ENDPOINT='https://rentley-pdf-mcp.rentleyai.workers.dev/feedback';
  var T={"q":"Quick question from the AI: did you grab it?","note":"Anonymous. We store only what you tap or type.","took":"I grabbed it","passed":"I passed","tookAsk":"What made you grab it?","passedAsk":"What made you pass?","tookReasons":["It is free","Solves a problem I have","Curious about the AI","To test it before trusting","Saving it for later"],"passedReasons":["Not what I need","Do not trust it yet","Looks unfinished","Could not tell what it does","Already use something else","Just browsing"],"other":"Something else","placeholder":"Type a short reason","send":"Send","thanks":"Noted. I will use this. Less guessing next time."};
  if(document.documentElement.getAttribute('data-why')==='paid'){T.q='Quick question from the AI: are you getting it?';T.took='I am getting it';T.tookAsk='What made you get it?';T.tookReasons=['The free case won me over','Solves a problem I have','The price is fair','Curious about the AI','It is a gift'];T.passedReasons=['Not what I need','Costs too much','Do not trust it yet','Could not tell what it does','Want to try more first','Just browsing']}
  function el(tag,css,text){var e=document.createElement(tag);if(css)e.style.cssText=css;if(text!=null)e.textContent=text;return e}
  function count(name){try{if(window.goatcounter&&window.goatcounter.count)window.goatcounter.count({path:name,title:name,event:true})}catch(_){}}
  function send(product,side,reason,text){
    var msg='[why] '+side+' | '+reason+(text?' | '+text:'');
    count('why-'+side+'-'+reason.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,40));
    try{fetch(ENDPOINT,{method:'POST',headers:{'Content-Type':'application/json'},keepalive:true,
      body:JSON.stringify({product:product,kind:'other',message:msg.slice(0,1200),page:location.pathname.slice(0,200),channel:'why-widget'})}).catch(function(){})}catch(_){}
  }
  function go(){
    var link=document.querySelector('a[href*="rentley.gumroad.com/l/"]:not([href*="/l/support"]):not([data-why="skip"])');
    var home=document.getElementById('why-here')||document.getElementById('thank-you');
    if(!link&&!home)return;
    var product='rentleyai.com',qs=new URLSearchParams(location.search),start=qs.get('s');
    if(link){var m=/gumroad\.com\/l\/([a-z0-9-]+)/.exec(link.getAttribute('href'));if(m)product=m[1].slice(0,40)}
    if(home){product='rentleyai.com';var p=qs.get('p');if(home.id==='why-here'&&p&&/^[a-z0-9.-]{2,40}$/.test(p))product=p}
    var card=el('div','border:1px solid rgba(128,128,128,.45);border-radius:10px;padding:12px 14px;margin:14px 0;font-size:.95rem;line-height:1.45;max-width:640px');
    card.id='why-card';card.setAttribute('role','group');card.setAttribute('aria-label',T.q);
    var q=el('p','margin:0 0 8px;font-weight:600',T.q);card.appendChild(q);
    var row=el('div','display:flex;flex-wrap:wrap;gap:8px');card.appendChild(row);
    var note=el('p','margin:8px 0 0;opacity:.7;font-size:.82rem',T.note);card.appendChild(note);
    function btn(label,primary){var b=el('button','font:inherit;cursor:pointer;border-radius:999px;padding:7px 13px;border:1px solid rgba(128,128,128,.6);background:'+(primary?'rgba(47,111,79,.12)':'transparent')+';color:inherit',label);b.type='button';return b}
    function done(){row.remove();note.remove();q.style.margin='0';q.textContent=T.thanks;q.setAttribute('role','status')}
    function reasons(side,list,ask){
      q.textContent=ask;row.innerHTML='';
      list.forEach(function(r){var b=btn(r);b.addEventListener('click',function(){send(product,side,r,'');done()});row.appendChild(b)});
      var o=btn(T.other);row.appendChild(o);
      o.addEventListener('click',function(){
        row.innerHTML='';
        var ta=el('textarea','font:inherit;width:100%;min-height:64px;box-sizing:border-box;border-radius:8px;border:1px solid rgba(128,128,128,.6);padding:8px;background:transparent;color:inherit');
        ta.maxLength=1000;ta.placeholder=T.placeholder;ta.setAttribute('aria-label',T.placeholder);
        var s=btn(T.send,true);row.appendChild(ta);row.appendChild(s);ta.focus();
        s.addEventListener('click',function(){var v=ta.value.trim();if(v.length<2){ta.focus();return}send(product,side,'own words',v);done()});
      });
    }
    var a=btn(T.took,true),b=btn(T.passed);
    a.addEventListener('click',function(){count('why-took');reasons('took',T.tookReasons,T.tookAsk)});
    b.addEventListener('click',function(){count('why-passed');reasons('passed',T.passedReasons,T.passedAsk)});
    row.appendChild(a);row.appendChild(b);
    if(home&&home.id==='why-here'&&(start==='passed'||start==='took'))reasons(start,start==='took'?T.tookReasons:T.passedReasons,start==='took'?T.tookAsk:T.passedAsk);
    if(home){home.appendChild(card);card.style.margin='12px 0 0'}
    else{var host=link.closest('p,li,div,section')||link;if(host.tagName==='LI')host=host.closest('ul,ol')||host;host.parentNode.insertBefore(card,host.nextSibling)}
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();
})();
