/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A movie's timeline laid out for the Screen (`MovieScreen.tsx`): its shots as the Picture lane,
 * its sound as the Dialogue, Effects, and Music lanes, and the shot at a time.
 *
 * The timeline places everything in the movie's frames, at its frames a second (`MovieTimeline`);
 * the Screen places it in seconds, the player's clock. A frame's time is its start, so a time
 * exactly on a cut is the first frame of the shot after it ({@link shotAt}), and a shot is played
 * from half a frame into its first frame ({@link shotStart}), which a player that rounds a time
 * to a frame still lands in. A shot's own sound, where it has no separated stems, has a lane of
 * its own (Sound) only where the movie has some; sound on a lane the Screen does not know is left
 * out of the lanes, and the render plays it all the same.
 *
 * A stretch of sound draws its own bars where the timeline carries them (`bars` on an entry of
 * `audio`: its stem or music file over just its frames), so Dialogue and Effects under one shot
 * show their own sound; a stretch without them draws its part of the file's sound, the mix
 * ({@link blockWave}).
 * @module
 */
import type { MovieShot, MovieTimeline, ScreenPointer } from '../lib/api';

/**
 * The lanes of sound the Screen draws under the picture, top to bottom. The last, a shot's own
 * sound where it has no separated stems, is drawn only where the movie has some.
 */
export const SOUND_LANES = [
  { id: 'dialogue', name: 'Dialogue' },
  { id: 'effects', name: 'Effects' },
  { id: 'music', name: 'Music' },
  { id: 'footage', name: 'Sound' },
] as const;

/** One lane of sound, by identifier. */
export type SoundLaneId = (typeof SOUND_LANES)[number]['id'];

/** How far into a frame a time is taken to be in it, in frames: what a sum of seconds may fall short by. */
const IN_FRAME = 1e-6;

/** One shot on the Picture lane, in seconds. */
export interface ShotBlock {
  /** The shot. */
  shot: MovieShot;
  /** Where it starts, in seconds. */
  from: number;
  /** Where it ends, in seconds. */
  to: number;
  /** How long it dissolves in from the shot before, in seconds; 0 for a cut. */
  dissolve: number;
}

/** One stretch of sound on its lane, in seconds. */
export interface SoundBlock {
  /** A key of its own among the lane's blocks. */
  key: string;
  /** Where it starts, in seconds. */
  from: number;
  /** Where it ends, in seconds. */
  to: number;
  /** The shot it belongs to, or `null` for one under many. */
  shot: string | null;
  /** The bars of its own sound, from 0 to 100, or `null` where it is drawn from the mix. */
  bars: readonly number[] | null;
}

/** What a stretch of sound draws: bars, and the part of them under the stretch, as shares from 0 to 1. */
export interface BlockWave {
  /** The bars. */
  bars: readonly number[];
  /** Where the part starts. */
  from: number;
  /** Where it ends. */
  to: number;
}

/** One lane of sound with what is on it. */
export interface SoundLane {
  /** The lane. */
  id: SoundLaneId;
  /** Its name. */
  name: string;
  /** Whether it is silenced in the mix. */
  muted: boolean;
  /** Its stretches, in the order they play. */
  blocks: SoundBlock[];
}

/**
 * Lays out the Picture lane: each shot from its first frame to its last.
 *
 * @param timeline The movie's timeline.
 * @returns A block for each shot, in the order they play.
 */
export function pictureBlocks(timeline: MovieTimeline): ShotBlock[] {
  return timeline.shots.map((shot) => ({
    shot,
    from: shot.start / timeline.fps,
    to: (shot.start + shot.frames) / timeline.fps,
    dissolve: Math.min(shot.dissolve, shot.frames) / timeline.fps,
  }));
}

/**
 * Lays out the lanes of sound: Dialogue, Effects, and Music always, an empty one too, and a
 * shot's own sound where the movie has any.
 *
 * @param timeline The movie's timeline.
 * @returns The lanes, top to bottom.
 */
export function soundLanes(timeline: MovieTimeline): SoundLane[] {
  const lanes = SOUND_LANES.map(({ id, name }) => ({
    id,
    name,
    muted: timeline.lanes[id]?.muted === true,
    blocks: timeline.audio
      .filter((sound) => sound.lane === id)
      .sort((a, b) => a.start - b.start)
      .map((sound, index) => ({
        key: `${String(index)}:${String(sound.start)}`,
        from: sound.start / timeline.fps,
        to: (sound.start + sound.frames) / timeline.fps,
        shot: sound.shot,
        bars: sound.bars,
      })),
  }));
  return lanes.filter((lane) => lane.id !== 'footage' || lane.blocks.length > 0);
}

/**
 * What a stretch of sound draws: its own bars whole, else its part of the file's sound.
 *
 * @param block The stretch.
 * @param mix The bars of the file's sound, or `null` where none were kept.
 * @param seconds How long the movie runs, in seconds; more than 0.
 * @returns The wave, or `null` where there is nothing to draw.
 */
export function blockWave(block: SoundBlock, mix: readonly number[] | null, seconds: number): BlockWave | null {
  if (block.bars !== null) {
    return { bars: block.bars, from: 0, to: 1 };
  }
  const from = Math.min(1, block.from / seconds);
  const to = Math.min(1, block.to / seconds);
  return mix === null || to <= from ? null : { bars: mix, from, to };
}

/**
 * The shot on screen at a time: the one whose frames hold it. A time exactly on a cut belongs to
 * the shot after the cut, and the time at the movie's end to its last shot.
 *
 * @param timeline The movie's timeline.
 * @param time The time, in seconds.
 * @returns The shot, or `null` for a time before the first shot, in a gap between two, or past
 * the last one.
 */
export function shotAt(timeline: MovieTimeline, time: number): MovieShot | null {
  const frame = time * timeline.fps + IN_FRAME;
  let found: MovieShot | null = null;
  for (const shot of timeline.shots) {
    if (shot.start > frame) {
      break;
    }
    found = shot;
  }
  if (found === null) {
    return null;
  }
  const last = timeline.shots.at(-1);
  const end = found.start + found.frames;
  return frame < end || (found === last && time <= timeline.seconds) ? found : null;
}

/**
 * The time a shot is played from: half a frame into its first frame.
 *
 * @param timeline The movie's timeline.
 * @param shot The shot.
 * @returns The time, in seconds.
 */
export function shotStart(timeline: MovieTimeline, shot: MovieShot): number {
  return (shot.start + 0.5) / timeline.fps;
}

/**
 * The shot one step from another, for the arrow keys.
 *
 * @param timeline The movie's timeline.
 * @param from The shot stepped from, or `null` to step from the time alone.
 * @param time The time the step is taken at, in seconds, where no shot is stepped from.
 * @param by `1` for the next shot, `-1` for the one before.
 * @returns The shot, or `null` where there is none that way.
 */
export function stepShot(timeline: MovieTimeline, from: MovieShot | null, time: number, by: 1 | -1): MovieShot | null {
  const { shots } = timeline;
  if (from !== null) {
    return shots[shots.indexOf(from) + by] ?? null;
  }
  const frame = time * timeline.fps + IN_FRAME;
  // Between shots, the next is the first after the time, and the one before the last before it.
  return by === 1
    ? (shots.find((shot) => shot.start > frame) ?? null)
    : (shots.findLast((shot) => shot.start + shot.frames <= frame) ?? null);
}

/**
 * The shot a newer timeline of the same edit made again: the first whose takes, or whose take in
 * the movie, differ from that shot's in the timeline before, which is where the Screen opens when
 * the newer one arrives. A shot the earlier timeline does not hold is a new shot, not a new take,
 * and is passed over.
 *
 * @param before The timeline shown before, or `null` where there was none.
 * @param after The newer timeline.
 * @returns The shot, or `null` where no shot got a new take (or the two are different edits).
 */
export function retakenShot(before: MovieTimeline | null, after: MovieTimeline): MovieShot | null {
  if (before?.edit !== after.edit) {
    return null;
  }
  return (
    after.shots.find((shot) => {
      const was = before.shots.find((one) => one.id === shot.id);
      return was !== undefined && (was.takes.length !== shot.takes.length || was.active !== shot.active);
    }) ?? null
  );
}

/**
 * Where the person is in a movie, as the chip shows it and a message says it.
 *
 * The time and the shot always agree: the shot is the one under the playhead, as the editor's
 * `at` finds it, so the agent reaches the same shot by either, and a shot pressed is the one
 * named only once the player stands in it (a file shorter than its timeline may not reach it).
 * The time, rounded to a tenth, is kept inside that shot where rounding would carry it over a
 * cut or past the movie's end.
 *
 * @param timeline The movie's timeline.
 * @param time The playhead's time, in seconds.
 * @returns The pointer, its time to a tenth of a second.
 */
export function pointerAt(timeline: MovieTimeline, time: number): ScreenPointer {
  const now = Math.min(Math.max(0, time), timeline.seconds);
  const under = shotAt(timeline, now);
  let at = Math.round(now * 10) / 10;
  if (under !== null && shotAt(timeline, at) !== under) {
    const first = Math.ceil((under.start / timeline.fps) * 10 - IN_FRAME) / 10;
    const end = Math.min(under.start + under.frames, timeline.seconds * timeline.fps);
    const last = Math.floor((end / timeline.fps) * 10 - IN_FRAME) / 10;
    at = first <= last ? Math.min(Math.max(at, first), last) : at;
  }
  return { timeline: timeline.edit, at, shot: under?.id ?? null };
}
