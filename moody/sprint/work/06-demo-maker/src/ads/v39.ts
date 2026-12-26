/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * V39, "Play it on your keyboard": a synth page made in the chat, played from a MIDI keyboard and
 * changed twice by asking.
 *
 * The film is `scenes/synth.html`, lit by `scenes/notes.json`, which `sound.py` also plays; the
 * music track is that synth, so the two changes are heard where they are seen.
 * @module
 */
import type { AdConfig, ChatItem, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

export const words = '../audio/voice/voice.words.json';

/** What is said, a caption line each; `sound.py` speaks the same lines. */
const SCRIPT = [
  'I play this one.',
  'On my own keyboard.',
  'I asked for it warmer.',
  'Then, an echo.',
  'Made in a chat.',
  "It's on Moody.",
  'Go make yours.',
];

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** When each follow-up starts to be typed, when it is sent, and what it says and gets back. */
const ASKS = [
  { from: 5.4, sent: 6.9, text: 'Make it warmer.', reply: 'Softer, with a longer tail.' },
  { from: 8.5, sent: 9.8, text: 'Add an echo.', reply: 'Echo is on.' },
] as const;

/** The ad, timed to the voice. */
export default function v39(timings: Timings): AdConfig {
  const captions = align(timings, SCRIPT);
  const end = 14.6;
  const press = 16.8;
  const follow = ASKS.flatMap((ask): ChatItem[] => [
    { kind: 'user', at: ask.sent, text: ask.text, typing: [ask.from, ask.sent - 0.1] },
    { kind: 'agent', at: ask.sent + 0.3, text: ask.reply },
  ]);
  return {
    name: 'v39',
    duration: 18.2,
    media: { clips: 'clips', keys: 'keys' },
    captions,
    sound: {
      voice: [{ at: 0, file: '../audio/voice/voice.wav' }],
      effects: [
        ...ASKS.flatMap((ask) => [
          sfx('typing', ask.from, -26, { until: ask.sent - 0.1, fadeOut: 0.05 }),
          sfx('send', ask.sent - 0.05, -18),
        ]),
        sfx('boom_logo', end, -14),
        sfx('click', press, -11),
      ],
      music: [{ at: 0, file: '../audio/music/bed.wav', until: 18.2, gain: -8, fadeOut: 0.3 }],
    },
    hook: { text: 'Play it on\nyour MIDI keyboard', until: 4.8 },
    note: 'Sequence shortened',
    shots: [{ at: 0, clip: 'synth' }],
    panel: [{ at: 0, height: 0.44, composer: true }],
    placeholder: 'Describe what to change',
    chat: [
      { kind: 'user', at: -2, text: 'Make a synth I can play from my MIDI keyboard.' },
      { kind: 'agent', at: 0.2, text: 'Ready. Your keyboard is connected.' },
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
      below: 'MIDI works in Chrome and Edge.',
      addressAt: 14.9,
      belowAt: 15.3,
      pressAt: press,
      embers: 0,
      film: { clip: 'synth', in: end, transition: { kind: 'fade', duration: 0.25 } },
    },
  } satisfies AdConfig;
}
