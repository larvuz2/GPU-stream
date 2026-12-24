/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The arithmetic of a track: how loud each part is, where its markers stand, and how finely its
 * parts are decoded.
 *
 * A solo wins over a mute, as on a mixing desk: while any part is soloed, the soloed ones are heard
 * and no other. A volume only turns a part down, so the parts together never come out louder than
 * the mix they were taken from.
 *
 * Markers are labels under the waveform, each beginning at its moment. Two that would overlap go on
 * rows of their own, and one near the end is moved back so that it ends inside the card; its line
 * stays at its moment. The labels are set in a monospaced face, so their widths are known without
 * measuring them.
 *
 * Decoded sound is heavy: a stereo part takes 21 MB a minute at a disc's rate. Parts that would
 * take more than {@link MEMORY} together are decoded at a lower rate, since a phone's browser ends
 * a page that takes too much; what is downloaded is the file itself, at its own.
 * @module
 */

/** How one part is set. */
export interface Level {
  /** Whether it is silenced. */
  muted: boolean;
  /** Whether it is heard alone, with any other soloed part. */
  solo: boolean;
  /** Its volume, 0 to 100. */
  volume: number;
}

/** How a part is set until the person touches it. */
export const OPENED: Level = { muted: false, solo: false, volume: 100 };

/**
 * Whether a part is as it opened.
 *
 * @param level How it is set.
 * @returns `true` where nothing about it was changed.
 */
export function isOpened(level: Level): boolean {
  return !level.muted && !level.solo && level.volume === OPENED.volume;
}

/**
 * Says how much of each part is heard.
 *
 * The volume is squared, so that a slider halfway sounds about half as loud.
 *
 * @param levels How the parts are set.
 * @returns One gain per part, 0 to 1.
 */
export function gainsOf(levels: readonly Level[]): number[] {
  const soloed = levels.some((level) => level.solo);
  return levels.map((level) => ((soloed ? level.solo : !level.muted) ? (level.volume / 100) ** 2 : 0));
}

/** A named moment of a track. */
export interface Marker {
  /** What happens there. */
  name: string;
  /** When, in seconds. */
  at: number;
}

/** A marker laid out under a waveform. */
export interface PlacedMarker extends Marker {
  /** Where its moment is, as a share of the waveform. */
  share: number;
  /** Where its label begins, in CSS pixels. */
  left: number;
  /** How wide its label is, in CSS pixels. */
  width: number;
  /** Which row its label is on, the first being 0. */
  row: number;
}

/** The width of one letter of a marker's label, and of the frame around the words, in CSS pixels (`track.css`). */
const LETTER = 6.65;
const FRAME = 14;

/** The space kept between two labels on a row, in CSS pixels. */
const APART = 4;

/**
 * Lays a track's markers out under its waveform.
 *
 * @param markers The markers, in any order.
 * @param length How long the track is, in seconds.
 * @param width How wide the waveform is, in CSS pixels.
 * @returns The markers that lie inside the track, in order of time. None before the width or the
 *   length is known.
 */
export function placeMarkers(markers: readonly Marker[], length: number, width: number): PlacedMarker[] {
  if (length <= 0 || width <= 0) {
    return [];
  }
  // Where the last label of each row ends.
  const ends: number[] = [];
  return markers
    .filter((marker) => marker.at >= 0 && marker.at < length)
    .toSorted((one, other) => one.at - other.at)
    .map((marker) => {
      const share = marker.at / length;
      const wide = Math.min(width, Math.ceil(marker.name.length * LETTER + FRAME));
      const left = Math.min(share * width, width - wide);
      const free = ends.findIndex((end) => end + APART <= left);
      const row = free < 0 ? ends.length : free;
      ends[row] = left + wide;
      return { ...marker, share, left, width: wide, row };
    });
}

/** How far an arrow key moves on the waveform, in seconds, and in a piece shorter than {@link SHORT}. */
const STEP = 5;
const SHORT_STEP = 1;
const SHORT = 30;

/**
 * Says how far an arrow key moves on a track's waveform.
 *
 * @param length How long the track is, in seconds.
 * @returns The step, in seconds.
 */
export function stepOf(length: number): number {
  return length < SHORT ? SHORT_STEP : STEP;
}

/** The most memory a track's decoded parts take, in bytes. */
export const MEMORY = 512 * 1024 * 1024;

/** The rates parts are decoded at, in samples a second, the finest that fits being taken. */
const RATES = [44_100, 32_000, 24_000, 16_000] as const;

/**
 * Chooses the rate a track's parts are decoded and played at.
 *
 * @param seconds How long the track is; 0 where it is not known.
 * @param parts How many parts it has, each taken as stereo.
 * @returns The rate, in samples a second.
 */
export function rateFor(seconds: number, parts: number): number {
  const lowest = RATES[RATES.length - 1] ?? 16_000;
  return RATES.find((rate) => seconds * parts * rate * 2 * Float32Array.BYTES_PER_ELEMENT <= MEMORY) ?? lowest;
}
