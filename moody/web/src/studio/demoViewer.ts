/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's `viewer` scene: the film with a last turn that shows every kind of file the studio's
 * media viewer opens (`viewer/`), drawn where a real session draws it.
 *
 * The person asks for the whole story boarded on one page. The agent generates the board's art (a
 * picture under its call), keeps the finished board in the library (the entry's line), looks at
 * it, and shows it on a card as a session in production did, with the board's size in its
 * caption; then three panels as a gallery card, a test of the opening move (a video under its
 * call), and the treatment kept to take away (a PDF). The card and the treatment are the turn's
 * result, so the art and the video under their calls are small thumbnails (`process` in
 * `transcript.ts`). Every picture is the site's own artwork, with the small picture the control
 * plane would make of it (`still`), so the viewer is seen loading the file itself over its small
 * picture.
 * @module
 */
import type { Asset, Media, UiData } from '../lib/api';
import { asset, SECOND, still, type Scheduled } from './demoKit';

/** The scene this module plays. */
export const VIEWER_SCENE = 'viewer';

/** The board's art as generated, before it was numbered. */
const ART: Media = still('discipline-experiences.webp', 'story-grid-art.png');

/** The finished board, as kept. */
const BOARD: Media = { ...still('discipline-media.webp', 'story-board.png'), size: 13_475_850 };

/** The three panels of the gallery card, with their captions. */
const PANELS: readonly { media: Media; caption: string }[] = [
  { media: still('character-theo.webp', 'panel-01.png'), caption: '1 · Pip wakes under the lamp' },
  { media: still('discipline-architecture.webp', 'panel-02.png'), caption: '2 · The glasshouse at dusk' },
  { media: still('character-mara.webp', 'panel-03.png'), caption: '3 · Mara finds the map' },
];

/** The test of the opening move. */
const MOVE: Media = {
  kind: 'video',
  url: '/media/preview-cut.mp4',
  thumb_url: '/media/preview-cut-poster.webp',
  name: 'opening-move-test.mp4',
};

/** The card that shows the whole board, as the session in production showed its own. */
const BOARD_CARD: UiData = {
  ui_id: 'ui-viewer-board',
  title: 'The whole story · storyboard',
  kind: 'components',
  spec: { type: 'image', src: 'grid', caption: '16 panels · left to right, row by row · PNG of 2354 × 4146 px' },
  submit: null,
  waits: false,
  media: [{ name: 'grid', kind: 'image', url: BOARD.url, thumb_url: BOARD.thumb_url }],
};

/** The card that shows three of the panels as a gallery. */
const PANELS_CARD: UiData = {
  ui_id: 'ui-viewer-panels',
  title: 'The first three panels',
  kind: 'components',
  spec: {
    type: 'gallery',
    columns: 3,
    items: PANELS.map((panel, index) => ({ src: `panel-${String(index + 1)}`, caption: panel.caption })),
  },
  submit: null,
  waits: false,
  media: PANELS.map((panel, index) => ({
    name: `panel-${String(index + 1)}`,
    kind: 'image',
    url: panel.media.url,
    thumb_url: panel.media.thumb_url,
  })),
};

/**
 * The library entries the turn keeps, which the film's library holds as well: the board, and the
 * treatment to take away.
 *
 * @param at When the person wrote, which the turn's events are timed from.
 * @returns The board's entry and the treatment's.
 */
export function viewerAssets(at: number): [Asset, Asset] {
  return [
    asset(
      {
        id: 'a-story-board',
        section: 'Storyboard',
        name: 'The whole story · 4 × 4',
        tag: '@story-board',
        description: 'The board to read left to right and top to bottom: sixteen panels over the seven scenes.',
        media: [BOARD],
      },
      at + 8 * SECOND,
    ),
    asset(
      {
        id: 'a-treatment',
        section: 'Exports',
        name: 'Treatment',
        tag: '@treatment',
        description: 'The treatment, as a PDF to read and send.',
        media: [
          {
            kind: 'file',
            url: '/media/preview-lead-sheet.pdf',
            thumb_url: '/media/preview-lead-sheet.webp',
            name: 'treatment.pdf',
            size: 29_537,
          },
        ],
      },
      at + 18 * SECOND,
    ),
  ];
}

/**
 * The film's last turn in the `viewer` scene.
 *
 * @param at When the person wrote.
 * @returns The events, with their times.
 */
export function viewerTurn(at: number): Scheduled[] {
  const turn = 'turn-viewer';
  const [board, treatment] = viewerAssets(at);
  /**
   * A call that started and ended.
   *
   * @param seconds When it ended, in seconds into the turn.
   * @param call Its identifier.
   * @param tool The tool.
   * @param title What its row says.
   * @param summary What it came to.
   * @param media What it made.
   * @returns Its two events.
   */
  const call = (seconds: number, call: string, tool: string, title: string, summary: string, media?: Media[]): Scheduled[] => [
    { at: at + (seconds - 2) * SECOND, event: { turn_id: turn, kind: 'tool_start', data: { call_id: call, tool, title } } },
    {
      at: at + seconds * SECOND,
      event: { turn_id: turn, kind: 'tool_end', data: { call_id: call, ok: true, summary, ...(media === undefined ? {} : { media }) } },
    },
  ];
  return [
    { at, event: { turn_id: turn, kind: 'user_message', data: { text: 'Board the whole story on one page, and send me the treatment.' } } },
    ...call(4, 'v1', 'generate_image', 'Generating 1 image', '1 image saved to @story-grid-art', [ART]),
    ...call(8, 'v2', 'library_keep', 'Keeping story-board.png in the library', 'Kept story-board.png in @story-board (Storyboard), 12.9 MB'),
    { at: at + 8 * SECOND, event: { turn_id: turn, kind: 'library', data: { asset: board } } },
    ...call(10, 'v3', 'library_look', 'Looking at @story-board', 'Looked at 1 file'),
    { at: at + 11 * SECOND, event: { turn_id: turn, kind: 'ui', data: BOARD_CARD } },
    { at: at + 12 * SECOND, event: { turn_id: turn, kind: 'ui', data: PANELS_CARD } },
    ...call(16, 'v4', 'generate_video', 'Testing the opening move', 'opening-move-test.mp4 · 6 s', [MOVE]),
    ...call(18, 'v5', 'library_keep', 'Keeping treatment.pdf in the library', 'Kept treatment.pdf in @treatment (Exports)'),
    { at: at + 18 * SECOND, event: { turn_id: turn, kind: 'library', data: { asset: treatment, asked: true } } },
    {
      at: at + 19 * SECOND,
      event: {
        turn_id: turn,
        kind: 'text',
        data: { text: 'Here is the whole story on one board, the first three panels larger, a test of the opening move, and the treatment.' },
      },
    },
    { at: at + 19 * SECOND, event: { turn_id: turn, kind: 'turn_end', data: {} } },
  ];
}
