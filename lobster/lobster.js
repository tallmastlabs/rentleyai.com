/* The Lord Pinchington Affair web companion. Nothing here talks to a server: answers are checked against salted hashes in data.js. */
(function (root) {
  'use strict';
  var D = root.LOBSTER, doc = root.document, KEY = 'lobster-v1';
  var $ = function (id) { return doc.getElementById(id); };
  var el = function (tag, cls, text) { var e = doc.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  var enc = new TextEncoder(), dec = new TextDecoder();
  function sha(bytes) { return root.crypto.subtle.digest('SHA-256', bytes).then(function (b) { return new Uint8Array(b); }); }
  function hex(u8) { return Array.prototype.map.call(u8, function (b) { return ('0' + b.toString(16)).slice(-2); }).join(''); }
  function hashStr(s) { return sha(enc.encode(s)).then(hex); }
  function unb64(s) { var bin = root.atob(s), u = new Uint8Array(bin.length); for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; }
  function unseal(keyStr, b64) {
    var data = unb64(b64);
    return sha(enc.encode(keyStr)).then(function (key) {
      var blocks = [], n = Math.ceil(data.length / 32);
      for (var i = 0; i < n; i++) { var c = new Uint8Array(36); c.set(key); c[32] = i >>> 24; c[33] = (i >>> 16) & 255; c[34] = (i >>> 8) & 255; c[35] = i & 255; blocks.push(sha(c)); }
      return Promise.all(blocks);
    }).then(function (ks) {
      var out = new Uint8Array(data.length);
      for (var i = 0; i < data.length; i++) out[i] = data[i] ^ ks[i >> 5][i & 31];
      var text = dec.decode(out);
      return text.slice(0, 3) === 'OK:' ? JSON.parse(text.slice(3)) : null;
    });
  }
  function load() { try { return JSON.parse(root.localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
  function save() { try { root.localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* private mode */ } }
  function count(name) { try { if (root.goatcounter && root.goatcounter.count) root.goatcounter.count({ path: 'lobster-' + name, title: 'Lord Pinchington: ' + name, event: true }); } catch (e) { /* analytics is optional */ } }
  var S = load(); S.hints = S.hints || [0, 0, 0];

  /* ---------- tabs ---------- */
  function showTab(which) {
    ['teaser', 'case'].forEach(function (id) { var on = id === which; $(id).hidden = !on; $(id === 'teaser' ? 'tabTeaser' : 'tabCase').setAttribute('aria-selected', on ? 'true' : 'false'); });
    S.tab = which; save();
  }
  $('tabTeaser').addEventListener('click', function () { showTab('teaser'); });
  $('tabCase').addEventListener('click', function () { showTab('case'); count('tab-case'); });

  /* ---------- teaser ---------- */
  var T = D.teaser;
  $('tKicker').textContent = T.kicker; $('tTitle').textContent = T.title; $('tSign').textContent = T.sign; $('tHow').textContent = T.how; $('tQuestion').textContent = T.question;
  T.intro.forEach(function (p) { $('tIntro').appendChild(el('p', '', p)); });
  function item(title, sub, body) {
    var box = el('div', 'item'), btn = el('button'), left = el('div'), tog = el('i', '', 'read');
    left.appendChild(el('b', '', title)); if (sub) { left.appendChild(doc.createElement('br')); left.appendChild(el('span', '', sub)); }
    btn.appendChild(left); btn.appendChild(tog); btn.setAttribute('aria-expanded', 'false');
    var b = el('div', 'body', body); b.hidden = true;
    btn.addEventListener('click', function () { b.hidden = !b.hidden; tog.textContent = b.hidden ? 'read' : 'fold'; btn.setAttribute('aria-expanded', b.hidden ? 'false' : 'true'); });
    box.appendChild(btn); box.appendChild(b); return box;
  }
  T.people.forEach(function (p) { $('panelA').appendChild(item(p[0], p[1], p[2])); });
  T.things.forEach(function (t) { $('panelB').appendChild(item(t[0], '', t[1])); });
  function showSide(s) {
    $('panelA').hidden = s !== 'A'; $('panelB').hidden = s !== 'B';
    $('sideA').setAttribute('aria-selected', s === 'A' ? 'true' : 'false'); $('sideB').setAttribute('aria-selected', s === 'B' ? 'true' : 'false');
    S.side = s; save();
  }
  $('sideA').addEventListener('click', function () { showSide('A'); count('teaser-side-a'); });
  $('sideB').addEventListener('click', function () { showSide('B'); count('teaser-side-b'); });
  function teaserEnding(idx, quiet) {
    return unseal(D.salt + '|tend|' + idx, T.ending).then(function (o) {
      if (!o) return;
      var box = $('tEnding'); box.textContent = ''; box.appendChild(el('h3', '', 'Case closed'));
      o.ending.forEach(function (p) { box.appendChild(el('p', '', p)); });
      box.hidden = false; $('tNext').hidden = false;
      if (!quiet) box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    });
  }
  T.choices.forEach(function (c, i) {
    var b = el('button', '', c);
    b.addEventListener('click', function () {
      hashStr(D.salt + '|t|' + i).then(function (h) {
        if (h === T.check) { b.className = 'right'; $('tMsg').textContent = 'That is the one.'; S.teaser = i; save(); count('teaser-solved'); teaserEnding(i); }
        else { b.className = 'wrong'; $('tMsg').textContent = T.wrong; count('teaser-wrong'); }
      });
    });
    $('tChoices').appendChild(b);
  });

  /* ---------- the printable's answer checker ---------- */
  var C = D.case, selects = [], marks = [];
  C.questions.forEach(function (q, i) {
    var box = el('div', 'q'), lab = el('label', '', (i + 1) + '. ' + q), sel = doc.createElement('select'), mark = el('span', 'mark');
    sel.id = 'q' + i; lab.setAttribute('for', sel.id);
    var first = el('option', '', 'Pick one'); first.value = ''; sel.appendChild(first);
    C.choices[i].forEach(function (c, k) { var o = el('option', '', c); o.value = String(k); sel.appendChild(o); });
    sel.addEventListener('change', function () { mark.textContent = ''; mark.className = 'mark'; });
    box.appendChild(lab); box.appendChild(sel); box.appendChild(mark); $('qs').appendChild(box); selects.push(sel); marks.push(mark);
  });
  function caseEnding(a, quiet) {
    return unseal(D.salt + '|end|' + a.join('|'), C.ending).then(function (o) {
      if (!o) return;
      var box = $('cEnding'); box.textContent = ''; box.appendChild(el('h3', '', 'Case closed. Here is what happened next.'));
      o.epilogue.forEach(function (p) { box.appendChild(el('p', '', p)); });
      box.appendChild(el('h3', 'sol', 'How it all fits'));
      o.solution.forEach(function (s) { var p = el('p'); p.appendChild(el('b', '', s[0] + ' ')); p.appendChild(doc.createTextNode(s[1])); box.appendChild(p); });
      box.hidden = false; if (!quiet) box.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  }
  $('checkBtn').addEventListener('click', function () {
    var vals = selects.map(function (s) { return s.value; });
    if (vals.indexOf('') >= 0) { $('cMsg').textContent = 'Pick an answer for all three first.'; return; }
    Promise.all(vals.map(function (v, i) { return hashStr(D.salt + '|q' + i + '|' + v); })).then(function (hs) {
      var right = 0;
      hs.forEach(function (h, i) { var ok = h === C.check[i]; if (ok) right++; marks[i].textContent = ok ? 'Right.' : 'Not this one.'; marks[i].className = 'mark ' + (ok ? 'ok' : 'no'); });
      count('check-' + right);
      if (right === 3) { $('cMsg').textContent = 'All three. Well done, deputies.'; S.solved = vals.map(Number); save(); caseEnding(S.solved); }
      else { $('cMsg').textContent = right + ' of 3 right. Talk it over, or try a nudge below.'; }
    });
  });
  /* ---------- hints ---------- */
  C.hints.forEach(function (hs, i) {
    var box = el('div', 'hintq'); box.appendChild(el('h3', '', 'Question ' + (i + 1) + ': ' + C.questions[i]));
    var list = el('div'), btn = el('button', 'ghost');
    function draw() {
      list.textContent = '';
      for (var k = 0; k < S.hints[i]; k++) list.appendChild(el('p', 'h', dec.decode(unb64(hs[k]))));
      if (S.hints[i] >= hs.length) btn.hidden = true; else { btn.hidden = false; btn.textContent = 'Show nudge ' + (S.hints[i] + 1) + ' of ' + hs.length; }
    }
    btn.addEventListener('click', function () { S.hints[i]++; save(); count('hint-q' + (i + 1) + '-' + S.hints[i]); draw(); });
    box.appendChild(list); box.appendChild(btn); $('hints').appendChild(box); draw();
  });
  /* ---------- restore and reset ---------- */
  $('resetBtn').addEventListener('click', function () { try { root.localStorage.removeItem(KEY); } catch (e) { /* nothing stored */ } root.location.reload(); });
  if (root.location.hash === '#check' || root.location.hash === '#hints') S.tab = 'case';
  showTab(S.tab === 'case' ? 'case' : 'teaser');
  if (S.side) showSide(S.side);
  if (typeof S.teaser === 'number') teaserEnding(S.teaser, true);
  if (S.solved) { S.solved.forEach(function (v, i) { selects[i].value = String(v); }); caseEnding(S.solved, true); }
})(window);
