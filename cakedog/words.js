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
  grandma: ['GRANDMOTHER ONLY GUEST TO ENJOY WEDDING', 'GRANDMA RATES DISASTER "DELICIOUS"', 'GRANDMA ASKS IF THERE IS MORE'],
  bestman: ['BEST MAN FAINTS BEFORE SPEECH. GUESTS RELIEVED.', 'BEST MAN DOWN. RINGS MISSING.', 'BEST MAN LYING DOWN "BY CHOICE"'],
  groom: ['GROOM CAN\'T SEE WHAT HE\'S MARRYING', 'GROOM WEARS CAKE. BRIDE SAYS IMPROVEMENT.', 'GROOM LAST SEEN INSIDE DESSERT'],
  girl: ['FLOWER GIRL NOW MOSTLY FLOUR', 'FLOWER GIRL MOVES INTO CAKE', 'CHILD FOUND IN CAKE, REFUSES TO LEAVE'],
  uncle: ['UNCLE RAY CLAIMS HE CAUGHT IT', 'UNCLE RAY FALLS FOR DESSERT', 'UNCLE RAY TAKES FAMILY DOWN WITH HIM'],
  bride: ['BRIDE "FINE". EVERYONE STEP BACK.', 'BRIDE THROWS BOUQUET EARLY AND HARD', 'SOMETHING OLD, SOMETHING NEW, SOMETHING VANILLA']
};
WORDS.pick = function (r, take, one) { if (r.star && !r.one && r.n < 6) { const a = WORDS.star[r.star]; return a[take % a.length]; } const W = WORDS, k = a => a[(take * 7 + r.n * 3 + r.best) % a.length], hit = id => r.by[id]; if (!r.ok) return k(r.n ? W.few : r.tiersLeft ? W.fail : W.empty); if (r.one) return k(W.one); if (r.n === 6) return k(W.six); if (r.n === 5) return W.onlyClean[r.clean[0]]; if (Object.values(r.by).includes('bank')) return k(W.bank); if (hit('bride') && hit('groom') && take % 2) return k(W.couple); const ids = Object.keys(r.by).filter(i => r.by[i] === 'direct'); if (ids.length && take % 3) return k(W.hit[ids[take % ids.length]]); return k(W.few); };
})(window);
