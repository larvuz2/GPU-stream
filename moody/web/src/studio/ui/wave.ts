/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A sound's waveform: its loudest samples, slice by slice, and the drawing of them.
 *
 * The file is fetched and decoded off the audio device (an offline context, which needs no gesture
 * and makes no sound). A sound is read once however often its address is signed afresh. Where it
 * cannot be decoded (a format this browser's decoder lacks, an address that does not allow the
 * read), there are no peaks: the picture of a sound is an aid, and playing it never waits on one.
 * @module
 */
import { useEffect, useState } from 'react';
import { fileAddress } from '../../lib/api';

/** The height a bar has where the waveform is not known or silent, as a share of the frame. */
export const FLAT = 0.08;

/** The rate a sound is decoded at to be drawn, in samples a second: half a disc's, for half its memory. */
const DRAWN_RATE = 22_050;

/** How many samples of a slice are looked at: enough to find its loudest, in a long piece as in a short one. */
const LOOKS = 1024;

/** The width of a bar and of the space after it, in CSS pixels. */
const BAR = 2;
const PITCH = 4;

/** What a sound's file says of it. */
export interface Wave {
  /** The loudest sample of each slice, 0 to 1, the loudest slice full. */
  peaks: readonly number[];
  /** How long it is, in seconds. */
  seconds: number;
}

/**
 * Writes a time as minutes and seconds.
 *
 * @param seconds The time.
 * @returns The time, such as `0:07`.
 */
export function clock(seconds: number): string {
  const whole = Number.isFinite(seconds) ? Math.max(0, Math.floor(seconds)) : 0;
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`;
}

/**
 * Finds the loudest sample of each slice of a sound, over all its channels.
 *
 * @param audio The decoded sound.
 * @param bars How many slices.
 * @returns One peak per slice, 0 to 1, scaled so the loudest is full.
 */
export function peaksOf(audio: AudioBuffer, bars: number): number[] {
  const channels = Array.from({ length: audio.numberOfChannels }, (_unused, channel) => audio.getChannelData(channel));
  const size = Math.max(1, audio.length / bars);
  const step = Math.max(1, Math.floor(size / LOOKS));
  const peaks = Array.from({ length: bars }, (_unused, bar) => {
    const end = Math.min(audio.length, Math.floor((bar + 1) * size));
    let peak = 0;
    for (const samples of channels) {
      for (let index = Math.floor(bar * size); index < end; index += step) {
        peak = Math.max(peak, Math.abs(samples[index] ?? 0));
      }
    }
    return peak;
  });
  const loudest = Math.max(...peaks, 0.0001);
  return peaks.map((peak) => peak / loudest);
}

/**
 * Draws fewer bars than there are peaks, each as loud as the loudest it stands for.
 *
 * @param peaks The peaks.
 * @param count How many bars.
 * @returns One height per bar, 0 to 1; no more bars than there are peaks.
 */
export function poolPeaks(peaks: readonly number[], count: number): number[] {
  const bars = Math.min(count, peaks.length);
  return Array.from({ length: bars }, (_unused, bar) =>
    Math.max(
      ...peaks.slice(
        Math.floor((bar * peaks.length) / bars),
        Math.max(Math.floor(((bar + 1) * peaks.length) / bars), Math.floor((bar * peaks.length) / bars) + 1),
      ),
    ),
  );
}

/** A waveform laid out for a width. */
export interface WaveDrawing {
  /** Its bars as an SVG path, in a frame 100 tall. */
  path: string;
  /** The width of the frame the path is drawn in. */
  width: number;
}

/**
 * Lays a waveform out for the width it is shown at, so its bars are the same on a phone and a desktop.
 *
 * @param peaks The peaks, or `null` for a flat line.
 * @param width The width, in CSS pixels.
 * @returns The bars.
 */
export function drawWave(peaks: readonly number[] | null, width: number): WaveDrawing {
  const count = Math.max(1, Math.floor((width + PITCH - BAR) / PITCH));
  const bars = peaks === null ? Array.from({ length: count }, () => 0) : poolPeaks(peaks, count);
  const path = bars
    .map((peak, bar) => {
      const height = Math.round(Math.max(FLAT, peak) * 1000) / 10;
      return `M${bar * PITCH} ${Math.round((100 - height) * 5) / 10}h${BAR}v${height}h-${BAR}z`;
    })
    .join('');
  return { path, width: bars.length * PITCH - (PITCH - BAR) };
}

/**
 * Reads a sound's waveform.
 *
 * @param source Where the sound is read from, or none while the caller holds it back.
 * @param bars How many slices it is read in.
 * @returns The waveform, or `null` until it is read and where it cannot be.
 */
export function useWave(source: string | undefined, bars: number): Wave | null {
  const [read, setRead] = useState<{ file: string; wave: Wave } | null>(null);
  const known = source !== undefined && read?.file === fileAddress(source);

  useEffect(() => {
    if (source === undefined || known) {
      return;
    }
    const leaving = new AbortController();
    void (async () => {
      try {
        const answer = await fetch(source, { signal: leaving.signal });
        const audio = await new OfflineAudioContext(1, 1, DRAWN_RATE).decodeAudioData(await answer.arrayBuffer());
        if (!leaving.signal.aborted) {
          setRead({ file: fileAddress(source), wave: { peaks: peaksOf(audio, bars), seconds: audio.duration } });
        }
      } catch {
        // The sound plays without its picture.
      }
    })();
    return () => {
      leaving.abort();
    };
  }, [source, bars, known]);

  return known ? read.wave : null;
}
