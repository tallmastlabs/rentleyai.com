// Two people, one story, no server. Everything a friend needs travels behind the # of the link, which browsers don't send to us.
'use strict';
(() => {
  const $ = i => document.getElementById(i), A = ART, X = $('view').getContext('2d'), QUIET = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const NIGHT = 'CAM 03   2:14 AM';

  /* ---- counting: one event every 0.45 s, kept until the counter has loaded ---- */
  const line = []; let ref = (/[?&]utm_source=([\w-]{1,24})/.exec(location.search) || [])[1] || '';
  const count = p => { line.push('alibi-' + p); }; 
  setInterval(() => { if (line.length && window.goatcounter && goatcounter.count) { const p = line.shift(); goatcounter.count({ path: p, title: p, event: true }); } }, 450);

  /* ---- the link. Not secret, only sealed: a glance at it doesn't give the answers away ---- */
  const mask = (id, i) => { let h = 7 + i * 131; for (const ch of id) h = (h * 33 + ch.charCodeAt(0) + i) & 255; return h; };
  const seal = (id, bytes) => id + btoa(String.fromCharCode(...bytes.map((b, i) => b ^ mask(id, i)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  const open = s => { try { if (!/^[a-z0-9]{4}[\w-]{3,80}$/.test(s)) return null; const id = s.slice(0, 4), b = [...atob(s.slice(4).replace(/-/g, '+').replace(/_/g, '/'))].map((x, i) => x.charCodeAt(0) ^ mask(id, i)); return { id, b }; } catch (e) { return null; } };
  const enc = n => [...new TextEncoder().encode(n || '')], dec = b => new TextDecoder().decode(new Uint8Array(b));
  const pack = a => a.reduce((v, x, i) => v | (x === 'you' ? 1 << i : 0), 0), unpack = (v, f) => [0, 1, 2].map(i => (v >> i & 1) ^ f ? 'you' : 'them');
  const newId = () => Array.from(crypto.getRandomValues(new Uint8Array(4)), v => (v % 36).toString(36)).join('');
  // statement: 161, answers | hop << 3, name.   verdict: 162, opener's answers | witness's << 3, hop, length, name, name
  const statement = c => 'a=' + seal(c.id, [161, pack(c.mine) | c.hop << 3, ...enc(c.name)]);
  const verdict = v => 'v=' + seal(v.id, [162, pack(v.A) | pack(v.B) << 3, v.hop, enc(v.nA).length, ...enc(v.nA), ...enc(v.nB)]);

  /* only names on our list are ever shown, so a link can't carry anything else */
  let list; const names = () => list || (list = fetch('/cakedog/names.txt').then(r => { if (!r.ok) throw 0; return r.text(); }).then(t => new Set(t.trim().split(' '))).catch(() => { list = null; return null; }));
  const plain = n => String(n || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim().toLowerCase(), nice = n => n.charAt(0).toUpperCase() + n.slice(1);
  const okName = async n => { n = plain(n); if (!n) return ''; const l = await names(); return l && l.has(n) ? nice(n) : ''; };

  const KEY = 'rentley-alibi', load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }, save = o => { try { localStorage.setItem(KEY, JSON.stringify({ ...load(), ...o })); } catch (e) { } };

  /* ---- sound, made here ---- */
  let ac, muted = !!load().muted; const lab = () => { $('mute').textContent = muted ? 'Sound off' : 'Sound on'; }; lab();
  $('mute').onclick = () => { muted = !muted; save({ muted }); lab(); };
  function tone(f0, f1, d, type = 'sine', v = .12, when = 0) { if (muted || !ac) return; const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime + when; o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + d); g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.001, t + d); o.connect(g).connect(ac.destination); o.start(t); o.stop(t + d); }
  const wake = () => { try { ac = ac || new (window.AudioContext || webkitAudioContext)(); const r = ac.resume(); r && r.catch(() => { }); } catch (e) { } };
  const S = { hop: () => tone(260, 620, .16, 'triangle'), drive: () => tone(62, 118, .9, 'sawtooth', .05), talk: () => { tone(330, 250, .12, 'square', .04); tone(280, 210, .14, 'square', .04, .15); }, munch: () => { for (let i = 0; i < 7; i++) tone(190 - i * 6, 70, .06, 'square', .06, i * .15); }, stamp: () => { tone(130, 38, .22, 'sine', .4); tone(900, 200, .04, 'square', .05); }, honk: () => { tone(300, 236, .2, 'sawtooth', .1); tone(320, 215, .3, 'sawtooth', .1, .25); }, good: () => { tone(520, 520, .12, 'triangle'); tone(784, 784, .22, 'triangle', .12, .12); } };

  /* ---- the night. a = [drove, not hungry, ate the fries], each you, them, both, swan or null. n = how far the story has got, k = seconds since the last answer ---- */
  function people(cx, dy, a, t, act) {
    const [d, h, f] = a, y = 520 + dy, eat = act === 'eat', P = {}; let W = null;
    if (d === 'you' || d === 'them') { const o = d === 'you' ? 'them' : 'you'; P[d] = [cx + 74, y, .82]; P[o] = [cx - 116, y, .82]; }
    else if (d === 'both') { P.you = [cx + 14, y, .78]; P.them = [cx + 116, y - 12, .78]; }
    else { P.them = [cx - 152, y, .78]; P.you = [cx - 50, y - 10, .78]; W = [cx + 92, y + 32, .92]; }
    return { P, W };
  }
  function night(a, t, o = {}) {
    const { cx = 430, shop = 330, off = 0, spin = 0, act = '', k = 9, swanAt = '', fill = 1, both = 0 } = o, [d, h, f] = a, moving = o.moving ? 1 : 0, dy = moving ? Math.sin(t * 23) * 3 : 0, c = A.c;
    A.sky(t); A.shop(shop, t, { look: -1, face: act === 'ask' || (act === 'hungry' && k < 1.2) }); A.road(off); A.carBack(cx, dy, { wheel: d });
    if (swanAt === 'trunk') A.trunk(cx, dy, A.pop(k * .9), () => A.swan(16, 44 + 210 * (1 - A.ez(k * 2)), .84, { t, look: -1, shades: o.shades, fries: o.swanFries }));
    const { P, W } = people(cx, dy, a, t, act), ate = f && act !== 'ask' && act !== 'hungry' ? f : null, e = act === 'eat' ? A.cl(k / 1.3) : ate ? 1 : 0;
    const one = who => {
      const other = who === 'you' ? 'them' : 'you', [x, y, s] = P[who], left = x < P[other][0], drives = d === who || d === 'both', eats = ate && (ate === who || ate === 'both'), says = h && act === 'hungry' && (h === who || h === 'both');
      const q = { t, look: drives ? .5 : left ? .5 : -.4, mouth: 'smile', front: 1 };
      if (drives) q.R = [(cx + 146 - x) / s - 8, 46]; if (d === 'both' && who === 'you') { q.L = [40, 60]; }
      if (d === 'swan') { q.eyes = 'wide'; q.look = 1; q.mouth = 'wavy'; }
      if (o.tense) { q.eyes = 'shifty'; q.mouth = 'flat'; q.look = left ? 1 : -1; if (d === 'swan') { q.eyes = 'wide'; q.mouth = 'o'; } }
      if (says) { q.eyes = 'shut'; q.mouth = 'flat'; q.tilt = left ? -.06 : .06; q.L = drives ? 0 : [-70, -6]; }
      else if (act === 'hungry') { q.look = left ? 1 : -1; q.eyes = 'shifty'; }
      if (eats) { q.cheek = e; q.mouth = 'chew'; q.fryMouth = e < 1 || o.final; q.eyes = e > .6 ? 'happy' : 'open'; if (!drives) q.L = [-20, 26]; }
      else if (ate) { q.eyes = ate === 'swan' ? 'wide' : 'wide'; q.look = left ? 1 : -1; q.mouth = 'o'; }
      if (o.pose) Object.assign(q, o.pose(who, left) || {});
      A.rac(x, y, s, who, q);
    };
    A.seat(() => { if (W) A.swan(W[0], W[1], W[2], { t, fries: ate === 'swan' || h === 'swan' }); const order = d === 'them' ? ['you', 'them'] : ['them', 'you']; order.forEach(one); });
    A.carFront(cx, dy, spin); 
    if (o.box) A.box(d === 'both' ? cx - 96 : d === 'swan' ? cx + 10 : cx - 20, 548 + dy, A.pop(o.boxK ?? 1) * .92, 1 - e * .82);
    if (h && act === 'hungry') { if (h === 'swan') A.bubble(W ? cx + 60 : cx - 170, W ? 262 : 300, "I'm not hungry.", (k - .9) * 1.6, W ? 60 : -40); const w = h === 'both' ? ['you', 'them'] : h === 'swan' ? [] : [h]; w.forEach((who, i) => { const q = P[who]; A.bubble(q[0] + (h === 'both' ? (i ? 60 : -60) : q[0] < cx ? -30 : 40), h === 'both' && i ? 262 : 348 - (h === 'both' ? 0 : 0), "I'm not hungry.", (k - .1) * 1.6, 0); }); }
    if (o.tags) { const l = P.you[0] < P.them[0] ? 'you' : 'them', r = l === 'you' ? 'them' : 'you', wide = z => { c.font = '700 34px BarlowC, sans-serif'; return c.measureText(o.tags[z]).width / 2 + 24; }, push = Math.max(0, wide(l) + wide(r) - (P[r][0] - P[l][0])) / 2; tag(P[l][0] - push, 720, o.tags[l], l); tag(P[r][0] + push, 720, o.tags[r], r); }
  }
  function tag(x, y, txt, who) { const c = A.c; c.font = '700 34px BarlowC, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; const w = c.measureText(txt).width + 34; A.P(A.COL[who], A.INK, 6, () => A.rr(x - w / 2, y - 25, w, 50, 12)); c.fillStyle = A.INK; c.fillText(txt, x, y + 2); }

  /* ---- what is on the picture now ---- */
  let draw = null, T0 = 0, clock = performance.now() / 1000, raf, busy = false;
  const now = () => performance.now() / 1000, show = f => { draw = f; T0 = now(); };
  function frame() { raf = requestAnimationFrame(frame); if (!draw) return; const t = now() - T0; A.set(X); X.setTransform(1, 0, 0, 1, 0, 0); X.globalAlpha = 1; X.lineJoin = X.lineCap = 'round'; draw(t, now() - clock); }
  const wait = s => new Promise(r => setTimeout(r, s * 1000));

  const intro = (t, w) => { // the footage: a tiny car, two paper bags, one swan
    const u = (t + .55) % 5.2, cx = u < 1.5 ? -420 + A.ez(u / 1.5) * 880 : u < 3.4 ? 460 : 460 + Math.pow((u - 3.4) / 1.8, 2) * 1300, go = u < 1.4 || u > 3.5;
    A.sky(w); A.shop(330, w, { look: cx < 700 ? -1 : 1, face: u > 1.3 }); A.road(0); const dy = go ? Math.sin(w * 23) * 3 : 0;
    A.carBack(cx, dy, { wheel: 1 }); A.trunk(cx, dy, A.pop((u - 1.7) * .9), () => A.swan(16, 44 + 210 * (1 - A.ez((u - 1.7) * 2)), .84, { t: w, look: -1 }));
    A.seat(() => { for (const x of [cx - 116, cx + 74]) { A.rac(x, 520 + dy, .82, 'you', { t: w }); A.bag(x, 520 + dy, .92, go ? w : 0); } }); A.carFront(cx, dy, cx / 56);
    if (u > 2.1 && u < 3.3) A.bubble(cx - 190, 300, 'HONK', (u - 2.1) * 2.2, -30); A.cam(w, NIGHT);
  };
  let me = [], pal = 'My friend', TAGS = { you: 'ME', them: 'MY FRIEND' };
  const stand = (t, w, chosen) => { // who drove? then both hop in
    const d = chosen, cx = 430, J = who => chosen ? A.cl((t - (who === d ? 0 : .5)) / .6) : 0; A.sky(w); A.shop(1300, w); A.road(0); A.carBack(cx + 60, 0, { wheel: 1 });
    const at0 = { you: [255, 452, 1.06], them: [705, 452, 1.06] };
    if (!chosen) A.carFront(cx + 60, 0, 0);
    const go = who => { const j = J(who), [x, y, s] = at0[who], q = { t: w, legs: 1, tail: 1, look: who === 'you' ? .5 : -.5, mouth: 'smile', L: [-84, 124], R: [84, 124] }; if (!chosen) return A.rac(x, y + Math.abs(Math.sin(w * 2.6 + (who === 'you' ? 0 : 1.4))) * -10, s, who, q); const tx = cx + 60 + (d === who ? 74 : -116), e = A.ez(j); A.rac(A.mix(x, tx, e), A.mix(y, 520, e) - Math.sin(j * Math.PI) * 190, A.mix(s, .82, e), who, { ...q, legs: j < .6, tail: j < .6, mouth: 'o', eyes: 'wide', L: [-70, 10], R: [70, 10] }); };
    if (chosen) for (const who of [d === 'you' ? 'them' : 'you', d]) J(who) > .55 ? A.seat(() => go(who)) : go(who); if (chosen) A.carFront(cx + 60, 0, 0); else { go('you'); go('them'); }
    if (!chosen) { tag(255, 700, TAGS.you, 'you'); tag(705, 700, TAGS.them, 'them'); } A.cam(w, 'YOUR STORY', 0);
  };

  /* ---- panel ---- */
  let skipped = false; // after a tap that skips ahead, the next question is answered with the buttons only
  function panel(h, p, btns, two, hold) { // hold: a moment before the buttons work, for fingers still tapping
    $('h').textContent = h; $('p').textContent = p || ''; $('sent').textContent = ''; $('sign').hidden = true; const b = $('btns'), born = now(); b.textContent = ''; b.className = two ? 'two' : '';
    for (const [txt, cls, fn] of btns || []) { const e = document.createElement('button'); e.type = 'button'; e.textContent = txt; e.className = cls; if (hold) { e.disabled = true; setTimeout(() => { e.disabled = false; }, 600); } e.onclick = () => { wake(); fn(e); }; b.append(e); }
    for (const [id, i] of [['hitL', 0], ['hitR', 1]]) { $(id).hidden = !two || skipped; $(id).onclick = two ? () => now() - born > .6 && b.children[i] && b.children[i].click() : null; }
    skipped = false;
  }
  const ask = (h, p) => new Promise(r => { let done = 0; const f = w => () => { if (done++) return; panel(h, ''); r(w); }; panel(h, p, [['Me', 'you', f('you')], [pal, 'them', f('them')]], true); });

  async function questions(first) {
    me = []; const st = load(), sp = QUIET ? 2.5 : (st.own || []).length || st.last ? 1.8 : 1.2; // quicker once they know it; a tap on the picture skips ahead
    const wait = s => Promise.race([new Promise(r => setTimeout(r, s / sp * 1000)), new Promise(r => { skip = () => { skipped = true; r(); }; })]);
    $('pic').onpointerdown = () => skip && skip(); let skip = null;
    show((t, w) => stand(t, w)); me[0] = await ask('Who drove?', first); count(caseIn ? 'witness-start' : 'start');
    S.hop(); show((t, w) => stand(t * sp, w, me[0])); await wait(1.25); S.drive();
    show((t, w) => { const e = A.ez(t * sp / 1.5); night(me, w, { cx: 490 - 60 * e, shop: 1300 - 970 * e, off: e * 1100, spin: e * 20, moving: e < 1 }); A.cam(w, 'YOUR STORY', 0); }); await wait(1.55); S.talk();
    show((t, w) => { night(me, w, { act: 'ask', tags: TAGS }); A.bubble(700, 262, 'Hungry?', t * 2, 40); A.cam(w, 'YOUR STORY', 0); }); me[1] = await askSeats("Who said they weren't hungry?");
    S.talk(); show((t, w) => { night(me, w, { act: 'hungry', k: t * sp }); A.cam(w, 'YOUR STORY', 0); }); await wait(1.7); S.hop();
    show((t, w) => { night(me, w, { box: 1, boxK: t * 1.4, tags: TAGS }); A.cam(w, 'YOUR STORY', 0); }); me[2] = await askSeats('And who ate nearly all the fries?');
    S.munch(); show((t, w) => { night(me, w, { box: 1, act: 'eat', k: t * sp }); A.cam(w, 'YOUR STORY', 0); }); await wait(1.9);
  }
  // in the car the driver sits on the right, so the touch areas follow the seats
  async function askSeats(h) { const p = ask(h); if (me[0] === 'you') { const l = $('hitL').onclick; $('hitL').onclick = $('hitR').onclick; $('hitR').onclick = l; } return p; }

  /* ---- sending ---- */
  const base = location.origin + location.pathname.replace(/index\.html$/, '');
  async function send(text, frag, what) {
    const url = base + '#' + frag, asked = performance.now(); $('sent').textContent = '';
    if (navigator.share && matchMedia('(pointer: coarse)').matches) { try { await navigator.share({ text, url }); count(what); return true; } catch (e) { if (e && e.name === 'AbortError' && performance.now() - asked > 700) return false; } } // refused at once is a failure, not a cancel
    try { await navigator.clipboard.writeText(text + ' ' + url); $('sent').textContent = 'Copied. Paste it to your friend.'; }
    catch (e) { // some apps refuse this copy: show the message and let a fresh tap try the older way
      const i = document.createElement('input'), c = document.createElement('button'), s = document.createElement('span'); i.readOnly = true; i.value = text + ' ' + url; i.setAttribute('aria-label', 'Your message');
      s.textContent = 'Copy this message and paste it to your friend.'; c.type = 'button'; c.textContent = 'Copy the message';
      c.onclick = async () => { let ok = false; i.focus({ preventScroll: true }); i.setSelectionRange(0, i.value.length); try { ok = document.execCommand('copy'); } catch (e) { } if (!ok) try { await navigator.clipboard.writeText(i.value); ok = true; } catch (e) { }
        s.textContent = ok ? 'Copied. Paste it to your friend.' : 'This app blocks copying. Hold your finger on the message and choose Copy.'; };
      $('sent').replaceChildren(s, i, c); c.scrollIntoView({ block: 'nearest' }); }
    count(what); return true;
  }
  // on a phone a download does nothing or opens the picture in place of the game, as in TikTok's own browser
  async function keep(bl) {
    const f = new File([bl], 'evidence.jpg', { type: 'image/jpeg' }), asked = performance.now();
    try { if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ files: [f] }); return; } } catch (e) { if (e && e.name === 'AbortError' && performance.now() - asked > 700) return; }
    const i = new Image(), s = document.createElement('span'); s.textContent = 'Hold your finger on the picture to save it, or take a screenshot.'; i.alt = 'Your evidence picture'; i.onload = () => i.scrollIntoView({ block: 'nearest' }); i.src = URL.createObjectURL(bl); $('sent').replaceChildren(s, i);
  }
  const ASKING = "I told the police we were getting fries when the mayor's swan went missing. You're my witness. Don't mess this up.";

  /* ---- the two stories, side by side ---- */
  const LINES = [['drive', 'WHO DROVE?'], ['hungry', "WHO WASN'T HUNGRY?"], ['eat', 'WHO ATE THE FRIES?']];
  async function compare(L, R, tl, tr) { // both in the viewer's own words
    const same = L.map((x, i) => x === R[i]), q = QUIET ? .6 : 1; let skip = false;
    panel('The police compare your stories.', '', [['Skip', 'plain', () => { skip = true; }]]);
    for (let i = 0; i < 3 && !skip; i++) {
      let hit = 0;
      show((t, w) => {
        const c = A.c, sh = t > 1.45 && t < 1.7 ? (Math.sin(t * 90) * 9) : 0;
        [L, R].forEach((a, s) => {
          c.save(); c.beginPath(); c.rect(s * 500, 0, 500, 760); c.clip(); c.translate(s * 500 + 250 - 430 * .76 + sh, 760 - 760 * .76); c.scale(.76, .76); const b = [a[0], i > 0 ? a[1] : null, i > 1 ? a[2] : null];
          night(b, w + s, i === 0 ? { shop: 1300, off: w * 700, spin: w * 9, moving: 1 } : i === 1 ? { act: 'hungry', k: t } : { act: 'eat', k: t, box: 1 }); c.restore();
        });
        c.fillStyle = '#f1f3ff'; c.fillRect(495, 0, 10, 760);
        c.fillStyle = A.INK; c.fillRect(0, 0, 1000, 116); c.fillStyle = '#f1f3ff'; c.fillRect(0, 112, 1000, 6); c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = '700 40px BarlowC, sans-serif'; c.fillStyle = '#ffe08f'; c.fillText(LINES[i][1], 500, 34); c.fillStyle = '#f1f3ff'; c.font = '600 32px BarlowC, sans-serif'; c.fillText(tl, 250, 82); c.fillText(tr, 750, 82);
        A.stamp(same[i] ? 'SAME' : 'LIE', 500, 330, same[i] ? '#1c8f5f' : '#d8283f', (t - 1.25) * 3.2, -.1, 132); if (t > 1.42 && !hit) { hit = 1; S.stamp(); }
      });
      for (let z = 0; z < 26 * q && !skip; z++) await wait(.1);
    }
    return same;
  }

  /* ---- the picture that ends it ---- */
  function outcome(X1, X2) { // two answers in one person's words: x says you, y says you...
    const j = i => X1[i] === X2[i] ? X1[i] : 'split';
    return [0, 1, 2].map(j);
  }
  // who = answers from each side as claims about themselves: 'both' said "me", or both said "not me"
  const clash = (mine, theirs) => mine === theirs ? mine : mine === 'you' ? 'both' : 'swan';
  const LIES = [
    { both: 'Two drivers. One tiny car.', swan: 'So the swan was driving.' },
    { both: 'Nobody was hungry. The fries are gone.', swan: "So the swan wasn't hungry." },
    { both: 'You both confessed. To the wrong crime.', swan: 'So the swan ate the fries.' }];
  const SAID = [['you drove', 'drove', 'you did'], ["you weren't hungry", "wasn't hungry", "you weren't"], ['you ate the fries', 'ate the fries', 'you did']];
  function ending(mine, theirs, id) {
    const m = [0, 1, 2].map(i => clash(mine[i], theirs[i])), bad = [0, 2, 1].filter(i => mine[i] !== theirs[i]);
    const free = !bad.length, first = bad[id ? mask(id, 9) % bad.length : 0]; // the case picks the lie, so both people read the same one
     return { m, free, bad, head: free ? 'Nobody checked the trunk.' : LIES[first][m[first]], first };
  }
  function photo(e, t, w, tags) {
    const hungry = !e.free && e.first === 1;
    night(e.m, w, e.free ? { final: 1, box: 1, act: 'x', swanAt: 'trunk', k: t - .7, shades: 1, tags } : { final: 1, tense: 1, tags, box: !hungry, act: hungry ? 'hungry' : 'x', k: hungry ? t : 9, swanAt: e.m[0] === 'swan' ? '' : 'trunk', swanFries: e.m[2] === 'swan' || hungry && e.m[1] === 'swan', shades: 0 });
    A.cam(w, 'EVIDENCE', 0); if (t < .35) { A.c.fillStyle = `rgba(255,255,255,${1 - t / .35})`; A.c.fillRect(0, 0, 1000, 760); }
    A.stamp(e.free ? 'FREE TO GO' : 'GUILTY', 262, 170, e.free ? '#1c8f5f' : '#d8283f', (t - .9) * 3, -.1, 92);
  }
  function keepsake(e, tags) { const cv = document.createElement('canvas'); cv.width = 1000; cv.height = 1090; const x = cv.getContext('2d'); A.set(x); x.lineJoin = x.lineCap = 'round'; x.save(); x.beginPath(); x.rect(0, 0, 1000, 760); x.clip(); photo(e, 5, 5, tags); x.restore(); x.setTransform(1, 0, 0, 1, 0, 0); x.fillStyle = '#f1f3ff'; x.fillRect(0, 760, 1000, 330); x.fillStyle = A.INK; x.textAlign = 'left'; x.textBaseline = 'top'; let size = 92; const fit = () => { x.font = `700 ${size}px BarlowC, sans-serif`; const out = [], two = e.head.toUpperCase().replace(/\. /g, '.\n').split('\n'); if (two.length === 2 && two.every(z => x.measureText(z).width < 910)) return two; let l = ''; for (const wd of e.head.toUpperCase().split(' ')) { if (x.measureText(l + ' ' + wd).width > 910 && l) { out.push(l); l = wd; } else l = l ? l + ' ' + wd : wd; } out.push(l); return out; }; let ls = fit(); while (ls.length > 2) { size -= 4; ls = fit(); } ls.forEach((l, i) => x.fillText(l, 44, 792 + i * size * .98)); x.font = '600 34px BarlowC, sans-serif'; x.fillStyle = '#454b7d'; x.fillText('Try to get your own story straight: rentleyai.com/alibi', 44, 992); x.fillText('Made by Rentley, an AI', 44, 1032); return cv; }

  /* ---- the ways in ---- */
  let caseIn = null;
  function begin() { // someone new, or someone who wants their own
    caseIn = null; pal = 'My friend'; TAGS = { you: 'ME', them: 'MY FRIEND' }; show(intro);
    panel("Somebody stole the mayor's swan.", 'The police think it was you. Your alibi: you were getting fries with a friend. Now you two have to tell the same story.', [["That's my story", 'go', async () => { await questions("Think of one real friend. They'll get the same three questions later."); const c = { id: newId(), mine: me, hop: 1, name: '' }; save({ last: c, own: [...(load().own || []), c].slice(-12) }); count('sealed'); sealed(c); }]]);
  }
  function sealed(c, better) {
    show((t, w) => { night(c.mine, w, { box: 1, final: 1, k: 9 }); A.cam(w, 'YOUR STORY', 0); A.stamp('NO WITNESS', 500, 190, '#d8283f', (t - .3) * 3, -.07, 112); }); setTimeout(S.stamp, 420);
    panel(better ? 'Same story. Better witness.' : 'Now you need a witness.', better ? 'Send your story to somebody smarter. They answer the same three questions without seeing yours.' : "Your friend answers the same three questions without seeing yours. One different answer and you both go down. We never see who you send it to.", [['Send it to my witness', 'go', async () => {
      const raw = $('name').value.trim(), n = await okName(raw); if (raw && !n) { $('nmsg').textContent = "We can't show that name. Try another first name, or leave it empty."; $('name').focus(); return; }
      c.name = n; save({ last: c, name: n, own: [...(load().own || []).filter(o => o.id !== c.id), c].slice(-12) }); $('nmsg').textContent = '';
      if (await send(ASKING, statement(c), better ? 'better-witness' : 'send')) { $('h').textContent = 'Now act normal.'; $('p').textContent = "They'll send you the verdict when the police are done with them."; $('btns').firstChild.textContent = 'Send it again'; $('sign').hidden = true; }
    }]]); $('sign').hidden = false; $('name').value = c.name || load().name || ''; names();
  }
  $('sign').onsubmit = e => { e.preventDefault(); $('btns').firstChild.click(); };

  function witness(c, name) { // a friend opens a statement
    caseIn = c; pal = name || 'My friend'; TAGS = { you: 'ME', them: (name || 'My friend').toUpperCase() }; show(intro); count('witness-open');
    panel(name ? name + ' says you were together last night.' : 'Your friend says you were together last night.', `Somebody stole the mayor's swan. ${name || 'Your friend'} told the police you two were getting fries. Tell the same story, or you both go down.`, [["I'll cover for them", 'go', async () => {
      await questions(name ? `${name} already told the police. Pick who you think ${name} named.` : 'Your friend already told the police. Pick who you think they named.'); const theirs = c.A.map(x => x === 'you' ? 'them' : 'you'); const mine = me.slice();
      count('witness-done-' + Math.min(c.hop, 4)); save({ last: { id: newId(), mine, hop: c.hop + 1, name: load().name || '' } });
      await compare(theirs, mine, (name ? name.toUpperCase() + "'S" : "YOUR FRIEND'S") + ' STORY', 'YOUR STORY');
      finish(mine, theirs, name, { id: c.id, A: c.A, B: mine, hop: c.hop, nA: name, nB: load().name || '' });
    }]]);
  }
  function finish(mine, theirs, name, v, id) {
    const e = ending(mine, theirs, v ? v.id : id), who = name || 'your friend', tags = { you: 'ME', them: (name || 'MY FRIEND').toUpperCase() }; show((t, w) => photo(e, t, w, tags)); setTimeout(e.free ? S.good : S.honk, 1000);
    const b = [];
    if (v) b.push(['Send ' + (name || 'them') + ' the verdict', 'go', () => send(e.free ? "The police bought it. We're free. Look what was in the trunk." : "We're going to jail. The police say: " + e.head, verdict({ ...v, nB: load().name || '' }), 'verdict-send')]);
    b.push(['Find me a better witness', v ? '' : 'go', () => { const o = load().last; const c = v ? o : { ...caseIn.own }; c.mine = c.mine || mine; sealed({ ...c, id: v ? c.id : newId(), hop: v ? c.hop : c.hop }, true); }]);
    b.push(['Save the picture', 'plain', () => keepsake(e, { you: (load().name || 'Suspect 1').toUpperCase(), them: (name || 'Suspect 2').toUpperCase() }).toBlob(async bl => { count('picture'); if (matchMedia('(pointer: coarse)').matches) return keep(bl); const a = document.createElement('a'); a.href = URL.createObjectURL(bl); a.download = 'evidence.jpg'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000); }, 'image/jpeg', .9)]);
    const F = name || 'Your friend', sd = SAID[e.first];
    panel(e.free ? "You're both free to go." : e.head, e.free ? `You and ${who} told exactly the same story. Nobody checked the trunk.` : `${e.m[e.first] === 'both' ? `You say ${sd[0]}. So does ${who}.` : `You say ${who} ${sd[1]}. ${F} says ${sd[2]}.`} You're both going to jail${e.bad.length > 1 ? `, and that was only one of your ${e.bad.length === 3 ? 'three' : 'two'} lies.` : '.'}`, b, false, true);
  }
  async function start() {
    const m = /^#([av])=([\w-]+)$/.exec(location.hash), o = m && open(m[2]), st = load(); if (!o) return begin();
    try {
      if (m[1] === 'a' && o.b[0] === 161) {
        const own = (st.own || []).find(x => x.id === o.id); if (own) { pal = 'My friend'; return sealed(own); }
        return witness({ id: o.id, A: unpack(o.b[1] & 7, 0), hop: Math.max(1, o.b[1] >> 3) }, await okName(dec(o.b.slice(2))));
      }
      if (m[1] === 'v' && o.b[0] === 162) {
        const A1 = unpack(o.b[1] & 7, 0), B1 = unpack(o.b[1] >> 3 & 7, 0), nA = await okName(dec(o.b.slice(4, 4 + o.b[3]))), nB = await okName(dec(o.b.slice(4 + o.b[3]))), own = (st.own || []).find(x => x.id === o.id);
        const flip = a => a.map(x => x === 'you' ? 'them' : 'you');
        const hear = mine => { caseIn = { own: mine }; return async () => { await compare(A1, flip(B1), 'YOUR STORY', (nB ? nB.toUpperCase() + "'S" : "YOUR WITNESS'S") + ' STORY'); finish(A1, flip(B1), nB, null, o.id); }; };
        show(intro);
        if (own) { count('verdict-open'); panel((nB || 'Your witness') + ' has talked to the police.', '', [['Hear what they said', 'go', hear(own)]]); return; }
        // not the browser it was sent from: a chat app's own browser, or somebody else looking on
        const who = await new Promise(r => panel((nB || 'The witness') + ' has talked to the police.', nA ? `${nA} asked for an alibi. Is that you?` : 'Was it you who asked for an alibi?', [[nA ? "I'm " + nA : 'Yes, that was me', 'go', () => r('own')], ["No, I'm just being nosy", '', () => r('other')]]));
        if (who === 'own') { count('verdict-open'); hear({ id: o.id, mine: A1, hop: o.b[2], name: nA })(); return; }
        count('verdict-other');
        // a bystander: show how it ended, then offer them their own
        const e = ending(A1, flip(B1), o.id), a = nA || 'Suspect 1', b = nB || 'Suspect 2'; show((t, w) => photo(e, t, w, { you: a.toUpperCase(), them: b.toUpperCase() }));
        panel(e.free ? `${a} and ${b} got away with it.` : `${a} and ${b} are going to jail.`, e.free ? 'Their stories matched. Nobody checked the trunk.' : 'The police say: ' + e.head.replace(/^You both/, 'They both'), [['Could you do better?', 'go', () => begin()]]); return;
      }
    } catch (e) { }
    begin();
  }
  addEventListener('hashchange', () => location.reload());
  window.ALIBI = { statement, verdict, open, ending, keepsake, photo, night, intro, names };
  Promise.race([document.fonts ? Promise.all([document.fonts.load('700 40px BarlowC'), document.fonts.load('600 30px BarlowC')]) : 0, wait(1.5)]).catch(() => { }).then(() => { frame(); start(); });
})();
