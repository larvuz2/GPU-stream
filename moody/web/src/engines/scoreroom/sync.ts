/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the film follows the music.
 *
 * The program's clock is the master: it is the audio the person hears, which cannot be bent
 * without being heard, while a film can run a few percent fast or slow unnoticed. The page asks
 * {@link follow} on every frame drawn and does what it answers.
 *
 * - **Stopped**, the film is paused on the music's place, so moving the playhead scrubs the film.
 * - **Playing**, a small drift is closed by the film's `playbackRate` (its sound keeps its pitch),
 *   and a large one, which a rate would take seconds to close, by a seek. A correction starts
 *   only past {@link DRIFT_START_SEC} and runs until the drift is under {@link DRIFT_STOP_SEC},
 *   and the rate moves in steps of {@link RATE_STEP}: a browser rebuilds its sound at every
 *   change of rate, and one changed on every frame falls behind.
 * - **Starting and seeking take time**, during which the music goes on, so a film that is running
 *   is sought that much ahead: {@link learnLead} keeps the time from what each seek came to.
 * - **At the film's end** the music stops too, unless it loops ({@link endOfFilm}).
 * @module
 */

/** The drift past which a correction by rate starts, in seconds. */
export const DRIFT_START_SEC = 0.02;
/** The drift under which a correction stops. */
export const DRIFT_STOP_SEC = 0.006;
/** The drift past which the film seeks instead. */
export const DRIFT_SEEK_SEC = 0.12;
/** The most the film's rate departs from 1 while correcting. */
export const RATE_LIMIT = 0.09;
/** The steps the film's rate moves in. */
export const RATE_STEP = 0.03;
/** The most a seek is aimed ahead, in seconds. */
export const LEAD_LIMIT_SEC = 0.4;
/** How far a paused film may stand from the music's place, about a frame. */
export const SCRUB_SEC = 1 / 60;

/** Where the music stands. */
export interface Music {
  /** Whether it runs. */
  playing: boolean;
  /** The playhead, in seconds. */
  positionSec: number;
}

/** Where the film stands. */
export interface Film {
  /** Its current time, in seconds. */
  timeSec: number;
  /** How long it runs. */
  durationSec: number;
  /** Whether it is paused. */
  paused: boolean;
  /** Whether a seek of it is under way, during which its time says nothing. */
  seeking: boolean;
}

/** What the page does to the film. */
export interface Step {
  /** Whether the film should run. */
  run: boolean;
  /** Where to seek it, or `null` to leave it. */
  seekSec: number | null;
  /** The rate it should play at. */
  rate: number;
  /** Whether a correction by rate is under way, handed back to the next call. */
  correcting: boolean;
}

/**
 * Says what to do with the film to have it with the music.
 *
 * @param music The master.
 * @param film The film.
 * @param correcting Whether the last step was correcting.
 * @param leadSec How far ahead a seek of a running film is aimed.
 * @returns The step.
 */
export function follow(music: Music, film: Film, correcting: boolean, leadSec = 0): Step {
  const target = Math.min(Math.max(music.positionSec, 0), film.durationSec);
  // Past the film's end there is nothing to run: it holds its last frame.
  const run = music.playing && music.positionSec < film.durationSec;
  const drift = film.timeSec - target;
  if (!run) {
    const off = !film.seeking && Math.abs(drift) > SCRUB_SEC;
    return { run, seekSec: off ? target : null, rate: 1, correcting: false };
  }
  if (film.seeking) {
    return { run, seekSec: null, rate: 1, correcting: false };
  }
  if (film.paused || Math.abs(drift) > DRIFT_SEEK_SEC) {
    const off = Math.abs(drift) > DRIFT_STOP_SEC;
    return { run, seekSec: off ? Math.min(target + leadSec, film.durationSec) : null, rate: 1, correcting: false };
  }
  const still = Math.abs(drift) > (correcting ? DRIFT_STOP_SEC : DRIFT_START_SEC);
  const steps = Math.max(1, Math.round(Math.min(RATE_LIMIT, Math.abs(drift) * 2) / RATE_STEP));
  const rate = still ? 1 - Math.sign(drift) * steps * RATE_STEP : 1;
  return { run, seekSec: null, rate, correcting: still };
}

/**
 * How far ahead to aim the next seek, from where the last one left the film.
 *
 * @param leadSec How far ahead the last was aimed.
 * @param driftSec How the film stood to the music once it ran again: film less music.
 * @returns The lead for the next.
 */
export function learnLead(leadSec: number, driftSec: number): number {
  return Math.min(LEAD_LIMIT_SEC, Math.max(0, leadSec - driftSec));
}

/**
 * Whether the music is to be stopped because the film, or the part asked to be played, ended.
 *
 * @param music The master.
 * @param endSec Where to stop: the film's end, or the end of the part asked for.
 * @param looping Whether the music loops, which the film's end does not stop.
 * @returns Whether to stop.
 */
export function endOfFilm(music: Music, endSec: number | null, looping: boolean): boolean {
  return music.playing && !looping && endSec !== null && music.positionSec >= endSec - 0.005;
}
