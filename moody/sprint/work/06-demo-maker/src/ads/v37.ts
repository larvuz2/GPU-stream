/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * V37, "Blender in a tab": a walnut side table is built, then changed three times from the chat.
 *
 * The film is `scenes/table.py`, rendered by Blender; its beats (`ROUND`, `EVENING`, `SPIN`) follow
 * each message's send here. The first message is already sent at the first frame, so the parts fly in
 * from the start.
 * @module
 */
import type { AdConfig, ChatItem, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

export const words = '../audio/voice/voice.words.json';

/** What is said, a caption line each; `sound.py` speaks the same lines. */
const SCRIPT = [
  'I asked for a side table.',
  'Blender built it, right there.',
  'Make the top round.',
  'Now, evening light.',
  'And spin it.',
  'Blender, in a browser tab.',
  "It's on Moody.",
  'Go make yours.',
];

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** When each follow-up starts to be typed, when it is sent, and what it says and gets back. */
const ASKS = [
  { from: 5.4, sent: 6.7, text: 'Make the top round.', reply: 'Round now.' },
  { from: 8.3, sent: 9.4, text: 'Evening light, and a vase.', reply: 'Warm and low.' },
  { from: 11.0, sent: 12.0, text: 'Spin it.', reply: 'Turntable.' },
] as const;

/** The ad, timed to the voice. */
export default function v37(timings: Timings): AdConfig {
  const captions = align(timings, SCRIPT);
  const end = 15.3;
  const press = 17.6;
  const follow = ASKS.flatMap((ask): ChatItem[] => [
    { kind: 'user', at: ask.sent, text: ask.text, typing: [ask.from, ask.sent - 0.1] },
    { kind: 'agent', at: ask.sent + 0.35, text: ask.reply },
  ]);
  return {
    name: 'v37',
    duration: 19,
    media: { clips: 'clips', keys: 'keys' },
    captions,
    sound: {
      voice: [{ at: 0, file: '../audio/voice/voice.wav' }],
      effects: [
        ...[0.15, 0.43, 0.71, 0.99].map((at) => sfx('flip', at, -15)),
        sfx('click', 2.05, -9),
        ...ASKS.flatMap((ask) => [
          sfx('typing', ask.from, -24, { until: ask.sent - 0.1, fadeOut: 0.05 }),
          sfx('send', ask.sent - 0.05, -14),
        ]),
        sfx('card_up', 6.85, -11),
        sfx('burn', 9.55, -18),
        sfx('flip', 12.2, -10),
        sfx('boom_logo', end, -10),
        sfx('click', press, -11),
      ],
      music: [{ at: 0, file: '../audio/music/bed.wav', until: 19, gain: -15, fadeOut: 0.3 }],
    },
    hook: { text: 'Real Blender,\nin a browser tab', until: 4.8 },
    note: 'Sequence shortened',
    shots: [{ at: 0, clip: 'table' }],
    panel: [{ at: 0, height: 0.44, composer: true }],
    placeholder: 'Describe what to change',
    chat: [
      { kind: 'user', at: -2, text: 'A walnut side table, 55 cm, tapered legs.' },
      { kind: 'agent', at: 0.2, text: 'Building it in Blender.' },
      ...follow,
    ],
    cursor: [
      { at: 4.6, to: { x: 392, y: 752 }, move: 0.01 },
      ...ASKS.map((ask) => ({ at: ask.sent - 0.1, to: { send: true as const }, move: 0.4, press: 0.16 })),
      { at: press - 0.45, to: { x: 372, y: 640 }, move: 0.01 },
      { at: press, to: { x: 262, y: 505 }, move: 0.4, press: 0.18 },
    ],
    exit: null,
    shakes: [],
    embers: [],
    shouts: [],
    end: {
      at: end,
      above: 'Make yours at',
      address: 'moody.tools',
      below: 'Blender runs on a plan.',
      addressAt: 15.6,
      belowAt: 16.1,
      pressAt: press,
      embers: 0,
      film: { clip: 'hero', push: 0.05, transition: { kind: 'fade', duration: 0.25 } },
    },
  } satisfies AdConfig;
}
