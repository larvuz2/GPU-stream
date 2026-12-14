/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A player's clock as the timelines on the Screen follow it (`VersionsScreen.tsx`,
 * `MovieScreen.tsx`), and the way they write a time.
 *
 * A timeline only follows the studio's player: it reads the clock when the player reports that
 * it moved, started, or stopped, and the stylesheet moves the playhead between two readings, so
 * no script runs per frame while a file plays.
 * @module
 */
import { useEffect, useState } from 'react';

/**
 * Writes a time in a video.
 *
 * @param seconds The time; a negative one reads as zero.
 * @returns Text such as `0:03.4`, with the tenth only where there is one.
 */
export function stamp(seconds: number): string {
  const tenths = Math.max(0, Math.round(seconds * 10));
  const minutes = Math.floor(tenths / 600);
  const rest = tenths - minutes * 600;
  const whole = `${minutes}:${String(Math.floor(rest / 10)).padStart(2, '0')}`;
  return rest % 10 === 0 ? whole : `${whole}.${rest % 10}`;
}

/**
 * Writes a time in a video always to its tenth, for a readout whose width must not jump as it runs.
 *
 * @param seconds The time; a negative one reads as zero.
 * @returns Text such as `0:43.0`.
 */
export function timecode(seconds: number): string {
  const written = stamp(seconds);
  return written.includes('.') ? written : `${written}.0`;
}

/** The events of a player after which its clock is read again. */
const CLOCK_EVENTS = [
  'timeupdate',
  'seeking',
  'seeked',
  'loadedmetadata',
  'durationchange',
  'ratechange',
  'play',
  'pause',
  'ended',
] as const;

/** A reading of a player's clock. */
export interface Clock {
  /** Where the player is, in seconds. */
  time: number;
  /** How long its file runs, in seconds; 0 until the file says. */
  length: number;
  /** Whether it is playing. */
  playing: boolean;
  /** How fast it plays, as a share of the file's own speed. */
  rate: number;
}

/** The clock of a player that has reported nothing yet. */
const AT_REST: Clock = { time: 0, length: 0, playing: false, rate: 1 };

/**
 * Follows a player's clock.
 *
 * The clock is read when the player reports that it moved, started, or stopped
 * ({@link CLOCK_EVENTS}), a few times a second while it plays, and never in between: a reading
 * taken at every render would differ from the last one whenever the file is playing and so
 * render again without end. A reading belongs to the player it was taken from, so a new player
 * is at rest until it reports.
 *
 * @param player The element that plays, or `null` before there is one.
 * @returns The player's last reading.
 */
export function usePlayerClock(player: HTMLMediaElement | null): Clock {
  const [read, setRead] = useState<(Clock & { of: HTMLMediaElement }) | null>(null);
  useEffect(() => {
    if (player === null) {
      return;
    }
    const changed = (): void => {
      setRead({
        of: player,
        time: player.currentTime,
        length: Number.isFinite(player.duration) ? player.duration : 0,
        playing: !player.paused && !player.ended,
        rate: player.playbackRate,
      });
    };
    for (const name of CLOCK_EVENTS) {
      player.addEventListener(name, changed);
    }
    return () => {
      for (const name of CLOCK_EVENTS) {
        player.removeEventListener(name, changed);
      }
    };
  }, [player]);
  return read !== null && read.of === player ? read : AT_REST;
}
