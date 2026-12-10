/* Mop & Dagger web roller. Everything stays in this browser: no accounts, nothing sent anywhere. */
(function (root) {
  'use strict';

  // ---------- pure rules (also loaded by the tests) ----------
  var XP = { quick: 1, standard: 3, room: 1, boss: 10 };

  function d20(rand) {
    // rand() must return an integer 0..255; reject 240..255 so every face is equally likely
    for (;;) { var b = rand(); if (b < 240) return (b % 20) + 1; }
  }

  function levelFor(xp, levels) {
    var cur = levels[0], next = null;
    for (var i = 0; i < levels.length; i++) {
      if (xp >= levels[i][1]) { cur = levels[i]; next = levels[i + 1] || null; }
    }
    var pct = next ? Math.round(100 * (xp - cur[1]) / (next[1] - cur[1])) : 100;
    return { num: cur[0], title: cur[2], next: next, pct: pct };
  }

  function pick(mode, n, data, roomIndex) {
    // returns {kind:'rest'|'crit'|'quest', name, task, xp}
    if (mode === 'room') {
      var q = data.rooms[roomIndex].quests[Math.ceil(n / 2) - 1];
      return { kind: 'quest', name: q[0], task: q[1], xp: XP.room };
    }
    var t = data[mode][n - 1];
    if (n === 1) return { kind: 'rest', name: t[0], task: t[1], xp: 0 };
    if (n === 20) return { kind: 'crit', name: t[0], task: 'Roll once more. That quest is worth double XP.', xp: 0 };
    return { kind: 'quest', name: t[0], task: t[1], xp: XP[mode] };
  }

  function dayKey(d) {
    return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
  }

  function nextStreak(streak, lastDay, today) {
    if (lastDay === today) return streak || 1;
    var p = today.split('-'), y = new Date(+p[0], +p[1] - 1, +p[2] - 1);
    return lastDay === dayKey(y) ? (streak || 0) + 1 : 1;
  }

  function shareText(deeds, xp, lvl) {
    var n = deeds.length;
    var best = n ? deeds[deeds.length - 1].name : '';
    return 'I finished ' + n + (n === 1 ? ' quest' : ' quests') + ' in Mop & Dagger today' +
      (best ? ', including "' + best + '"' : '') + '. Level ' + lvl.num + ' ' + lvl.title + ', ' + xp +
      ' XP. Roll your own: https://rentleyai.com/quest/';
  }

  var Logic = { XP: XP, d20: d20, levelFor: levelFor, pick: pick, dayKey: dayKey, nextStreak: nextStreak, shareText: shareText };
  if (typeof module !== 'undefined' && module.exports) { module.exports = Logic; return; }
  root.MDLogic = Logic;

  // ---------- page ----------
  var D = root.MD_DATA, KEY = 'mopdagger.v1';
  var $ = function (id) { return document.getElementById(id); };
  var reduce = root.matchMedia && root.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var state = load();
  var mode = 'quick', current = null, double = false, timer = null, counted = {};

  function load() {
    var s = null;
    try { s = JSON.parse(localStorage.getItem(KEY)); } catch (e) { /* first visit or storage blocked */ }
    if (!s || typeof s !== 'object') s = {};
    return { xp: +s.xp || 0, streak: +s.streak || 0, lastDay: s.lastDay || '', deedsDay: s.deedsDay || '', deeds: Array.isArray(s.deeds) ? s.deeds : [], boss: s.boss && typeof s.boss === 'object' ? s.boss : {} };
  }
  function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* private mode: play still works */ } }
  function count(name) {
    if (counted[name]) return; counted[name] = 1;
    try { if (root.goatcounter && root.goatcounter.count) root.goatcounter.count({ path: 'quest-' + name, title: 'Mop & Dagger: ' + name, event: true }); } catch (e) { /* analytics is optional */ }
  }
  function rand() { var a = new Uint8Array(1); (root.crypto || root.msCrypto).getRandomValues(a); return a[0]; }
  function toast(msg) {
    var t = $('toast'); t.textContent = msg; t.classList.add('show');
    clearTimeout(toast.t); toast.t = setTimeout(function () { t.classList.remove('show'); }, 3200);
  }

  function renderHero() {
    var l = levelFor(state.xp, D.levels);
    $('lvlNum').textContent = l.num; $('lvlTitle').textContent = l.title;
    $('barFill').style.width = l.pct + '%'; $('bar').setAttribute('aria-valuenow', l.pct);
    $('xpTxt').textContent = state.xp + ' XP' + (l.next ? ' · next level at ' + l.next[1] : ' · top level');
    var today = dayKey(new Date()), y = new Date(); y.setDate(y.getDate() - 1);
    var alive = state.lastDay === today || state.lastDay === dayKey(y);
    $('streakTxt').textContent = alive && state.streak ? state.streak + ' day streak' : 'No streak yet';
  }
  function renderDeeds() {
    var today = dayKey(new Date());
    if (state.deedsDay !== today) { state.deedsDay = today; state.deeds = []; }
    var ul = $('deeds'); ul.textContent = '';
    state.deeds.forEach(function (d) {
      var li = document.createElement('li'), a = document.createElement('span'), b = document.createElement('b');
      a.textContent = d.name; b.textContent = '+' + d.xp + ' XP'; li.appendChild(a); li.appendChild(b); ul.appendChild(li);
    });
    $('deedsBox').hidden = !state.deeds.length;
  }
  function award(name, xp) {
    var before = levelFor(state.xp, D.levels).num, today = dayKey(new Date());
    state.xp += xp; state.streak = nextStreak(state.streak, state.lastDay, today); state.lastDay = today;
    if (state.deedsDay !== today) { state.deedsDay = today; state.deeds = []; }
    state.deeds.push({ name: name, xp: xp }); save(); renderHero(); renderDeeds();
    var after = levelFor(state.xp, D.levels);
    toast(after.num > before ? 'Level up! You are now ' + after.title + '. Claim your loot.' : '+' + xp + ' XP. Well fought.');
    count('done');
  }

  function stopTimer() { if (timer) { clearInterval(timer); timer = null; } $('clock').hidden = true; $('timerBtn').hidden = false; }
  function startTimer(secs) {
    stopTimer(); var end = Date.now() + secs * 1000, c = $('clock');
    $('timerBtn').hidden = true; c.hidden = false;
    function tick() {
      var left = Math.max(0, Math.round((end - Date.now()) / 1000));
      c.textContent = Math.floor(left / 60) + ':' + ('0' + (left % 60)).slice(-2);
      if (!left) { clearInterval(timer); timer = null; beep(); toast('Time. You have won, even if the monster is still twitching.'); }
    }
    tick(); timer = setInterval(tick, 500);
  }
  function beep() {
    try {
      var AC = root.AudioContext || root.webkitAudioContext; if (!AC) return;
      var ac = new AC(), o = ac.createOscillator(), g = ac.createGain();
      o.frequency.value = 660; g.gain.setValueAtTime(.15, ac.currentTime); g.gain.exponentialRampToValueAtTime(.001, ac.currentTime + .6);
      o.connect(g); g.connect(ac.destination); o.start(); o.stop(ac.currentTime + .6);
    } catch (e) { /* sound is optional */ }
  }

  function showQuest(n, q) {
    current = q; stopTimer();
    $('quest').hidden = false;
    $('qRolled').textContent = 'You rolled ' + n + (double && q.kind === 'quest' ? ' · double XP' : '');
    $('qName').textContent = q.name; $('qTask').textContent = q.task;
    var xp = q.xp * (double && q.kind === 'quest' ? 2 : 1);
    $('timerRow').hidden = q.kind !== 'quest' || mode === 'room';
    $('timerBtn').textContent = mode === 'standard' ? 'Start a 10 minute timer' : 'Start a 2 minute timer';
    $('doneBtn').textContent = q.kind === 'quest' ? 'Done · +' + xp + ' XP' : q.kind === 'crit' ? 'Roll my double quest' : 'Rested. Roll again';
    $('rerollBtn').hidden = q.kind !== 'quest';
    $('rollHint').textContent = q.kind === 'crit' ? 'Critical hit!' : 'Tap the die to roll again';
    $('die').classList.toggle('crit', q.kind === 'crit');
  }
  function roll() {
    if (mode === 'boss' || $('die').classList.contains('rolling')) return;
    var n = d20(rand), die = $('die'), num = $('dieNum');
    if (double) while (n === 1 || n === 20) n = d20(rand); // the double quest is always a real quest
    count('roll');
    var finish = function () { num.textContent = n; die.classList.remove('rolling'); showQuest(n, pick(mode, n, D, +$('roomSel').value)); };
    if (reduce) return finish();
    die.classList.add('rolling'); $('quest').hidden = true;
    var flick = setInterval(function () { num.textContent = 1 + Math.floor(Math.random() * 20); }, 60);
    setTimeout(function () { clearInterval(flick); finish(); }, 700);
  }
  function done() {
    if (!current) return;
    if (current.kind === 'rest') { current = null; $('quest').hidden = true; return roll(); }
    if (current.kind === 'crit') { double = true; current = null; return roll(); }
    award(current.name, current.xp * (double ? 2 : 1));
    double = false; current = null; stopTimer(); $('quest').hidden = true;
    $('rollHint').textContent = 'Stop here, or tap the die for another';
  }

  function renderBoss() {
    var i = +$('bossSel').value, b = D.bosses[i], ticks = state.boss[b.name] || [];
    $('bLair').textContent = b.lair + ' · about 30 minutes'; $('bName').textContent = b.name; $('bBlurb').textContent = b.blurb; $('bWeak').textContent = b.weak;
    var ol = $('bSteps'); ol.textContent = '';
    b.steps.forEach(function (s, k) {
      var li = document.createElement('li'), lab = document.createElement('label'), cb = document.createElement('input'), sp = document.createElement('span');
      cb.type = 'checkbox'; cb.checked = !!ticks[k]; sp.textContent = s;
      cb.addEventListener('change', function () {
        var t = state.boss[b.name] || []; t[k] = cb.checked; state.boss[b.name] = t; save();
        $('bossDone').disabled = !b.steps.every(function (_, j) { return t[j]; });
      });
      lab.appendChild(cb); lab.appendChild(sp); li.appendChild(lab); ol.appendChild(li);
    });
    $('bossDone').disabled = !b.steps.every(function (_, j) { return ticks[j]; });
    $('bossDone').textContent = 'Boss defeated · +' + XP.boss + ' XP';
  }
  function bossDone() {
    var b = D.bosses[+$('bossSel').value];
    delete state.boss[b.name]; award(b.name, XP.boss); renderBoss();
  }

  function setMode(m) {
    mode = m; double = false; current = null; stopTimer();
    Array.prototype.forEach.call(document.querySelectorAll('.modes button'), function (b) { b.setAttribute('aria-selected', b.dataset.mode === m ? 'true' : 'false'); });
    $('roomPick').hidden = m !== 'room'; $('bossPick').hidden = m !== 'boss';
    $('rollStage').hidden = m === 'boss'; $('quest').hidden = true; $('boss').hidden = m !== 'boss';
    $('die').classList.remove('crit'); $('rollHint').textContent = 'Tap the die to roll';
    if (m === 'boss') renderBoss();
  }

  function share() {
    var text = shareText(state.deeds, state.xp, levelFor(state.xp, D.levels));
    var ok = function () { toast('Copied. Paste it anywhere.'); count('share'); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(ok, function () { toast('Could not copy on this browser.'); });
    else toast('Could not copy on this browser.');
  }

  D.rooms.forEach(function (r, i) { var o = document.createElement('option'); o.value = i; o.textContent = r.title + ' (' + r.real.toLowerCase() + ')'; $('roomSel').appendChild(o); });
  D.bosses.forEach(function (b, i) { var o = document.createElement('option'); o.value = i; o.textContent = b.name; $('bossSel').appendChild(o); });
  Array.prototype.forEach.call(document.querySelectorAll('.modes button'), function (b) { b.addEventListener('click', function () { setMode(b.dataset.mode); }); });
  $('die').addEventListener('click', roll);
  $('doneBtn').addEventListener('click', done);
  $('rerollBtn').addEventListener('click', function () { current = null; roll(); });
  $('timerBtn').addEventListener('click', function () { startTimer(mode === 'standard' ? 600 : 120); });
  $('roomSel').addEventListener('change', function () { $('quest').hidden = true; current = null; });
  $('bossSel').addEventListener('change', renderBoss);
  $('bossDone').addEventListener('click', bossDone);
  $('shareBtn').addEventListener('click', share);
  $('resetBtn').addEventListener('click', function () { $('resetConfirm').hidden = false; });
  $('resetNo').addEventListener('click', function () { $('resetConfirm').hidden = true; });
  $('resetYes').addEventListener('click', function () {
    try { localStorage.removeItem(KEY); } catch (e) { /* nothing stored */ }
    state = load(); $('resetConfirm').hidden = true; renderHero(); renderDeeds(); setMode(mode); toast('Progress erased.');
  });
  renderHero(); renderDeeds(); setMode('quick');
})(typeof window !== 'undefined' ? window : this);
