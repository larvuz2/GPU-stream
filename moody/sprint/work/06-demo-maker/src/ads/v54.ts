/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * V54, "From a sentence to a file you can open": a desk lamp is asked for, turned red, turned around,
 * and handed over as a `.blend` and a `.glb`.
 *
 * At the press on Download the film shows the same lamp as gray clay with its wires: it bows once and
 * turns red again.
 *
 * The film is `lamp/lamp.py`, rendered by Blender, and the two files are the ones the same script saves,
 * at their real sizes. Its beats (`RED`, `TURN`) follow each message's send here. The file cards are
 * the studio's `FileCards`, which `v54.patch` adds to the renderer's copy.
 * @module
 */
import type { AdConfig, ChatItem, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

export const words = '../audio/voice/voice.words.json';

/** What is said, a caption line each; `sound.py` speaks the same lines. */
const SCRIPT = [
  'I asked for a lamp that bends.',
  'Blender built it.',
  'Then I made it red.',
  'Now turn it around.',
  'The Blender file is mine to keep.',
  'Open moody.tools.',
];

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** When each follow-up starts to be typed, when it is sent, and what it says and gets back. */
const ASKS = [
  { from: 3.0, sent: 4.4, text: 'Make it red.', reply: 'Red now.' },
  { from: 5.9, sent: 7.6, text: 'Turn it around. Send me the file.', reply: 'Here, with a GLB copy.' },
] as const;

/** The ad, timed to the voice. */
export default function v54(timings: Timings): AdConfig {
  const captions = align(timings, SCRIPT);
  const end = 13.2;
  const press = 11.4;
  const follow = ASKS.flatMap((ask): ChatItem[] => [
    { kind: 'user', at: ask.sent, text: ask.text, typing: [ask.from, ask.sent - 0.1] },
    { kind: 'agent', at: ask.sent + 0.35, text: ask.reply },
  ]);
  return {
    name: 'v54',
    duration: 16.2,
    media: { clips: 'clips', keys: 'keys' },
    captions,
    sound: {
      voice: [{ at: 0, file: '../audio/voice/voice.wav' }],
      effects: [
        sfx('boom_logo', 0.0, -15),
        ...ASKS.flatMap((ask) => [
          sfx('typing', ask.from, -24, { until: ask.sent - 0.1, fadeOut: 0.05 }),
          sfx('send', ask.sent - 0.05, -14),
        ]),
        sfx('flip', 4.9, -8),
        sfx('card_up', 8.0, -10),
        sfx('card_up', 8.7, -12),
        sfx('click', press, -8),
        sfx('flip', press + 0.05, -9),
        sfx('card_up', 12.7, -11),
        sfx('boom_logo', end, -11),
      ],
      music: [{ at: 0, file: '../audio/music/bed.wav', until: 16.2, gain: -15, fadeOut: 0.3 }],
    },
    hook: { text: 'Ask for a lamp. Keep the file.', until: 1.9 },
    note: 'Sequence shortened',
    shots: [{ at: 0, clip: 'lamp' }],
    panel: [
      { at: 0, height: 0.44, composer: true },
      { at: 8.3, height: 0.47, composer: false },
    ],
    placeholder: 'Describe what to change',
    chat: [
      { kind: 'user', at: -2, text: 'A desk lamp that bends.' },
      { kind: 'agent', at: 0.2, text: 'Building it in Blender.' },
      ...follow,
      { kind: 'files', at: 8.7, files: [{ file: 'desk-lamp.blend', size: 108766 }, { file: 'desk-lamp.glb', size: 101716 }] },
    ],
    cursor: [
      { at: 2.6, to: { x: 392, y: 752 }, move: 0.01 },
      ...ASKS.map((ask) => ({ at: ask.sent - 0.1, to: { send: true as const }, move: 0.4, press: 0.16 })),
      { at: press - 0.7, to: { x: 372, y: 700 }, move: 0.3 },
      { at: press, to: { x: 362, y: 508 }, move: 0.5, press: 0.18 },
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
      addressAt: 13.4,
      belowAt: 13.9,
      embers: 0,
      film: { clip: 'lamp', in: 13, push: 0.05, transition: { kind: 'fade', duration: 0.25 } },
    },
  } satisfies AdConfig;
}
