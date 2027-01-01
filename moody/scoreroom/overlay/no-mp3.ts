/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Stands in for the program's MP3 writer, which is LGPL and left out of the build.
 *
 * The build aliases `@/audio/mp3` here, so neither the encoder nor its worker is bundled, and a
 * patch takes MP3 out of the choices (`patches/export-formats.patch`), so nothing asks for one.
 * The numbers are kept for the words that name them.
 * @module
 */

/** The bit rate the program's own writer used, which some descriptions name. */
export const MP3_BITRATE_KBPS = 320;

/** The rate an MP3 would be written at, for the words that say it. */
export function mp3SampleRate(sampleRate: number): number {
  return sampleRate;
}

/** The bit rate an MP3 would be written at, for the words that say it. */
export function mp3BitrateKbps(): number {
  return MP3_BITRATE_KBPS;
}

/** Refuses: there is no MP3 writer in this build. */
export function encodeMp3(): Promise<never> {
  return Promise.reject(new Error('The Score Room writes WAV files only.'));
}

/** The encoder the program would load; there is none. */
export function loadMp3Encoder(): Promise<never> {
  return encodeMp3();
}
