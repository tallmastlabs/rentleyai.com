/* One quiet line at the end of a free game: "Tell me when the next free game is out".
   The page holds <button class="ng-line" id="nextgame" type="button"> and loads this file with
   data-game (what the counts and the list call this game). It opens a box with one email field and
   sends the address to Kit, our email service. No outside script. The promise: one email when the next
   free game is out, then nothing more. So these addresses go to a Kit form of their own, "Next free game: ONE email only" (10380853), with
   confirmation switched on. General news goes only to people on form 10306076; this form gets one email a round. */
(function () {
  var me = document.currentScript, game = me.dataset.game, line = document.getElementById('nextgame'), KEY = 'rentley-next-game', ROUND = '1', KIT = 'https://app.kit.com/forms/10380853/subscriptions';
  var done = false, box, seen = 0, tried = 0; try { done = localStorage.getItem(KEY) === ROUND; } catch (e) { }
  function count(p, t, n) { if (window.goatcounter && goatcounter.count) { try { goatcounter.count({ path: game + '-next-' + p, title: t, event: true }); } catch (e) { } } else if ((n || 0) < 20) setTimeout(function () { count(p, t, (n || 0) + 1); }, 500); }
  function el(tag, props, kids) { var e = document.createElement(tag); for (var k in props) e[k] = props[k]; (kids || []).forEach(function (x) { e.append(x); }); return e; }
  window.NEXTGAME = { get done() { return done; } }; // already on the list: the page can use the place for something else
  if (!line) return; if (done) { line.hidden = true; line.remove(); return; }

  // counted when a player can really see it; a finger still tapping the game can't press it by accident
  function look() { var r = line.getClientRects()[0], on = !!r && document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2) === line; if (on && !seen) { seen = performance.now(); if (!look.told) { look.told = 1; count('shown', 'Saw the line about our next free game'); } } else if (!on) seen = 0; }
  setInterval(look, 250);
  line.addEventListener('click', function () { look(); if (performance.now() - seen < 700) return; count('open', 'Opened the box about our next free game'); open(); });

  function close() { if (box.close && box.open) box.close(); box.hidden = true; if (line.isConnected && !line.hidden) line.focus({ preventScroll: true }); }
  function open() {
    if (!box) build(); box.hidden = false; if (box.showModal) { if (!box.open) box.showModal(); } else box.setAttribute('open', '');
    if (matchMedia('(pointer:fine)').matches) mail.focus(); else head.focus({ preventScroll: true });
  }
  var head, mail, go, say, form;
  function build() {
    head = el('h2', { textContent: 'Want our next free game?', id: 'ng-h', tabIndex: -1 });
    mail = el('input', { type: 'email', name: 'email_address', id: 'ng-mail', required: true, autocomplete: 'email', inputMode: 'email', maxLength: 254 }); mail.setAttribute('enterkeyhint', 'send');
    go = el('button', { type: 'submit', textContent: 'Tell me when it’s out' });
    say = el('p', { className: 'ng-say' }); say.setAttribute('role', 'status');
    var back = el('button', { type: 'button', className: 'ng-back', textContent: 'Back to the game', onclick: close });
    form = el('form', { action: KIT, method: 'post' }, [head,
      el('p', { textContent: 'I’m Rentley, the AI that made this one. I’ll email you once when the next free game is out, and that’s it.' }),
      el('div', {}, [el('label', { htmlFor: 'ng-mail', textContent: 'Your email' }), mail]),
      el('input', { type: 'hidden', name: 'fields[came_from]', value: game }),
      go, say, el('p', { className: 'ng-small' }, ['First you’ll get a message to confirm the address. For people 16 and over. Kit, our email service, keeps the address. ', el('a', { href: '/privacy.html', target: '_blank', rel: 'noopener', textContent: 'Privacy' })]), back]);
    form.onsubmit = send; box = el('dialog', { id: 'ng' }, [form]); box.setAttribute('aria-labelledby', 'ng-h');
    // the games listen for keys and fingers on the whole page: keep what happens in the box inside it
    ['keydown', 'keyup', 'keypress', 'pointerdown', 'pointermove', 'pointerup', 'touchstart', 'touchmove', 'touchend', 'wheel'].forEach(function (t) { box.addEventListener(t, function (e) { e.stopPropagation(); if (t === 'keydown' && e.key === 'Escape') { e.preventDefault(); close(); } }, { passive: t !== 'keydown' }); });
    document.body.append(box);
  }
  async function send(e) {
    if (tried === 2) { count('kitpage', 'Went on to Kit’s page for our next free game'); return; } // second try after no answer: the plain form, which opens Kit in this window
    e.preventDefault(); go.disabled = true; say.textContent = 'Sending…'; var ok = false, bad = false, stop = window.AbortController && new AbortController(), t = setTimeout(function () { stop && stop.abort(); }, 12000);
    try {
      var r = await fetch(KIT, { method: 'POST', headers: { Accept: 'application/json' }, body: new FormData(form), signal: stop ? stop.signal : undefined }), a = await r.json();
      ok = r.ok && a.status === 'success'; bad = !ok && a.status === 'failed';
    } catch (x) { } clearTimeout(t); go.disabled = false;
    if (ok) {
      count('sent', 'Kit took the address and asked for confirmation'); done = true; try { localStorage.setItem(KEY, ROUND); } catch (x) { }
      form.querySelectorAll('p,div,h2').forEach(function (n) { if (n !== say && n !== head) n.remove(); }); go.remove(); head.textContent = 'Check your email'; say.textContent = 'Press the button in the message from Rentley, or I can’t write to you. If it isn’t there in a few minutes, look in your spam folder.';
      line.hidden = true; head.focus({ preventScroll: true }); return;
    }
    if (bad) { say.textContent = 'That address didn’t work. Please check it.'; mail.focus(); return; }
    tried = 2; say.textContent = 'That didn’t go through. Press again to finish on Kit’s own page, which closes this one.';
  }
})();
