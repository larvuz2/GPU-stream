/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's movie timeline scenes (`/app/?demo=timeline`, `timeline-16x9`, `timeline-21x9`): a
 * short movie stitched from generated chunks into shots, on the Screen as its timeline
 * (`MovieScreen.tsx`).
 *
 * The movie is invented: "The Lamplighter's Last Night", a story of no one real. Its timeline is
 * written as the control plane sends one (`MovieTimeline`, read by `readTimeline`), at 24 frames
 * a second: one shot with a second take, a dissolve where a chunk begins, dialogue and effects
 * under most shots, and music cues under the whole, each stretch with bars of its own sound
 * ({@link laneBars}: speech in phrases, effects in sparse hits, music in slow swells) beside the
 * mix's. The upright scene plays the demo's own
 * upright sample film and the wide ones its wide sample clip, and each timeline is exactly as
 * long as its file and cut where the file cuts ({@link SAMPLES}), so the timecode, the shot
 * marked, and the picture agree wherever the person presses.
 *
 * `timeline-time` goes on past the opening to a turn that ran out of its time while it made the
 * shots again ({@link timelineTimedOut}): its plan on its first step, the call in flight stopped,
 * and the turn's end on the time limit.
 *
 * A message sent in the scene is answered with the place it carried (`screen`), the way the agent
 * reads "this shot": the time and the shot, or that none came with it. One that asks for the shot
 * it points at to be made again ({@link REDO_WORDS}) is answered as the control plane's shot redo
 * is: the movie shown again with that shot's new take in it, the old take kept, which the Screen
 * opens at.
 * @module
 */
import type { MovieShot, MovieSound, MovieTimeline, Project, ScreenPointer, TurnId } from '../lib/api';
import { stamp } from './playerClock';
import { SECOND, type Scheduled, type Script } from './demoKit';

/** The scenes' project. */
export const TIMELINE_PROJECT = 'demo-timeline';

/** The scenes, by name, with the shape each movie is made in. */
export const TIMELINE_SCENES: Readonly<Record<string, string>> = {
  timeline: '9:16',
  'timeline-16x9': '16:9',
  'timeline-21x9': '21:9',
  'timeline-time': '9:16',
};

/** What the control plane says of a turn that ran out of its time (`TIME_REACHED` in `moody/control/turn.py`). */
const TIME_REACHED = 'This turn reached its time limit and stopped before it was done. Send a message to go on.';

/** The movie's frames a second, the sample files' own. */
const FPS = 24;

/** A sample file the demo plays as its movie, and where it cuts. */
interface Sample {
  /** Its address. */
  url: string;
  /** Its first frame as a still. */
  poster: string;
  /** Where each of its shots starts, in frames, and last its length: the cuts measured in the file. */
  cuts: readonly number[];
  /** The first shot of each chunk but the first, by number. */
  chunks: readonly number[];
  /** The shot made twice. */
  redone: number;
  /** The music cues, in seconds from the start, and their ends. */
  cues: readonly (readonly [number, number])[];
}

/** The upright sample film and the wide sample clip, each with its cuts. */
const SAMPLES: Readonly<Record<'upright' | 'wide', Sample>> = {
  upright: {
    url: '/media/minifilm/the-brass-token.mp4',
    poster: '/media/minifilm/the-brass-token-poster.webp',
    cuts: [0, 72, 144, 216, 288, 348, 432, 552, 624, 696, 756, 828, 900, 1020],
    chunks: [6, 10],
    redone: 7,
    cues: [
      [0, 20],
      [22, 42.5],
    ],
  },
  wide: {
    url: '/media/preview-cut.mp4',
    poster: '/media/preview-cut-poster.webp',
    cuts: [0, 72, 144],
    chunks: [2],
    redone: 2,
    cues: [[0, 6]],
  },
};

/** What the second take of the shot made twice asked for. */
const REDONE_NOTE = 'redo: she smiles at the lamp';

/** The words that ask for a shot to be made again. */
const REDO_WORDS = /\b(again|redo|remake|replace|new take)\b/i;

/** How many bars the movie's sound is drawn as. */
const BARS = 340;

/**
 * The sample a scene plays.
 *
 * @param aspect The movie's shape, such as `9:16`.
 * @returns The sample.
 */
function sampleFor(aspect: string): Sample {
  return aspect === '9:16' ? SAMPLES.upright : SAMPLES.wide;
}

/**
 * Builds the movie's timeline.
 *
 * @param aspect Its shape, such as `9:16`.
 * @returns The timeline.
 */
export function demoTimeline(aspect: string): MovieTimeline {
  const sample = sampleFor(aspect);
  const shots: MovieShot[] = [];
  const audio: MovieSound[] = [];
  sample.cuts.slice(0, -1).forEach((start, index) => {
    const n = index + 1;
    const frames = (sample.cuts[index + 1] ?? start) - start;
    const chunk = 1 + sample.chunks.filter((first) => first <= n).length;
    const id = `c${String(n)}`;
    shots.push({
      id,
      n,
      label: `s${String(n).padStart(2, '0')}`,
      chunk: `c0${String(chunk)}`,
      start,
      frames,
      dissolve: n === sample.chunks.at(-1) ? 18 : 0,
      text: n === 1 ? 'The Lamplighter’s Last Night' : '',
      note: '',
      takes:
        n === sample.redone
          ? [
              { k: 0, note: 'original' },
              { k: 1, note: REDONE_NOTE },
            ]
          : [{ k: 0, note: '' }],
      active: n === sample.redone ? 1 : 0,
    });
    if (n % 4 !== 1) {
      audio.push({ lane: 'dialogue', start: start + 6, frames: frames - 12, shot: id, volume: 1, bars: null });
    }
    if (n % 3 !== 2) {
      audio.push({ lane: 'effects', start, frames, shot: id, volume: 1, bars: null });
    }
  });
  const frames = sample.cuts.at(-1) ?? 0;
  for (const [from, to] of sample.cues) {
    audio.push({ lane: 'music', start: from * FPS, frames: Math.min(to * FPS, frames) - from * FPS, shot: null, volume: 0.16, bars: null });
  }
  for (const sound of audio) {
    sound.bars = laneBars(sound, frames);
  }
  return {
    edit: 'movie',
    fps: FPS,
    aspect: aspect === '9:16' ? 9 / 16 : aspect === '21:9' ? 21 / 9 : 16 / 9,
    seconds: frames / FPS,
    frames,
    current: true,
    shots,
    audio,
    lanes: {
      dialogue: { volume: 1, muted: false },
      effects: { volume: 1, muted: false },
      music: { volume: 1, muted: false },
    },
    sound: soundBars(),
  };
}

/**
 * Draws the bars of one stretch's own sound, at the mix's density: speech in phrases on Dialogue,
 * sparse hits over a low bed on Effects, and slow swells on Music.
 *
 * @param sound The stretch.
 * @param frames How many frames the movie runs.
 * @returns The bars, from 0 to 100.
 */
function laneBars(sound: MovieSound, frames: number): number[] {
  const count = Math.max(1, Math.round((sound.frames / frames) * BARS));
  return Array.from({ length: count }, (_, index) => {
    const bar = index + sound.start / 7;
    if (sound.lane === 'dialogue') {
      const phrase = Math.max(0, Math.sin(bar * 0.45));
      return Math.round(4 + 80 * phrase * (0.4 + 0.6 * Math.abs(Math.sin(bar * 2.3))));
    }
    if (sound.lane === 'effects') {
      const hit = Math.sin(bar * 0.9) > 0.93 ? 70 + 25 * Math.abs(Math.sin(bar)) : 0;
      return Math.round(Math.min(100, 8 + 4 * Math.abs(Math.sin(bar * 3.1)) + hit));
    }
    return Math.round(30 + 22 * Math.sin(bar * 0.08) + 6 * Math.abs(Math.sin(bar * 1.3)));
  });
}

/**
 * Draws the bars of the movie's sound: speech in phrases over a quiet bed, louder where a cue swells.
 *
 * @returns The bars, from 0 to 100.
 */
function soundBars(): number[] {
  return Array.from({ length: BARS }, (_, bar) => {
    const phrase = Math.max(0, Math.sin(bar * 0.21));
    const syllable = 0.5 + 0.5 * Math.abs(Math.sin(bar * 1.7));
    const swell = 10 + 8 * Math.sin(bar * 0.035);
    return Math.round(Math.min(100, swell + 60 * phrase * syllable));
  });
}

/**
 * The scenes' project, made a while before the page opens.
 *
 * @param now The time the demo opens at.
 * @returns The project.
 */
export function timelineProject(now: number): Project {
  const time = new Date(now - 40 * SECOND).toISOString();
  return {
    id: TIMELINE_PROJECT,
    name: 'The Lamplighter’s Last Night',
    discipline: 'media',
    format: 'Film & TV',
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
 * The scene as it opens: the person asked for the chunks stitched together, and the agent showed
 * the movie with its timeline.
 *
 * @param now The time the demo opens at.
 * @param aspect The movie's shape, such as `9:16`.
 * @returns The turn, already played.
 */
export function timelineOpening(now: number, aspect: string): Script {
  const turn = 'stitch-1';
  const at = (seconds: number): number => now - 30 * SECOND + seconds * SECOND;
  const timeline = demoTimeline(aspect);
  const sample = sampleFor(aspect);
  const upright = aspect === '9:16';
  const chunks = sample.chunks.length + 1;
  const counted = `${String(chunks)} chunks cut into ${String(timeline.shots.length)} shots`;
  return {
    events: [
      {
        at: at(0),
        event: {
          turn_id: turn,
          kind: 'user_message',
          data: { text: 'The chunks are done. Stitch them together so I can watch the whole thing.' },
        },
      },
      { at: at(2), event: { turn_id: turn, kind: 'tool_start', data: { call_id: 'stitch', tool: 'preview', title: 'Stitching the movie' } } },
      {
        at: at(8),
        event: {
          turn_id: turn,
          kind: 'preview',
          data: {
            engine_id: 'demo-no-engine',
            caption: `The ${counted}, with dialogue, effects, and music.`,
            compare: false,
            version: 'Cut 1',
            items: [
              {
                kind: 'video',
                url: sample.url,
                thumb_url: sample.poster,
                name: 'movie.mp4',
                seconds: timeline.seconds,
                width: upright ? 1080 : aspect === '21:9' ? 2520 : 1920,
                height: upright ? 1920 : 1080,
                timeline,
              },
            ],
          },
        },
      },
      { at: at(8.2), event: { turn_id: turn, kind: 'tool_end', data: { call_id: 'stitch', ok: true, summary: 'Showed Cut 1' } } },
      {
        at: at(9),
        event: {
          turn_id: turn,
          kind: 'text',
          data: {
            text: `The whole movie is on the Screen, ${stamp(timeline.seconds)} in ${String(timeline.shots.length)} shots. Play it, and tell me what to change: “the shot at 0:04”, or press a shot first and say “this one”.`,
          },
        },
      },
      { at: at(9.2), event: { turn_id: turn, kind: 'turn_end', data: {} } },
    ],
  };
}

/** The movie as the scene last showed it. */
interface Shown {
  /** Its timeline. */
  timeline: MovieTimeline;
  /** What the agent called it. */
  version: string | undefined;
}

/**
 * The movie the scene showed last.
 *
 * @param entries The project's log so far.
 * @returns It, or `null` before any was shown.
 */
function lastShown(entries: readonly Scheduled[]): Shown | null {
  for (const { event } of entries.toReversed()) {
    const timeline = event.kind === 'preview' ? event.data.items.findLast((item) => item.timeline !== undefined)?.timeline : undefined;
    if (event.kind === 'preview' && timeline !== undefined) {
      return { timeline, version: event.data.version };
    }
  }
  return null;
}

/**
 * A turn after the opening that ran out of its time while it made the shots again: its plan, a
 * video it was generating stopped, and the time limit's notice, as the control plane writes them.
 *
 * @param now The time the demo opens at.
 * @returns The turn, already played.
 */
export function timelineTimedOut(now: number): Script {
  const turn = 'remake-1';
  const at = (seconds: number): number => now - 20 * SECOND + seconds * SECOND;
  const steps = ['Make shots 1 to 4 again', 'Make shots 5 to 13 again', 'Cut them in and render'];
  return {
    events: [
      { at: at(0), event: { turn_id: turn, kind: 'user_message', data: { text: 'Make every shot again, warmer light.' } } },
      {
        at: at(1),
        event: {
          turn_id: turn,
          kind: 'plan',
          data: { items: steps.map((title, index) => ({ id: String(index + 1), title, status: index === 0 ? 'active' : 'pending' })) },
        },
      },
      { at: at(2), event: { turn_id: turn, kind: 'tool_start', data: { call_id: 'remake', tool: 'generate_video', title: 'Generating a video' } } },
      { at: at(9), event: { turn_id: turn, kind: 'tool_end', data: { call_id: 'remake', ok: false, summary: 'Stopped' } } },
      { at: at(9.1), event: { turn_id: turn, kind: 'error', data: { message: TIME_REACHED, limit: 'time' } } },
      { at: at(9.2), event: { turn_id: turn, kind: 'turn_end', data: {} } },
    ],
  };
}

/**
 * The agent's answer to a message sent in the scene: what it read as the place pointed at, or,
 * where the message asks for the shot it points at to be made again, that shot's new take cut in.
 *
 * @param turn The turn.
 * @param start When it starts.
 * @param screen The place the message carried, if it carried one.
 * @param aspect The movie's shape, for the shot's number.
 * @param text The message's words.
 * @param entries The project's log so far, whose last movie a new take is cut into.
 * @returns The turn.
 */
export function timelineReply(
  turn: TurnId,
  start: number,
  screen: ScreenPointer | undefined,
  aspect: string,
  text: string,
  entries: readonly Scheduled[],
): Script {
  const shot = screen?.shot === null || screen === undefined ? undefined : demoTimeline(aspect).shots.find((one) => one.id === screen.shot);
  const shown = lastShown(entries);
  if (shot !== undefined && shown !== null && REDO_WORDS.test(text)) {
    return retake(turn, start, shown, shot.id, aspect);
  }
  const answer =
    screen === undefined
      ? 'Your message came without a place on the movie. Tell me the time, or press a shot on the Screen and send it again.'
      : `You are at ${stamp(screen.at)}${shot === undefined ? '' : `, on Shot ${String(shot.n)}`}. ${shot === undefined ? 'Press a shot to point at it.' : 'Ask me to make it again, and its new take is cut in.'}`;
  return {
    events: [
      { at: start + 1.2 * SECOND, event: { turn_id: turn, kind: 'text', data: { text: answer } } },
      { at: start + 1.4 * SECOND, event: { turn_id: turn, kind: 'turn_end', data: {} } },
    ],
  };
}

/**
 * A shot made again: the movie shown again with a new take of the shot, in play, after the takes
 * it had.
 *
 * @param turn The turn.
 * @param start When it starts.
 * @param shown The movie as last shown.
 * @param id The shot's identifier.
 * @param aspect The movie's shape.
 * @returns The turn.
 */
function retake(turn: TurnId, start: number, shown: Shown, id: string, aspect: string): Script {
  const sample = sampleFor(aspect);
  const upright = aspect === '9:16';
  const timeline: MovieTimeline = {
    ...shown.timeline,
    shots: shown.timeline.shots.map((one) => {
      if (one.id !== id) {
        return one;
      }
      const k = Math.max(...one.takes.map((take) => take.k), -1) + 1;
      return { ...one, takes: [...one.takes, { k, note: 'redo' }], active: k };
    }),
  };
  const shot = timeline.shots.find((one) => one.id === id);
  const n = String(shot?.n ?? '');
  const at = (seconds: number): number => start + seconds * SECOND;
  return {
    events: [
      { at: at(0.6), event: { turn_id: turn, kind: 'tool_start', data: { call_id: `${turn}-redo`, tool: 'preview', title: `Making shot ${n} again` } } },
      {
        at: at(3),
        event: {
          turn_id: turn,
          kind: 'preview',
          data: {
            engine_id: 'demo-no-engine',
            caption: `The movie with a new take of shot ${n}`,
            compare: false,
            ...(shown.version === undefined ? {} : { version: shown.version }),
            items: [
              {
                kind: 'video',
                url: sample.url,
                thumb_url: sample.poster,
                name: 'movie.mp4',
                seconds: timeline.seconds,
                width: upright ? 1080 : aspect === '21:9' ? 2520 : 1920,
                height: upright ? 1920 : 1080,
                timeline,
              },
            ],
          },
        },
      },
      { at: at(3.2), event: { turn_id: turn, kind: 'tool_end', data: { call_id: `${turn}-redo`, ok: true, summary: `Made shot ${n} again` } } },
      {
        at: at(3.6),
        event: {
          turn_id: turn,
          kind: 'text',
          data: { text: `Shot ${n} is made again and cut in. The old take is kept, so you can go back to it.` },
        },
      },
      { at: at(3.8), event: { turn_id: turn, kind: 'turn_end', data: {} } },
    ],
  };
}
