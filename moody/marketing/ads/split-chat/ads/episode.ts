/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Ad 04, "Who Lit It?": the ad is an episode of a micro show, and the candle it sells is the clue.
 *
 * Everything hangs from the words of one voice take through {@link SCRIPT}. The film and the panel
 * go black on the shout's last word, and a match strikes into the take's own pause.
 *
 * Two of the clips are pages drawn frame by frame outside this folder, `feed` and `post`;
 * {@link FEED} and {@link POST} mirror the times inside them.
 * @module
 */
import type { AdConfig, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

/** The one take, and its transcript. */
const TAKE = '../audio/voice/take.wav';
export const words = '../audio/voice/take.sc.json';

/** What the take says, a caption line each. */
const SCRIPT = [
  'She lives alone. So... who lit the candle?',
  "That's not a movie. That's my candle ad!",
  'Nobody waits for the next ad. Everybody waits for the next episode.',
  "In 2027, brands won't run campaigns. They'll run seasons.",
  'Who did it? The ex? Nah. The neighbor? Ooh... HER. Do it.',
  'Post it. Everywhere.',
  'Wait. Why are there TWO candles? Behind you. BEHIND YOU—',
  "Who is it? You decide. Go make episode one. It's on Moody.",
];

/** In `feed.mp4`: when each flick starts, and when the hall has stopped. */
const FEED = { flicks: [0.27, 0.7, 1.11, 1.24, 1.34], stop: 1.55 } as const;
/** In `post.mp4`: when the copies leave for the marks. */
const POST = { leave: 0.75 } as const;

/** How long the black holds before the match flares out of it. */
const BLACK = 0.67;

/** A card picture's square: the face of who stands at the end of the hall. */
const FACE = { x: 0.59, y: 0.27, width: 0.26 } as const;

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** The ad, timed to the take. */
export default function episode(timings: Timings): AdConfig {
  const spoken = align(timings, SCRIPT);
  /** When a word of the script is said: the `nth` of that spelling. */
  const said = (text: string, nth = 0): number => {
    const found = spoken.filter((word) => word.text === text)[nth];
    if (found === undefined) {
      throw new Error(`The script does not say ${text}.`);
    }
    return found.start;
  };
  /** When the last word of a line ends. */
  const ends = (line: number): number => spoken.findLast((word) => word.line === line)?.end ?? 0;
  const SAID = {
    so: said('So...'),
    lit: said('lit'),
    notMovie: said("That's"),
    candle: said('candle'),
    nobody: said('Nobody'),
    everybody: said('Everybody'),
    next: said('next', 1),
    in: said('In'),
    refuse: said("won't"),
    theyll: said("They'll"),
    run: said('run', 1),
    who: said('Who'),
    ex: said('ex?'),
    theNeighbor: said('The', 1),
    neighbor: said('neighbor?'),
    ooh: said('Ooh...'),
    her: said('HER.'),
    doIt: said('Do'),
    post: said('Post'),
    everywhere: said('Everywhere.'),
    wait: said('Wait.'),
    two: said('TWO'),
    behind: said('Behind'),
    shout: said('BEHIND'),
    go: said('Go'),
    one: said('one.'),
    moody: said('Moody.'),
    its: said("It's"),
  };

  /** When the shout ends, and the film with it. */
  const cut = ends(SCRIPT.length - 2);
  const matchAt = cut + BLACK;
  const end = SAID.go - 0.15;
  const duration = SAID.moody + 1.81;
  /** When "TWO candles?" has been asked. */
  const asked = spoken.find((word) => word.text === 'candles?')?.end ?? SAID.two;
  const send = SAID.candle + 0.05;
  const reply = send + 0.35;

  // The feed stops as "Everybody" begins the answer to the ads it flicked past.
  const feedAt = SAID.nobody - 0.15;
  const feedSpeed = FEED.stop / (SAID.everybody + 0.1 - feedAt);
  const inFeed = (second: number): number => feedAt + second / feedSpeed;
  // A row of the season slams in with every other swipe.
  const rows = [inFeed(FEED.flicks[0]) + 0.05, inFeed(FEED.flicks[2]), inFeed(FEED.flicks[4])] as const;

  const ring = SAID.so + 0.9;
  const label = SAID.notMovie - 0.1;
  const street = SAID.in;
  const bakery = SAID.refuse - 0.36;
  const sneaker = bakery + 0.72;
  const sauce = SAID.theyll + 0.05;
  const whoDid = SAID.who - 0.15;
  const ex = SAID.ex - 0.1;
  const neighbor = SAID.theNeighbor;
  const double = SAID.ooh;
  const postAt = SAID.post - 0.08;
  const allow = SAID.everywhere + 0.15;
  // The second flame is a spark half a second in, just before "TWO", and the face behind it is clear by "Behind".
  const behind = SAID.wait - 0.06;
  const hand = SAID.behind;

  return {
    name: 'episode',
    duration,
    media: { clips: 'clips', keys: 'keys' },
    captions: spoken,
    sound: {
      voice: [{ at: 0, file: TAKE }],
      effects: [
        sfx('door_creak', 0, -11),
        sfx('hall_room', 0, -16, { until: ring + 0.9, fadeOut: 0.2 }),
        sfx('flame', 0, -16, { until: ring + 0.9, fadeOut: 0.2 }),
        sfx('step', 0.95, -10),
        sfx('typing', 0.3, -22, { until: 2.7 }),
        sfx('gasp', SAID.lit - 0.2, -12),
        sfx('send', send - 0.03, -14, { pan: 0.2 }),
        sfx('pop', reply, -18, { pan: -0.3 }),
        sfx('jar_turn', label, -15),
        ...FEED.flicks.map((flick, index) => sfx(`swipe_${String(1 + (index % 3))}`, inFeed(flick), -15)),
        sfx('feed_stop', inFeed(FEED.stop) - 0.05, -8),
        sfx('card_up', inFeed(FEED.flicks[0]), -15),
        ...rows.map((at) => sfx('hover_tick', at + 0.05, -9)),
        // As each shop of `street` switches on.
        ...[0.1, 0.42, 0.74].map((late, index) => sfx(`window_on_${String(index + 1)}`, street + late, -11, { pan: (index - 1) * 0.3 })),
        sfx('pop', bakery + 0.05, -16),
        sfx('pop', sneaker + 0.05, -16, { rate: 1.12 }),
        sfx('pop', sauce + 0.05, -16, { rate: 1.26 }),
        sfx('card_up', SAID.theyll, -15, { rate: 1.1 }),
        sfx('card_up', SAID.run, -14, { rate: 1.25 }),
        sfx('card_up', whoDid + 0.05, -12),
        // Short, so that "Nah" is heard.
        sfx('reveal_1', ex, -15, { until: ex + 0.45, fadeOut: 0.2 }),
        sfx('reveal_2', neighbor, -13),
        sfx('reveal_3', double, -13),
        sfx('hover_tick', SAID.ex, -10, { pan: -0.35 }),
        sfx('hover_tick', SAID.neighbor, -10),
        sfx('click', SAID.her, -9, { pan: 0.35 }),
        sfx('click', SAID.doIt, -8),
        sfx('card_up', postAt + 0.05, -13),
        sfx('approve_tap', allow, -10),
        sfx('post_fly', allow, -10),
        sfx('heartbeat', behind + 0.4, -13, { until: cut, fadeOut: 0.012 }),
        sfx('second_flame', behind + 0.5, -10),
        sfx('flame_lean', behind + 1, -14),
        sfx('cut_black', cut, -10),
        // The strike's flare comes a moment into the file.
        sfx('match_strike', matchAt - 0.45, -7),
        sfx('wick_catch', matchAt + 0.05, -12),
        sfx('click', SAID.one + 0.1, -13),
      ],
      music: [
        { at: 0, file: '../audio/music/part1_suspense.wav', gain: -12, until: 3.5, fadeOut: 0.3 },
        { at: 3.2, file: '../audio/music/part2_groove.wav', gain: -14, until: behind + 0.02, fadeOut: 0.04 },
        // It dies dead with the picture.
        { at: behind, file: '../audio/music/part3_dread.wav', gain: -13, until: cut, fadeOut: 0.012 },
        { at: matchAt - 0.25, file: '../audio/music/part4_warm.wav', gain: -9, until: duration, fadeOut: 0.5 },
      ],
    },
    hook: { text: 'POV: this is a candle ad', until: 3 },
    note: 'Sequence shortened',
    blackout: [cut, matchAt],
    shots: [
      { at: 0, clip: 'hall', zoom: 1.02, push: 0.05, stills: [['k_hall', 6]] },
      { at: ring, clip: 'ring', zoom: 1.03, push: 0.06, stills: [['k_ring', 6]] },
      // A push that holds the label over the captions.
      { at: label, clip: 'label', speed: 0.92, zoom: 1.12, push: 0.1, focus: { x: 0.5, y: 0.66 }, stills: [['k_label', 6]], transition: { kind: 'flash', duration: 0.25 } },
      { at: feedAt, clip: 'feed', speed: feedSpeed, zoom: 1, settle: 0.01, stills: [['k_hall', 6]] },
      { at: street, clip: 'street', push: 0.04, stills: [['k_street', 6]], transition: { kind: 'wipe', duration: 0.3 } },
      { at: bakery, clip: 'bakery', in: 1.3, push: 0.07, stills: [['k_bakery', 6]], transition: { kind: 'fade', duration: 0.15 } },
      { at: sneaker, clip: 'sneaker', in: 0.55, push: 0.07, stills: [['k_sneaker', 6]], transition: { kind: 'wipe', duration: 0.2 } },
      { at: sauce, clip: 'sauce', in: 0.35, push: 0.08, stills: [['k_sauce', 6]], transition: { kind: 'wipe', duration: 0.2 } },
      { at: whoDid, clip: 'hall', zoom: 1.14, push: 0.06, focus: { x: 0.55, y: 0.4 }, stills: [['k_hall', 6]], transition: { kind: 'fade', duration: 0.2 } },
      { at: ex, clip: 'ex', in: 0.8, zoom: 1.14, push: 0.05, focus: { x: 0.55, y: 0.4 }, stills: [['k_ex', 6]], transition: { kind: 'radial', duration: 0.3, from: [250, 240] } },
      { at: neighbor, clip: 'neighbor', in: 0.6, zoom: 1.14, push: 0.05, focus: { x: 0.55, y: 0.42 }, stills: [['k_neighbor', 6]], transition: { kind: 'radial', duration: 0.3, from: [250, 260] } },
      // Her double leans into the light as "HER" is said.
      { at: double, clip: 'double', in: 0.5, zoom: 1.14, push: 0.1, focus: { x: 0.66, y: 0.4 }, stills: [['k_double', 6]], transition: { kind: 'radial', duration: 0.35, from: [330, 220] } },
      // The copies leave as Allow is pressed.
      { at: postAt, clip: 'post', in: Math.max(0, POST.leave - (allow - postAt)), zoom: 1, settle: 0.01, stills: [['k_double', 6]] },
      { at: behind, clip: 'behind', zoom: 1.13, push: 0.05, focus: { x: 0.56, y: 0.6 }, stills: [['k_behind', 8]], transition: { kind: 'fade', duration: 0.2 } },
      // A hard cut, then the camera creeps to the ring until the black.
      { at: hand, clip: 'hand', in: 0.9, zoom: 1.05, push: 0.4, focus: { x: 0.6, y: 0.58 }, settle: 0.01, stills: [['k_hand', 6]] },
      { at: matchAt, clip: 'match', zoom: 1, settle: 0.01, stills: [['k_match', 8]] },
    ],
    labels: [
      { from: bakery + 0.05, until: sneaker, text: 'The Last Loaf', sub: 'thriller', x: 216, y: 356, title: true },
      { from: sneaker + 0.05, until: sauce, text: 'Same Size', sub: 'romance', x: 216, y: 356, title: true },
      { from: sauce + 0.05, until: whoDid, text: 'Too Hot to Forgive', sub: 'feud', x: 216, y: 104, title: true },
    ],
    panel: [
      { at: 0, height: 0.3, composer: true },
      { at: inFeed(FEED.flicks[0]) - 0.1, height: 0.36, composer: false },
      { at: whoDid, height: 0.44, composer: false },
      { at: postAt, height: 0.3, composer: false },
    ],
    placeholder: 'Describe what to make next',
    chat: [
      { kind: 'agent', at: -2, text: 'What are we making?' },
      { kind: 'user', at: send, text: 'Make my candle a show', typing: [0.3, 2.7] },
      { kind: 'agent', at: reply, text: 'Season 1, episode 1. Who lit it?' },
      {
        kind: 'part',
        at: inFeed(FEED.flicks[0]),
        fresh: true,
        id: 'season',
        part: {
          type: 'season',
          title: 'Season 1',
          episodes: [
            { at: rows[0], image: 'k_hall', title: 'Who lit it?', state: 'Ready' },
            { at: rows[1], image: 'k_ring', title: 'The spare key', state: 'Next' },
            { at: rows[2], image: 'k_behind', title: 'Two candles', state: 'Locked' },
          ],
          later: [
            { at: SAID.theyll, title: 'Season 2', images: ['k_label', 'k_ring', 'k_neighbor'] },
            { at: SAID.run, title: 'Season 3', images: ['k_hand', 'k_behind', 'k_match'] },
          ],
        },
      },
      {
        kind: 'card',
        at: whoDid,
        fresh: true,
        id: 'who',
        card: {
          kind: 'pick',
          title: 'Who lit it?',
          input: 'who',
          tiles: [
            { value: 'ex', label: 'The ex', image: 'k_ex' },
            { value: 'neighbor', label: 'The neighbor', image: 'k_neighbor', crop: { x: 0.59, y: 0.31, width: 0.26 } },
            // Her double stands to the right of her.
            { value: 'herself', label: 'Herself', image: 'k_double', crop: { x: 0.82, y: 0.25, width: 0.27 } },
          ],
          button: 'Make it her',
          crop: FACE,
        },
        changes: [{ at: SAID.her, value: 'herself' }],
        lockAt: SAID.doIt + 0.08,
      },
      {
        kind: 'part',
        at: postAt,
        fresh: true,
        id: 'post',
        part: {
          type: 'post',
          title: 'Post episode 1?',
          detail: 'To your own accounts',
          tool: 'social_post',
          networks: [['tiktok', 'TikTok'], ['instagram', 'Instagram'], ['youtube', 'YouTube']],
          allow,
        },
      },
      // The panel empties for the dread, then says one thing.
      { kind: 'part', at: behind, fresh: true, id: 'clear', part: { type: 'clear' } },
      { kind: 'agent', at: asked + 0.2, fresh: true, text: "Don't turn around.", face: 'surprised', alone: { clearFrom: asked + 0.2, finding: true } },
    ],
    cursor: [
      { at: send - 0.75, to: { x: 396, y: 752 }, move: 0.01 },
      { at: send, to: { send: true }, move: 0.6, press: 0.15 },
      { at: send + 0.7, to: { x: 414, y: 790 }, move: 0.45 },
      { at: whoDid + 0.3, to: { x: 392, y: 752 }, move: 0.01 },
      { at: SAID.ex, to: { card: 'who', tile: 'The ex' }, move: 0.5 },
      { at: SAID.neighbor, to: { card: 'who', tile: 'The neighbor' }, move: 0.45 },
      { at: SAID.her, to: { card: 'who', tile: 'Herself' }, move: 0.4, press: 0.18 },
      { at: SAID.doIt, to: { card: 'who', button: true }, move: 0.4, press: 0.18 },
      { at: allow, to: { card: 'post', button: true }, move: 0.5, press: 0.16 },
      { at: allow + 0.75, to: { x: 414, y: 790 }, move: 0.45 },
      // It comes back on the end card to press the address after "episode one".
      { at: SAID.one - 0.35, to: { x: 376, y: 660 }, move: 0.01 },
      { at: SAID.one + 0.1, to: { x: 270, y: 512 }, move: 0.45, press: 0.18 },
      { at: SAID.one + 0.85, to: { x: 384, y: 570 }, move: 0.45 },
    ],
    exit: { kind: 'dark', at: cut, duration: 0.4 },
    shakes: [
      { at: inFeed(FEED.stop) - 0.1, duration: 0.25, amount: 3 },
      { at: SAID.two, duration: 0.45, amount: 3 },
      { at: SAID.shout, duration: cut - SAID.shout, amount: 7 },
    ],
    embers: [],
    shouts: [[SAID.shout - 0.05, cut]],
    end: {
      at: end,
      above: 'Make yours at',
      address: 'moody.tools',
      below: 'Start free. No card needed.',
      addressAt: end + 0.2,
      belowAt: SAID.its,
      pressAt: SAID.one + 0.1,
      embers: 0,
      // The match's clip goes on behind the card, its candle burning alone.
      film: { clip: 'match', in: end - matchAt, zoom: 1, settle: 0.01 },
    },
  } satisfies AdConfig;
}
