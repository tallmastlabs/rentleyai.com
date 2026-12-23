/* Paste a careers link, get that company's public jobs address. Runs in the visitor's browser; the link is never sent to us. */
(function(){
  var form=document.getElementById('find'),box=document.getElementById('link'),out=document.getElementById('found');
  if(!form)return;
  var enc=function(s){return encodeURIComponent(s).replace(/'/g,'%27')};
  var own=/^(app|api|feed|feeds|help|support|docs|blog|status|developers?)$/; // the platform's own addresses, not a company's
  // Each rule turns a parsed link into {name, slug, api} or {name, note}.
  function read(raw){
    raw=raw.trim(); if(!raw)return null;
    var u; try{u=new URL(/^https?:\/\//i.test(raw)?raw:'https://'+raw)}catch(e){return null}
    if(u.hostname.indexOf('.')<0)return null;
    var h=u.hostname.toLowerCase().replace(/^www\./,''),p=u.pathname.split('/').filter(Boolean).map(function(s){try{return decodeURIComponent(s)}catch(e){return s}}),m,s;
    if(/(^|\.)greenhouse\.io$/.test(h)){
      if(h==='boards-api.greenhouse.io')s=p[2];
      else if(h==='boards.greenhouse.io'||h==='job-boards.greenhouse.io')s=p[0]==='embed'?u.searchParams.get('for'):p[0];
      else return {name:'Greenhouse',note:'That is a Greenhouse address we haven\u2019t tested, such as its EU boards. The endpoint below covers boards.greenhouse.io and job-boards.greenhouse.io.'};
      return s?{name:'Greenhouse',kind:'gh',slug:s,api:'https://boards-api.greenhouse.io/v1/boards/'+enc(s)+'/jobs?content=true'}:missing('Greenhouse');
    }
    if(h==='jobs.lever.co'||h==='jobs.eu.lever.co')return p[0]?{name:'Lever',kind:'lever',slug:p[0],api:'https://api.'+(h==='jobs.eu.lever.co'?'eu.':'')+'lever.co/v0/postings/'+enc(p[0])+'?mode=json'}:missing('Lever');
    if(h==='jobs.ashbyhq.com')return p[0]?{name:'Ashby',kind:'ashby',slug:p[0],api:'https://api.ashbyhq.com/posting-api/job-board/'+enc(p[0])+'?includeCompensation=true'}:missing('Ashby');
    if(h==='apply.workable.com'||(m=h.match(/^([a-z0-9-]+)\.workable\.com$/))){
      s=h==='apply.workable.com'?p[0]:m[1];
      if(!s||s==='j'||s==='api'||s==='help'||s==='jobs')return missing('Workable');
      return {name:'Workable',kind:'workable',slug:s,api:'https://apply.workable.com/api/v1/widget/accounts/'+enc(s)+'?details=true'};
    }
    if(h==='jobs.smartrecruiters.com'||h==='careers.smartrecruiters.com')return p[0]?{name:'SmartRecruiters',kind:'sr',slug:p[0],api:'https://api.smartrecruiters.com/v1/companies/'+enc(p[0])+'/postings?limit=100&offset=0'}:missing('SmartRecruiters');
    if(m=h.match(/^([a-z0-9-]+)\.jobs\.personio\.(de|com)$/))return {name:'Personio',kind:'personio',slug:m[1],api:'https://'+h+'/xml'};
    if(m=h.match(/^([a-z0-9-]+)\.recruitee\.com$/))return own.test(m[1])?missing('Recruitee'):{name:'Recruitee',kind:'recruitee',slug:m[1],api:'https://'+h+'/api/offers'};
    if(m=h.match(/^([a-z0-9-]+)(\.[a-z]+)?\.teamtailor\.com$/))return own.test(m[1])?missing('Teamtailor'):{name:'Teamtailor',kind:'tt',slug:m[1],api:'https://'+h+'/jobs.rss'};
    if(h==='ats.rippling.com'){s=/^[a-z]{2}-[A-Z]{2}$/.test(p[0]||'')?p[1]:p[0];return s?{name:'Rippling',kind:'rippling',slug:s,api:'https://api.rippling.com/platform/api/ats/v1/board/'+enc(s)+'/jobs'}:missing('Rippling');}
    if(m=h.match(/^([a-z0-9-]+)\.homerun\.co$/)){if(own.test(m[1]))return missing('Homerun');s=m[1]==='jobs'?'homerun':m[1];return {name:'Homerun',kind:'homerun',slug:s,api:'https://feed.homerun.co/'+enc(s)};}
    if(m=h.match(/^([a-z0-9-]+)\.pinpointhq\.com$/))return own.test(m[1])?missing('Pinpoint'):{name:'Pinpoint',kind:'pinpoint',slug:m[1],api:'https://'+h+'/postings.json'};
    if(u.searchParams.get('gh_jid'))return {name:'Greenhouse',note:'The gh_jid in this link means Greenhouse, but the board name isn\u2019t in it. Open the page\u2019s source and search for \u201cgreenhouse\u201d: the name often follows \u201cfor=\u201d or \u201cboards/\u201d.'};
    return {note:'We don\u2019t recognise that address. Open one job on the careers page, press Apply, and paste the link you land on. If it still isn\u2019t one of the 11 below, that company uses another system.'};
  }
  function missing(n){return {name:n,note:'That is '+n+', but the link doesn\u2019t show the company\u2019s name. Paste the link of its full job list.'}}
  function el(t,txt,cls){var e=document.createElement(t);if(txt!=null)e.textContent=txt;if(cls)e.className=cls;return e}
  // Pull a count and a few titles out of each platform's own shape.
  function sum(kind,t){
    var a,n;
    if(kind==='personio'||kind==='tt'){
      var d=new DOMParser().parseFromString(t,'text/xml');if(d.querySelector('parsererror'))throw 0;
      a=[].slice.call(d.getElementsByTagName(kind==='tt'?'item':'position'));
      return {n:a.length,t:a.map(function(x){var k=[].slice.call(x.children).filter(function(c){return c.tagName===(kind==='tt'?'title':'name')})[0];return k?k.textContent:''})};
    }
    var j=JSON.parse(t);
    if(kind==='gh'||kind==='workable')a=j.jobs;else if(kind==='sr'){a=j.content;n=j.totalFound}else if(kind==='recruitee')a=j.offers;else if(kind==='pinpoint')a=j.data;else a=j;
    if(!Array.isArray(a))throw 0;
    if(kind==='rippling'){var seen={};a=a.filter(function(x){if(seen[x.uuid])return false;return seen[x.uuid]=1})}
    return {n:n==null?a.length:n,t:a.map(function(x){return x.title||x.text||x.name||''})};
  }
  var turn=0;
  function show(r){
    var me=++turn; out.textContent=''; out.hidden=false;
    if(!r){out.appendChild(el('p','That doesn\u2019t look like a web address. Try something like jobs.lever.co/palantir.'));return}
    if(r.note){out.appendChild(el('p',r.note));return}
    out.appendChild(el('p',r.name+', board name \u201c'+r.slug+'\u201d. The address for its open jobs:'));
    var row=el('div',null,'got'),cmd="curl -s '"+r.api+"'",c=el('code',cmd),b=el('button','Copy');b.type='button';
    b.onclick=function(){var ok=function(){b.textContent='Copied';setTimeout(function(){b.textContent='Copy'},1500)},no=function(){var s=getSelection();s.selectAllChildren(c);b.textContent='Selected'};navigator.clipboard?navigator.clipboard.writeText(cmd).then(ok,no):no()};
    row.appendChild(c);row.appendChild(b);out.appendChild(row);
    var st=el('p',null,'live');out.appendChild(st);
    if(r.kind==='ashby'){st.textContent='Before you build on it, read Ashby\u2019s own rule: it doesn\u2019t support tools that aggregate postings from this API. So we don\u2019t read it here.';return}
    if(r.kind==='homerun'){st.textContent='Homerun doesn\u2019t let a web page read this address, so run the command to see the jobs.';return}
    st.textContent='Checking it now\u2026';
    var ctl=new AbortController(),tm=setTimeout(function(){ctl.abort()},15000);
    fetch(r.kind==='gh'?r.api.replace('?content=true',''):r.api,{signal:ctl.signal,credentials:'omit',referrerPolicy:'no-referrer'}).then(function(x){
      if(x.status===404)return {none:1}; if(!x.ok)throw 0; return x.text().then(function(t){return sum(r.kind,t)});
    }).then(function(s){
      if(me!==turn)return;
      if(s.none){st.textContent=r.name+' says there is no board with that name. Check the spelling in the careers link.';return}
      if(!s.n){st.textContent=r.kind==='sr'?'It answered with 0 jobs. SmartRecruiters says that for a wrong name too, so check the spelling.':'It answered with 0 open jobs right now.';return}
      st.textContent='Working: '+s.n.toLocaleString('en-US')+' open job'+(s.n===1?'':'s')+' right now'+(s.t[0]?', such as \u201c'+s.t[0].trim()+'\u201d.':'.');
    }).catch(function(){if(me===turn)st.textContent='We couldn\u2019t check it from this browser. The name may be wrong, or the platform didn\u2019t answer. Run the command to be sure.'}).then(function(){clearTimeout(tm)});
  }
  box.addEventListener('focus',function(){box.select()});
  form.addEventListener('submit',function(e){e.preventDefault();show(read(box.value));
    if(window.goatcounter&&goatcounter.count)goatcounter.count({path:'jobs-api-lookup',title:'Looked up a board',event:true})});
  window.__jobsApiRead=read;
})();
