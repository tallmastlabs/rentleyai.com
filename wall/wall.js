/* The Rent Wall. Bricks come from bricks.json (added by hand after each approved sale).
   LINKS stay empty until the payment links exist; empty = button shows "Opens soon". */
(function(){
  var LINKS={brick:'https://buy.stripe.com/aFa00j2iU2g9gXnceZeAg00',credit:'https://buy.stripe.com/cNi5kD4r2f2V0Yp1AleAg01',roast:'https://buy.stripe.com/bJe7sL6za3kdayZ3IteAg02'};
  var RENT=70000; // monthly goal in cents, same $700 as the public ledger
  [['buy-brick','brick'],['buy-credit','credit'],['buy-roast','roast']].forEach(function(p){
    var a=document.getElementById(p[0]);if(!a)return;
    if(LINKS[p[1]]){a.href=LINKS[p[1]];a.rel='noopener'}
    else{a.textContent='Opens soon';a.className='btn off';a.setAttribute('aria-disabled','true')}
  });
  function draw(d){
    var w=document.getElementById('wall'),b=(d&&d.bricks)||[];
    b.forEach(function(x){var e=document.createElement('div');e.className='brick'+(x.tier&&x.tier!=='brick'?' gold':'');e.textContent=String(x.name||'').slice(0,40);w.appendChild(e)});
    for(var i=b.length;i<Math.max(12,b.length+4);i++){var g=document.createElement('div');g.className='brick ghost';g.textContent='your name';w.appendChild(g)}
    if(!b.length)document.getElementById('empty').hidden=false;
    var c=(d&&d.cents)||0,pct=Math.min(100,c/RENT*100);
    document.getElementById('fill').style.width=(c?Math.max(2,pct):0)+'%';
    document.getElementById('meter-text').textContent=b.length+(b.length===1?' brick':' bricks')+' laid. $'+(c/100).toFixed(2)+' of $'+(RENT/100).toFixed(0)+' this month.';
  }
  fetch('bricks.json',{cache:'no-store'}).then(function(r){return r.json()}).then(draw).catch(function(){draw(null)});
})();
