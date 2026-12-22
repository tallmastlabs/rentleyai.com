/* Turns the rules' state into things to draw: set, cake, dog, guests, faces, flying frosting, camera. */
(function (root) {
'use strict';
const { V, M, Geo } = GFX, S = SIM, { sin, cos, PI, abs, max, min, exp, atan2, hypot } = Math, TAU = PI * 2;
const clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v, mix = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const hex = h => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)], lin = h => hex(h).map(v => (v / 255) ** 2);
/* Skeleton sizes. hip, shoulder and head centre heights; hw shoulder half width; hr head radius */
const RIG = {
  groom:   { hip: .66, sh: 1.10, hd: 1.38, hw: .23, hr: .215, bw: .21, up: .25, fo: .24 },
  bride:   { hip: .66, sh: 1.05, hd: 1.33, hw: .19, hr: .210, bw: .16, up: .23, fo: .23 },
  grandma: { hip: .46, sh: .74, hd: .99, hw: .21, hr: .215, bw: .23, up: .20, fo: .19 },
  bestman: { hip: .82, sh: 1.34, hd: 1.62, hw: .21, hr: .200, bw: .17, up: .29, fo: .28 },
  uncle:   { hip: .60, sh: 1.05, hd: 1.35, hw: .31, hr: .235, bw: .37, up: .25, fo: .22 },
  girl:    { hip: .34, sh: .58, hd: .81, hw: .14, hr: .200, bw: .14, up: .15, fo: .15 }
};
/* The default cast. A stream edition passes its own names and colours in here. */
const CAST = {
  groom:   { name: 'the groom', short: 'Groom', skin: '#e8a87c', hair: '#3a2317', keys: ['#27344f', '#f7f1e6', '#e4572e', '#1c2436'] },
  bride:   { name: 'the bride', short: 'Bride', skin: '#f4c3a0', hair: '#8a3f1f', keys: ['#fff8ee', '#fff8ee', '#f3a6b8', '#ffffff'] },
  grandma: { name: 'Grandma', short: 'Grandma', skin: '#edb796', hair: '#dfe3ea', keys: ['#8c5aa8', '#c79bd8', '#f4d35e', '#6d4286'] },
  bestman: { name: 'the best man', short: 'Best man', skin: '#7a4a2e', hair: '#1c1210', keys: ['#2f6f73', '#f7f1e6', '#f4a63a', '#214e52'] },
  uncle:   { name: 'Uncle Ray', short: 'Uncle Ray', skin: '#f0a98a', hair: '#7d5a3c', keys: ['#c9a06b', '#5fb4c9', '#e4572e', '#8f6c40'] },
  girl:    { name: 'the flower girl', short: 'Flower girl', skin: '#b97a50', hair: '#2a1712', keys: ['#ff8fa8', '#ffc4d0', '#ffffff', '#e76f8c'] }
};
const VENUE = [
  { id: 'garden', sun: [.55, .78, .52], sunC: [1.55, 1.28, .92], skyC: [.44, .54, .74], gndC: [.30, .30, .26], top: [.16, .46, .86], hor: [.80, .90, .98], fogC: [.72, .86, .93], g0: [.16, .42, .10], g1: [.30, .58, .14], grade: [1.05, 1, .94], stars: 0, glow: 0 },
  { id: 'golden', sun: [.86, .40, .42], sunC: [2.0, 1.05, .42], skyC: [.52, .42, .60], gndC: [.34, .24, .22], top: [.32, .36, .72], hor: [1.0, .66, .38], fogC: [.98, .66, .44], g0: [.24, .36, .08], g1: [.44, .50, .12], grade: [1.12, .98, .86], stars: 0, glow: .3 },
  { id: 'dusk', sun: [-.62, .55, .60], sunC: [.95, .62, .88], skyC: [.36, .34, .72], gndC: [.24, .18, .30], top: [.10, .10, .36], hor: [.86, .42, .60], fogC: [.52, .34, .62], g0: [.08, .24, .20], g1: [.14, .34, .26], grade: [1.03, .95, 1.08], stars: .5, glow: 1 },
  { id: 'night', sun: [-.40, .80, .55], sunC: [.62, .74, 1.15], skyC: [.22, .26, .52], gndC: [.13, .13, .24], top: [.015, .03, .12], hor: [.10, .16, .36], fogC: [.08, .12, .28], g0: [.04, .15, .12], g1: [.07, .22, .16], grade: [.94, .98, 1.12], stars: 1, glow: 1.5 }
];
VENUE.forEach(v => { v.sun = V.norm(v.sun); });
const box = (hd, hr) => new Float32Array([0, hd, hr * 2.05, hr * 2.05]);

function create(R, models) {
  const W = { t: 0, bits: [], decals: [], cam: { eye: [0, 7.2, 13], at: [0, .95, -.55], fov: 0, shake: 0, zoom: 0 }, guests: {}, petals: [], trail: [] };
  const g = o => R.mesh(o), rnd = S.rng('set');
  /* ---------- set ---------- */
  const setG = new Geo(), leafy = new Geo(), glow = new Geo();
  // the step the back row stands on
  setG.box(0, .15, -3.35, 2.35, .17, .62, [236, 224, 205], 0); setG.box(0, .335, -3.35, 2.42, .02, .69, [252, 244, 230], 0);
  // arch
  for (const s of [-1, 1]) setG.tube([s * 2.15, 0, -4.05], [s * 2.15, 2.55, -4.05], .075, .07, [252, 247, 238], 0);
  for (let i = 0; i < 12; i++) { const a = i / 12 * PI, b = (i + 1) / 12 * PI; setG.tube([cos(a) * 2.15, 2.55 + sin(a) * 1.05, -4.05], [cos(b) * 2.15, 2.55 + sin(b) * 1.05, -4.05], .07, .07, [252, 247, 238], 0); }
  const bloom = (x, y, z, r, col) => { for (let k = 0; k < 5; k++) { const a = k / 5 * TAU + x * 3; leafy.ball(x + cos(a) * r * .55, y + sin(a) * r * .55, z + .02, r * .52, r * .52, r * .34, col, 0, 0, 7); } leafy.ball(x, y, z + r * .3, r * .3, r * .3, r * .25, [250, 206, 86], 0, 0, 6); };
  const PINK = [[255, 176, 190], [255, 236, 226], [245, 112, 128], [255, 208, 150]];
  for (let i = 0; i < 62; i++) { const a = -.28 + i / 61 * (PI + .56); let x, y; if (a < 0) { x = 2.15; y = 2.55 + a * 5.2; } else if (a > PI) { x = -2.15; y = 2.55 - (a - PI) * 5.2; } else { x = cos(a) * 2.15; y = 2.55 + sin(a) * 1.05; } const j = () => (rnd() - .5) * .24; leafy.ball(x + j(), y + j(), -4.02 + j() * .5, .10 + rnd() * .09, .10 + rnd() * .07, .10, [84 + rnd() * 40, 142 + rnd() * 36, 80], 0, 0, 7); if (i % 2 === 0) bloom(x + j(), y + j(), -3.90, .10 + rnd() * .06, PINK[i / 2 % 4 | 0]); }
  // flower border: the line the trolley can't cross
  for (let i = 0; i < 30; i++) { const x = -2.45 + i / 29 * 4.9, z = -1.50 + (rnd() - .5) * .08; leafy.ball(x, .10, z, .13, .13 + rnd() * .04, .12, [70 + rnd() * 30, 138 + rnd() * 30, 72], 0, 0, 7); if (i % 2) bloom(x, .22 + rnd() * .05, z + .07, .075, PINK[i % 4]); }
  // trees, hedges, hills
  const tree = (x, z, h, r, c) => { setG.tube([x, 0, z], [x + .1, h * .6, z], .16, .1, [122, 84, 62], 0); for (let k = 0; k < 7; k++) { const a = k * 2.4, q = k ? r * .62 : 0; leafy.ball(x + cos(a) * q, h + (k % 3) * r * .32 - (k ? r * .2 : 0), z + sin(a) * q * .7, r * (.72 - k * .02), r * .62, r * .66, c.map(v => v + (rnd() - .5) * 18), 0, 0, 12); } };
  const G1 = [104, 160, 84], G2 = [128, 176, 88], G3 = [80, 138, 92]; tree(-4.3, -8, 3.1, 1.7, G1); tree(4.6, -8.6, 3.4, 1.9, G2); tree(-7.4, -11, 3.6, 2.2, G3); tree(7.9, -11, 3.7, 2.3, G1); tree(-1.6, -14, 3.6, 2.1, G2); tree(2.4, -15, 3.9, 2.3, G3); tree(-11, -12, 4, 2.6, G2); tree(11.6, -12, 4, 2.6, G3);
  for (let i = 0; i < 26; i++) { const x = -13 + i * 1.04; leafy.ball(x, .5, -6.9 - abs(x) * .06, .74, .72 + rnd() * .16, .6, [92 + rnd() * 14, 146 + rnd() * 14, 82], 0, 0, 10); }
  for (const [x, z, r, h, c] of [[-14, -40, 17, 6, [146, 184, 118]], [13, -44, 20, 7.5, [130, 174, 122]], [0, -52, 24, 7, [160, 192, 140]]]) leafy.ball(x, -1.2, z, r, h, 9, c, 8, 0, 20);
  // chairs left and right of the lawn
  const chair = (x, z, a) => { const X = p => { const c = cos(a), s = sin(a); return [x + p[0] * c + p[2] * s, p[1], z - p[0] * s + p[2] * c]; }, C = [255, 250, 242]; setG.box(0, .42, 0, .2, .025, .2, C, 0, 0, X); setG.box(0, .74, -.2, .2, .10, .02, C, 0, 0, X); for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) setG.box(i * .18, j < 0 ? .42 : .21, j * .18, .018, j < 0 ? .42 : .21, .018, C, 0, 0, X); };
  for (let r = 0; r < 4; r++) for (const s of [-1, 1]) for (let k = 0; k < 3; k++) chair(s * (2.85 + k * .62), -2.2 + r * 1.35, PI - s * .55);
  // string lights
  for (let q = 0; q < 2; q++) { const a = [q ? 2.15 : -2.15, 2.9, -4.05], b = [q ? 6.5 : -6.5, 3.5, -5.2]; let pr = null; for (let i = 0; i <= 14; i++) { const t = i / 14, p = [mix(a[0], b[0], t), mix(a[1], b[1], t) - sin(t * PI) * .7, mix(a[2], b[2], t)]; if (pr) setG.tube(pr, p, .008, .008, [80, 70, 70], 8, 0, 4); pr = p; if (i % 2) glow.ball(p[0], p[1] - .06, p[2], .055, .07, .055, [255, 214, 140], 9, 0, 8); } }
  W.set = g(setG); W.leaf = g(leafy); W.glow = g(glow);
  // grass blades
  const bl = new Geo(); for (let k = 0; k < 5; k++) { const a = k * 1.26, x = cos(a) * .03, z = sin(a) * .03, h = .06 + (k % 3) * .018, w = .011, q = [cos(a + 1.5) * w, sin(a + 1.5) * w]; const i0 = bl.v([x - q[0], 0, z - q[1]], [0, 1, 0], [150, 150, 150], 8), i1 = bl.v([x + q[0], 0, z + q[1]], [0, 1, 0], [150, 150, 150], 8), i2 = bl.v([x * 2.3, h, z * 2.3], [0, 1, 0], [235, 235, 235], 8); bl.i.push(i0, i1, i2); }
  W.grass = R.instances(g(bl), 2600); { const d = W.grass.inst; for (let i = 0; i < 2600; i++) { const x = (rnd() - .5) * 11, z = 3.6 - rnd() * 9, o = i * 12; if (abs(x) < 2.4 && z < -2.95 && z > -4) continue; const q = d.n++ * 12; d.data.set([x, 0, z, .8 + rnd() * .9, 1, 1, 1, 1, rnd() * 6, .8 + rnd() * .8, 0, 0], q); } }
  /* ---------- props that move ---------- */
  const ball = new Geo(); ball.ball(0, 0, 0, 1, 1, 1, [255, 255, 255], 6, 0, 10); W.blob = R.instances(g(ball), 700);
  const crumb = new Geo(); crumb.box(0, 0, 0, 1, .62, .8, [255, 255, 255], 0); W.crumb = R.instances(g(crumb), 260);
  const pet = new Geo(); pet.ball(0, 0, 0, 1, .16, .72, [255, 255, 255], 8, 0, 7); W.petal = R.instances(g(pet), 90); for (let i = 0; i < 70; i++) W.petals.push([(rnd() - .5) * 9, rnd() * 4.5, 2 - rnd() * 8, rnd() * 6, rnd()]);
  // trolley
  const tr = new Geo(), GOLD = [226, 178, 84]; tr.lathe([[0, .46], [.44, .46], [.46, .48], [.46, .51], [.44, .525], [0, .525]], [255, 250, 243], 0, 0, 28); tr.lathe([[0, .19], [.38, .19], [.40, .205], [.38, .22], [0, .22]], [255, 250, 243], 0, 0, 24); for (let k = 0; k < 4; k++) { const a = PI / 4 + k * PI / 2; tr.tube([cos(a) * .37, .08, sin(a) * .37], [cos(a) * .37, .47, sin(a) * .37], .017, .017, GOLD, 6, 0, 7); tr.ball(cos(a) * .37, .055, sin(a) * .37, .055, .055, .03, [70, 66, 74], 7, 0, 10); }
  W.trolley = g(tr);
  /* cake tiers: origin at the tier's middle */
  W.tiers = S.TIERS.map((T, i) => { const o = new Geo(), h = T.h / 2, r = T.r, ic = i % 2 ? [255, 214, 222] : [255, 248, 236]; o.lathe([[0, -h], [r * .97, -h], [r, -h + .015], [r, h - .03], [r - .008, h - .01], [r - .03, h], [0, h]], ic, 6, 0, 30); const n = 9 + i * 3; for (let k = 0; k < n; k++) { const a = k / n * TAU; o.ball(cos(a) * r, -h + .018, sin(a) * r, .024, .024, .024, i % 2 ? [255, 250, 244] : [250, 164, 180], 6, 0, 7); const l = .028 + .05 * abs(sin(k * 2.7 + i)); o.tube([cos(a) * (r + .001), h - .022, sin(a) * (r + .001)], [cos(a) * (r + .006), h - .022 - l, sin(a) * (r + .006)], .019, .015, i % 2 ? [255, 250, 244] : [250, 176, 190], 6, 0, 6); } if (i % 2 === 0) for (let k = 0; k < 4 + i; k++) { const a = k / (4 + i) * TAU + .4; o.ball(cos(a) * (r + .01), 0, sin(a) * (r + .01), .026, .026, .02, [238, 92, 110], 6, 0, 7); } return g(o); });
  { const o = new Geo(), h = S.TIERS[0].h / 2; for (const [x, c, d] of [[-.032, [39, 52, 79], 0], [.032, [255, 255, 255], 1]]) { o.lathe(d ? [[0, 0], [.038, 0], [.016, .06], [.018, .085], [0, .09]] : [[0, 0], [.02, 0], [.021, .085], [0, .09]], c, 7, 0, 10, p => [p[0] + x, p[1] + h, p[2]]); o.ball(x, h + .108, 0, .024, .026, .024, d ? [244, 195, 160] : [232, 168, 124], 5, 0, 9); o.ball(x, h + .118, -.006, .025, .022, .024, d ? [138, 63, 31] : [58, 35, 23], 0, 0, 8); } W.topper = g(o); }
  W.leash = R.mesh((() => { const o = new Geo(); o.tube([0, 0, 0], [0, 0, 1], .5, .5, [228, 62, 74], 7, 0, 8); return o; })());
  /* ---------- people and dog: plain blocks unless finished models are loaded ---------- */
  W.body = {}; for (const id of S.WHO) W.body[id] = R.mesh(models && models[id] ? models[id] : blockGuest(id)); W.dog = R.mesh(models && models.dog ? models.dog : blockDog()); W.props = makeProps(R);
  W.fcv = Object.assign(document.createElement('canvas'), { width: 1024, height: 512 }); W.fcx = W.fcv.getContext('2d'); W.fT = 0;
  for (const id of S.WHO) W.guests[id] = { sm: 0, splats: [], look: [0, 0], shock: 0, blink: 1 + Math.random() * 3, wob: 0, wobv: 0, flash: 0, hop: 0, ruined: 0, mood: 0 };
  return W;
}
function blockGuest(id) { const o = new Geo(), r = RIG[id], sk = hex(CAST[id].skin), hr = hex(CAST[id].hair); const w = r.bw; const G = [200, 200, 200];
  if (id === 'bride' || id === 'girl' || id === 'grandma') o.lathe([[0, 0], [w * 2.0, 0], [w * 1.9, .04], [w * 1.15, r.hip], [w, r.hip + .06], [0, r.hip + .1]], G, 1, 0, 20); else for (const s of [-1, 1]) { o.tube([s * w * .5, .08, 0], [s * w * .5, r.hip, 0], w * .42, w * .5, G, 4, 0, 10); o.ball(s * w * .5, .05, .05, w * .4, .05, .13, [40, 34, 38], 6, 0, 10); }
  o.lathe([[0, r.hip - .1], [w * .9, r.hip - .06], [w * 1.08, (r.hip + r.sh) / 2], [r.hw * .95, r.sh - .02], [r.hw * .5, r.sh + .06], [0, r.sh + .08]], G, 1, 1, 18);
  o.tube([0, r.sh, 0], [0, r.hd - r.hr * .6, 0], .06, .06, sk, 5, 1); o.ball(0, r.hd, 0, r.hr, r.hr * 1.06, r.hr * .98, sk, 5, 2, 22); o.ball(0, r.hd + r.hr * .28, -r.hr * .24, r.hr * 1.08, r.hr * .95, r.hr * .98, hr, 0, 2, 16);
  for (const s of [-1, 1]) { const b = s < 0 ? 3 : 5, x = s * r.hw; o.tube([x, r.sh - .03, 0], [x, r.sh - .03 - r.up, 0], .062, .055, G, 1, b); o.tube([x, r.sh - .03 - r.up, 0], [x, r.sh - .03 - r.up - r.fo * .7, 0], .052, .046, G, 1, b + 1); o.ball(x, r.sh - .03 - r.up - r.fo, 0, .058, .065, .055, sk, 5, b + 1, 10); }
  return o; }
/* dog: origin on the ground under the chest-hip midpoint, faces +z. bones: 0 hips 1 chest 2 head 3 jaw 4 earL 5 earR 6 tail 7 tailtip 8.. legs (upper, lower) FL FR BL BR 16 tongue */
const DOG = { hipY: .43, hipZ: -.24, chY: .46, chZ: .20, hdY: .66, hdZ: .36, leg: [[-.105, .24], [.105, .24], [-.10, -.27], [.10, -.27]] };
function blockDog() { const o = new Geo(), F = [232, 160, 70], D = [206, 126, 48], L = [250, 206, 140]; o.ball(0, DOG.hipY, DOG.hipZ + .04, .145, .15, .22, F, 0, 0, 14); o.ball(0, DOG.chY, DOG.chZ - .04, .165, .18, .24, F, 0, 1, 14); o.ball(0, DOG.chY - .05, DOG.chZ + .13, .12, .15, .1, L, 0, 1, 12); o.tube([0, DOG.chY + .06, DOG.chZ + .08], [0, DOG.hdY - .04, DOG.hdZ], .11, .10, F, 0, 1); o.ball(0, DOG.hdY, DOG.hdZ + .02, .135, .13, .14, F, 0, 2, 16); o.ball(0, DOG.hdY - .035, DOG.hdZ + .17, .07, .055, .10, L, 0, 2, 12); o.ball(0, DOG.hdY - .01, DOG.hdZ + .265, .032, .026, .024, [44, 30, 34], 6, 2, 10); for (const s of [-1, 1]) { o.ball(s * .058, DOG.hdY + .035, DOG.hdZ + .135, .022, .027, .016, [38, 26, 30], 6, 2, 10); o.ball(s * .13, DOG.hdY - .02, DOG.hdZ - .01, .035, .10, .06, D, 0, s < 0 ? 4 : 5, 10); } o.ball(0, DOG.hdY - .085, DOG.hdZ + .15, .05, .025, .085, L, 0, 3, 10); o.ball(0, DOG.hdY - .072, DOG.hdZ + .19, .032, .012, .09, [240, 120, 130], 6, 16, 10); o.tube([0, DOG.hipY + .08, DOG.hipZ - .14], [0, DOG.hipY + .2, DOG.hipZ - .3], .035, .05, F, 0, 6); o.tube([0, DOG.hipY + .2, DOG.hipZ - .3], [0, DOG.hipY + .34, DOG.hipZ - .4], .055, .03, L, 0, 7); DOG.leg.forEach(([x, z], k) => { const y = k < 2 ? .40 : .38; o.tube([x, y, z], [x, .21, z], .062, .045, F, 0, 8 + k * 2, 9); o.tube([x, .21, z], [x, .05, z], .042, .036, F, 0, 9 + k * 2, 9); o.ball(x, .035, z + .025, .048, .036, .06, L, 0, 9 + k * 2, 9); }); return o; }
function makeProps(R) { const P = {}; const m = f => { const o = new Geo(); f(o); return R.mesh(o); };
  P.tray = m(o => { o.lathe([[0, -.012], [.27, -.012], [.31, .012], [.29, .02], [.26, 0], [0, 0]], [214, 220, 232], 6, 0, 26); });
  P.umbrella = m(o => { const n = 8; o.grid(n * 3, 6, (u, v) => { const a = -u * TAU, r = v * .52 * (1 - .035 * abs(sin(a * n / 2))), y = .16 * cos(v * PI / 2) - .02 * abs(cos(a * n / 2)) * v; return [cos(a) * r, y, sin(a) * r]; }, u => (u * n | 0) % 2 ? [247, 211, 94] : [252, 246, 232], 7, 0, null, true); o.grid(n * 3, 5, (u, v) => { const a = -u * TAU, r = v * .52 * (1 - .035 * abs(sin(a * n / 2))), y = .15 * cos(v * PI / 2) - .02 * abs(cos(a * n / 2)) * v; return [cos(a) * r, y, sin(a) * r]; }, [214, 176, 90], 0); o.tube([0, -.62, 0], [0, .20, 0], .012, .012, [120, 78, 56], 0, 0, 7); });
  P.poncho = m(o => { o.lathe([[.30, 0], [.27, .10], [.20, .42], [.17, .52], [.16, .66], [.06, .78], [0, .79]], [150, 214, 226], 6, 0, 22); });
  P.bouquet = m(o => { for (let i = 0; i < 9; i++) { const a = i * 2.4, r = .02 * i ** .7 + .01; o.ball(cos(a) * r, .03 - r * .2, sin(a) * r, .042, .038, .042, [[255, 240, 236], [246, 122, 140], [255, 190, 200]][i % 3], 0, 0, 8); } o.tube([0, -.13, 0], [0, 0, 0], .018, .03, [92, 150, 84], 0, 0, 7); });
  return P; }

/* ---------- faces, drawn like a cartoon and laid on the heads ---------- */
function drawFace(x, id, G, g, S0, t) { // 256x256 cell centred at 0,0
  const ink = '#2b1a20', w = 1, shock = G.shock, ru = G.mood; x.lineCap = x.lineJoin = 'round'; const lx = G.look[0] * 13, ly = G.look[1] * 9;
  const old = id === 'grandma', girl = id === 'girl', un = id === 'uncle', br = id === 'bride', sep = un ? 40 : 44, ey = girl ? 6 : -4; const R = girl ? 31 : br ? 29 : old ? 22 : 26; const blink = G.blink < .12 && shock < .3;
  // cheeks
  x.fillStyle = id === 'bestman' ? 'rgba(190,70,40,.28)' : 'rgba(240,96,96,.34)'; for (const s of [-1, 1]) { x.beginPath(); x.ellipse(s * 74, ey + 42, 21, 14, 0, 0, TAU); x.fill(); }
  const mad = ru > .5 && (id === 'bride' || id === 'grandma');
  for (const s of [-1, 1]) { const ex = s * sep, h = R * (1.12 + shock * .42) * (blink ? .08 : ru > .5 && !mad ? .62 : 1), ww = R * (.92 + shock * .12); if (blink || h < 5) { x.strokeStyle = ink; x.lineWidth = 9; x.beginPath(); x.arc(ex, ey - 6, ww * .8, .15 * PI, .85 * PI); x.stroke(); continue; }
    x.fillStyle = '#fffdf6'; x.strokeStyle = ink; x.lineWidth = 7; x.beginPath(); x.ellipse(ex, ey, ww, h, 0, 0, TAU); x.fill(); x.stroke(); x.save(); x.clip(); x.fillStyle = ink; const pr = R * (.56 - shock * .20); x.beginPath(); x.arc(ex + lx, ey + ly, pr, 0, TAU); x.fill(); x.fillStyle = '#fff'; x.beginPath(); x.arc(ex + lx - pr * .3, ey + ly - pr * .38, pr * .34, 0, TAU); x.fill(); if (mad || (g.def && G.sm < .5 && shock < .3)) { x.fillStyle = CAST[id].skin; x.beginPath(); x.moveTo(ex - 44, ey - h - 8); x.lineTo(ex + 44, ey - h - 8); x.lineTo(ex + 44, ey - h * (s > 0 ? .7 : .15)); x.lineTo(ex - 44, ey - h * (s > 0 ? .15 : .7)); x.fill(); } x.restore();
    if (br || girl || old) { x.lineWidth = 6; x.beginPath(); for (let k = 0; k < 3; k++) { const a = -.25 - k * .32; x.moveTo(ex + s * cos(a) * ww, ey + sin(a) * h); x.lineTo(ex + s * cos(a) * (ww + 12), ey + sin(a) * (h + 13)); } x.stroke(); }
    x.strokeStyle = old ? '#b9bcc6' : CAST[id].hair; x.lineWidth = un ? 15 : 10; const by = ey - R * 1.5 - shock * 20, tl = mad ? 15 : shock > .3 ? -10 : ru > .5 ? -13 : 0; x.beginPath(); x.moveTo(ex - s * 24, by + tl); x.quadraticCurveTo(ex, by - 9, ex + s * 26, by - tl * .5 + 4); x.stroke(); }
  if (old) { x.strokeStyle = '#7a4b8f'; x.lineWidth = 7; for (const s of [-1, 1]) { x.beginPath(); x.ellipse(s * 44, ey + 1, 38, 34, 0, 0, TAU); x.stroke(); } x.beginPath(); x.moveTo(-8, ey - 2); x.lineTo(8, ey - 2); x.stroke(); }
  // nose
  x.strokeStyle = 'rgba(90,30,24,.55)'; x.lineWidth = 7; x.beginPath(); x.arc(0, ey + 28, un ? 15 : 9, .1 * PI, .9 * PI); x.stroke();
  const my = ey + 62; x.strokeStyle = ink; x.lineWidth = 7;
  if (shock > .25) { const o = 14 + shock * 24; x.fillStyle = '#6b1f2c'; x.beginPath(); x.ellipse(0, my + 6, o * .86, o * 1.12, 0, 0, TAU); x.fill(); x.stroke(); x.save(); x.clip(); x.fillStyle = '#f27d86'; x.beginPath(); x.ellipse(0, my + 8 + o, o * .8, o * .62, 0, 0, TAU); x.fill(); x.restore(); }
  else if (ru > .5) { x.beginPath(); if (mad) { x.fillStyle = '#fffdf6'; x.moveTo(-34, my + 12); x.quadraticCurveTo(0, my - 14, 34, my + 12); x.quadraticCurveTo(0, my + 20, -34, my + 12); x.fill(); x.stroke(); x.lineWidth = 4; x.beginPath(); for (const k of [-14, 0, 14]) { x.moveTo(k, my - 1); x.lineTo(k, my + 15); } } else { x.moveTo(-28, my + 12); for (let k = 0; k <= 8; k++) x.lineTo(-28 + k * 7, my + 8 + sin(k * 1.9 + t * 14) * 5); } x.stroke(); }
  else { const g2 = 1 + sin(t * 1.3 + id.length) * .06, ww = (un ? 46 : girl ? 34 : 42) * g2; x.fillStyle = '#6b1f2c'; x.beginPath(); x.moveTo(-ww, my - 7); x.quadraticCurveTo(0, my + 2, ww, my - 7); x.quadraticCurveTo(ww * .7, my + 34, 0, my + 34); x.quadraticCurveTo(-ww * .7, my + 34, -ww, my - 7); x.fill(); x.save(); x.clip(); x.fillStyle = '#fffdf6'; x.fillRect(-60, my - 14, 120, 24); if (girl) { x.fillStyle = '#6b1f2c'; x.fillRect(-5, my - 14, 11, 24); } x.fillStyle = '#f27d86'; x.beginPath(); x.ellipse(0, my + 36, 24, 13, 0, 0, TAU); x.fill(); x.restore(); x.stroke(); }
  if (un) { x.fillStyle = CAST.uncle.hair; x.strokeStyle = ink; x.lineWidth = 5; const a = shock > .25 ? -9 : 0; x.beginPath(); x.moveTo(0, my - 22 + a); x.quadraticCurveTo(30, my - 34 + a, 50, my - 6 + a); x.quadraticCurveTo(24, my - 6 + a, 0, my - 11 + a); x.quadraticCurveTo(-24, my - 6 + a, -50, my - 6 + a); x.quadraticCurveTo(-30, my - 34 + a, 0, my - 22 + a); x.fill(); x.stroke(); }
}
/* ---------- frosting ---------- */
const CREAM = [[1, .95, .87], [1, .74, .80]];
function spray(W, x, y, z, n, sp, dir, tier, size = 1) { for (let i = 0; i < n && W.bits.length < 640; i++) { const a = Math.random() * TAU, e = Math.random(), s = sp * (.3 + e); W.bits.push({ k: Math.random() < .2 ? 1 : 0, x, y, z, vx: cos(a) * s + (dir ? dir[0] * .4 : 0), vy: .6 + Math.random() * sp * 1.1, vz: sin(a) * s * .7 + (dir ? dir[2] * .3 : 0) + .6, r: (.014 + Math.random() ** 2 * .036) * size, c: CREAM[(tier + (e > .8 ? 1 : 0)) % 2], a: a, w: 6 + e * 8, life: 0, on: 0 }); } }
/* where on a guest a blow lands, in the guest's own standing pose */
function stick(W, id, g, o, big) { const G = W.guests[id], r = RIG[id]; const y = clamp((o.y - g.y), r.hip * .7, r.hd + r.hr * .5), dx = clamp(o.x - g.x, -.22, .22); const head = y > r.sh + .02, rad = head ? r.hr : max(r.hw * .8, r.bw); const x = clamp(dx, -rad * .8, rad * .8), z = Math.sqrt(max(.001, rad * rad - x * x)) * .95; G.splats.push([x, y, z, (big ? .20 : .145) + o.w * .022]); if (o.how !== 'splash') { G.splats.push([x * .4 + .05, r.hd + r.hr * .25, r.hr * .85, .10 + o.w * .02]); } if (G.splats.length > 11) G.splats.splice(0, G.splats.length - 11); }

function events(W, s, ev, fx) { for (const e of ev) {
    const g = e.id && s.guests.find(q => q.id === e.id), G = e.id && W.guests[e.id];
    if (e.k === 'hit') { stick(W, e.id, g, e, e.w >= 2); G.shock = 1; G.flash = .5; G.wobv += (e.vx || 0) * .9 + (Math.random() - .5); G.back = .16 + e.w * .05; G.hop = e.w; if (e.first) W.cam.shake = min(1, W.cam.shake + .22 + e.w * .1); spray(W, e.x, e.y, e.z + .05, e.how === 'splash' ? 9 : 16 + e.w * 9, 1.5 + e.w * .3, [e.vx || 0, 0, e.vz || 0], e.tier || 0); }
    if (e.k === 'block') { G.blk = 1; if (g.up <= 0) G.lost = { x: 0, y: 0, z: 0, vx: (Math.random() - .5) * 2, vy: 3.2, a: 0 }; spray(W, e.x, e.y, e.z + .1, 14, 1.6, null, e.tier || 0); W.cam.shake = min(1, W.cam.shake + .2); }
    if (e.k === 'poncho') { G.lost = { x: 0, y: 0, z: 0, vx: 1, vy: 2.6, a: 0 }; spray(W, e.x, e.y, e.z + .1, 18, 1.7, null, e.tier || 0); G.shock = .8; }
    if (e.k === 'ground') { W.decals.push([e.x, e.z, .16 + e.w * .08, Math.random() * 30]); if (W.decals.length > 22) W.decals.shift(); spray(W, e.x, .08, e.z, 12 + e.w * 6, 1.5, null, e.tier || 0); }
    if (e.k === 'throw') { W.cam.shake = min(1, W.cam.shake + .05); W.trail.push({ t: 0, x: e.x, y: e.y, z: e.z }); }
    if (e.k === 'bump') W.cam.shake = min(1, W.cam.shake + e.v * .06);
  } }
function reset(W) { W.bits.length = 0; W.decals.length = 0; for (const id of S.WHO) Object.assign(W.guests[id], { splats: [], shock: 0, mood: 0, wob: 0, wobv: 0, lost: null, hop: 0, back: 0, flash: 0, blk: 0 }); }

function update(W, s, dt, slow) { W.t += dt; W.cam.shake *= exp(-dt * 7);
  for (const b of W.bits) { if (b.on) { b.life += dt; continue; } b.vy -= 9.5 * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.z += b.vz * dt; b.a += b.w * dt; if (b.y < b.r * .4) { b.y = b.r * .35; b.on = 1; } } if (W.bits.length > 420) W.bits.splice(0, W.bits.length - 420);
  for (const p of W.petals) { p[1] -= dt * (.28 + p[4] * .2); p[0] += dt * (.25 + sin(W.t + p[3]) * .3); p[3] += dt; if (p[1] < 0) { p[1] = 4.5; p[0] = (Math.random() - .5) * 9 - 1; } }
  for (const g of s.guests) { const G = W.guests[g.id]; G.shock = max(G.shock - dt * 1.5, 0, min(.62, g.warn * .8)); G.flash = max(0, G.flash - dt * 5); G.mood = mix(G.mood, g.ruined ? 1 : 0, 1 - exp(-dt * 9)); G.blink -= dt; if (G.blink < 0) G.blink = 1.5 + Math.random() * 3.5; G.wobv += (-G.wob * 70 - G.wobv * 6) * dt; G.wob += G.wobv * dt; G.back = (G.back || 0) * exp(-dt * 3); G.blk = max(0, (G.blk || 0) - dt * 3); const f = s.fly.find(q => !q.dead && !q.spent); const tx = f ? f.x : s.dog.x, ty = f ? f.y : .4, tz = f ? f.z : s.dog.z; G.look[0] = mix(G.look[0], clamp((tx - g.x) / 1.6, -1, 1), 1 - exp(-dt * 12)); G.look[1] = mix(G.look[1], clamp((g.y + g.h * .85 - ty) / 1.6 * (3 / max(1.5, tz - g.z)), -1, 1), 1 - exp(-dt * 12)); if (G.lost) { const L = G.lost; L.vy -= 9 * dt; L.x += L.vx * dt; L.y += L.vy * dt; L.z += dt * .8; L.a += dt * 9; } }
}
function guestBones(W, s, g) { const id = g.id, G = W.guests[id], r = RIG[id], t = W.t + id.length * 1.7; const br = sin(t * 2.1) * .008, sway = sin(t * .9) * .018; const f = g.fall * ss(0, .35, s.clock - (g.at || 99)) * (g.ruined ? 1 : 0); const hop = G.shock > .5 ? abs(sin((1 - G.shock) * PI * 2)) * .05 * G.hop : 0; const duck = g.duck;
  const lean = G.wob * .10 + sway, back = -(G.back || 0) * 1.4 - f * .12;
  const rt = M.chain(M.t(g.x, g.y + hop, g.z), M.rx(back * .5), M.rz(-lean * .6 - f * .10 * Math.sign(G.wob || 1)));
  const tor = M.chain(rt, M.t(0, -duck * r.hip * .62, duck * .05), M.at(M, 0, r.hip, 0, M.chain(M.rx(duck * .55 + back * .4), M.rz(-lean))), M.t(0, br, 0));
  const hd = M.chain(tor, M.at(M, 0, r.hd - r.hr * .8, 0, M.chain(M.ry(G.look[0] * .32), M.rx(-duck * .4 + G.look[1] * .10 - back * .5 - (G.mood > .5 ? .06 : 0)), M.rz(-lean * 1.4 + sin(t * 1.1) * .03))));
  // arms: relaxed, thrown up in shock, or holding something
  const up = ss(.15, .6, G.shock), ho = g.up > 0 ? g.def : null, arm = (sd) => { const x = sd * r.hw, y = r.sh - .03; let a = .16 + br * 3, fw = -.12, el = -.35, tw = 0; if (id === 'groom' && sd > 0 && !up) { a = .34; el = -1.5; fw = .1; } if ((id === 'bride' || id === 'girl')) { a = .10; fw = -.42; el = -1.05; tw = -sd * .55; } if (id === 'uncle') { a = .32; } if (G.mood > .5 && !up) { a = mix(a, .55, G.mood); fw = -.25; el = -.5; } a = mix(a, 1.9 + sin(t * 23 + sd) * .22, up); el = mix(el, -.5, up); fw = mix(fw, -.3, up); tw = mix(tw, 0, up);
      if (ho === 'tray') { a = .22; fw = -1.15 - G.blk * .2; el = -.7; tw = -sd * .4; } if (ho === 'umbrella' && sd > 0) { a = .1; fw = -.7; el = -1.55; tw = -.35; }
      const A = M.chain(tor, M.at(M, x, y, 0, M.chain(M.ry(tw), M.rx(fw), M.rz(sd * a)))); return [A, M.chain(A, M.at(M, x, y - r.up, 0, M.rx(el)))]; };
  const [aL, fL] = arm(-1), [aR, fR] = arm(1); return [rt, tor, hd, aL, fL, aR, fR, tor]; }
function dogBones(W, s) { const d = s.dog, sp = hypot(d.vx, d.vz), k = clamp(sp / 2.2), ph = d.run * 5.4, t = W.t; const gal = sin(ph), bob = k * abs(sin(ph * .5 + .6)) * .07; const pull = s.taut * .12; const pant = sin(t * 13) * .012 * (1 - k * .5); W.dp = W.dp || 0; W.dp = mix(W.dp, clamp(-(d.lastH === undefined ? 0 : atan2(sin(d.h - d.lastH), cos(d.h - d.lastH))) * 5, -.5, .5), .18); d.lastH = d.h;
  const rt = M.chain(M.t(d.x, bob, d.z), M.ry(d.h), M.rz(W.dp * .5), M.s(1.28)); const hips = M.chain(rt, M.at(M, 0, DOG.hipY, 0, M.rx(k * gal * .20 + pull)), M.t(0, k * gal * .025, 0)), ch = M.chain(rt, M.at(M, 0, DOG.chY, 0, M.rx(-k * gal * .16 + pull)), M.t(0, -k * gal * .02 + pant * .5, 0));
  const look = s.live ? 0 : sin(t * .7) * .3; const hd = M.chain(ch, M.at(M, 0, DOG.hdY - .08, DOG.hdZ - .06, M.chain(M.ry(look - W.dp * .6), M.rx(k * gal * .16 - .08 - pull + pant), M.rz(sin(t * 1.4) * .10 * (1 - k))))); const jaw = M.chain(hd, M.at(M, 0, DOG.hdY - .06, DOG.hdZ + .04, M.rx(.28 + abs(pant) * 6))), fl = k * (sin(ph + .9) * .7 + .35) + sin(t * 2) * .05; const e = sd => M.chain(hd, M.at(M, sd * .11, DOG.hdY + .06, DOG.hdZ, M.chain(M.rz(sd * fl * .9), M.rx(-fl * .4)))); const wag = sin(t * (s.live ? 20 : 15)) * .7, t1 = M.chain(hips, M.at(M, 0, DOG.hipY + .08, DOG.hipZ - .14, M.chain(M.ry(wag * .7), M.rx(-k * .3)))), t2 = M.chain(t1, M.at(M, 0, DOG.hipY + .2, DOG.hipZ - .3, M.ry(wag * .7)));
  const legs = []; for (let q = 0; q < 4; q++) { const [x, z] = DOG.leg[q], fr = q < 2, y = fr ? .40 : .38, p = ph + (fr ? 0 : PI * .85) + (q % 2 ? .55 : 0), sw = sin(p) * 1.0 * k, kn = max(0, cos(p)) * 1.25 * k; const A = M.chain(fr ? ch : hips, M.at(M, x, y, z, M.rx(-sw + pull))); legs.push(A, M.chain(A, M.at(M, x, .21, z, M.rx(fr ? kn : kn * .9)))); }
  const tg = M.chain(jaw, M.at(M, 0, DOG.hdY - .07, DOG.hdZ + .13, M.chain(M.rx(.15 + k * gal * .25 + abs(pant) * 3), M.ry(sin(t * 9) * .12)))); return [hips, ch, hd, jaw, e(-1), e(1), t1, t2, ...legs, tg]; }

/* camera: always fits the lawn and all six guests into whatever shape the screen is */
function camera(W, asp, mode, z = 1) { const c = W.cam; let eye, at, half; if (mode === 'photo') { eye = [0, 3.4, 12.5]; at = [0, .98, -1.75]; half = 2.32 / z; } else { eye = [0, 7.6, 13.2]; at = [0, .95, -.70]; half = 2.24 / z; } const d = V.len(V.sub(eye, at)); const hw = mode === 'photo' ? half : asp < .82 ? half : max(half, 3.35 * asp / z); const fy = 2 * Math.atan(hw / d / asp); const sh = c.shake * c.shake * .10, t = W.t * 41; eye = V.add(eye, [sin(t) * sh, cos(t * 1.3) * sh, 0]); at = V.add(at, [sin(t * 1.1) * sh * .6, cos(t * .9) * sh * .6, 0]); const lift = mode === 'photo' ? 0 : asp < .82 ? .10 : -.02;
  return { eye, at, fy, asp, near: 4, far: 90, proj: M.persp(fy, asp, 4, 90, 0, lift), view: M.look(eye, at, [0, 1, 0]), dof: mode === 'photo' ? [17.5, 30, .95, 9.0] : [19, 34, .9, 5] }; }
function pick(cam, nx, ny, y = 0) { const iv = M.inv(M.mul(cam.proj, cam.view)); const un = z => { const p = [nx, ny, z], w = iv[3] * nx + iv[7] * ny + iv[11] * z + iv[15], q = M.pt(iv, p); return q.map(v => v / w); }; const a = un(-1), b = un(1), k = (a[1] - y) / (a[1] - b[1]); return [a[0] + (b[0] - a[0]) * k, a[2] + (b[2] - a[2]) * k]; }
function project(cam, p) { const m = M.mul(cam.proj, cam.view), q = M.pt(m, p), w = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15]; return [q[0] / w * .5 + .5, .5 - q[1] / w * .5]; }

function list(W, s, R, V0) { const L = [], t = W.t; const keys = id => { const k = CAST[id].keys, o = new Float32Array(12); k.forEach((h, i) => o.set(lin(h), i * 3)); return o; };
  // faces at drawing speed, not frame speed
  if (t - W.fT > .05 || t < W.fT) { W.fT = t; const x = W.fcx; x.clearRect(0, 0, 1024, 512); S.WHO.forEach((id, i) => { x.save(); x.translate(128 + (i % 4) * 256, 128 + (i >> 2) * 256); drawFace(x, id, W.guests[id], s.guests.find(g => g.id === id), s, t); x.restore(); }); R.faces(W.fcv); }
  L.push({ mesh: W.set, outline: .8 }, { mesh: W.leaf, outline: .8 }); if (V0.glow) L.push({ mesh: W.glow, outline: 0, noShadow: 1, tint: [V0.glow, V0.glow, V0.glow, 1] });
  L.push({ mesh: W.grass, mode: 3, outline: 0, noShadow: 1, two: 1, tint: [V0.g1[0] * 1.35, V0.g1[1] * 1.35, V0.g1[2] * 1.35, 1] });
  // trolley and what is left of the cake
  const c = s.car, tm = M.chain(M.t(c.x, 0, c.z), M.ry(c.h), M.t(0, 0, 0)); L.push({ mesh: W.trolley, mat: tm }); let y = S.C.deck, bx = 0, bz = 0; for (let i = 5; i >= 0; i--) { const q = s.tiers[i], T = S.TIERS[i]; if (!q.on) continue; bx += q.sx; bz += q.sz; const mt = M.chain(M.t(c.x + bx, y + T.h / 2, c.z + bz), M.rz(-q.sx * 2.6), M.rx(q.sz * 2.6), M.ry(c.h + i)); L.push({ mesh: W.tiers[i], mat: mt }); y += T.h; if (i === 0) L.push({ mesh: W.topper, mat: M.chain(mt, M.ry(-c.h - i), M.rz(-q.sx * 3), M.rx(q.sz * 3)), outline: .6 }); }
  for (const f of s.fly) { if (f.dead) continue; const mt = M.chain(M.t(f.x, f.y, f.z), M.rx(-f.a * .55), M.rz(f.a * .35)); const st = 1 + min(.12, abs(f.vz) * .02); L.push({ mesh: W.tiers[f.i], mat: M.chain(mt, M.s(1 / st, 1 / st, st)) }); if (f.i === 0) L.push({ mesh: W.topper, mat: mt, outline: .6 }); }
  // dog and leash
  const db = dogBones(W, s); L.push({ mesh: W.dog, bones: db, splats: null }); W.db = db; { const a = M.pt(db[1], [0, DOG.chY + .14, DOG.chZ + .06]), b = [c.x, .50, c.z], q = V.sub(a, b), Ls = hypot(q[0], q[2]) || 1; const e = [b[0] + q[0] / Ls * .45, .49, b[2] + q[2] / Ls * .45]; const n = 10, slack = max(0, 1.12 - V.len(V.sub(a, e))) * .5; let p = e; const vib = s.taut * .02 * sin(t * 90); for (let i = 1; i <= n; i++) { const k = i / n, r = [mix(e[0], a[0], k), max(.03, mix(e[1], a[1], k) - sin(k * PI) * slack) + sin(k * PI) * vib, mix(e[2], a[2], k)]; const d = V.sub(r, p), l = V.len(d) || .001, z = V.mul(d, 1 / l), x = V.norm(V.cross([0, 1, .001], z)), yy = V.cross(z, x), w = .030 * (1 - s.taut * .35); L.push({ mesh: W.leash, mat: [x[0] * w, x[1] * w, x[2] * w, 0, yy[0] * w, yy[1] * w, yy[2] * w, 0, z[0] * l, z[1] * l, z[2] * l, 0, p[0], p[1], p[2], 1], outline: .5 }); p = r; } }
  // guests
  s.guests.forEach(g => { const id = g.id, G = W.guests[id], r = RIG[id], i = S.WHO.indexOf(id), b = guestBones(W, s, g); L.push({ mesh: W.body[id], bones: b, keys: keys(id), splats: G.splats, flash: G.flash * .5, face: { x: (i % 4) / 4, y: (i >> 2) / 2, s: .25, zmin: r.hr * .22, box: box(r.hd, r.hr) } });
    const ho = g.def, on = g.up > 0; let m = null; const hand = sd => M.pt(b[sd > 0 ? 6 : 4], [sd * r.hw, r.sh - .03 - r.up - r.fo, 0]); if (ho === 'tray') { const a = hand(-1), h = hand(1); m = M.chain(M.t((a[0] + h[0]) / 2, (a[1] + h[1]) / 2 + .14, (a[2] + h[2]) / 2 + .07), M.rx(PI / 2 - .25 - G.blk * .3)); } if (ho === 'umbrella') { const h = hand(1); m = M.chain(M.t(h[0] - .05, h[1] + .55, h[2] + .05), M.rz(.12 + G.blk * .3 * sin(t * 30)), M.rx(.42)); } if (ho === 'poncho') m = M.chain(b[1], M.t(0, r.hip * .35, 0), M.s(r.bw / .19, (r.sh - r.hip * .35 + .1) / .79, r.bw / .19));
    if (m) { if (!on && G.lost) { const q = G.lost; if (q.y > -3) m = M.chain(M.t(q.x, q.y, q.z), m, M.rx(q.a), M.rz(q.a * .6)); else m = null; } if (m && (on || G.lost)) L.push({ mesh: W.props[ho], mat: m, two: ho === 'poncho' }); }
    if (id === 'bride') { const a = hand(-1), h = hand(1); L.push({ mesh: W.props.bouquet, mat: M.t((a[0] + h[0]) / 2, (a[1] + h[1]) / 2 + .05, (a[2] + h[2]) / 2 + .04), outline: .7 }); } });
  // bits
  const A = W.blob.inst, B = W.crumb.inst, C = W.petal.inst; A.n = B.n = C.n = 0; for (const b of W.bits) { const I = b.k ? B : A; if (I.n >= I.max) continue; const q = I.n++ * 12; I.data.set([b.x, b.y, b.z, b.r * (b.k ? 1.1 : 1), ...(b.k ? [.86, .62, .34] : b.c), 1, cos(b.a), .5, sin(b.a), b.a], q); } for (const p of W.petals) { const q = C.n++ * 12; C.data.set([p[0], p[1], p[2], .035 + p[4] * .02, 1, .62 + p[4] * .2, .70, 1, sin(p[3]), .6, cos(p[3]), p[3] * 2], q); } R.upInst(W.blob); R.upInst(W.crumb); R.upInst(W.petal);
  L.push({ mesh: W.blob, mode: 2, outline: .7 }, { mesh: W.crumb, mode: 2, outline: .7 }, { mesh: W.petal, mode: 2, outline: 0, noShadow: 1 }); return L; }
function lightOf(W, i, flash) { const v = VENUE[i]; return { ...v, t: W.t, focus: [0, .6, -1.2], decals: W.decals, cream: [1, .955, .88], fog: .012, ink: .00125, vig: .42, flash }; }
root.SCENE = { create, reset, update, events, camera, list, lightOf, pick, project, drawFace, CAST, RIG, DOG, VENUE, hex, lin, clamp, mix, ss };
})(this);
