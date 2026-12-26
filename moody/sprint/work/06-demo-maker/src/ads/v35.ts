/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * V35, "Pick the look": one shot of a harbor in three looks, the choice on the studio's picture pick,
 * then the film in the look that was chosen.
 *
 * The pictures are `shaders/harbor.glsl`, one shader with a look per clip, each rendered from time 0
 * so a shot's in-point is its own time and the sea keeps its phase across the looks. The sound is
 * `sound.py`, whose lines are {@link SCRIPT}.
 * @module
 */
import type { AdConfig, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

export const words = '../audio/voice/voice.words.json';

/** What is said, a caption line each; `sound.py` speaks the same lines. */
const SCRIPT = [
  'A lighthouse waking up a harbor.',
  'Paper?',
  'Ink print?',
  'Neon?',
  'Paper. That one.',
  'Same shot. My look.',
  "It's on Moody.",
  'Go make yours.',
];

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** The ad, timed to the voice. */
export default function v35(timings: Timings): AdConfig {
  const captions = align(timings, SCRIPT);
  const send = 2;
  const lookCard = 2.4;
  const paper = 3.45;
  const ink = 4.65;
  const neon = 5.95;
  const chosen = 7.45;
  const use = 8.6;
  const leave = 10.4;
  const end = 14.6;
  const duration = 18.4;
  const radial = { kind: 'radial' as const, duration: 0.3, from: [216, 240] as const };
  const wipe = { kind: 'wipe' as const, duration: 0.3 };
  return {
    name: 'v35',
    duration,
    media: { clips: 'clips', keys: 'keys' },
    captions,
    sound: {
      voice: [{ at: 0, file: '../audio/voice/voice.wav' }],
      effects: [
        sfx('flip', 0.6, -16),
        sfx('flip', 1.3, -16),
        sfx('typing', 0.1, -24, { until: send - 0.1, fadeOut: 0.05 }),
        sfx('send', send - 0.05, -14),
        sfx('card_up', lookCard - 0.05, -10),
        sfx('hover_tick', paper, -10, { pan: -0.3 }),
        sfx('flip', paper - 0.05, -13),
        sfx('hover_tick', ink, -10),
        sfx('flip', ink - 0.05, -13),
        sfx('hover_tick', neon, -10, { pan: 0.3 }),
        sfx('flip', neon - 0.05, -13),
        sfx('click', chosen + 0.15, -9),
        sfx('flip', chosen - 0.05, -13),
        sfx('click', use, -8),
        sfx('burn', leave - 0.1, -11),
        sfx('boom_logo', end, -10),
        sfx('click', 16.7, -11),
      ],
      music: [{ at: 0, file: '../audio/music/bed.wav', until: duration, gain: -15, fadeOut: 1.2 }],
    },
    hook: { text: 'Pick the look first', until: lookCard - 0.1 },
    note: 'Sequence shortened',
    shots: [
      { at: 0, clip: 'paper' },
      { at: 0.65, clip: 'ink', in: 0.65, transition: wipe },
      { at: 1.35, clip: 'neon', in: 1.35, transition: wipe },
      { at: paper, clip: 'paper', in: paper, transition: radial },
      { at: ink, clip: 'ink', in: ink, transition: radial },
      { at: neon, clip: 'neon', in: neon, transition: radial },
      { at: chosen, clip: 'paper', in: chosen, transition: radial },
    ],
    panel: [
      { at: 0, height: 0.3, composer: true },
      { at: lookCard - 0.05, height: 0.44, composer: false },
    ],
    placeholder: 'Describe what to make next',
    chat: [
      { kind: 'agent', at: -2, text: 'What are we making?' },
      { kind: 'user', at: send, text: 'A lighthouse waking up a harbor.', typing: [0.1, send - 0.1] },
      { kind: 'agent', at: send + 0.15, text: 'Three looks of your shot.' },
      {
        kind: 'card',
        at: lookCard,
        id: 'look',
        card: {
          kind: 'pick',
          title: 'Pick a look',
          input: 'look',
          tiles: [
            { value: 'paper', label: 'Paper', image: 'look_paper' },
            { value: 'ink', label: 'Ink print', image: 'look_ink' },
            { value: 'neon', label: 'Neon', image: 'look_neon' },
          ],
          button: 'Use this look',
          crop: { x: 0.5, y: 0.34, width: 0.9 },
        },
        changes: [{ at: chosen + 0.15, value: 'paper' }],
        lockAt: use + 0.08,
      },
      { kind: 'agent', at: use + 0.45, text: 'Paper it is. Drawing your film.' },
    ],
    cursor: [
      { at: lookCard + 0.25, to: { x: 392, y: 752 }, move: 0.01 },
      { at: paper, to: { card: 'look', tile: 'Paper' }, move: 0.5 },
      { at: ink, to: { card: 'look', tile: 'Ink print' }, move: 0.45 },
      { at: neon, to: { card: 'look', tile: 'Neon' }, move: 0.45 },
      { at: chosen + 0.15, to: { card: 'look', tile: 'Paper' }, move: 0.5, press: 0.18 },
      { at: use, to: { card: 'look', button: true }, move: 0.45, press: 0.16 },
      { at: 16.25, to: { x: 372, y: 640 }, move: 0.01 },
      { at: 16.7, to: { x: 262, y: 505 }, move: 0.4, press: 0.18 },
    ],
    exit: { kind: 'burn', at: leave, duration: 1.1 },
    shakes: [],
    embers: [],
    shouts: [],
    end: {
      at: end,
      above: 'Make yours at',
      address: 'moody.tools',
      below: 'Start with free credits.',
      addressAt: 15,
      belowAt: 15.5,
      pressAt: 16.7,
      embers: 0,
      film: { clip: 'paper', in: end, transition: { kind: 'fade', duration: 0.25 } },
    },
  } satisfies AdConfig;
}
