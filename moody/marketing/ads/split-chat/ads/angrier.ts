/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Ad 01, "Angrier": a baby dragon who cannot breathe fire is made angrier until the chat burns.
 *
 * The picture is cut to one continuous take of the voice, split once, after "Do it.", to leave room
 * for the inhale: the second piece plays {@link GAP} seconds later, with the take's own room tone
 * under the joint. Whatever lands on a word takes its time from the take's transcript through
 * {@link SCRIPT}; {@link B} holds the beats that no word sets, and the clips' in-points and speeds
 * are on the shots.
 * @module
 */
import type { AdConfig, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

/** The one take, and its transcript. */
const TAKE = '../audio/voice2/raw/kling_w.wav';
export const words = '../audio/voice2/work/kling_w.sc.json';

/** Where the take is cut, where its second piece starts in the ad, and so how much later that piece runs. */
const CUT = 15.44;
const RESUME = 16.54;
const GAP = RESUME - CUT;

/** What the take says, a caption line each. */
const SCRIPT = [
  "Okay... let's make a movie about a baby dragon who can't breathe fire.",
  'Ooh. Anime?',
  "Clay's cute...",
  'No, wait. 3D. That one.',
  'Aww.',
  'Nope, too sweet.',
  'Make him angry.',
  'ANGRIER!',
  '...Do it.',
  'WHOA!',
  'Okay!',
  "That's my movie.",
  'I just... typed that.',
  "It's called Moody. Go make yours.",
];

/** The beats that no word sets. */
const B = {
  egg: 1.4,
  hatch: 2.9,
  send: 3.55,
  puff: 4.1,
  reply: 3.7,
  lookCard: 4.05,
  useLook: 9.05,
  moodCard: 9.35,
  grumpy: 11.25,
  furious: 12.4,
  eruption: 12.75,
  press: 13.2,
  away: 13.36,
  sure: 13.65,
  inhale: 15.12,
  fireball: 16.4,
  blast: 16.6,
  flight: 17.75,
  cliff: 19.45,
  end: 22.05,
  duration: 25,
} as const;

/** The camera's focus on the hero in the look shots, and on the face. */
const BODY = { x: 0.5, y: 0.536 } as const;
const FACE = { x: 0.5, y: 0.4 } as const;

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** The ad, timed to the take. */
export default function angrier(timings: Timings): AdConfig {
  const spoken = align(timings, SCRIPT).map((word) => {
    const later = word.start >= CUT ? GAP : 0;
    return { ...word, start: word.start + later, end: word.end + later };
  });
  /** When a word of the script is said: the `nth` of that spelling. */
  const said = (text: string, nth = 0): number => {
    const found = spoken.filter((word) => word.text === text)[nth];
    if (found === undefined) {
      throw new Error(`The script does not say ${text}.`);
    }
    return found.start;
  };
  /** When the key words are said. */
  const SAID = {
    anime: said('Anime?'),
    clays: said("Clay's"),
    threeD: said('3D.'),
    thatOne: said('That'),
    angry: said('angry.'),
    angrier: said('ANGRIER!'),
    doIt: said('...Do'),
    whoa: said('WHOA!'),
    moody: said('Moody.'),
    go: said('Go'),
  };

  return {
    name: 'angrier',
    duration: B.duration,
    media: { clips: 'clips', keys: 'keys' },
    captions: spoken,
    sound: {
      voice: [
        { at: 0, file: TAKE, until: CUT + 0.01, fadeOut: 0.06 },
        { at: CUT - 0.05, file: TAKE, in: 13.6, until: RESUME + 0.06, fadeIn: 0.06, fadeOut: 0.06 },
        { at: RESUME, file: TAKE, in: CUT, fadeIn: 0.008 },
      ],
      effects: [
        sfx('typing', 0.15, -28),
        sfx('typing', 2.4, -28, { until: 3.4 }),
        sfx('egg_crack', B.egg - 0.15, -9),
        sfx('send', B.send - 0.05, -16, { pan: 0.3 }),
        sfx('pop', B.reply, -18, { pan: -0.3 }),
        sfx('cough_puff', B.puff, -8, { pan: -0.15 }),
        sfx('card_up', B.lookCard - 0.05, -12),
        sfx('hover_tick', SAID.anime, -8, { pan: -0.35 }),
        sfx('whoosh_style', SAID.anime - 0.05, -17, { pan: -0.3 }),
        sfx('hover_tick', SAID.clays, -8),
        sfx('whoosh_style', SAID.clays - 0.05, -17),
        sfx('hover_tick', SAID.threeD, -8, { pan: 0.35 }),
        sfx('whoosh_style', SAID.threeD - 0.05, -17, { pan: 0.3 }),
        sfx('click', SAID.thatOne, -11, { pan: 0.3 }),
        sfx('click', B.useLook, -10),
        sfx('card_up', B.moodCard, -14),
        sfx('slider_drag', SAID.angry, -15, { until: SAID.angry + 0.4 }),
        { at: B.grumpy + 0.05, file: '../audio/voice2/sfx/grumble1.wav', gain: -13, until: B.furious },
        sfx('slider_drag', SAID.angrier, -13, { until: SAID.angrier + 0.34, rate: 1.2 }),
        sfx('growl', B.eruption, -12, { until: B.press }),
        sfx('click', B.press, -8),
        // Near silence under the question: only him fuming.
        { at: B.sure + 0.25, file: '../audio/voice2/sfx/grumble2.wav', gain: -19, until: B.inhale },
        sfx('pop', B.sure, -14, { rate: 0.7 }),
        sfx('pop', B.inhale, -13, { pan: 0.3 }),
        sfx('inhale', B.inhale, -6, { until: B.blast, fadeOut: 0.03 }),
        // The roar runs out before the flight's fire does, so its middle comes in again, lower, under the end.
        { at: B.blast, file: '../audio/voice2/sfx/roar_fire.wav', gain: -5, until: B.blast + 2.4, fadeOut: 0.7 },
        { at: B.flight + 0.2, file: '../audio/voice2/sfx/roar_fire.wav', in: 0.7, gain: -12, until: B.cliff + 0.15, fadeIn: 0.5, fadeOut: 0.3 },
        sfx('burn', SAID.whoa, -13),
        sfx('wings', B.flight, -11, { pan: -0.3 }),
        sfx('wings', B.flight + 0.8, -14, { pan: 0.3 }),
        sfx('boom_logo', B.end, -11),
        sfx('click', SAID.go, -12),
      ],
      music: [
        // The build's last hit, 12.6 s into the file, lands on the press; the music dies there.
        { at: B.press - 12.6, file: '../audio/music/build.wav', until: B.press + 0.05, gain: -13, fadeOut: 0.06 },
        // The drop, with its bar of 1.904 s from 2.096 s played twice, so that it resolves on the end card.
        { at: B.blast, file: '../audio/music/drop.wav', until: B.blast + 4.04, gain: -9, fadeOut: 0.04 },
        { at: B.blast + 4, file: '../audio/music/drop.wav', in: 2.096, until: B.duration, gain: -9, fadeIn: 0.04, fadeOut: 0.8 },
      ],
    },
    hook: { text: 'POV: you make a movie by typing', until: 3.4 },
    note: 'Sequence shortened',
    shots: [
      { at: 0, clip: 'c01', zoom: 1.1, push: 0.03, focus: { x: 0.5, y: 0.47 } },
      { at: B.hatch, clip: 'c02', speed: 0.95, zoom: 1.13, push: 0.03, focus: { x: 0.5, y: 0.47 }, transition: { kind: 'fade', duration: 0.2 } },
      { at: SAID.anime, clip: 'c03', zoom: 1.28, push: 0.01, focus: BODY, transition: { kind: 'radial', duration: 0.4 } },
      { at: SAID.clays, clip: 'c04', in: 0.6, fps: 12, zoom: 1.29, push: 0.01, focus: BODY, transition: { kind: 'wipe', duration: 0.38 } },
      { at: SAID.threeD, clip: 'c05', zoom: 1.3, push: 0.04, focus: BODY, transition: { kind: 'radial', duration: 0.42 } },
      { at: B.grumpy, clip: 'c06', in: 0.4, speed: 1.7, zoom: 1.45, push: 0.15, focus: { x: 0.5, y: 0.47 }, transition: { kind: 'wipe', duration: 0.3 } },
      { at: B.furious, clip: 'c07', in: 1.25, zoom: 1.65, push: 0.25, focus: FACE, transition: { kind: 'flash', duration: 0.25 } },
      { at: B.inhale, clip: 'c08', in: 0.5, speed: 1.8, zoom: 1.9, push: 0.12, focus: FACE, transition: { kind: 'fade', duration: 0.2 } },
      // The fire clip twice over: the camera snaps out on the first, the white flash lands on the blast with the second.
      { at: B.fireball, clip: 'c09', in: 0.55, zoom: 1, settle: 0.2 },
      { at: B.blast, clip: 'c09', in: 0.55 + B.blast - B.fireball, zoom: 1, transition: { kind: 'blast', duration: 0.3 } },
      { at: B.flight, clip: 'c10', zoom: 1, transition: { kind: 'flash', duration: 0.3 } },
      { at: B.cliff, clip: 'c11', in: 0.6, speed: 1.02, zoom: 1, transition: { kind: 'flash', duration: 0.25 } },
    ],
    panel: [
      { at: 0, height: 0.3, composer: true },
      { at: B.lookCard - 0.05, height: 0.44, composer: false },
      { at: B.away, height: 0.3, composer: false },
    ],
    placeholder: 'Describe what to make next',
    chat: [
      { kind: 'agent', at: -2, text: 'What are we making?' },
      { kind: 'user', at: B.send, text: "Let's make a movie about a baby dragon who can't breathe fire.", typing: [0.15, 3.4] },
      { kind: 'agent', at: B.reply, text: 'Love him already. Pick a look.' },
      {
        kind: 'card',
        at: B.lookCard,
        id: 'look',
        card: {
          kind: 'pick',
          title: 'Pick a look',
          input: 'look',
          tiles: [
            { value: 'anime', label: 'Anime', image: 'k1_anime' },
            { value: 'clay', label: 'Clay', image: 'k1_clay' },
            { value: '3d', label: '3D', image: 'k1_3d' },
          ],
          button: 'Use this look',
          crop: { x: 0.5, y: 0.37, width: 0.55 },
        },
        changes: [{ at: SAID.thatOne, value: '3d' }],
        lockAt: B.useLook + 0.08,
      },
      {
        kind: 'card',
        at: B.moodCard,
        id: 'mood',
        card: {
          kind: 'slider',
          title: 'How does Ember feel?',
          input: 'mood',
          label: 'Mood',
          ends: ['Sweet', 'Furious'],
          start: 8,
          button: 'Set the mood',
        },
        changes: [
          { at: SAID.angry + 0.4, value: 55, over: 0.4 },
          { at: SAID.angrier + 0.34, value: 100, over: 0.34 },
        ],
        lockAt: B.press + 0.06,
      },
      { kind: 'agent', at: B.sure, text: 'Are you sure?', face: 'angry', alone: { clearFrom: B.away } },
      { kind: 'user', at: B.inhale, text: 'do it' },
    ],
    cursor: [
      { at: B.lookCard + 0.3, to: { x: 392, y: 752 }, move: 0.01 },
      { at: SAID.anime, to: { card: 'look', tile: 'Anime' }, move: 0.45 },
      { at: SAID.clays, to: { card: 'look', tile: 'Clay' }, move: 0.35 },
      { at: SAID.threeD, to: { card: 'look', tile: '3D' }, move: 0.45 },
      { at: SAID.thatOne, to: { card: 'look', tile: '3D' }, press: 0.18 },
      { at: B.useLook, to: { card: 'look', button: true }, move: 0.3, press: 0.16 },
      { at: B.moodCard + 0.5, to: { x: 392, y: 752 }, move: 0.35 },
      { at: SAID.angry, to: { card: 'mood', thumb: true }, move: 0.6, press: 0.45 },
      { at: SAID.angrier, to: { card: 'mood', thumb: true }, move: 0.3, press: 0.38 },
      { at: B.press, to: { card: 'mood', button: true }, move: 0.3, press: 0.14 },
      { at: B.sure, to: { x: 400, y: 790 }, move: 0.35 },
      // It comes back on the end card to press the address on "Go make yours".
      { at: SAID.go - 0.45, to: { x: 372, y: 640 }, move: 0.01 },
      { at: SAID.go, to: { x: 262, y: 505 }, move: 0.4, press: 0.18 },
      // And steps off, so the address is read.
      { at: SAID.go + 0.75, to: { x: 372, y: 560 }, move: 0.4 },
    ],
    exit: { kind: 'burn', at: SAID.whoa, duration: 1.1 },
    shakes: [
      { at: B.egg - 0.05, duration: 0.5, amount: 3 },
      { at: SAID.angrier, duration: 0.9, amount: 5 },
      { at: B.blast, duration: 2.2, amount: 9 },
    ],
    embers: [
      { at: SAID.angrier, duration: B.inhale - SAID.angrier, amount: 30 },
      { at: B.inhale, duration: B.end - B.inhale, amount: 80 },
    ],
    shouts: [
      [SAID.angrier, B.sure],
      // "Okay!" is said over the flight, in the ordinary size.
      [SAID.whoa, said('Okay!') - 0.1],
    ],
    end: {
      at: B.end,
      above: 'Make yours at',
      address: 'moody.tools',
      below: 'Start free. No card needed.',
      addressAt: SAID.moody,
      belowAt: SAID.moody + 0.36,
      pressAt: SAID.go,
      // The sweet one again, waving, held between a tenth and a half of the height.
      film: { clip: 'c05', in: 0.5, speed: 0.85, zoom: 1.12, focus: { x: 0.5, y: 0.553 }, settle: 0.01, transition: { kind: 'flash', duration: 0.3 } },
    },
  } satisfies AdConfig;
}
