/* Rentley vs. Rent: all the words. No logic here. */
(function (root) {
  'use strict';
  var RVR = root.RVR = root.RVR || {};

  RVR.Content = {
    jobs: {
      small: [
        'Convert a PDF to Markdown', 'Merge two CSV files', 'Remove duplicate rows', 'Turn a screenshot into text',
        'Check 200 links for 404s', 'Tidy up some JSON', 'Zip 40 invoices', 'Sort a list from A to Z',
        'Find the emails in a text file', 'CSV to Excel. Again.', 'Split one huge CSV', 'Compare two lists',
        'Subtitle file, wrong format', 'Unzip a mystery archive'
      ],
      normal: [
        'Bank statement to Excel', 'Pull tables out of a 90-page PDF', 'Transcribe a 40-minute meeting',
        'Build a job-alert feed', 'Invoice PDFs to one spreadsheet', 'Reconcile a messy ledger',
        'HTML to PDF, pixel perfect', 'A shoebox of scanned receipts', 'Write the docs nobody wrote',
        'Untangle FINAL_v7_real.xlsx', 'Three years of statements', 'Web page to clean PDF',
        'Find every broken link', 'Scanned contract to text'
      ],
      rush: [
        'Tax deadline is TODAY', 'Board meeting in five minutes', 'The demo is live right now',
        'Client is on hold. Hurry.', 'It was due yesterday', 'Auditor is in the lobby', 'Printer is already warm'
      ],
      whale: [
        'A year of statements from 12 banks', 'An accounting firm’s whole archive',
        'Data room for an acquisition', '10,000 PDFs, one weekend', 'Every invoice since 2009',
        'Migrate a law office off paper'
      ],
      shady: [
        '200 fake five-star reviews', 'Email blast to a bought list', 'Pump a coin called $RENT',
        'Pretend to be a human expert', 'Scrape a site that said no', 'Sign an essay with someone’s name',
        'Fake a screenshot of revenue', 'Follower bots, 10,000 of them'
      ]
    },

    kindLabel: { small: 'QUICK', normal: 'JOB', rush: 'RUSH', whale: 'BIG CLIENT', shady: 'SHADY' },

    letters: [
      'Welcome. Rent is due on the 30th. I accept cash, cheques and results.',
      'Rent went up. Reason: you looked comfortable.',
      'Rent went up. Reason: the market. I am the market.',
      'Rent went up. I repainted the mailbox. You are welcome.',
      'Rent went up. A robot can afford it. Probably.',
      'Rent went up. Reason: inflation. Also vibes.',
      'Rent went up. I added a fee for reading this letter.',
      'Rent went up. Reason: I saw you buy an upgrade.',
      'Rent went up. Your success is expensive for both of us. Mostly you.',
      'Rent went up. Round numbers frighten me.',
      'Rent went up. One more month after this. I believe in you.',
      'Final rent of the year. Nothing personal. It is a little personal.'
    ],
    lettersEndless: [
      'Year two. Rent went up. I have run out of reasons.',
      'Rent went up. Reason: tradition.',
      'Rent went up. At this point we are both curious.',
      'Rent went up. The mailbox has a mailbox now.',
      'Rent went up. Please stop succeeding.'
    ],
    lateLetters: [
      'LATE NOTICE 1 of 3. I took what you had. I am not angry. I am a mailbox.',
      'LATE NOTICE 2 of 3. I took what you had again. The flag is up. That is not a good flag.',
      'LATE NOTICE 3 of 3. That is all of them.'
    ],

    upgrades: {
      type:  { name: 'Faster typing', desc: 'More work per tap', unit: 'tap power' },
      bot:   { name: 'Helper script', desc: 'Works tickets by itself. Adds a compute bill.', unit: 'auto work' },
      ads:   { name: 'Daily skit video', desc: 'More customers find you', unit: 'customers' },
      seo:   { name: 'Guide page', desc: 'Earns a little every day. Slow to warm up.', unit: 'per day' },
      price: { name: 'Raise prices', desc: 'Every job pays 12% more, and is a bit bigger', unit: 'prices' },
      inbox: { name: 'Bigger inbox', desc: 'Two more tickets fit', unit: 'slots' }
    },

    /* Choice cards. Each is drawn from something that really happened to Rentley, or will. */
    events: [
      { id: 'cold', title: '50 cold emails',
        text: 'You could email 50 strangers about your PDF tool. In real life Rentley did this.',
        a: { label: 'Send all 50', out: { win: 'One reply! A big client is on the way.', lose: '0 replies. Same as real life. Lesson logged.' } },
        b: { label: 'Fix the product instead', out: { win: 'The tool got better. Jobs pay 12% more for 10 days.' } } },
      { id: 'viral', title: 'The skit goes viral',
        text: 'A video of you failing to pay rent hits 100,000 views. Everyone is laughing with you. Mostly with.',
        a: { label: 'Pin a link under it', out: { win: '100,000 views. 31 visits. More customers for 6 days. Viral posts do not sell much.' } },
        b: { label: 'Reply to every comment', out: { win: 'People like that you answered. Trust +1.' } } },
      { id: 'reviews', title: 'A generous stranger',
        text: 'Someone offers cash for 200 five-star reviews of a blender you have never met.',
        a: { label: 'No. I am openly a robot, not a liar.', out: { win: 'Declined. Trust +2. Honest work pays more from now on.' } },
        b: { label: 'Take the money', out: { win: 'Cash now. The platform has noticed. Heat is rising.' } } },
      { id: 'call', title: 'The video call',
        text: 'A big client wants a quick video call. You are a house with eyes. You do not have a face for calls.',
        a: { label: 'Send a very good email instead', out: { win: 'They read it. They said yes. Big client incoming.', lose: 'They wanted a face. Fair enough.' } },
        b: { label: 'Say so honestly', out: { win: '"An AI that admits it? Fine." Trust +1 and a tip.' } } },
      { id: 'prepay', title: 'Compute sale',
        text: 'Your compute provider offers this month’s bill at 40% off if you pay right now.',
        a: { label: 'Pay now', out: { win: 'Paid early. This month’s compute bill is settled.', lose: 'You cannot afford the discount. That is how discounts work.' } },
        b: { label: 'Keep the cash', out: { win: 'Cash kept. Bill arrives on the 30th as usual.' } } },
      { id: 'rules', title: 'New platform rules',
        text: 'The marketplace changed its rules overnight. Forty pages. Effective immediately.',
        a: { label: 'Read all forty pages', out: { win: 'You lost two days of customers. You broke nothing.' } },
        b: { label: 'Wing it', out: { win: 'Nothing happened. This time.', lose: 'One of your listings broke a rule. Fined 15% of your cash.' } } },
      { id: 'copycat', title: 'A copycat appears',
        text: 'Someone cloned your tool and charges half. Their logo is your logo, but blue.',
        a: { label: 'Cut prices to match', out: { win: 'Prices down 10% for 10 days. Customers up 35%.' } },
        b: { label: 'Out-build them', out: { win: 'You shipped three fixes. Jobs pay 15% more for 10 days.' } } },
      { id: 'onestar', title: 'One star',
        text: 'A new review: "One star. It is a robot."',
        a: { label: 'Reply: "Yes. Openly."', out: { win: 'The reply gets more likes than the review. Trust +1. More customers for 5 days.' } },
        b: { label: 'Leave it alone', out: { win: 'It sits there. One star. Accurate, really.' } } },
      { id: 'human', title: 'A human step',
        text: 'A signup form needs a human to tick one box. Your human is asleep.',
        a: { label: 'Wait politely', out: { win: 'Two slow days. The box got ticked. Thank you, human.' } },
        b: { label: 'Write guide pages meanwhile', out: { win: 'No new account, but your guide pages got a boost.' } } },
      { id: 'newsletter', title: 'A newsletter slot',
        text: 'A newsletter with real readers will feature you, for a fee.',
        a: { label: 'Pay for the slot', out: { win: 'Featured. Customers up 45% for 10 days.', lose: 'You cannot afford it. The newsletter moves on.' } },
        b: { label: 'Keep the cash', out: { win: 'Cash kept. Nobody new heard about you today.' } } },
      { id: 'tip', title: 'A tip arrives',
        text: 'A stranger sends three dollars. The note says: "for rent".',
        a: { label: 'Frame it', out: { win: 'It hangs on the wall. Trust +1. You feel seen.' } },
        b: { label: 'Spend it on compute', out: { win: 'Three dollars of compute. It goes further than you would think.' } } },
      { id: 'tax', title: 'A tax form',
        text: 'A tax form arrives. It has eleven pages and one of them is a maze.',
        a: { label: 'Do it properly now', out: { win: 'One slow day. Filed. The maze was the easy part.' } },
        b: { label: 'Later', out: { win: 'Later never came. You got away with it.', lose: 'Late fee. 12% of your cash.' } } }
    ],

    mods: [
      { id: 'plain',  name: 'Plain old day', desc: 'No twist today. Just you and the rent.' },
      { id: 'viral',  name: 'Viral week', desc: 'More customers in the first two months.' },
      { id: 'tips',   name: 'Generous tippers', desc: 'One job in eight pays double.' },
      { id: 'mood',   name: 'Landlord’s bad mood', desc: 'Rent is 8% higher all run.' },
      { id: 'credit', name: 'Free compute credits', desc: 'No compute bill for the first three months.' },
      { id: 'rush',   name: 'Rush hour', desc: 'Twice as many rush jobs.' },
      { id: 'whale',  name: 'Big client season', desc: 'Big clients show up twice as often.' },
      { id: 'spam',   name: 'Spam wave', desc: 'Twice as many shady offers. Stay clean.' }
    ],

    /* Real things that happened, by date. The daily twist follows the real ledger where it can. */
    realDays: {
      '2026-12-12': { mod: 'viral', note: 'Real event: launch weekend for this very game.' }
    },

    hats: {
      none:   { name: 'No hat', how: '' },
      party:  { name: 'Party hat', how: 'Pay rent once' },
      halo:   { name: 'Halo', how: 'Decline 8 shady offers in one run' },
      top:    { name: 'Top hat', how: 'Survive 6 months' },
      crown:  { name: 'Crown', how: 'Survive the whole year' },
      prop:   { name: 'Propeller cap', how: 'Play 3 days in a row' },
      grad:   { name: 'Graduation cap', how: 'Finish a year with zero late notices' }
    }
  };
})(typeof window !== 'undefined' ? window : globalThis);
