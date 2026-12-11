/* "Set my die up" for the one-tap d20 at /quest/#roll.
   Each of the 20 sides holds one quest. People swap sides for quests from the ready-made tables (rooms, yard, pets, car)
   or write their own, so the die fits their home. The die is saved in this browser only; nothing is sent anywhere. */
(function (root) {
  'use strict';
  var doc = root.document, D = root.MD_DATA;
  var box = doc.getElementById('roll'), panel = doc.getElementById('rlSetup'), body = doc.getElementById('rlSetBody');
  if (!D || !box || !panel || !body) return;
  var KEY = 'mopdagger.die.v1', NAME_MAX = 40, TASK_MAX = 140;
  var titleEl = doc.getElementById('rlSetTitle'), backBtn = doc.getElementById('rlBack'), doneBtn = doc.getElementById('rlDone'), openBtn = doc.getElementById('rlSetBtn');
  var REST = { n: 'Rest at the Inn', t: 'Have some water and a stretch, then roll again.', k: 'rest' };
  var CRIT = { n: 'Critical Hit!', t: 'Pick any side you like. It counts double.', k: 'crit' };

  function quest(q) { return { n: q[0], t: q[1], k: 'quest' }; }
  // tables to pick single quests from
  var TABLES = [
    { label: 'Quick quests (about 2 minutes)', quests: D.quick.slice(1, 19).map(quest), full: D.quick },
    { label: 'Standard quests (about 10 minutes)', quests: D.standard.slice(1, 19).map(quest), full: D.standard }
  ];
  (D.rooms || []).concat(D.extra || []).forEach(function (r) { TABLES.push({ label: r.real, quests: r.quests.map(quest) }); });

  function fromTable(t) {
    var s = [], i;
    if (t.full) { // a 20-row table: side 1 rests, side 20 is the critical hit, as printed
      for (i = 0; i < 20; i++) s.push(i === 0 ? { n: t.full[0][0], t: t.full[0][1], k: 'rest' } : i === 19 ? { n: t.full[19][0], t: t.full[19][1], k: 'crit' } : quest(t.full[i]));
    } else { // a 10-quest table: two sides each, like the printed room tables
      for (i = 0; i < 20; i++) s.push(quest([t.quests[Math.floor(i / 2)].n, t.quests[Math.floor(i / 2)].t]));
    }
    return s;
  }
  function clean(v, max) { return String(v == null ? '' : v).replace(/\s+/g, ' ').trim().slice(0, max); }
  function load() {
    var s = null, ok;
    try { s = JSON.parse(root.localStorage.getItem(KEY)); } catch (e) { /* first visit or storage blocked */ }
    ok = s && typeof s === 'object' && Array.isArray(s.sides) && s.sides.length === 20 && s.sides.every(function (x) { return x && typeof x.t === 'string' && typeof x.n === 'string'; });
    if (!ok) return { numOnly: false, custom: false, sides: fromTable(TABLES[0]) };
    return { numOnly: !!s.numOnly, custom: true, sides: s.sides.map(function (x) { return { n: clean(x.n, NAME_MAX) || 'My quest', t: clean(x.t, TASK_MAX), k: x.k === 'rest' || x.k === 'crit' ? x.k : 'quest' }; }) };
  }
  var state = load();
  function save() {
    state.custom = true;
    try { root.localStorage.setItem(KEY, JSON.stringify({ v: 1, numOnly: state.numOnly, sides: state.sides })); } catch (e) { /* private mode: the die still works until the page closes */ }
    count('qr-setup-save');
  }
  var counted = {};
  function count(name) {
    if (counted[name]) return; counted[name] = 1;
    try { if (root.goatcounter && root.goatcounter.count) root.goatcounter.count({ path: 'quest-' + name, title: 'Mop & Dagger: ' + name, event: true }); } catch (e) { /* analytics is optional */ }
  }

  // roll.js asks this what a rolled number means
  root.MDDie = {
    side: function (n) { return state.numOnly ? null : state.sides[n - 1]; },
    isOpen: function () { return !panel.hidden; }
  };

  // ---------- the setup sheet ----------
  function el(tag, cls, text) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function tableSelect(id, labelText) {
    var wrap = el('label', 'rl-field'), sel = el('select');
    wrap.appendChild(el('span', '', labelText)); sel.id = id;
    TABLES.forEach(function (t, i) { var o = el('option', '', t.label); o.value = i; sel.appendChild(o); });
    wrap.appendChild(sel); return { wrap: wrap, sel: sel };
  }
  function twoStep(btn, armedText, fn) { // a second tap confirms; no pop-up dialogs
    var plain = btn.textContent, timer = 0;
    btn.addEventListener('click', function () {
      if (btn.classList.contains('armed')) { root.clearTimeout(timer); btn.classList.remove('armed'); btn.textContent = plain; return fn(); }
      btn.classList.add('armed'); btn.textContent = armedText;
      timer = root.setTimeout(function () { btn.classList.remove('armed'); btn.textContent = plain; }, 4500);
    });
  }
  function sideLabel(s) { return s.k === 'rest' ? 'Rest' : s.k === 'crit' ? 'Critical hit' : ''; }

  var view = 'sides', flash = 0, lastTable = 0;
  function showSides(note) {
    view = 'sides'; titleEl.textContent = 'Set my die up'; backBtn.hidden = true; body.textContent = '';
    body.appendChild(el('p', 'rl-intro', 'Your die has 20 sides and each side is one quest. Tap a side to swap it for a quest that fits your home, yard or pets. Your die is saved on this device only.'));
    if (note) { var n = el('p', 'rl-note', note); n.setAttribute('role', 'status'); body.appendChild(n); }

    var card = el('div', 'rl-card'), ts = tableSelect('rlFillSel', 'Start from a ready-made table'), fill = el('button', 'rl-btn', 'Fill all 20 sides');
    fill.type = 'button'; ts.sel.value = lastTable;
    ts.sel.addEventListener('change', function () { lastTable = +ts.sel.value; });
    twoStep(fill, 'Tap again to replace all 20 sides', function () {
      var t = TABLES[+ts.sel.value]; state.sides = fromTable(t); save(); showSides('All 20 sides now come from ' + t.label.replace(/ \(.*/, '') + '.');
    });
    card.appendChild(ts.wrap); card.appendChild(fill); body.appendChild(card);

    var chk = el('label', 'rl-check'), cb = el('input'); cb.type = 'checkbox'; cb.checked = state.numOnly;
    cb.addEventListener('change', function () { state.numOnly = cb.checked; save(); });
    chk.appendChild(cb); chk.appendChild(el('span', '', 'Show the number only. I look it up on my printed tables.')); body.appendChild(chk);

    var ol = el('ol', 'rl-sides');
    state.sides.forEach(function (s, i) {
      var li = el('li'), b = el('button', 'rl-side' + (s.k !== 'quest' ? ' is-' + s.k : '') + (flash === i + 1 ? ' is-new' : '')), txt = el('span', 'rl-st');
      b.type = 'button'; b.setAttribute('aria-label', 'Side ' + (i + 1) + ': ' + s.n + '. Change it');
      b.appendChild(el('span', 'rl-sn', i + 1)); txt.appendChild(el('b', '', s.n)); txt.appendChild(el('small', '', s.t)); b.appendChild(txt); b.appendChild(el('span', 'rl-go', 'Change'));
      b.addEventListener('click', function () { showSide(i + 1); });
      li.appendChild(b); ol.appendChild(li);
    });
    body.appendChild(ol);

    var reset = el('button', 'rl-btn rl-quiet', 'Back to the starter die'); reset.type = 'button';
    twoStep(reset, 'Tap again to undo all my changes', function () {
      state.sides = fromTable(TABLES[0]); state.numOnly = false; state.custom = false;
      try { root.localStorage.removeItem(KEY); } catch (e) { /* nothing stored */ }
      showSides('Your die is back to the starter quests.');
    });
    body.appendChild(reset);
    if (flash) { var f = ol.children[flash - 1]; flash = 0; if (f && f.scrollIntoView) f.scrollIntoView({ block: 'center' }); } else panel.scrollTop = 0;
  }

  function showSide(n) {
    view = 'side'; titleEl.textContent = 'Side ' + n; backBtn.hidden = false; body.textContent = '';
    var cur = state.sides[n - 1], now = el('p', 'rl-now');
    now.appendChild(doc.createTextNode('Now: ')); now.appendChild(el('b', '', cur.n)); now.appendChild(doc.createTextNode(' ' + cur.t)); body.appendChild(now);
    function set(s) { state.sides[n - 1] = { n: s.n, t: s.t, k: s.k }; save(); flash = n; showSides('Side ' + n + ' is now ' + s.n + '.'); }

    var ts = tableSelect('rlPickSel', 'Pick a quest from'), list = el('div', 'rl-picks');
    ts.sel.value = lastTable;
    function fillList() {
      list.textContent = ''; lastTable = +ts.sel.value;
      TABLES[lastTable].quests.forEach(function (q) {
        var b = el('button', 'rl-pick'); b.type = 'button'; b.appendChild(el('b', '', q.n)); b.appendChild(el('small', '', q.t));
        b.addEventListener('click', function () { set(q); }); list.appendChild(b);
      });
    }
    ts.sel.addEventListener('change', fillList); fillList();
    body.appendChild(ts.wrap); body.appendChild(list);

    var own = el('div', 'rl-card'), nameIn = el('input'), taskIn = el('input'), saveBtn = el('button', 'rl-btn', 'Use my quest'), err = el('p', 'rl-err');
    own.appendChild(el('h3', '', 'Or write your own'));
    nameIn.type = 'text'; nameIn.maxLength = NAME_MAX; nameIn.placeholder = 'Quest name, like Coop Dragons'; nameIn.setAttribute('aria-label', 'Quest name'); nameIn.autocomplete = 'off';
    taskIn.type = 'text'; taskIn.maxLength = TASK_MAX; taskIn.placeholder = 'What to do, like: Sweep out the chicken coop'; taskIn.setAttribute('aria-label', 'What to do'); taskIn.autocomplete = 'off';
    saveBtn.type = 'button'; err.setAttribute('role', 'alert');
    saveBtn.addEventListener('click', function () {
      var t = clean(taskIn.value, TASK_MAX), nm = clean(nameIn.value, NAME_MAX);
      if (!t) { err.textContent = 'Write what to do first.'; taskIn.focus(); return; }
      set({ n: nm || 'My quest', t: t, k: 'quest' });
    });
    own.appendChild(nameIn); own.appendChild(taskIn); own.appendChild(saveBtn); own.appendChild(err); body.appendChild(own);

    var sp = el('div', 'rl-card rl-row'), r = el('button', 'rl-btn rl-quiet', 'Make it a rest'), c = el('button', 'rl-btn rl-quiet', 'Make it a critical hit');
    r.type = c.type = 'button';
    r.addEventListener('click', function () { set(REST); }); c.addEventListener('click', function () { set(CRIT); });
    sp.appendChild(el('h3', '', 'Or a special side')); sp.appendChild(r); sp.appendChild(c); body.appendChild(sp);
    panel.scrollTop = 0;
  }

  function open() { panel.hidden = false; box.classList.add('is-setup'); showSides(); count('qr-setup-open'); doneBtn.focus(); }
  function close() { panel.hidden = true; box.classList.remove('is-setup'); if (openBtn) openBtn.focus(); if (root.MDDie.onClose) root.MDDie.onClose(); }
  if (openBtn) openBtn.addEventListener('click', open);
  doneBtn.addEventListener('click', close);
  backBtn.addEventListener('click', function () { showSides(); });
  doc.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && !panel.hidden) { if (view === 'side') showSides(); else close(); } });
  root.addEventListener('hashchange', function () { if (root.location.hash !== '#roll' && !panel.hidden) { panel.hidden = true; box.classList.remove('is-setup'); } });
})(typeof window !== 'undefined' ? window : this);
