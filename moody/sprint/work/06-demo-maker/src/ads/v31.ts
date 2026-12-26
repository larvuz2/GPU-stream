/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * V31, "From a cube to a chair": every modeling step over the chat that asks for it.
 *
 * The film is `chair/chair.py`, rendered by Blender; its beats follow each message's send here, and each
 * step is named over the film while it happens.
 * @module
 */
import type { AdConfig, ChatItem, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

export const words = '../audio/voice/voice.words.json';

/** What is said, a caption line each; `sound.py` speaks the same lines. */
const SCRIPT = [
  'From one cube to a chair.',
  'Cut it.',
  'Pull the legs down.',
  'Push the back up.',
  'I asked for it taller.',
  'Walnut. Now spin.',
  'Moody runs real Blender.',
  'Open moody.tools.',
];

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** When each follow-up starts to be typed, when it is sent, and what it says and gets back. */
const ASKS = [
  { from: 8.7, sent: 9.6, text: 'Make the back taller.', reply: 'Taller.' },
  { from: 10.5, sent: 11.35, text: 'Walnut. Then spin it.', reply: 'Walnut on.' },
] as const;

/** Each modeling step's name, and while it happens. */
const STEPS = [
  [0.45, 1.9, 'Scale'],
  [2.0, 3.1, 'Loop cuts'],
  [3.2, 4.8, 'Extrude'],
  [4.9, 5.9, 'Taper'],
  [6.0, 7.5, 'Extrude'],
  [7.6, 9.2, 'Bridge'],
  [9.9, 11.3, 'Move'],
  [11.4, 12.9, 'Material'],
] as const;

/** The ad, timed to the voice. */
export default function v31(timings: Timings): AdConfig {
  const captions = align(timings, SCRIPT);
  const end = 14.6;
  const follow = ASKS.flatMap((ask): ChatItem[] => [
    { kind: 'user', at: ask.sent, text: ask.text, typing: [ask.from, ask.sent - 0.1] },
    { kind: 'agent', at: ask.sent + 0.35, text: ask.reply },
  ]);
  return {
    name: 'v31',
    duration: 16.6,
    media: { clips: 'clips', keys: 'keys' },
    captions,
    sound: {
      voice: [{ at: 0, file: '../audio/voice/voice.wav' }],
      effects: [
        sfx('boom_logo', 0.0, -15),
        sfx('card_up', 0.5, -12),
        sfx('flip', 2.0, -10),
        ...[3.25, 6.05, 7.65, 10.0].map((at) => sfx('card_up', at, -11)),
        ...[4.55, 7.25, 8.55, 10.75].map((at) => sfx('click', at, -9)),
        ...ASKS.flatMap((ask) => [
          sfx('typing', ask.from, -24, { until: ask.sent - 0.1, fadeOut: 0.05 }),
          sfx('send', ask.sent - 0.05, -14),
        ]),
        sfx('burn', 11.45, -17),
        sfx('flip', 12.5, -9),
        sfx('boom_logo', end, -11),
      ],
      music: [{ at: 0, file: '../audio/music/bed.wav', until: 16.6, gain: -15, fadeOut: 0.3 }],
    },
    hook: { text: '', until: 0 },
    note: 'Sequence shortened',
    labels: STEPS.map(([from, until, text]) => ({ from, until, text, x: 74, y: 112 })),
    shots: [{ at: 0, clip: 'chair' }],
    panel: [{ at: 0, height: 0.42, composer: true }],
    placeholder: 'Describe what to change',
    chat: [
      { kind: 'user', at: -2, text: 'Make a chair, starting from a cube.' },
      { kind: 'agent', at: 0.2, text: 'Modeling it in Blender.' },
      { kind: 'agent', at: 5.0, text: 'Seat and legs are in.' },
      { kind: 'agent', at: 8.2, text: 'There is your chair.' },
      ...follow,
    ],
    cursor: [
      { at: 8.0, to: { x: 392, y: 752 }, move: 0.01 },
      ...ASKS.map((ask) => ({ at: ask.sent - 0.1, to: { send: true as const }, move: 0.4, press: 0.16 })),
      // The hand leaves the frame before the end card.
      { at: 13.2, to: { x: 500, y: 800 }, move: 0.5 },
    ],
    exit: null,
    shakes: [],
    embers: [],
    shouts: [],
    end: {
      at: end,
      above: 'Open',
      address: 'moody.tools',
      below: '',
      addressAt: 14.8,
      belowAt: 15.3,
      embers: 0,
      film: { clip: 'card', push: 0.04 },
    },
  } satisfies AdConfig;
}
