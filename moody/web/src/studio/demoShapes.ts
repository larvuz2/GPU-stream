/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's `shapes` scene: the film with a last turn in which the agent cut the teaser for every
 * feed, a vertical, a wide, a square, and an ultra-wide clip, each shown as the file a tool made,
 * and then the vertical one again as a version, so the Latest panel plays it.
 *
 * It shows a video's box taking the clip's own shape wherever a video is shown. The clips' files
 * carry no size, as a tool's files from the control plane carry none, so each box takes its shape
 * from its poster, then from the video's own metadata (`videoShape.ts`); the version is shown with
 * no size either, so the Latest panel and the preview card find the shape the same way.
 *
 * The clips are the demo's own: an animated gradient with a box crossing it, drawn by ffmpeg's
 * test sources at 360×640, 480×480, and 840×360, each with its opening frame at half size as its
 * poster; the wide one is the opening animatic the film already shows.
 * @module
 */
import type { Media, PreviewItem } from '../lib/api';
import { SECOND, type Scheduled } from './demoKit';

/** The scene this module plays. */
export const SHAPES_SCENE = 'shapes';

/** The vertical cut, 9:16. */
const VERTICAL: PreviewItem = {
  kind: 'video',
  url: '/media/shape-vertical.mp4',
  thumb_url: '/media/shape-vertical-poster.webp',
  name: 'beacon-teaser-vertical.mp4',
};

/** The cuts, in the order the agent made them, with the line its tool wrote for each. */
const CUTS: readonly { title: string; summary: string; media: Media }[] = [
  { title: 'Teaser for stories and shorts', summary: 'beacon-teaser-vertical.mp4 · 3 s · 9:16', media: VERTICAL },
  {
    title: 'Teaser for the trailer page',
    summary: 'beacon-teaser-wide.mp4 · 6 s · 16:9',
    media: {
      kind: 'video',
      url: '/media/preview-cut.mp4',
      thumb_url: '/media/preview-cut-poster.webp',
      name: 'beacon-teaser-wide.mp4',
    },
  },
  {
    title: 'Teaser for the feed',
    summary: 'beacon-teaser-square.mp4 · 3 s · 1:1',
    media: {
      kind: 'video',
      url: '/media/shape-square.mp4',
      thumb_url: '/media/shape-square-poster.webp',
      name: 'beacon-teaser-square.mp4',
    },
  },
  {
    title: 'Teaser for the cinema slot',
    summary: 'beacon-teaser-scope.mp4 · 3 s · 21:9',
    media: {
      kind: 'video',
      url: '/media/shape-ultrawide.mp4',
      thumb_url: '/media/shape-ultrawide-poster.webp',
      name: 'beacon-teaser-scope.mp4',
    },
  },
];

/**
 * The film's last turn in the `shapes` scene.
 *
 * @param engine The film's engine, which the version's preview names.
 * @param at When the turn started.
 * @returns The events, with their times.
 */
export function shapesTurn(engine: string, at: number): Scheduled[] {
  const turn = 'turn-shapes';
  const events: Scheduled[] = [
    { at, event: { turn_id: turn, kind: 'user_message', data: { text: 'Cut the teaser for every feed we post to.' } } },
  ];
  CUTS.forEach((cut, index) => {
    const call = `s${String(index + 1)}`;
    const made = at + (4 + 10 * index) * SECOND;
    events.push(
      { at: made, event: { turn_id: turn, kind: 'tool_start', data: { call_id: call, tool: 'generate_video', title: cut.title } } },
      {
        at: made + 8 * SECOND,
        event: { turn_id: turn, kind: 'tool_end', data: { call_id: call, ok: true, summary: cut.summary, media: [cut.media] } },
      },
    );
  });
  const shown = at + 45 * SECOND;
  events.push(
    {
      at: shown,
      event: {
        turn_id: turn,
        kind: 'preview',
        data: {
          engine_id: engine,
          caption: 'The vertical cut, for stories and shorts.',
          items: [{ ...VERTICAL, seconds: 3 }],
          compare: false,
          version: 'Teaser vertical',
        },
      },
    },
    {
      at: shown + SECOND,
      event: {
        turn_id: turn,
        kind: 'text',
        data: { text: 'Here are the four cuts: vertical, wide, square, and scope. The vertical one is up in Latest.' },
      },
    },
    { at: shown + SECOND, event: { turn_id: turn, kind: 'turn_end', data: {} } },
  );
  return events;
}
