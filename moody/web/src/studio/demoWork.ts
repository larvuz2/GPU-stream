/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's `work` scene: a project for each thing the Screen can show of where a project was left
 * (`work.ts`), so each is a click away in the sidebar.
 *
 * It opens on After Bedtime, a Three.js game project whose work is a page the agent published
 * (`public/media/demo-room.html`): a child's room at night with a nebula moving in its window, drawn
 * for the demo, which answers to a touch once it is opened. The next is the same page while the
 * agent is at work on it: pictures of it arrive every few seconds, and after a minute the next
 * version of the page takes the first one's place. Then a picture, a vertical video, a sound, a 3D
 * model, a PDF, and a text; a game whose starter world was changed; and four that have made nothing:
 * one the agent has just begun, one that is a game and has only been talked about, one never used,
 * and a game never used, which has the starter to play.
 *
 * The files are the site's own artwork and the demo's own sounds, clips, and documents.
 * @module
 */
import type { Asset, Media, PreviewItem, Project } from '../lib/api';
import { asset, DAY, HOUR, MINUTE, SECOND, type EventBody, type Scheduled } from './demoKit';
import { worldTurn } from './demoOpenings';

/** The scene this module plays. */
export const WORK_SCENE = 'work';

/** A project of the scene. */
interface WorkProject {
  /** The end of its identifier, after `demo-work-`. */
  id: string;
  /** Its name. */
  name: string;
  /** Its discipline and kind. */
  discipline: string;
  format: string;
  /** How long ago it was last worked on, in milliseconds. */
  ago: number;
  /** Its log, by when it was last worked on. */
  log: (last: number) => Scheduled[];
}

/** What an event of a turn says, without the turn. */
type Step = EventBody extends infer Body ? (Body extends { turn_id: unknown } ? Omit<Body, 'turn_id'> : never) : never;

/**
 * Writes a turn, its steps one after the other, that has ended.
 *
 * @param turn The turn's identifier.
 * @param end When it ended.
 * @param asked The message that started it.
 * @param steps What the agent did, ten seconds apart.
 * @param answer What it answered.
 * @returns The events, with their times.
 */
function told(turn: string, end: number, asked: string, steps: readonly Step[], answer: string): Scheduled[] {
  const bodies: Step[] = [
    { kind: 'user_message', data: { text: asked } },
    ...steps,
    { kind: 'text', data: { text: answer } },
    { kind: 'turn_end', data: {} },
  ];
  return bodies.map((body, place) => ({ at: end - (bodies.length - 1 - place) * 10 * SECOND, event: { ...body, turn_id: turn } }));
}

/**
 * Writes a tool's call: its start and its end.
 *
 * @param call The call's identifier.
 * @param tool The tool.
 * @param title What it does, as the conversation shows it.
 * @param summary What came of it.
 * @param media The files it made.
 * @returns The two steps.
 */
function used(call: string, tool: string, title: string, summary: string, media?: Media[]): Step[] {
  return [
    { kind: 'tool_start', data: { call_id: call, tool, title } },
    { kind: 'tool_end', data: { call_id: call, ok: true, summary, ...(media === undefined ? {} : { media }) } },
  ];
}

/**
 * Writes the publishing of the room.
 *
 * @param call The call's identifier.
 * @param summary What came of it.
 * @returns The steps, the page's own among them.
 */
function published(call: string, summary: string): Step[] {
  const [start, end] = used(call, 'artifact', 'Publishing After Bedtime', summary);
  const page: Step = {
    kind: 'artifact',
    data: { name: 'after-bedtime', title: 'After Bedtime', path: 'pages/after-bedtime.html', url: '/media/demo-room.html', media: [] },
  };
  return [start, page, end].filter((step) => step !== undefined);
}

/**
 * Writes a preview.
 *
 * @param caption What it shows.
 * @param item Its file.
 * @param kind Whether it is a step on the way or a version of the piece, by its label.
 * @returns The step.
 */
function shown(caption: string, item: PreviewItem, kind: { step: true } | { version: string }): Step {
  return { kind: 'preview', data: { engine_id: 'workspace', caption, items: [item], compare: false, ...kind } };
}

/**
 * A picture of the room.
 *
 * @param place Which: 1 with its lamp lit, 2 with it out.
 * @returns The file.
 */
const roomPicture = (place: 1 | 2): PreviewItem => ({
  kind: 'image',
  url: `/media/demo-room-look-${place}.jpg`,
  name: `room-${place}.jpg`,
  width: 960,
  height: 540,
});

/** The looks the agent takes at the room while it works on it, with what each is of. */
const LOOKS: readonly { caption: string; item: PreviewItem }[] = [
  { caption: 'The nebula at half its speed', item: roomPicture(1) },
  { caption: 'The room by the light of the sky alone', item: roomPicture(2) },
  { caption: 'The lamp a shade softer', item: roomPicture(1) },
];

/**
 * The room's first turn, which every project of the room starts with.
 *
 * @param end When it ended.
 * @returns The events, with their times.
 */
function roomMade(end: number): Scheduled[] {
  return told(
    'turn-room',
    end,
    'Make a page of a little girl’s room at night, with a nebula in the window that moves slowly.',
    [
      ...used('r1', 'generate_image', 'Drawing the mood of the room', 'room-2.jpg · 960×540'),
      shown('The mood: the only light is the sky’s.', roomPicture(2), { version: 'Mood picture' }),
      ...used('r2', 'write', 'Writing the page', 'pages/after-bedtime.html · 14 KB'),
      ...published('r3', 'Published After Bedtime'),
    ],
    'Her room is up: the lamp answers to a touch, and touching the sky sends a shooting star across it.',
  );
}

/**
 * The room while the agent changes it: a turn begun just before the page opens, a look every few
 * seconds, and the next version of the page after a minute.
 *
 * @param now When the page opens.
 * @returns The events, with their times.
 */
function roomChanging(now: number): Scheduled[] {
  const turn = 'turn-room-slower';
  const start = now - 20 * SECOND;
  const at = (seconds: number, body: Step): Scheduled => ({ at: start + seconds * SECOND, event: { ...body, turn_id: turn } });
  return [
    ...roomMade(now - 2 * HOUR),
    at(0, { kind: 'user_message', data: { text: 'Lovely. Can the nebula drift slower, and the lamp be softer?' } }),
    at(6, { kind: 'text', data: { text: 'Slowing the sky first, then the lamp.' } }),
    at(8, { kind: 'tool_start', data: { call_id: 's0', tool: 'write', title: 'Writing the page' } }),
    ...LOOKS.flatMap(({ caption, item }, place) => {
      const call = `s${String(place + 1)}`;
      const then = 16 + place * 16;
      return [
        ...(place === 0 ? [at(then, { kind: 'tool_end', data: { call_id: 's0', ok: true, summary: '2 changes' } })] : []),
        at(then + 1, { kind: 'tool_start', data: { call_id: call, tool: 'preview', title: 'Looking at the page' } }),
        at(then + 3, shown(caption, item, { step: true })),
        at(then + 4, { kind: 'tool_end', data: { call_id: call, ok: true, summary: caption } }),
      ];
    }),
    ...published('s9', 'Updated After Bedtime').map((step, place) => at(74 + place * 2, step)),
    at(82, { kind: 'text', data: { text: 'The sky drifts at half its speed now, and the lamp is a shade warmer and dimmer.' } }),
    at(83, { kind: 'turn_end', data: {} }),
  ];
}

/**
 * Writes the turn a project's one file came from, kept in its library as the work.
 *
 * @param turn The turn's identifier.
 * @param end When it ended.
 * @param asked What the person asked.
 * @param file The file, and what it is called.
 * @param answer What the agent answered.
 * @returns The events, with their times.
 */
function kept(turn: string, end: number, asked: string, file: { name: string; media: Media }, answer: string): Scheduled[] {
  const entry = asset(
    { id: `${turn}-file`, section: 'Exports', name: file.name, tag: null, description: null, media: [file.media] },
    end - 30 * SECOND,
  );
  return told(
    turn,
    end,
    asked,
    [
      { kind: 'tool_start', data: { call_id: `${turn}-1`, tool: 'library_keep', title: `Keeping ${file.name}` } },
      { kind: 'library', data: { asset: entry, asked: true } },
      { kind: 'tool_end', data: { call_id: `${turn}-1`, ok: true, summary: `Kept ${file.name} in the library` } },
    ],
    answer,
  );
}

/** The scene's projects, in the sidebar's order. */
const PROJECTS: readonly WorkProject[] = [
  {
    id: 'room',
    name: 'After Bedtime',
    discipline: 'games',
    format: 'Three.js game',
    ago: 3 * HOUR,
    log: roomMade,
  },
  {
    id: 'changing',
    name: 'After Bedtime, at work',
    discipline: 'games',
    format: 'Three.js game',
    ago: 0,
    log: roomChanging,
  },
  {
    id: 'picture',
    name: 'Lantern Festival poster',
    discipline: 'art',
    format: 'Illustration',
    ago: 5 * HOUR,
    log: (last) =>
      told(
        'turn-picture',
        last,
        'Paint the poster in watercolor, upright.',
        [
          ...used('p1', 'generate_image', 'Painting the poster', 'festival-poster.webp · 1200×1500'),
          shown(
            'The poster, in watercolor.',
            {
              kind: 'image',
              url: '/media/landing/art-watercolor.webp',
              thumb_url: '/media/landing/art-watercolor-480.webp',
              name: 'festival-poster.webp',
              width: 1200,
              height: 1500,
            },
            { version: 'Poster v1' },
          ),
        ],
        'Here is the first poster. The lower third is quiet, so the date fits there.',
      ),
  },
  {
    id: 'clip',
    name: 'The Brass Token',
    discipline: 'media',
    format: 'Film & TV',
    ago: 26 * HOUR,
    log: (last) =>
      told(
        'turn-clip',
        last,
        'Cut the short upright, for phones.',
        [
          ...used('c1', 'generate_video', 'Cutting the short', 'the-brass-token.mp4 · 9:16'),
          shown(
            'The whole short, upright.',
            {
              kind: 'video',
              url: '/media/minifilm/the-brass-token.mp4',
              thumb_url: '/media/minifilm/the-brass-token-poster.webp',
              name: 'the-brass-token.mp4',
              width: 720,
              height: 1280,
            },
            { version: 'Vertical cut' },
          ),
        ],
        'The vertical cut is ready to watch.',
      ),
  },
  {
    id: 'sound',
    name: 'Harbor cue',
    discipline: 'music',
    format: 'Original score',
    ago: 2 * DAY,
    log: (last) =>
      kept(
        'turn-sound',
        last,
        'Write a short cue for the harbor at dawn.',
        { name: 'Harbor at dawn', media: { kind: 'audio', url: '/media/card-cue-harbor.m4a', name: 'harbor-at-dawn.m4a' } },
        'A slow cue, low strings under one horn.',
      ),
  },
  {
    id: 'model',
    name: 'Workshop robot',
    discipline: 'games',
    format: 'Unity game',
    ago: 3 * DAY,
    log: (last) =>
      kept(
        'turn-model',
        last,
        'Model the little robot from the sketch.',
        { name: 'Workshop robot', media: { kind: 'file', url: '/media/card-robot.glb', name: 'workshop-robot.glb' } },
        'The robot is modeled and ready to turn.',
      ),
  },
  {
    id: 'pdf',
    name: 'Lead sheet',
    discipline: 'music',
    format: 'Original score',
    ago: 4 * DAY,
    log: (last) =>
      kept(
        'turn-pdf',
        last,
        'Print the theme as a lead sheet.',
        {
          name: 'Lighthouse lead sheet',
          media: {
            kind: 'file',
            url: '/media/preview-lead-sheet.pdf',
            thumb_url: '/media/preview-lead-sheet.webp',
            name: 'lighthouse-lead-sheet.pdf',
          },
        },
        'The lead sheet is one page, melody and chords.',
      ),
  },
  {
    id: 'text',
    name: 'Cue notes',
    discipline: 'writing',
    format: 'Script',
    ago: 5 * DAY,
    log: (last) =>
      kept(
        'turn-text',
        last,
        'Write the cue notes down so I can send them.',
        { name: 'Cue notes', media: { kind: 'file', url: '/media/preview-cue-notes.md', name: 'cue-notes.md' } },
        'The notes are a page of Markdown.',
      ),
  },
  {
    id: 'world',
    name: 'Night market',
    discipline: 'games',
    format: 'Three.js game',
    ago: 6 * DAY,
    log: (last) => [
      { at: last - 3 * SECOND, event: { turn_id: 'turn-world', kind: 'user_message', data: { text: 'Make it night, with neon.' } } },
      ...worldTurn('turn-world', last - 3 * SECOND, 1).events,
    ],
  },
  {
    id: 'begun',
    name: 'Paper city',
    discipline: 'art',
    format: 'Illustration',
    ago: 0,
    log: (last) => [
      { at: last - 9 * SECOND, event: { turn_id: 'turn-begun', kind: 'user_message', data: { text: 'A city folded from paper, at sunrise.' } } },
      {
        at: last - 5 * SECOND,
        event: {
          turn_id: 'turn-begun',
          kind: 'tool_start',
          data: { call_id: 'b1', tool: 'generate_image', title: 'Drawing the first streets' },
        },
      },
      {
        at: last + 10 * MINUTE,
        event: { turn_id: 'turn-begun', kind: 'tool_end', data: { call_id: 'b1', ok: true, summary: 'streets.png' } },
      },
      { at: last + 10 * MINUTE + SECOND, event: { turn_id: 'turn-begun', kind: 'turn_end', data: {} } },
    ],
  },
  {
    id: 'asked',
    name: 'Tide pools',
    discipline: 'games',
    format: 'Three.js game',
    ago: 7 * DAY,
    log: (last) =>
      told(
        'turn-asked',
        last,
        'I want a calm game about tide pools.',
        [],
        'Lovely. Should the tide keep its own time, or wait for the player?',
      ),
  },
  { id: 'new', name: 'Untitled', discipline: 'art', format: 'Illustration', ago: MINUTE, log: () => [] },
  { id: 'new-game', name: 'Untitled game', discipline: 'games', format: 'Three.js game', ago: MINUTE, log: () => [] },
];

/**
 * Writes a project's identifier.
 *
 * @param project The project.
 * @returns It.
 */
const identify = (project: WorkProject): string => `demo-work-${project.id}`;

/**
 * The scene's projects.
 *
 * @param now The time the demo opens at.
 * @returns Them, in the sidebar's order.
 */
export function workProjects(now: number): Project[] {
  return PROJECTS.map((project) => ({
    id: identify(project),
    name: project.name,
    discipline: project.discipline,
    format: project.format,
    pinned: false,
    created_at: new Date(now - project.ago - HOUR).toISOString(),
    updated_at: new Date(now - project.ago).toISOString(),
    github_repo: null,
    github_repos: [],
    library_sections: ['Exports', 'Attachments'],
    plan: [],
    permissions: {},
  }));
}

/**
 * The scene's logs, by project.
 *
 * @param now The time the demo opens at.
 * @returns Each project's identifier with its log.
 */
export function workLogs(now: number): [string, Scheduled[]][] {
  return PROJECTS.map((project) => [identify(project), project.log(now - project.ago)]);
}

/**
 * The scene's libraries, by project: what each log kept.
 *
 * @param now The time the demo opens at.
 * @returns Each project's identifier with its entries.
 */
export function workLibraries(now: number): [string, Asset[]][] {
  return workLogs(now).map(([id, log]) => [
    id,
    log.flatMap(({ event }) => (event.kind === 'library' && 'asset' in event.data ? [event.data.asset] : [])),
  ]);
}
