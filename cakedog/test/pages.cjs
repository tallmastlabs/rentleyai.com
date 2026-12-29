// One address for each guest who can be the star of the front page, so the link preview shows whose photo it is.
// The page is the original photo game (guest-template.txt with another preview), so nothing redirects and visits still count as /cakedog/.
//   node test/pages.cjs            write the pages again after guest-template.txt changes
//   node test/pages.cjs check      say if a page is out of date
//   node test/pages.cjs pictures   render the preview pictures (needs Playwright)
const fs = require('fs'), path = require('path'), http = require('http'), dir = path.join(__dirname, '..');
const P = { // star in the game: address, headline (one of its own in words.js), who is hit, what the picture shows
  kiss: ['groom', 'You may now lick the groom', 'groom,bride', 'A golden dog licks icing off the groom while the bride hangs upside down behind them'],
  wrong: ['wrong-one', 'Groom kisses wrong one', 'groom', 'A golden dog licks icing off the groom while the bride watches in horror'],
  uncle: ['uncle', 'Uncle Ray now a bench', 'uncle', 'A golden dog sits on Uncle Ray, who lies flat in the grass at the wedding'],
  grandma: ['grandma', 'Grandma refuses to share', 'grandma', 'Grandma, covered in cake, eats it happily while a golden dog leans in for a taste'],
  bestman: ['best-man', 'Best man replaced by better boy', 'bestman', 'A golden dog in a red bow tie stands in the best man’s place at the wedding'],
  girl: ['flower-girl', 'Flower girl moves into cake', 'girl', 'The flower girl wears a whole cake tier on her head while a golden dog licks it'],
  bride: ['bride', 'Bride says she is “fine”', 'bride', 'The bride hangs upside down behind a golden dog who sits in her place']
};
const mode = process.argv[2], src = fs.readFileSync(path.join(__dirname, 'guest-template.txt'), 'utf8');
function page([slug, head, , alt]) {
  let h = src; const put = (a, b) => { if (h.split(a).length !== 2) throw Error('expected once in guest-template.txt: ' + a); h = h.replace(a, () => b); }, q = s => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;');
  put("base-uri 'none'", "base-uri 'self'"); put('<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="/cakedog/">');
  put('<meta property="og:title" content="Who tied the dog to the wedding cake?">', `<meta property="og:title" content="${q(head)}">`);
  put('<meta property="og:description" content="', '<meta property="og:description" content="Who tied the dog to the wedding cake? ');
  put('<meta property="og:url" content="https://rentleyai.com/cakedog/">', `<meta property="og:url" content="https://rentleyai.com/cakedog/${slug}/">`);
  put('https://rentleyai.com/cakedog/og.jpg', `https://rentleyai.com/cakedog/${slug}/og.jpg`);
  h = h.replace(/(og:image:alt" content=")[^"]*/, (m, a) => a + q(alt)); return h;
}
if (mode !== 'pictures') { let bad = 0; for (const p of Object.values(P)) { const f = path.join(dir, p[0], 'index.html'), h = page(p); if (mode === 'check') { if (!fs.existsSync(f) || fs.readFileSync(f, 'utf8') !== h) { bad++; console.log('out of date: ' + p[0]); } } else { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, h); } } if (mode === 'check') console.log(bad ? 'run: node test/pages.cjs' : 'pages match guest-template.txt'); process.exitCode = bad ? 1 : 0; }
else (async () => {
  const { chromium } = require('playwright'), T = { '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2', '.html': 'text/html' };
  const srv = http.createServer((q, r) => { let f = path.join(dir, '..', q.url.split('?')[0]); if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(d); }); }); await new Promise(r => srv.listen(0, r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  for (const [star, [slug, head, hit]] of Object.entries(P)) { const p = await b.newPage({ viewport: { width: 390, height: 844 } }); p.on('pageerror', e => console.log('ERR', slug, e.message)); await p.route(/goatcounter|zgo/, r => r.abort()); await p.goto(`http://127.0.0.1:${srv.address().port}/cakedog/groom/?take=1`); await p.waitForFunction(() => window.CAKEDOG);
    const out = await p.evaluate(async ([star, head, hit]) => { const C = CAKEDOG, ids = hit.split(','); C.stop(); await Promise.all(['20px Abril', '20px Nunito'].map(f => document.fonts.load(f))); const s = C.s, W = C.W; for (let i = 0; i < 30; i++) C.step(1 / 60);
      for (const g of s.guests) if (ids.includes(g.id)) { SCENE.events(W, s, [{ k: 'hit', id: g.id, first: 1, count: 2, how: 'direct', w: 2, x: g.x, y: g.y + g.h * .85, z: g.z + .2, vx: 0, vz: -3, tier: 1, sw: 1 }]); g.ruined = true; } for (let i = 0; i < 130; i++) SCENE.update(W, s, 1 / 60);
      const by = {}; ids.forEach(i => { by[i] = 'direct'; }); const r = { n: ids.length, need: 2, ok: true, best: 1, one: false, clean: [], by, got: 1, fresh: 1, take: 1 }, shot = C.snap(r); if (r.star !== star) throw Error('star is ' + r.star + ', wanted ' + star);
      const c = document.createElement('canvas'); c.width = 1200; c.height = 630; const x = c.getContext('2d'), ink = '#1d1720'; x.fillStyle = '#f6efe0'; x.fillRect(0, 0, 1200, 630);
      const pw = 594, ph = Math.round(1010 * pw / 1080), px = 1200 - pw - 32, py = 37; x.drawImage(shot, 48, 304, 984, 1010 * 984 / 1080, px, py, pw, ph); x.lineWidth = 3; x.strokeStyle = ink; x.strokeRect(px, py, pw, ph);
      x.fillStyle = ink; x.textAlign = 'center'; const mid = 287, wide = 510; x.font = '50px Abril'; x.fillText('The Daily Vow', mid, 82); x.fillRect(32, 104, wide, 4); x.fillRect(32, 113, wide, 1.5);
      const words = head.toUpperCase().replace(/[“”]/g, '"').split(' '); let fs = 104, ls; for (; fs > 50; fs -= 2) { x.font = fs + 'px Abril'; ls = ['']; for (const w of words) { const t = ls[ls.length - 1] ? ls[ls.length - 1] + ' ' + w : w; if (ls[ls.length - 1] && x.measureText(t).width > wide) ls.push(w); else ls[ls.length - 1] = t; } if (ls.length <= 4 && Math.max(...ls.map(l => x.measureText(l).width)) <= wide && ls.length * fs * 1.04 < 400) break; }
      ls.forEach((l, i) => x.fillText(l, mid, 325 - (ls.length - 1) * fs * .52 + i * fs * 1.04 + fs * .34)); x.fillRect(32, 540, wide, 1.5); x.font = '30px Nunito'; x.fillText('Drag the dog. Ruin the photo.', mid, 585);
      return c.toDataURL('image/jpeg', .88); }, [star, head, hit]); fs.mkdirSync(path.join(dir, slug), { recursive: true }); fs.writeFileSync(path.join(dir, slug, 'og.jpg'), Buffer.from(out.split(',')[1], 'base64')); await p.close(); }
  await b.close(); srv.close();
})();
