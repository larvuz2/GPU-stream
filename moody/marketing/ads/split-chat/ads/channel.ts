/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Ad 03, "Run my channel": a wall of short videos, the viewers under each as points of light, and
 * the agent finding the second they leave.
 *
 * The film is `src/wall.ts`'s scene. This module places its screens, moves its camera, and names the
 * curve of each showing, all hung from the words of the voice take, so a new take moves the whole ad.
 * Every number on screen is an example, which the panel says while one shows.
 * @module
 */
import type { AdConfig, CameraKey, SoundEffect, TileMove, Vec3, WallTile } from '../config.ts';
import { align, type Timings } from '../script.ts';

/** The one take, and its transcript. */
const TAKE = '../audio/voice/take.wav';
export const words = '../audio/voice/take.sc.json';

/** What the take says, a caption line each. */
const SCRIPT = [
  'Okay. Run my whole channel.',
  'Like... all of it.',
  'Weird science. Tiny cliffhangers.',
  'Twenty videos. Go!',
  'Post them.',
  "Wait... why's everyone leaving?",
  'Ohhh. Cut it.',
  "They're staying!",
  'Okay, MORE of that one. MORE!',
  'Now put ten bucks on it.',
  '...Is that a sale?',
  "That's a SALE!",
  'I just typed that.',
  "It's on Moody. Go make yours.",
];

/** The curves of the story's video, as example numbers: with the title card, and opening on the knock. */
const WITH_TITLE = [[0, 100], [1, 92], [2, 81], [2.97, 80], [3.03, 48], [4, 41], [5, 36], [6, 32], [7, 29], [8, 28], [9, 27]] as const;
const ON_KNOCK = [[0, 100], [1, 96], [2, 93], [3, 90], [4, 87], [5, 85], [6, 82], [7, 80], [8, 79], [9, 78]] as const;

/** The clips a screen may play: the finished one, the artists' tile of it, or the stand-in. */
function clips(name: string, ...standIns: readonly string[]): string[] {
  return [`clips/${name}`, `tiles/${name}`, `clips/${name}_tile`, ...standIns.map((one) => `tiles/${one}`)];
}

const KNOCK = clips('knock_a', 'standin_knock_a');
const CUT = clips('knock_b', 'standin_knock_b');
const WINDOW = clips('window', 'hole_earth');
const ICE = clips('ice', 'hole_ripples');
const BOLT = clips('bolt', 'hole_neon');
const SEA = clips('sea', 'hole_merge');
const HEART = clips('heart', 'dragon_fire');
const HOLE = clips('hole', 'hole_blueprint');
const BEE = clips('bee', 'dragon_anime');
const SNOW = clips('snow', 'hole_ring');
const DRAMA = [clips('drama1', 'dragon_cliff'), clips('drama2', 'dragon_grumpy')] as const;
const DRAGONS = ['dragon_ink', 'dragon_clay', 'dragon_3d', 'dragon_flight', 'dragon_fury', 'dragon_inhale'].map((name) => clips(name));
const HOLES = ['hole_pair', 'hole_neon', 'hole_ripples'].map((name) => clips(name));

/** The wall's columns and rows: where screens' feet stand. */
const COLUMNS = [-2.4, -1.2, 0, 1.2, 2.4] as const;
const ROWS = [0, 2.1, 4.2, 6.3] as const;

/** A place on the curved wall, facing the middle of the hall. */
function onWall(x: number, y: number, z = 0): { place: Vec3; yaw: number } {
  return { place: [x, y, z + 0.085 * x * x], yaw: -Math.atan(0.17 * x) };
}

/** The twenty videos, row by row from the floor; the hero is the middle of the second row. */
const TWENTY: readonly (readonly string[])[] = [
  DRAGONS[0] ?? [], BOLT, DRAMA[0], DRAGONS[1] ?? [], SEA,
  WINDOW, HOLES[0] ?? [], KNOCK, HEART, DRAGONS[2] ?? [],
  SNOW, HOLES[1] ?? [], ICE, DRAGONS[3] ?? [], HOLE,
  DRAGONS[4] ?? [], DRAMA[1], BEE, HOLES[2] ?? [], DRAGONS[5] ?? [],
];
const HERO = 7;

/** What the winner's lane makes next: three of its own, and until they come, videos no other screen plays. */
const NEXT = [
  // The stairs go black near the end, and the elevator is at its best while its doors open.
  { clips: clips('stairs', 'dragon_cliff'), span: [0, 4.5] },
  { clips: clips('elevator', 'hole_ring'), span: [1.7, 4.7] },
  { clips: clips('call', 'dragon_grumpy'), span: [0, 4.9] },
] as const;

/** Videos for the screens the story does not follow. */
const SPARE = ['dragon_ink2', 'dragon_anime', 'dragon_fire', 'hole_earth', 'hole_blueprint', 'hole_merge', 'hole_ring', 'dragon_cliff', 'dragon_grumpy'].map((name) => clips(name));

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** The ad, timed to the take. */
export default function channel(timings: Timings): AdConfig {
  const spoken = align(timings, SCRIPT);
  /** When a word of the script is said: the `nth` of that spelling. */
  const said = (text: string, nth = 0): number => {
    const found = spoken.filter((word) => word.text === text)[nth];
    if (found === undefined) {
      throw new Error(`The script does not say ${text}.`);
    }
    return found.start;
  };
  const SAID = {
    all: said('Like...'),
    weird: said('Weird'),
    tiny: said('Tiny'),
    twenty: said('Twenty'),
    go: said('Go!'),
    it: said('it.', 1),
    post: said('Post'),
    wait: said('Wait...'),
    leaving: said('leaving?'),
    ohh: said('Ohhh.'),
    cut: said('Cut'),
    staying: said('staying!'),
    okay: said('Okay,'),
    again: said('MORE'),
    more: said('MORE!'),
    now: said('Now'),
    on: said('on'),
    is: said('...Is'),
    sale: said('SALE!'),
    typed: said('I'),
    moody: said('Moody.'),
    goMake: said('Go', 0),
    yours: said('yours.'),
  };

  const clear = SAID.weird - 0.15;
  const stream = SAID.post + 0.29;
  const chart = SAID.wait - 0.24;
  /** When the crowd begins to fall, as "leaving" is said. */
  const leave = SAID.leaving - 0.12;
  const cut = SAID.cut;
  /** When the two ends of the cut film have joined. */
  const snap = cut + 0.9;
  const winners = SAID.okay - 0.1;
  const lift = SAID.now - 0.1;
  const allow = SAID.on + 0.63;
  const dark = allow + 0.2;
  const first = SAID.is;
  const sold = SAID.sale;
  const end = SAID.typed - 0.57;
  const duration = SAID.yours + 1.85;

  // The slams: the story's video first, a handful on each phrase, the last on "Go!".
  const order = [HERO, 2, 11, 5, 9, 16, 0, 13, 4, 18, 6, 12, 1, 19, 8, 15, 3, 10, 14, 17];
  const beats = [[0, SAID.weird + 0.05], [8, SAID.tiny], [15, SAID.twenty], [19, SAID.go - 0.05]] as const;
  const slamOf = (index: number): number => {
    const place = order.indexOf(index);
    let [from, at]: readonly [number, number] = beats[0];
    for (const [to, until] of beats.slice(1)) {
      if (place <= to) {
        return at + ((until - at) * (place - from)) / (to - from);
      }
      [from, at] = [to, until];
    }
    return at;
  };

  const twenty: WallTile[] = TWENTY.map((list, index) => {
    const x = COLUMNS[index % 5] ?? 0;
    const row = Math.floor(index / 5);
    const { place, yaw } = onWall(x, ROWS[row] ?? 0);
    const hero = index === HERO;
    const flank: Vec3 | null = list === WINDOW ? [-1.85, 2.05, 0.5] : list === ICE ? [1.85, 2.05, 0.5] : null;
    const moves: TileMove[] = [];
    if (hero) {
      moves.push(
        { at: winners, over: 0.6, scale: 1, light: 1, to: [0, 2.2, 0.6] },
        { at: SAID.again - 0.05, over: 0.3, scale: 1.38, light: 1.05, to: [0, 1.9, 0.75] },
        { at: SAID.more - 0.05, over: 0.3, scale: 1.85, light: 1.1, to: [0, 1.5, 0.9] },
        { at: lift, over: 0.9, scale: 1.7, light: 1.1, to: [0, 1.8, 1.7] },
        { at: end, over: 0.8, scale: 1.35, light: 1, to: [0, 2.1, 0.9] },
      );
    } else {
      // The others stand back and out of the winner's way; the lane's own come up beside it.
      const out: Vec3 = flank ?? [place[0] * (row === 1 || row === 2 ? 1.3 : 1.05), place[1] + (row >= 2 ? 0.4 : 0), place[2] - 1.6];
      moves.push({ at: winners + (index % 5) * 0.08, over: 0.7, scale: flank === null ? 0.72 : 0.96, light: flank === null ? 0.32 : 1, to: out });
      moves.push({ at: end, over: 0.8, scale: 1, light: 0.85, to: place });
    }
    // The opening wall is already where these will slam again.
    return { clips: list, place, yaw, width: 1, opening: true, slam: slamOf(index), moves, viewers: hero ? 1900 : 140 };
  });

  // More of the opening wall, out to the sides and up, which the clearing throws away.
  const pool = [...SPARE, ...TWENTY.filter((_, index) => index !== HERO)];
  const opening: WallTile[] = [-8.4, -7.2, -6, -4.8, -3.6, 3.6, 4.8, 6].flatMap((x, column) =>
    ROWS.map((y) => ({ clips: SPARE[0] ?? BOLT, ...onWall(x, y + (column % 2) * 0.35), width: 1, opening: true, viewers: 0 })),
  );
  // Two screens close to the first camera, which give it depth before they are thrown away.
  opening.push(
    { clips: SPARE[0] ?? BOLT, place: [-4.55, 0.35, 2.9], yaw: 0.5, width: 0.8, opening: true, viewers: 0 },
    { clips: SPARE[0] ?? BOLT, place: [-2.2, 1.0, 2.0], yaw: -0.25, width: 0.62, opening: true, viewers: 0 },
  );
  // What the winner's lane makes next, above and below the two it already has.
  const places = [[-1.85, 3.95], [1.85, 0.15], [-1.85, 0.15]] as const;
  const more: WallTile[] = places.map(([x, y], index) => ({
    clips: NEXT[index]?.clips ?? CUT,
    span: NEXT[index]?.span,
    ...onWall(x, y, 0.25),
    width: 0.96,
    opening: false,
    slam: winners + 0.45 + index * 0.45,
    viewers: 110,
  }));

  const camera: CameraKey[] = [
    { at: 0, over: 0, eye: [-6.0, 1.9, 6.0], look: [-1.6, 3.15, 0.2] },
    { at: 0, over: clear, eye: [-2.2, 2.7, 6.6], look: [0.3, 3.1, 0], even: true },
    { at: clear, over: 1.1, eye: [0, 3.4, 10.6], look: [0, 3.3, 0] },
    { at: SAID.go - 0.5, over: 1.2, eye: [0, 3.1, 12.8], look: [0, 2.6, 0] },
    { at: stream + 0.7, over: 1.4, eye: [0.9, 3.4, 11.0], look: [0, 3.1, 0] },
    { at: SAID.wait - 0.9, over: 0.8, eye: [0, 2.75, 3.12], look: [0, 2.73, 0] },
    { at: SAID.wait - 0.1, over: winners - SAID.wait, eye: [0.06, 2.75, 3.02], look: [0, 2.73, 0], even: true },
    { at: winners, over: 0.7, eye: [0, 3.4, 11.2], look: [0, 2.9, 0.4] },
    { at: lift, over: 1.0, eye: [1.1, 3.2, 8.6], look: [0, 3.0, 1.4] },
    { at: dark, over: 0.9, eye: [0, 3.0, 7.8], look: [0, 2.85, 1.2] },
    { at: sold, over: 0.4, eye: [0, 3.1, 9.0], look: [0, 2.95, 1] },
    { at: end - 0.2, over: 1.5, eye: [-1.6, 3.7, 11.0], look: [0, 3.2, 0] },
    // The video plays again, so the camera ends where it begins.
    { at: end + 1.3, over: duration - end - 1.3, eye: [-6.0, 1.9, 6.0], look: [-1.6, 3.15, 0.2] },
  ];

  return {
    name: 'channel',
    duration,
    media: { clips: 'clips', keys: 'keys' },
    loop: 0.35,
    captions: spoken,
    sound: {
      ceiling: -2.8,
      voice: [{ at: 0, file: TAKE }],
      effects: [
        sfx('wall_whoosh', 0, -14),
        sfx('hall_room', 0, -26, { until: dark + 0.7, fadeOut: 0.6 }),
        sfx('typing', 0.15, -26, { until: SAID.all - 0.2 }),
        sfx('send', SAID.all - 0.15, -14),
        sfx('wall_whoosh', clear - 0.05, -12),
        ...order.map((index, place) => sfx(`tile_slam_${String(1 + (place % 3))}`, slamOf(index), place < 3 ? -10 : -17)),
        sfx('click', SAID.go + 0.45, -10),
        sfx('wall_whoosh', stream + 0.08, -12),
        sfx('post_burst', stream + 0.1, -8),
        sfx('crowd_in', stream + 0.4, -12),
        sfx('curve_draw', chart + 0.3, -16),
        sfx('curve_snap', leave + 0.2, -9),
        sfx('crowd_leave', leave + 0.2, -8),
        sfx('pop', SAID.ohh, -12, { rate: 0.6 }),
        sfx('slice', cut - 0.02, -9),
        sfx('slice', SAID.it - 0.02, -9, { rate: 1.2 }),
        sfx('title_thud', SAID.it + 0.3, -15),
        sfx('knock', snap, -5),
        sfx('crowd_in', cut + 0.4, -13),
        sfx('grow_swell', 14.4, -14),
        sfx('grow_swell', SAID.again - 0.05, -13),
        sfx('grow_swell', SAID.more - 0.05, -10),
        sfx('bar_slide', SAID.again, -13),
        sfx('bar_slide', SAID.more, -11),
        sfx('card_up', lift + 0.2, -10),
        sfx('approve_tap', allow, -8),
        sfx('wall_whoosh', allow + 0.12, -11),
        sfx('coin_ping', first, -5),
        sfx('coin_rain', sold + 0.2, -12),
        sfx('pop', end, -14),
        sfx('click', SAID.goMake, -12),
        // Under the last frames, the rush that opens the first.
        sfx('wall_whoosh', duration - 0.45, -18, { until: duration, fadeIn: 0.4 }),
      ],
      music: [
        { at: 0, file: '../audio/music/part1_build.wav', gain: -13, until: 9.3, fadeOut: 0.05 },
        { at: 9.3, file: '../audio/music/part2_tension.wav', gain: -12, until: 12.5, fadeOut: 0.05 },
        { at: 12.5, file: '../audio/music/part3_lift.wav', gain: -13, until: dark + 0.7, fadeOut: 0.6 },
        { at: 23.25, file: '../audio/music/part4_payoff.wav', gain: -9, until: duration },
      ],
    },
    hook: { text: 'POV: your whole channel\nruns from one chat', until: 3 },
    note: 'Sequence shortened',
    notes: [{ from: chart, until: end, text: 'Example numbers' }],
    shots: [],
    wall: {
      tiles: [...twenty, ...opening, ...more],
      camera,
      hero: HERO,
      wallClips: clips('knock_tile', 'standin_knock_b'),
      cutClips: CUT,
      clear,
      stream: { at: stream, until: stream + 0.95 },
      before: { playhead: [[chart, 0], [leave, 2.97], [leave + 0.2, 3.03], [SAID.ohh - 0.35, 7.5], [cut, 9]], curve: WITH_TITLE },
      // The fixed film's first knock hits once the ends have joined.
      after: { playhead: [[snap, 0], [SAID.staying, 3.4], [winners - 0.3, 9]], curve: ON_KNOCK },
      cut,
      second: SAID.it,
      snap,
      pool,
      chart: { from: chart, until: winners },
      title: 3,
      drain: SAID.leaving + 0.6,
      last: SAID.ohh,
      crowd: SAID.staying,
      wave: allow + 0.15,
      sale: { dark, first, arrive: sold, until: end - 0.1 },
    },
    panel: [
      { at: 0, height: 0.3, composer: true },
      { at: SAID.weird + 0.9, height: 0.3, composer: false },
    ],
    placeholder: 'What should your channel do?',
    chat: [
      { kind: 'agent', at: -2, text: 'What are we making?' },
      { kind: 'user', at: SAID.all - 0.1, text: 'Run my whole channel', typing: [0.1, SAID.all - 0.25] },
      {
        kind: 'part',
        at: SAID.weird + 0.95,
        fresh: true,
        id: 'goal',
        part: { type: 'goal', title: "The channel's goal", goal: 'More views', lanes: ['One fact, one picture', 'Micro suspense', 'Micro drama'], button: 'Start', press: SAID.go + 0.45 },
      },
      { kind: 'part', at: stream + 0.25, fresh: true, id: 'posted', part: { type: 'posted', count: 20, networks: [['tiktok', 'TikTok'], ['youtube', 'YouTube'], ['instagram', 'Instagram']] } },
      { kind: 'agent', at: SAID.leaving + 0.25, fresh: true, text: "41% leave at 0:03. It's the title card.", alone: { clearFrom: SAID.leaving + 0.25, finding: true } },
      { kind: 'part', at: cut + 0.35, fresh: true, id: 'theory', part: { type: 'theory', claim: 'Open on the knock', test: 'no title card', held: SAID.staying + 0.25 } },
      {
        kind: 'part',
        at: winners + 0.1,
        fresh: true,
        id: 'lanes',
        part: {
          type: 'lanes',
          moves: [SAID.again, SAID.more],
          lanes: [
            // The product's own split of the next batch for these posts and ratios.
            { name: 'Micro suspense', from: 0.34, to: 0.66, posts: 7, ratio: 2.1 },
            { name: 'One fact, one picture', from: 0.33, to: 0.2, posts: 7, ratio: 0.9 },
            { name: 'Micro drama', from: 0.33, to: 0.14, posts: 6, ratio: 0.7 },
          ],
        },
      },
      {
        kind: 'part',
        at: lift + 0.2,
        fresh: true,
        id: 'ads',
        part: {
          type: 'approval',
          amount: '$10.00 a day',
          // The studio's card with the title `Agent.title` gives this change, and of its detail the one line on who bills.
          title: 'Meta Ads: update_campaign',
          detail: 'Billed by Meta to your own ad account',
          tool: 'ads',
          allow,
        },
      },
      { kind: 'part', at: sold + 0.1, fresh: true, id: 'sale', part: { type: 'sale', text: '1 purchase', from: 'from your ad' } },
    ],
    cursor: [
      { at: SAID.go - 0.35, to: { x: 396, y: 744 }, move: 0.01 },
      { at: SAID.go + 0.45, to: { card: 'goal', button: true }, move: 0.45, press: 0.16 },
      { at: SAID.go + 0.95, to: { x: 404, y: 790 }, move: 0.3 },
      { at: allow - 0.55, to: { x: 396, y: 744 }, move: 0.01 },
      { at: allow, to: { card: 'ads', button: true }, move: 0.5, press: 0.16 },
      { at: allow + 0.8, to: { x: 410, y: 790 }, move: 0.4 },
    ],
    exit: null,
    shakes: [
      { at: slamOf(HERO), duration: 0.35, amount: 5 },
      { at: SAID.go - 0.05, duration: 0.4, amount: 4 },
      { at: leave, duration: 0.5, amount: 3 },
      { at: cut, duration: 0.25, amount: 4 },
      { at: SAID.more - 0.1, duration: 0.6, amount: 5 },
      { at: sold, duration: 0.8, amount: 5 },
    ],
    embers: [],
    shouts: [
      [SAID.go - 0.05, SAID.post],
      [SAID.more - 0.05, SAID.now],
      [sold - 0.05, end],
    ],
    end: {
      at: end,
      over: true,
      above: '',
      address: 'moody.tools',
      below: 'Start free. No card needed.',
      addressAt: end + 0.3,
      pulseAt: SAID.moody,
      belowAt: SAID.moody + 0.36,
      embers: 0,
    },
  };
}
