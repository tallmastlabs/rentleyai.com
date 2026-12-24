// delay-sim.js: play Chat Stole My BRB with one simulated viewer who sees the stream late.
//
//   node delay-sim.js <widget.js> <seconds behind> [breaks, default 6] [cut seconds]
//
// Leave [cut seconds] out and the game file uses its own setting for how long a letter hangs.
//
// It loads the real game file in headless Chromium, replaces the clock so a
// four-minute break runs in about a second, and feeds the game chat messages
// the way a late viewer would send them: the viewer looks at the game as it was
// <seconds behind> ago, takes 2.5 to 3.5 seconds to read and type, then answers.
// Nothing here talks to Twitch or to any network. Needs Node and Playwright.
const fs = require('fs');
const { chromium } = require('playwright');

const [file, behindArg, breaksArg, cutArg] = process.argv.slice(2);
if (!file || behindArg === undefined) {
  console.error('usage: node delay-sim.js <widget.js> <seconds behind> [breaks] [cut seconds]');
  process.exit(1);
}
const BEHIND = +behindArg, BREAKS = +(breaksArg || 6), CUT = cutArg === undefined ? null : +cutArg;

// The page the game runs in: its canvas, its caption, and a clock we can wind by hand.
const PAGE = `<body><canvas id="brb-film" width="1920" height="1080"></canvas><span id="brb-caption"></span>
<script>
  let T = 0, frames = [];
  performance.now = () => T;
  window.requestAnimationFrame = f => { frames.push(f); return 1; };
  window.step = ms => { T += ms; const run = frames; frames = []; run.forEach(f => f(T)); };
  window.now = () => T / 1000;
  window.game = null;                       // the game reports its state in this event
  addEventListener('brb:status', e => { game = e.detail; }, true);
</script>
<script src="/widget.js"></script>`;

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on('pageerror', e => console.log('page error:', e.message));
  await page.route('**/*', route => {
    const url = route.request().url();
    if (url.endsWith('/sim.html')) return route.fulfill({ contentType: 'text/html', body: PAGE });
    if (url.endsWith('/widget.js')) return route.fulfill({ contentType: 'text/javascript', body: fs.readFileSync(file, 'utf8') });
    return route.abort();                   // no other request leaves the page
  });
  await page.goto('https://rentleyai.com/sim.html');  // answered by the route above, never fetched
  await page.waitForTimeout(400);

  const results = await page.evaluate(async ([BEHIND, CUT, BREAKS]) => {
    // Drawing is not needed to play, and skipping it makes the run fast.
    for (const k of ['drawImage', 'fill', 'stroke', 'fillRect', 'fillText', 'strokeText', 'clip', 'roundRect',
      'ellipse', 'arc', 'clearRect', 'bezierCurveTo', 'quadraticCurveTo', 'lineTo']) CanvasRenderingContext2D.prototype[k] = () => {};

    // Start the game the way its host page does, with the sound off.
    const settings = CUT === null ? { volume: 0 } : { volume: 0, cutSeconds: CUT };
    dispatchEvent(new CustomEvent('onWidgetLoad', { detail: { fieldData: settings } }));
    for (let i = 0; i < 30; i++) step(50);
    await new Promise(r => setTimeout(r, 50));
    for (let i = 0; i < 60; i++) step(100);

    let sent = 0;
    const chat = (name, text, streamer) => dispatchEvent(new CustomEvent('onEventReceived', { detail: { listener: 'message',
      event: { data: { nick: name, displayName: name, userId: 'u-' + name, msgId: 'm' + (++sent), text,
        tags: streamer ? { badges: 'broadcaster/1' } : {} } } } }));

    const out = [];
    for (let b = 0; b < BREAKS; b++) {
      const t0 = now();
      let seen = [];                        // what the game looked like, kept for BEHIND seconds
      let freeAt = now() + BEHIND;          // when the viewer can next start typing
      let waiting = [];                     // messages typed but not sent yet
      let answered = '', first = null, messages = 0, result = null;

      while (now() - t0 < 900) {
        step(100);
        const t = now(), g = game;
        seen.push({ t, mode: g.mode, lane: g.lane, mask: g.mask });
        while (seen.length > 2 && seen[1].t <= t - BEHIND) seen.shift();
        const late = seen[0];               // the picture the viewer has on screen right now

        for (const m of waiting.filter(m => m.at <= t)) { chat('viewer', m.text); messages++; if (first === null) first = t; }
        waiting = waiting.filter(m => m.at > t);

        // One answer per thing seen: "!cut N" when a letter is ready, "!catch N" when it is being sawn or falls.
        const what = late.mode === 'ready' ? 'cut' : (late.mode === 'saw' || late.mode === 'drop') ? 'catch' : '';
        const key = what && what + late.mask + (what === 'catch' ? '_' + late.lane : '');
        if (key && key !== answered) {
          answered = key;
          const think = (what === 'cut' ? 4 : 1) * (0.5 + Math.random()) + 2;   // catch: 2.5 to 3.5 s
          const at = Math.max(t, freeAt) + think;
          freeAt = at;
          waiting.push({ at, text: '!' + what + ' ' + late.lane });
        }

        if (g.mode === 'back' || g.mode === 'replay') {
          if (!result) result = { caught: g.saves, cut: g.loot, seconds: Math.round(t - (first || t0)), messages };
          if (g.mode === 'back') break;
        }
      }
      out.push(result || { stuck: game.mode, cut: game.loot });
      for (let i = 0; i < 40; i++) step(50);
      chat('streamer', '!cut', true);       // the streamer starts the next break
      for (let i = 0; i < 10; i++) step(50);
    }
    return out;
  }, [BEHIND, CUT, BREAKS]);

  await browser.close();
  console.log(`${file}, viewer ${BEHIND} s behind` + (CUT === null ? ':' : `, letter let go after ${CUT} s:`));
  results.forEach((r, i) => console.log(r.stuck ? `  break ${i + 1}: stuck in "${r.stuck}" after ${r.cut} cut`
    : `  break ${i + 1}: caught ${r.caught} of ${r.cut}, ${r.seconds} s, ${r.messages} chat messages`));
})();
