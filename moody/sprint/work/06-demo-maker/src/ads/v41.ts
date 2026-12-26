/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * V41, "A floor plan that is a drawing": a flat is described, drawn in CADCraft, and then looked at as
 * a drawing: a layer off, a zoom to the bathroom, the DXF.
 *
 * The film is `floorplan/shoot.ts` over CADCraft's own layer exports; its furniture switch and camera
 * follow each message's send here. The description and the yes to the sizes are already sent at the
 * first frame, so the walls draw from the start.
 * @module
 */
import type { AdConfig, ChatItem, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

export const words = '../audio/voice/voice.words.json';

/** What is said, a caption line each; `sound.py` speaks the same lines. */
const SCRIPT = [
  'I described my flat.',
  'It drew the plan.',
  'Rooms and sizes, all to scale.',
  'Layers switch off.',
  'Zoom in. Still sharp.',
  "It's a real drawing.",
  "It's on Moody.",
  'Go make yours.',
];

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** When each follow-up starts to be typed, when it is sent, and what it says and gets back. */
const ASKS = [
  { from: 7.6, sent: 8.9, text: 'Hide the furniture.', reply: 'Layer off. Walls stay.' },
  { from: 9.8, sent: 11.0, text: 'Zoom to the bathroom.', reply: '6.93 m2.' },
  { from: 12.2, sent: 13.6, text: 'Send me the DXF.', reply: 'flat.dxf. Furniture back on.' },
] as const;

/** The ad, timed to the voice. */
export default function v41(timings: Timings): AdConfig {
  const captions = align(timings, SCRIPT);
  const end = 15.3;
  const press = 17.6;
  const follow = ASKS.flatMap((ask): ChatItem[] => [
    { kind: 'user', at: ask.sent, text: ask.text, typing: [ask.from, ask.sent - 0.1] },
    { kind: 'agent', at: ask.sent + 0.35, text: ask.reply },
  ]);
  return {
    name: 'v41',
    duration: 19,
    media: { clips: 'clips', keys: 'keys' },
    captions,
    sound: {
      voice: [{ at: 0, file: '../audio/voice/voice.wav' }],
      effects: [
        sfx('typing', 0.1, -27, { until: 1.9, fadeOut: 0.1 }),
        ...[1.9, 2.5, 3.1, 3.5, 4.7, 5.6].map((at) => sfx('click', at, -16)),
        ...ASKS.flatMap((ask) => [
          sfx('typing', ask.from, -24, { until: ask.sent - 0.1, fadeOut: 0.05 }),
          sfx('send', ask.sent - 0.05, -14),
        ]),
        sfx('flip', 9.0, -12),
        sfx('card_up', 11.1, -12),
        sfx('flip', 13.7, -12),
        sfx('boom_logo', end, -10),
        sfx('click', press, -11),
      ],
      music: [{ at: 0, file: '../audio/music/bed.wav', until: 19, gain: -15, fadeOut: 0.3 }],
    },
    hook: { text: 'Describe your flat.\nGet a drawn plan.', until: 4.6 },
    note: 'Sequence shortened',
    shots: [{ at: 0, clip: 'plan' }],
    panel: [{ at: 0, height: 0.44, composer: true }],
    placeholder: 'Describe what to change',
    chat: [
      { kind: 'user', at: -3, text: 'A two-bedroom flat, 10 by 8 m.' },
      { kind: 'agent', at: -2, text: 'Walls 200 mm. Draw these sizes?' },
      { kind: 'user', at: -1, text: 'Yes, draw it.' },
      ...follow,
    ],
    cursor: [
      { at: 7.0, to: { x: 392, y: 752 }, move: 0.01 },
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
      below: '',
      addressAt: 15.6,
      belowAt: 16.1,
      pressAt: press,
      embers: 0,
      film: { clip: 'hero', push: 0.04, transition: { kind: 'fade', duration: 0.25 } },
    },
  } satisfies AdConfig;
}
