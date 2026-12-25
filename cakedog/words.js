/* Every line people read after the shutter. {A} a ruined guest, {C} a clean guest, {N} how many. Picked from what really happened. */
(function (root) {
'use strict';
root.WORDS = {
  one: ['ONE SWING. SIX GUESTS. NO SURVIVORS.', 'DOG CLEARS ENTIRE WEDDING IN ONE GO', 'CAKE SERVED TO EVERYONE AT ONCE'],
  six: ['EVERYONE GOT CAKE', 'CAKE WAS "FOR ALL TO ENJOY"', 'PHOTOGRAPHER ASKS TO BE PAID IN ADVANCE', 'DOG INVITED BY NOBODY, SEEN BY EVERYONE'],
  onlyClean: { grandma: 'GRANDMA SAW IT COMING', groom: 'GROOM IS FINE. NOBODY ASKED.', bride: 'BRIDE UNTOUCHED, NOW HUNTING FOR DOG', bestman: 'BEST MAN CLEAN, ALREADY WRITING NEW SPEECH', uncle: 'UNCLE RAY DISAPPOINTED HE GOT NONE', girl: 'FLOWER GIRL SPOTLESS AND ASKING FOR MORE' },
  bank: ['UMBRELLA MAKES IT MUCH WORSE', 'GRANDMA CLAIMS SHE WAS "ONLY HELPING"'],
  couple: ['COUPLE CUTS CAKE. CAKE STARTED IT.', 'FIRST KISS TASTES OF BUTTERCREAM', 'THEY SAID "I DO". THE DOG DID.'],
  hit: { bride: ['BRIDE WEARS SOMETHING BORROWED, SOMETHING VANILLA'], groom: ['GROOM ASKED TO "TRY THE CAKE"'], grandma: ['GRANDMA SAYS SPONGE "A BIT DRY"'], uncle: ['UNCLE RAY CALLS IT "THE BEST BIT"'], bestman: ['BEST MAN LOSES RING, SPEECH AND EYEBROWS'], girl: ['FLOWER GIRL NOW FLOUR GIRL'] },
  few: ['DOG "VERY SORRY", SAYS DOG', 'WEDDING PHOTO NEEDS "A LITTLE CROPPING"', 'PLANNER INSISTS THIS IS THE THEME'],
  fail: ['LOVELY DAY HAD BY ALL', 'NICEST WEDDING PHOTO EVER TAKEN', 'DOG BEHAVES. FAMILY STUNNED.', 'PERFECT PHOTO GOES STRAIGHT ON WALL'],
  empty: ['WEDDING SAVED. CAKE STILL MISSING.', 'EVERYONE CLEAN. NOBODY HAD CAKE.', 'DOG CAN EXPLAIN'],
  need: ['They want a retake.', 'Nobody is framing that.', 'The photographer is taking a moment.', '"One more," says the photographer.', 'That one stays in the camera.'],
  kept: ['They love it. It\'s going on the wall.', 'They\'re framing it. You failed.', 'That\'s the Christmas card now.']
};
WORDS.star = {
  kiss: ['YOU MAY NOW LICK THE GROOM', 'GROOM SAYS "I DO" TO WRONG PARTY', 'BRIDE REPLACED AT SHORT NOTICE'],
  wrong: ['GROOM KISSES WRONG ONE', 'BRIDE MEETS THE OTHER WOMAN', 'GROOM: "SOMETHING ABOUT HER BREATH"'],
  uncle: ['UNCLE RAY NOW A BENCH', 'UNCLE RAY DOWN. DOG COMFORTABLE.', 'DOG ACCEPTS UNCLE RAY AS SOFA'],
  grandma: ['GRANDMA REFUSES TO SHARE', 'GRANDMA RATES DISASTER "DELICIOUS"', 'GRANDMOTHER ONLY GUEST TO ENJOY WEDDING'],
  bestman: ['BEST MAN REPLACED BY BETTER BOY', 'BEST MAN PLANTED', 'NEW BEST MAN HAS LOST RING. ATE IT.'],
  girl: ['FLOWER GIRL MOVES INTO CAKE', 'FLOWER GIRL NOW MOSTLY FLOUR', 'CHILD REFUSES TO LEAVE CAKE'],
  bride: ['ONLY ONE OF THESE BRIDES IS "FINE"', 'BRIDE SAYS SHE IS "FINE"', 'BRIDE OUTSHONE AT OWN WEDDING']
};
/* A friend's first name in the paper. Only jokes about the cake and the dog, never about the person. {N} is the name. */
WORDS.friend = {
  groom: ['DOG FINDS ICING ON {N}. SEARCH CONTINUES.', 'DOG LICKS {N}. PHOTOGRAPHER ASKS FOR ONE MORE.'],
  bride: ['DOG BORROWS VEIL FROM {N}. WON\'T GIVE IT BACK.', 'DOG WEARS VEIL. {N} REQUESTS PHOTO ROTATED.'],
  bestman: ['{N} DELIVERS TOAST FROM HEDGE. DOG TAKES A BOW.', 'DOG STANDS IN FOR {N}. HEDGE GETS THE SPEECH.'],
  uncle: ['DOG SITS ON UNCLE {N}. SEATING CHART AMENDED.', '"PLEASE BE SEATED." DOG CHOOSES UNCLE {N}.'],
  grandma: ['GRANDMA {N} REQUESTS SECONDS AT THE SAME SPEED.', 'GRANDMA {N} EATS THE EVIDENCE.'],
  dog: { kiss: '{N} FINDS ICING ON GROOM. SEARCH CONTINUES.', wrong: '{N} FINDS ICING ON GROOM. SEARCH CONTINUES.', uncle: '{N} ACCEPTS UNCLE RAY AS SOFA.', grandma: 'GRANDMA REFUSES TO SHARE WITH {N}.', bestman: 'BEST MAN REPLACED BY {N}.', girl: 'FLOWER GIRL GETS CAKE HOUSE. {N} WANTS A DOG FLAP.', bride: '{N} BORROWS VEIL. WON\'T GIVE IT BACK.' }
};
WORDS.used = {};
/* The other languages have fewer lines (say.js), so the choice is shorter: the star of the photo first, then how many were hit. */
function other(L, r, take) { const k = a => a[(take * 7 + r.n * 3 + r.best) % a.length], turn = (key, a) => { const n = WORDS.used[key] || 0; WORDS.used[key] = n + 1; return a[n % a.length]; };
  if (r.star && r.friend) { const F = r.friend, star = r.star === 'kiss' || r.star === 'wrong' ? 'groom' : r.star, h = F.role === 'dog' ? L.friend.dog[r.star] : F.role === star ? turn('f' + star, L.friend[star]) : ''; if (h) { r.named = true; return h.replace('{N}', TALK.up(F.name)); } }
  if (r.star) return turn(r.star, L.star[r.star]); return k(!r.ok ? r.n ? L.few : r.tiersLeft ? L.fail : L.empty : r.one ? L.one : r.n === 6 ? L.six : r.n === 5 ? L.five : L.few); }
WORDS.pick = function (r, take, one) { const L = root.TALK && TALK.paper; if (L) return other(L, r, take); if (r.star && r.friend) { const F = r.friend, star = r.star === 'kiss' || r.star === 'wrong' ? 'groom' : r.star, U = 'f' + F.role; let h = ''; if (F.role === 'dog') h = WORDS.friend.dog[r.star]; else if (F.role === star) { const n = WORDS.used[U] || 0, a = WORDS.friend[star]; WORDS.used[U] = n + 1; h = a[n % a.length]; } if (h) { r.named = true; h = h.replace('{N}', F.name.toUpperCase()); return h.indexOf('.') === h.length - 1 ? h.slice(0, -1) : h; } } if (r.star) { const a = WORDS.star[r.star], n = WORDS.used[r.star] || 0; WORDS.used[r.star] = n + 1; return a[n % a.length]; } const W = WORDS, k = a => a[(take * 7 + r.n * 3 + r.best) % a.length], hit = id => r.by[id]; if (!r.ok) return k(r.n ? W.few : r.tiersLeft ? W.fail : W.empty); if (r.one) return k(W.one); if (r.n === 6) return k(W.six); if (r.n === 5) return W.onlyClean[r.clean[0]]; if (Object.values(r.by).includes('bank')) return k(W.bank); if (hit('bride') && hit('groom') && take % 2) return k(W.couple); const ids = Object.keys(r.by).filter(i => r.by[i] === 'direct'); if (ids.length && take % 3) return k(W.hit[ids[take % ids.length]]); return k(W.few); };
})(window);
