/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * V42, "A game you can play in the tab": the game every Three.js project starts with is played, and
 * changed three times from the chat while it is played: coins, a neon night, a higher jump. It opens
 * on the jump that falls short, before the changes are shown.
 *
 * The film is `game/shoot.ts`, the studio's own game program, whose changes follow each message's
 * send here (`v42.beats.ts`). The chat is scripted.
 * @module
 */
import type { AdConfig, ChatItem, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';
import { BEATS, LANDS } from './v42.beats.ts';

export const words = '../audio/voice/voice.words.json';

/** What is said, a caption line each; `sound.py` speaks the same lines. */
const SCRIPT = [
  'That coin? Too high.',
  'This game runs in a tab.',
  'I asked for coins.',
  'Then, a neon night.',
  'So I asked to jump higher.',
  'Got it.',
  'Open moody.tools.',
];

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** What each message says and gets back. */
const ASKS = [
  { ...BEATS.coins, text: 'Add coins and a score.', reply: 'Coins are in. Score on top.' },
  { ...BEATS.night, text: 'Make it a neon night.', reply: 'Night, neon, and a disco ball.' },
  { ...BEATS.jump, text: 'Let me jump higher.', reply: 'Higher now. Try the coin.' },
] as const;

/** The ad, timed to the voice. */
export default function v42(timings: Timings): AdConfig {
  const captions = align(timings, SCRIPT);
  const { end } = BEATS;
  const press = 15.6;
  const follow = ASKS.flatMap((ask): ChatItem[] => [
    { kind: 'user', at: ask.sent, text: ask.text, typing: [ask.from, ask.sent - 0.1] },
    { kind: 'agent', at: ask.sent + LANDS + 0.1, text: ask.reply },
  ]);
  return {
    name: 'v42',
    duration: 16.4,
    media: { clips: 'clips', keys: 'keys' },
    captions,
    sound: {
      voice: [{ at: 0, file: '../audio/voice/voice.wav' }],
      effects: [
        ...ASKS.flatMap((ask) => [
          sfx('typing', ask.from, -24, { until: ask.sent - 0.1, fadeOut: 0.05 }),
          sfx('send', ask.sent - 0.05, -14),
        ]),
        sfx('card_up', BEATS.coins.sent + LANDS, -12),
        sfx('flip', BEATS.night.sent + LANDS, -10),
        sfx('card_up', BEATS.jump.sent + LANDS, -12),
        sfx('boom_logo', end, -10),
        sfx('click', press, -11),
      ],
      music: [{ at: 0, file: '../audio/music/bed.wav', until: 16.4, gain: -15, fadeOut: 0.3 }],
    },
    hook: { text: '', until: 0 },
    note: 'Sequence shortened',
    shots: [{ at: 0, clip: 'game' }],
    panel: [{ at: 0, height: 0.44, composer: true }],
    placeholder: 'Describe what to change',
    chat: [{ kind: 'agent', at: -2, text: 'Your game is running. What next?' }, ...follow],
    cursor: [
      { at: 0.1, to: { x: 392, y: 752 }, move: 0.01 },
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
      above: 'Open',
      address: 'moody.tools',
      below: '',
      addressAt: end + 0.3,
      belowAt: end + 0.8,
      pressAt: press,
      embers: 0,
      film: { clip: 'hero', push: 0.04, transition: { kind: 'fade', duration: 0.25 } },
    },
  } satisfies AdConfig;
}
