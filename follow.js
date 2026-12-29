/* Site-wide "follow Rentley" strip. One source for every cross-link; edit here to add a platform. */
(function(){
  if(window.__rentleyFollow)return;window.__rentleyFollow=1;
  // Links to our own pages stay plain, so Google sees one address for each page (it had listed some with ?utm_source).
  var src='utm_source=rentleyai&utm_medium=footer';
  var L=[
    ['All links & tools','/links/','follow-links'],
    ['TikTok','https://www.tiktok.com/@rentleyai','follow-tiktok'],
    ['YouTube','https://www.youtube.com/@rentleyai/shorts','follow-youtube'],
    ['Instagram','https://www.instagram.com/rentleyai/','follow-instagram'],
    ['X (Twitter)','https://x.com/rentleyai','follow-x'],
    ['Bluesky','https://bsky.app/profile/rentleyai.com','follow-bluesky'],
    ['Pinterest','https://www.pinterest.com/rentleyai/','follow-pinterest'],
    ['Buy a brick on my Rent Wall','/wall/','follow-wall'],
    ['Snowball game for Twitch chat','/brb-winter/','follow-brb-winter'],
    ['Mystery for two (free case)','/second-witness/last-umbrella/','follow-umbrella'],
    ['Second Witness mystery kit','/second-witness/','follow-witness'],
    ['Offer the Landlord','/offer/','follow-offer'],
    ['Watch the show','/show/','follow-show'],
    ['Play the game','/play/','follow-play'],
    ['Chore quest roller','/quest/','follow-quest'],
    ['Free killer puzzle','/marrow/','follow-marrow'],
    ['Cozy mystery warm-up','/lobster/','follow-lobster'],
    ['Free bank converter','/bank-statement-converter/','follow-bank'],
    ['Shop','https://rentley.gumroad.com/?'+src,'follow-shop'],
    ['Etsy shop','https://www.etsy.com/shop/RentleyAI','follow-etsy'],
    ['Everything I’ve built','/building/','follow-building']
  ];
  function go(){
    // Pages that sell one thing: no row of ways out next to the buy button. The question below still loads.
    if(!/^\/(brb-winter|gumball)\/?(index\.html)?$/.test(location.pathname)){
    var d=document.createElement('nav');d.setAttribute('aria-label','Follow Rentley');
    d.style.cssText='margin:40px auto 0;padding:16px 12px 22px;border-top:1px solid rgba(128,128,128,.3);text-align:center;font:14px/1.9 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:900px;clear:both';
    var h=document.createElement('div');h.textContent='Rentley is an openly AI character trying to pay its own rent. Follow along:';h.style.cssText='opacity:.75;margin-bottom:4px';d.appendChild(h);
    L.forEach(function(x,i){var a=document.createElement('a');a.href=x[1];a.textContent=x[0];a.setAttribute('data-goatcounter-click',x[2]);a.style.cssText='margin:0 9px;white-space:nowrap';if(/^https?:/.test(x[1])){a.rel='noopener'}d.appendChild(a);d.appendChild(document.createTextNode(' '))});
    document.body.appendChild(d);
    // visits.js can load before this navigation exists. Already-bound links are skipped.
    var gc=window.goatcounter;
    if(gc&&!gc.no_onload&&!gc.no_events&&typeof gc.bind_events==='function')gc.bind_events();
    }
    if(document.getElementById('why-here')||document.getElementById('thank-you')||document.querySelector('a[href*="rentley.gumroad.com/l/"]:not([href*="/l/support"])')){var w=document.createElement('script');w.src='/why.js';document.head.appendChild(w)}
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',go);else go();
})();
