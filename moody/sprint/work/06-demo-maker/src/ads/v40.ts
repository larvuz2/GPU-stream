/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * V40, "A song, a cover, and a video in one project".
 *
 * The film is V04's visualizer, raised above the chat, and it moves to the track that is heard. The
 * song is the studio's own `track` card, drawn as playing the ad's music, and the cover its `image`
 * component over a square of the same shader. The chat leaves into the shape, and the video has the
 * whole frame.
 * @module
 */
import type { AdConfig, ChatItem, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

export const words = '../audio/voice/voice.words.json';

/** What is said, a caption line each; `sound.py` speaks the same lines. */
const SCRIPT = [
  'A song, a cover, and a video.',
  'All in one project.',
  'A cover for it.',
  'Then a video that moves to it.',
  'Watch it follow the drums.',
  'Open moody.tools.',
];

/** Where in the track the ad starts, on a drum hit. */
const FROM = 9.8;

/** The ad's length. */
const SECONDS = 18.6;

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** When each request starts to be typed, when it is sent, and what it says. */
const ASKS = [
  { from: 4.5, sent: 5.5, text: 'Make it a cover.' },
  { from: 8.2, sent: 9.6, text: 'Now a video that moves to it.' },
] as const;

/** The ad, timed to the voice. */
export default function v40(timings: Timings): AdConfig {
  const captions = align(timings, SCRIPT);
  const leave = 11.5;
  const end = 16.1;
  const press = 17.6;
  const user = (ask: (typeof ASKS)[number]): ChatItem => ({ kind: 'user', at: ask.sent, text: ask.text, typing: [ask.from, ask.sent - 0.1] });
  const chat: ChatItem[] = [
    { kind: 'user', at: -2, text: 'Write a slow instrumental.' },
    {
      kind: 'card',
      at: -1,
      id: 'song',
      changes: [],
      card: {
        kind: 'ui',
        title: 'Weight',
        spec: { type: 'track', title: 'Weight', src: 'mix', facts: ['64 BPM', 'Instrumental'], length: 30 },
        media: [{ name: 'mix', kind: 'audio', file: 'song.flac' }],
        clock: { offset: FROM },
      },
    },
    user(ASKS[0]),
    {
      kind: 'card',
      at: 6,
      id: 'cover',
      changes: [],
      card: {
        kind: 'ui',
        title: 'Cover',
        spec: { type: 'image', src: 'cover' },
        media: [{ name: 'cover', kind: 'image', file: 'cover.jpg' }],
      },
    },
    user(ASKS[1]),
    { kind: 'agent', at: 10, text: 'On it. It reads the track’s beats.' },
  ];
  return {
    name: 'v40',
    duration: SECONDS,
    media: { clips: 'clips', keys: 'keys' },
    captions,
    sound: {
      voice: [{ at: 0, file: '../audio/voice/voice.wav' }],
      effects: [
        ...ASKS.flatMap((ask) => [
          sfx('typing', ask.from, -28, { until: ask.sent - 0.1, fadeOut: 0.05 }),
          sfx('send', ask.sent - 0.05, -20),
        ]),
        sfx('card_up', 6, -18),
        sfx('flip', leave, -14),
        sfx('click', press, -11),
      ],
      music: [{ at: 0, file: '../audio/song.flac', in: FROM, until: SECONDS, gain: -2, fadeOut: 0.3 }],
    },
    hook: { text: 'One project: song, cover, video', until: 2.7 },
    note: 'Sequence shortened',
    shots: [
      { at: 0, clip: 'song' },
      // With the chat gone the shape comes down and grows.
      { at: leave, clip: 'song', in: leave, zoom: 1.25, focus: { x: 0.474, y: 0.31 }, settle: 0.8 },
    ],
    panel: [
      { at: 0, height: 0.47, composer: false },
      { at: 4.3, height: 0.47, composer: true },
    ],
    placeholder: 'Describe what to change',
    chat,
    cursor: [
      { at: 3.9, to: { x: 392, y: 752 }, move: 0.01 },
      ...ASKS.map((ask) => ({ at: ask.sent - 0.1, to: { send: true as const }, move: 0.4, press: 0.16 })),
      { at: press - 0.45, to: { x: 372, y: 660 }, move: 0.01 },
      { at: press, to: { x: 262, y: 515 }, move: 0.4, press: 0.18 },
    ],
    exit: { kind: 'swallow', at: leave, duration: 0.7, into: [205, 240] },
    shakes: [],
    embers: [],
    shouts: [],
    end: {
      at: end,
      above: 'Open',
      address: 'moody.tools',
      below: '',
      addressAt: 16.3,
      belowAt: 16.7,
      pressAt: press,
      embers: 0,
      film: { clip: 'song', in: end, transition: { kind: 'fade', duration: 0.25 } },
    },
  } satisfies AdConfig;
}
