/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Ad 02, "Closer": two giant black holes are pushed together with a slider until one swallows the
 * chat.
 *
 * Every picture is a shader of `shaders/closer/`, rendered beforehand by `shade.ts` to the clips.
 * `c04` is one clip from "Cinematic." through the slider, the question, and the merger to the
 * shockwave: it plays at speed 1 with no cut, so the shader's timing constants are the ad's beats
 * counted from that word; `c01` to `c03` likewise name the ad time each starts at, so the orbit keeps
 * its phase across the looks.
 *
 * The voice is one take, opened twice so the question and the merger have room: by {@link GAP} before
 * "...Do it.", and before "WHOA!" by as much as puts it just after the merger, {@link INHALE} after
 * "it." begins. The take's own room tone lies under both joints.
 * @module
 */
import { FRAME, type AdConfig, type Sound, type SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

/** The one take, and its transcript. */
const TAKE = '../audio/voice/take.wav';
export const words = '../audio/voice/take.sc.json';

/** Where the take is opened, in silences of its own, before "...Do" and before "WHOA!". */
const CUTS = [12.3, 13.4] as const;
/** How much later the take runs from the first cut. */
const GAP = 1;
/** How long the light is drawn inward, from "it." to the merger, and how long after that "WHOA!" comes. */
const INHALE = 1.2;
const SHOUT = 0.15;
/** A stretch of the take with nobody speaking, for the joints. */
const TONE = { from: 11.86, seconds: 0.94 } as const;

/** What the take says, a caption line each. */
const SCRIPT = [
  'Wait, scientists found two giant black holes that might collide?',
  'Show me.',
  'Ooh. Blueprint?',
  "Neon's cool...",
  'No, wait. Cinematic. That one.',
  'Okay, closer.',
  'CLOSER!',
  '...Do it.',
  'WHOA!',
  "That's space itself, rippling.",
  'And that light is almost twelve billion years old.',
  "So... it might've already happened.",
  'I just typed that.',
  "It's on Moody.",
  'Go make yours.',
];

/** Where the holes' pair is centered, and where the chat is drawn to. */
const HOLE = [FRAME.width / 2, FRAME.height * 0.36] as const;

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** The ad, timed to the take. */
export default function closer(timings: Timings): AdConfig {
  const taken = align(timings, SCRIPT);
  const [it = 0, whoa = 0] = ['it.', 'WHOA!'].map((text) => taken.find((word) => word.text === text)?.start);
  /** How much later the take runs from the second cut. */
  const later = it + GAP + INHALE + SHOUT - whoa;
  const spoken = taken.map((word) => {
    const shift = word.start >= CUTS[1] ? later : word.start >= CUTS[0] ? GAP : 0;
    return { ...word, start: word.start + shift, end: word.end + shift };
  });
  /** A stretch of room tone from `at`. */
  const tone = (at: number, seconds: number): Sound => ({ at, file: TAKE, in: TONE.from, until: at + seconds, fadeIn: 0.05, fadeOut: 0.05 });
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
    show: said('Show'),
    ooh: said('Ooh.'),
    neon: said("Neon's"),
    cinematic: said('Cinematic.'),
    thatOne: said('That'),
    closer: said('closer.'),
    closest: said('CLOSER!'),
    doIt: said('...Do'),
    it: said('it.'),
    whoa: said('WHOA!'),
    space: said("That's"),
    light: said('And'),
    maybe: said('So...'),
    already: said('already'),
    typed: said('I'),
    moody: said('Moody.'),
    go: said('Go'),
    yours: said('yours.'),
  };
  /** The beats that hang from them. */
  const send = SAID.show - 0.35;
  const lookCard = send + 0.35;
  const useLook = SAID.thatOne + 0.45;
  const distanceCard = useLook + 0.15;
  /** The two drags of the slider, each ending at `at`. */
  const half = { at: SAID.closer + 0.45, over: 0.45 };
  const full = { at: SAID.closest + 0.45, over: 0.45 };
  const press = full.at + 0.42;
  const away = press + 0.15;
  const sure = away + 0.23;
  const merger = SAID.it + INHALE;
  const gone = merger + 1.1;
  const ripples = SAID.space - 0.1;
  const flight = SAID.light - 0.1;
  const end = SAID.typed - 0.2;
  const duration = SAID.yours + 1.1;

  return {
    name: 'closer',
    duration,
    media: { clips: 'clips', keys: 'keys' },
    captions: spoken,
    sound: {
      voice: [
        { at: 0, file: TAKE, until: CUTS[0], fadeOut: 0.05 },
        { at: CUTS[0] + GAP, file: TAKE, in: CUTS[0], until: CUTS[1] + GAP, fadeIn: 0.05, fadeOut: 0.05 },
        { at: CUTS[1] + later, file: TAKE, in: CUTS[1], fadeIn: 0.05 },
        tone(CUTS[0] - 0.04, TONE.seconds),
        tone(CUTS[0] - 0.04 + TONE.seconds - 0.05, GAP + 0.13 - TONE.seconds),
        tone(CUTS[1] + GAP - 0.04, later - GAP + 0.08),
      ],
      effects: [
        sfx('braam_whoosh', 0, -18),
        sfx('typing', 0.15, -28),
        sfx('typing', 2.3, -28, { until: send - 0.15, fadeOut: 0.05 }),
        sfx('send', send - 0.05, -16, { pan: 0.3 }),
        sfx('card_up', lookCard - 0.05, -12),
        sfx('hover_tick', SAID.ooh, -8, { pan: -0.35 }),
        sfx('blueprint_flick', SAID.ooh - 0.05, -13, { pan: -0.3 }),
        sfx('hover_tick', SAID.neon, -8),
        sfx('neon_zap', SAID.neon - 0.05, -15),
        sfx('hover_tick', SAID.cinematic, -8, { pan: 0.35 }),
        sfx('braam_whoosh', SAID.cinematic - 0.05, -14),
        sfx('click', SAID.thatOne, -11, { pan: 0.3 }),
        sfx('click', useLook, -10),
        sfx('card_up', distanceCard, -14),
        sfx('slider_drag', half.at - half.over, -15, { until: half.at }),
        sfx('slider_drag', full.at - full.over, -13, { until: full.at, rate: 1.2 }),
        // The pair whirls faster as it closes and stops dead on the button, so the question is asked over nothing.
        sfx('orbit_whirr', half.at - half.over, -16, { until: press, fadeIn: 0.3, fadeOut: 0.012 }),
        sfx('click', press, -8),
        sfx('rumble_loop', press + 0.1, -17, { until: merger, fadeIn: 0.5, fadeOut: 0.02 }),
        sfx('pop', sure, -16, { rate: 0.7 }),
        sfx('send', SAID.doIt + 0.3, -18, { pan: 0.3 }),
        // The light drawn inward, from "it." to the merger: the last 1.2 s of the 1.4 s file.
        sfx('reverse_inhale', SAID.it, -9, { in: 1.4 - INHALE }),
        // Under "WHOA!", which comes just after.
        sfx('merger_hit', merger, -10),
        sfx('swallow', merger, -9),
        sfx('space_shimmer', ripples, -15),
        sfx('light_whoosh', flight, -15),
        sfx('quiet_bell', SAID.already, -14),
        sfx('boom_logo', end, -11),
        sfx('click', SAID.go, -12),
      ],
      music: [
        // The build's last hit, 13 s into the file, lands on the button, and the question is asked in silence.
        { at: Math.max(0, press - 13), in: Math.max(0, 13 - press), file: '../audio/music/build.wav', until: press + 0.22, gain: -13, fadeOut: 0.1 },
        // The drop is the merger. It is gone before "So... it might've already happened.", which is said close and
        // quiet, and its last hit, 9 s into the file, is struck on the end card.
        { at: merger, file: '../audio/music/drop.wav', until: SAID.maybe + 0.2, gain: -12, fadeOut: 1 },
        { at: end, file: '../audio/music/drop.wav', in: 9, until: duration, gain: -11, fadeOut: 0.8 },
      ],
    },
    hook: { text: 'POV: you ask what two black holes\ncolliding looks like', until: lookCard - 0.15 },
    note: 'Sequence shortened',
    shots: [
      { at: 0, clip: 'c01' },
      { at: SAID.ooh, clip: 'c02', transition: { kind: 'radial', duration: 0.3, from: HOLE } },
      { at: SAID.neon, clip: 'c03', transition: { kind: 'wipe', duration: 0.28 } },
      { at: SAID.cinematic, clip: 'c04', transition: { kind: 'radial', duration: 0.32, from: HOLE } },
      { at: ripples, clip: 'c05', transition: { kind: 'fade', duration: 0.2 } },
      // The Earth holds still before the reveal, so the camera creeps in on it.
      { at: flight, clip: 'c06', push: 0.05, transition: { kind: 'fade', duration: 0.25 } },
    ],
    panel: [
      { at: 0, height: 0.3, composer: true },
      { at: lookCard - 0.05, height: 0.44, composer: false },
      // The composer is back under the question, where "do it" is typed.
      { at: away, height: 0.44, composer: true },
    ],
    placeholder: 'Describe what to make next',
    chat: [
      { kind: 'agent', at: -2, text: 'What are we making?' },
      { kind: 'user', at: send, text: 'Two giant black holes might collide. Show me what that looks like.', typing: [0.15, send - 0.15] },
      { kind: 'agent', at: send + 0.2, text: 'On it. Pick a look.' },
      {
        kind: 'card',
        at: lookCard,
        id: 'look',
        card: {
          kind: 'pick',
          title: 'Pick a look',
          input: 'look',
          tiles: [
            { value: 'blueprint', label: 'Blueprint', image: 'look_blueprint' },
            { value: 'neon', label: 'Neon', image: 'look_neon' },
            { value: 'cinematic', label: 'Cinematic', image: 'look_cinematic' },
          ],
          button: 'Use this look',
          crop: { x: 0.5, y: 0.36, width: 0.8 },
        },
        changes: [{ at: SAID.thatOne, value: 'cinematic' }],
        lockAt: useLook + 0.08,
      },
      {
        kind: 'card',
        at: distanceCard,
        id: 'distance',
        card: { kind: 'slider', title: 'How close?', input: 'distance', label: 'Closeness', ends: ['Far', 'Touching'], start: 8, button: 'Set the distance' },
        changes: [
          { at: half.at, value: 55, over: half.over },
          { at: full.at, value: 100, over: full.over },
        ],
        lockAt: press + 0.06,
      },
      { kind: 'agent', at: sure, text: 'Are you sure?', face: 'surprised', alone: { clearFrom: away } },
      { kind: 'user', at: SAID.doIt + 0.35, text: 'do it', typing: [SAID.doIt - 0.2, SAID.doIt + 0.2] },
    ],
    cursor: [
      { at: lookCard + 0.25, to: { x: 392, y: 752 }, move: 0.01 },
      { at: SAID.ooh, to: { card: 'look', tile: 'Blueprint' }, move: 0.4 },
      { at: SAID.neon, to: { card: 'look', tile: 'Neon' }, move: 0.35 },
      { at: SAID.cinematic, to: { card: 'look', tile: 'Cinematic' }, move: 0.4 },
      { at: SAID.thatOne, to: { card: 'look', tile: 'Cinematic' }, press: 0.18 },
      { at: useLook, to: { card: 'look', button: true }, move: 0.3, press: 0.16 },
      { at: half.at - half.over, to: { card: 'distance', thumb: true }, move: 0.45, press: half.over },
      { at: full.at - full.over, to: { card: 'distance', thumb: true }, move: 0.3, press: full.over },
      { at: press, to: { card: 'distance', button: true }, move: 0.3, press: 0.14 },
      { at: sure, to: { x: 400, y: 790 }, move: 0.35 },
      // It comes back on the end card to press the address on "Go make yours".
      { at: SAID.go - 0.45, to: { x: 372, y: 640 }, move: 0.01 },
      { at: SAID.go, to: { x: 262, y: 505 }, move: 0.4, press: 0.18 },
      { at: SAID.go + 0.75, to: { x: 366, y: 462 }, move: 0.4 },
    ],
    exit: { kind: 'swallow', at: merger, duration: gone - merger, into: HOLE },
    shakes: [
      { at: merger, duration: 1.6, amount: 7 },
    ],
    embers: [
      // Dust falls in as the pair closes, harder once they are touching, and stops for the merger.
      { at: half.at - half.over, duration: full.at - (half.at - half.over), amount: 45, toward: HOLE },
      { at: full.at, duration: merger - full.at, amount: 90, toward: HOLE },
    ],
    labels: [
      // The blueprint draws its own dimension line under this one.
      { from: SAID.ooh + 0.05, until: SAID.neon, text: '570 light-years apart', x: HOLE[0], y: 112 },
      { from: ripples + 0.35, until: flight, text: 'Gravitational waves', sub: 'ripples in space itself', x: HOLE[0], y: 112 },
      { from: flight + 0.35, until: SAID.maybe - 0.1, text: 'Light left nearly 12 billion years ago', x: HOLE[0], y: 132 },
      { from: end + 0.5, until: duration + 1, text: "Based on NASA Chandra data, Dec 2026. Artist's view, not to scale.", x: HOLE[0], y: 604, quiet: true },
    ],
    shouts: [
      [SAID.closest, sure],
      [SAID.whoa, ripples],
    ],
    end: {
      at: end,
      above: 'Make yours at',
      address: 'moody.tools',
      below: 'Start free. No card needed.',
      addressAt: SAID.moody,
      belowAt: SAID.moody + 0.36,
      pressAt: SAID.go,
      embers: 0,
      film: { clip: 'c07', settle: 0.01, transition: { kind: 'fade', duration: 0.25 } },
    },
  } satisfies AdConfig;
}
