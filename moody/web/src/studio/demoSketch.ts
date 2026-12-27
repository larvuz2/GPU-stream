/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's sketches: the whole life of one, watched in a project with nothing made yet.
 *
 * `?demo=sketch` opens on an earlier request whose sketch is finished and small, then sends
 * another as the page opens: its sketch is drawn, revealed, and left standing.
 * `?demo=sketch-gone` draws one that ends without a picture. The picture is a stand-in drawn here
 * in SVG, so the demo downloads nothing and generates nothing.
 * @module
 */
import type { Project } from '../lib/api';
import type { Sketch } from '../lib/sketch';
import { MINUTE, SECOND, type Scheduled, type Script } from './demoKit';

/** The project the sketch scenes open on. */
export const SKETCH_PROJECT = 'demo-sketch';

/** A boat on a lake at dawn, a rod bending: a flat painting with a dark line round each shape. */
const PICTURE = [
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 576" width="1024" height="576">',
  '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">',
  '<stop offset="0" stop-color="#47598f"/><stop offset="0.55" stop-color="#e8927c"/><stop offset="1" stop-color="#ffd79a"/>',
  '</linearGradient><linearGradient id="water" x1="0" y1="0" x2="0" y2="1">',
  '<stop offset="0" stop-color="#e7a07e"/><stop offset="1" stop-color="#233552"/></linearGradient></defs>',
  '<rect width="1024" height="340" fill="url(#sky)"/>',
  '<circle cx="690" cy="300" r="74" fill="#ffe9b0"/>',
  '<path d="M0 340 L0 252 Q110 196 214 262 Q300 214 392 290 L470 340Z" fill="#3b4a6b" stroke="#141a2a" stroke-width="5"/>',
  '<path d="M560 340 Q690 250 790 300 Q900 222 1024 268 L1024 340Z" fill="#55608a" stroke="#141a2a" stroke-width="5"/>',
  '<rect y="340" width="1024" height="236" fill="url(#water)"/>',
  '<path d="M0 340H1024" stroke="#141a2a" stroke-width="5"/>',
  '<path d="M618 372h150M646 398h96M668 426h56M120 420h120M820 470h130M180 500h90" stroke="#ffe2b4" stroke-width="7" stroke-linecap="round" fill="none"/>',
  '<path d="M250 420 Q300 486 420 486 Q524 486 560 420 Q410 436 250 420Z" fill="#8a3f33" stroke="#141a2a" stroke-width="7" stroke-linejoin="round"/>',
  '<path d="M262 436 Q410 452 548 436" stroke="#f3d3a0" stroke-width="7" fill="none"/>',
  '<path d="M356 428 Q350 368 378 348 Q410 360 408 428Z" fill="#2f5d62" stroke="#141a2a" stroke-width="6" stroke-linejoin="round"/>',
  '<circle cx="381" cy="326" r="24" fill="#e9b08a" stroke="#141a2a" stroke-width="6"/>',
  '<path d="M350 316 Q380 278 412 314 L428 320 H336Z" fill="#d9a441" stroke="#141a2a" stroke-width="6" stroke-linejoin="round"/>',
  '<path d="M396 378 L446 372" stroke="#2f5d62" stroke-width="14" stroke-linecap="round" fill="none"/>',
  '<path d="M430 380 Q560 196 742 238" stroke="#141a2a" stroke-width="7" stroke-linecap="round" fill="none"/>',
  '<path d="M742 238 Q766 330 756 430" stroke="#f7efdc" stroke-width="2.5" fill="none"/>',
  '<path d="M722 436 q34 -18 68 0 q-34 16 -68 0" stroke="#141a2a" stroke-width="3" fill="none"/>',
  '<path d="M150 150q16 -14 30 0q14 -14 30 0M230 118q12 -10 22 0q10 -10 22 0" stroke="#141a2a" stroke-width="4" fill="none" stroke-linecap="round"/>',
  '</svg>',
].join('');

/** The stand-in picture's address. */
export const SKETCH_PICTURE = `data:image/svg+xml,${encodeURIComponent(PICTURE)}`;

/** The stand-in's words and shape. */
export const SKETCH_CAPTION = 'A boat on a lake at dawn, a rod bending';

/**
 * A demo sketch in one of its states.
 *
 * @param id The identifier its events share.
 * @param state How far along it is.
 * @returns The sketch.
 */
export function demoSketch(id: string, state: Sketch['state']): Sketch {
  return {
    id,
    state,
    caption: state === 'gone' ? '' : SKETCH_CAPTION,
    width: 1024,
    height: 576,
    ...(state === 'ready' ? { url: SKETCH_PICTURE } : {}),
  };
}

/**
 * The project of the sketch scenes.
 *
 * @param now The time the demo opens at.
 * @returns The project, with nothing made.
 */
export function sketchProject(now: number): Project {
  const time = new Date(now).toISOString();
  return {
    id: SKETCH_PROJECT,
    name: 'Fishing at dawn',
    discipline: 'media',
    format: 'Social Media',
    pinned: false,
    created_at: time,
    updated_at: time,
    github_repo: null,
    github_repos: [],
    library_sections: [],
    plan: [],
    permissions: {},
  };
}

/**
 * What a sketch scene's log holds and will hold.
 *
 * @param now The time the demo opens at.
 * @param gone Whether the scene's sketch ends without a picture.
 * @returns The turns, timed around the opening.
 */
export function sketchScript(now: number, gone: boolean): Script {
  const past = now - 5 * MINUTE;
  const earlier: Scheduled[] = gone
    ? []
    : [
        { at: past, event: { turn_id: 'sketch-1', kind: 'user_message', data: { text: 'Draw me a lake at dawn.' } } },
        { at: past + SECOND, event: { turn_id: 'sketch-1', kind: 'sketch', data: demoSketch('earlier', 'ready') } },
        {
          at: past + 2 * SECOND,
          event: { turn_id: 'sketch-1', kind: 'text', data: { text: 'A still lake, first light. Tell me who is on it.' } },
        },
        { at: past + 3 * SECOND, event: { turn_id: 'sketch-1', kind: 'turn_end', data: {} } },
      ];
  const turn = 'sketch-2';
  const events: Scheduled[] = [
    {
      at: now,
      event: {
        turn_id: turn,
        kind: 'user_message',
        data: { text: 'A fishing game on that lake, like https://huggingface.co/some/long-model-name' },
      },
    },
    { at: now + 1.2 * SECOND, event: { turn_id: turn, kind: 'sketch', data: demoSketch('live', 'drawing') } },
    {
      at: now + 4 * SECOND,
      event: {
        turn_id: turn,
        kind: 'text',
        data: { text: 'A rowboat, a rod, and fish that take their time. I am setting up the water first.' },
      },
    },
    { at: now + 8 * SECOND, event: { turn_id: turn, kind: 'sketch', data: demoSketch('live', gone ? 'gone' : 'ready') } },
    { at: now + 30 * SECOND, event: { turn_id: turn, kind: 'turn_end', data: {} } },
  ];
  return { events: [...earlier, ...events] };
}
