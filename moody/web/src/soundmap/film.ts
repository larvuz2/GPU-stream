/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */


/**
 * Puts what happens at a moment on a frame of a film, as the machine's `bake` does.
 *
 * A film has no picture at second 2.007. Read at its frames' own seconds, a drum there shows on the
 * next of them, up to a frame late and already fading, while a cue set at 2 has let go one frame
 * before. So where a picture is drawn by the frame, one being at second 0:
 *
 * - Every hit, of the mix and of the stems, is at `near(t) = floor(t fps + 0.5) / fps`, with its
 *   strength, before hits are thinned for a calm picture, so that what is thinned is what is shown.
 * - A cue with an onset of the mix within half a frame first takes the second of the nearest such
 *   onset, the earlier of two as near, and then goes to its frame too.
 * - `since:name` with an `over` no longer than a frame is 1 from the cue's frame on, a step.
 * - `beat` and `bar` start over on the frame nearest to where they do ({@link countOn}).
 *
 * A hit is thus seen up to half a frame before it is heard or after, and channels, `lfo`, and `time`
 * are read at the frame's own second. Halves go to the later frame, and a hair is added so that a
 * rounding does not send them to the other.
 * @module
 */
import { cuesNamed, type Control, type Cue, type Hit } from './control';
import { HAIR, readerOf, type Reader } from './mapper';

/** A track as the frames of a film read it. */
export interface Film {
  readonly reader: Reader;
  /** The second each cue of the track is shown at, in the track's order. */
  readonly shown: readonly number[];
}

/**
 * Finds the second a cue is meant at.
 *
 * @param at Where it was set.
 * @param onsets The onsets of the mix.
 * @param reach How far an onset may be from it, in seconds.
 * @returns The second of the nearest onset in reach, or `at`.
 */
function settled(at: number, onsets: readonly Hit[], reach: number): number {
  let nearest = at;
  let least = Infinity;
  for (const [second] of onsets) {
    const gap = Math.abs(second - at);
    if (gap < least && gap <= reach + HAIR) {
      [nearest, least] = [second, gap];
    }
  }
  return nearest;
}

/**
 * Reads a track for a film.
 *
 * @param control The track.
 * @param fps Frames a second.
 * @returns The track with its hits and cues on the film's frames.
 */
export function filmOf(control: Control, fps: number): Film {
  const plain = readerOf(control);
  const near = (at: number): number => Math.floor(at * fps + 0.5 + HAIR) / fps;
  const cues = control.track.cues.map((cue): Cue => ({ ...cue, at: near(settled(cue.at, control.hits('onset') ?? [], 0.5 / fps)) }));
  const moved = new Map<readonly Hit[], readonly Hit[]>();
  const reader: Reader = {
    ...plain,
    frame: 1 / fps,
    cues: (name) => cuesNamed(cues, name),
    hits: (address) => {
      if (address.startsWith('hit:')) {
        return cuesNamed(cues, address.slice(4));
      }
      const hits = plain.hits(address);
      if (hits === null) {
        return null;
      }
      const held = moved.get(hits) ?? hits.map(([at, strength]): Hit => [near(at), strength]);
      moved.set(hits, held);
      return held;
    },
  };
  return { reader, shown: cues.map((cue) => cue.at) };
}
