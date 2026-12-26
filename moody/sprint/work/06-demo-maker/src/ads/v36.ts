/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * V36, "Say it once": a person says what they like in one project, and a second project, opened
 * later, proposes it unasked.
 *
 * The first project's film is V35's paper harbor; the second is `shaders/cabin.glsl` in the same
 * cut paper. The new project is told by the chat's own moment: what came before scrolls away and
 * the agent's opening line lands alone.
 * @module
 */
import type { AdConfig, SoundEffect } from '../config.ts';
import { align, type Timings } from '../script.ts';

export const words = '../audio/voice/voice.words.json';

/** What is said, a caption line each; `sound.py` speaks the same lines. */
const SCRIPT = [
  'I told it once.',
  'Next day. New project.',
  'A cabin in the mountains.',
  'It already knew.',
  'No reminding it.',
  "It's on Moody.",
  'Go make yours.',
];

/** An effect by the name of its file. */
function sfx(name: string, at: number, gain: number, more: Partial<SoundEffect> = {}): SoundEffect {
  return { at, file: `../audio/sfx/${name}.wav`, gain, ...more };
}

/** The ad, timed to the voice. */
export default function v36(timings: Timings): AdConfig {
  const captions = align(timings, SCRIPT);
  const told = 1.25;
  const fresh = 3.1;
  const asked = 5.2;
  const knew = 5.6;
  const leave = 8.8;
  const end = 12.0;
  return {
    name: 'v36',
    duration: 15.6,
    media: { clips: 'clips', keys: 'keys' },
    captions,
    sound: {
      voice: [{ at: 0, file: '../audio/voice/voice.wav' }],
      effects: [
        sfx('typing', 0.1, -24, { until: told - 0.1, fadeOut: 0.05 }),
        sfx('send', told - 0.05, -14),
        sfx('hover_tick', told + 0.35, -12),
        sfx('flip', fresh - 0.3, -10),
        sfx('card_up', fresh, -12),
        sfx('typing', 3.4, -24, { until: asked - 0.1, fadeOut: 0.05 }),
        sfx('send', asked - 0.05, -14),
        sfx('card_up', knew + 0.3, -11),
        sfx('burn', leave - 0.1, -11),
        sfx('boom_logo', end, -10),
        sfx('click', 14.1, -11),
      ],
      music: [{ at: 0, file: '../audio/music/bed.wav', until: 15.6, gain: -15, fadeOut: 1.2 }],
    },
    hook: { text: 'Tell it your style once', until: fresh - 0.4 },
    note: 'Sequence shortened',
    shots: [
      { at: 0, clip: 'paper', push: 0.06 },
      { at: knew + 0.3, clip: 'snow', in: knew + 0.3, transition: { kind: 'radial', duration: 0.5 } },
    ],
    panel: [{ at: 0, height: 0.485, composer: true }],
    placeholder: 'Describe what to make next',
    chat: [
      { kind: 'agent', at: -2, text: 'Your harbor film is ready.' },
      { kind: 'user', at: told, text: 'Love it. Cut paper is my style, always.', typing: [0.1, told - 0.1] },
      { kind: 'agent', at: told + 0.2, text: 'Saved in Settings, Memory.' },
      { kind: 'agent', at: fresh, text: 'New project', alone: { clearFrom: fresh - 0.35 } },
      { kind: 'user', at: asked, text: 'A cabin in the mountains.', typing: [3.4, asked - 0.1] },
      { kind: 'agent', at: knew, text: 'In cut paper, the way you like it.' },
    ],
    cursor: [
      { at: 13.65, to: { x: 372, y: 640 }, move: 0.01 },
      { at: 14.1, to: { x: 262, y: 505 }, move: 0.4, press: 0.18 },
    ],
    exit: { kind: 'burn', at: leave, duration: 1.1 },
    shakes: [],
    embers: [],
    shouts: [],
    end: {
      at: end,
      above: 'It remembers you.',
      address: 'moody.tools',
      below: '',
      addressAt: 12.4,
      belowAt: 12.9,
      pressAt: 14.1,
      embers: 0,
      film: { clip: 'snow', in: end, transition: { kind: 'fade', duration: 0.25 } },
    },
  } satisfies AdConfig;
}
