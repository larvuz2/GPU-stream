/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The measurements the analyzer and the live ear share: what one moment of sound reads as.
 *
 * The analyzer (`analyzer.ts`, whose docblock is the written definition) asks a {@link Meter} about
 * every control frame of a finished piece; the live ear (`ear.ts`) asks it about the newest samples.
 * @module
 */
import { clamp01, levelOfRms } from './control';
import { Fft } from './fft';

/** The bands of a mix: their lower and upper edges in hertz. */
export const BANDS = { sub: [20, 60], bass: [60, 150], low: [150, 500], mid: [500, 2000], high: [2000, 6000], air: [6000, 16000] } as const;

/** The names of the bands, low to high. */
export const BAND_NAMES = ['sub', 'bass', 'low', 'mid', 'high', 'air'] as const;

/** What a mix reads as at one moment: every channel but `flux`, which needs the moment before. */
export interface Reading {
  level: number;
  peak: number;
  sub: number;
  bass: number;
  low: number;
  mid: number;
  high: number;
  air: number;
  /** `null` in silence, where the last value is held. */
  bright: number | null;
  /** `null` in silence, where the last value is held. */
  noise: number | null;
  /** `null` in silence, where the last value is held. */
  width: number | null;
}

/** The share of one transform bin that falls in a band. */
interface Share {
  readonly bin: number;
  readonly part: number;
}

/** How many bands the onset detector listens in, equal ratios from 30 Hz to 16 kHz. */
export const ONSET_BANDS = 24;
/** The level of a full-scale white noise's flatness when one window of it is read: e^-0.5772. */
const WHITE_FLATNESS = 0.5615;
/** The quietest power a bin is taken to have, -120 dB, so that an empty one has a logarithm. */
const LEAST_POWER = 1e-12;
/** Where the long window gives way to the short one, in hertz. */
const SPLIT_HZ = 500;

/**
 * The bins a band covers, each by the part of it inside: bin `k` spans `k - 0.5` to `k + 0.5` bins.
 *
 * @param low The band's lower edge in hertz.
 * @param high Its upper edge.
 * @param size The transform's length.
 * @param sampleRate Samples a second.
 * @returns The shares, without the bins at zero and at half the sample rate.
 */
function sharesOf(low: number, high: number, size: number, sampleRate: number): Share[] {
  const width = sampleRate / size;
  const shares: Share[] = [];
  for (let bin = 1; bin < size / 2; bin += 1) {
    const part = Math.min(high / width, bin + 0.5) - Math.max(low / width, bin - 0.5);
    if (part > 0) {
      shares.push({ bin, part: Math.min(1, part) });
    }
  }
  return shares;
}

/**
 * The edges of bands of equal ratio.
 *
 * @param low The lowest edge.
 * @param high The highest.
 * @param bands How many bands there are.
 * @returns One more edge than there are bands.
 */
export function bandEdges(low: number, high: number, bands: number): number[] {
  return Array.from({ length: bands + 1 }, (_, index) => low * (high / low) ** (index / bands));
}

/** One window length: its taper, its transform, and the powers it last read. */
class Window {
  /** The one-sided power of each bin, averaged over the two channels; a full-scale sine sums to 0.5. */
  readonly power: Float64Array;
  readonly #taper: Float64Array;
  readonly #fft: Fft;
  readonly #re: Float64Array;
  readonly #im: Float64Array;

  /**
   * Makes the window.
   *
   * @param size Its length in samples, a power of two.
   */
  constructor(size: number) {
    this.#fft = new Fft(size);
    this.#taper = Float64Array.from({ length: size }, (_, index) => 0.5 - 0.5 * Math.cos((2 * Math.PI * index) / size));
    this.#re = new Float64Array(size);
    this.#im = new Float64Array(size);
    this.power = new Float64Array(size / 2);
  }

  /**
   * Reads the powers of a stretch of sound, silence standing for what is outside it.
   *
   * @param left The left channel.
   * @param right The right channel.
   * @param start The stretch's first sample.
   */
  read(left: ArrayLike<number>, right: ArrayLike<number>, start: number): void {
    const { power } = this;
    const [re, im, taper] = [this.#re, this.#im, this.#taper];
    const size = taper.length;
    for (let index = 0; index < size; index += 1) {
      const weight = taper[index] ?? 0;
      re[index] = weight * (left[start + index] ?? 0);
      im[index] = weight * (right[start + index] ?? 0);
    }
    this.#fft.run(re, im);
    // The squares of a Hann taper of this length sum to three eighths of it.
    const scale = 1 / (2 * size * 0.375 * size);
    for (let bin = 1; bin < size / 2; bin += 1) {
      power[bin] = scale * ((re[bin] ?? 0) ** 2 + (im[bin] ?? 0) ** 2 + (re[size - bin] ?? 0) ** 2 + (im[size - bin] ?? 0) ** 2);
    }
  }

  /**
   * The amplitude of a band in what was last read.
   *
   * @param shares The band's bins.
   * @returns The RMS of the sound inside the band.
   */
  rms(shares: readonly Share[]): number {
    let sum = 0;
    for (const { bin, part } of shares) {
      sum += part * (this.power[bin] ?? 0);
    }
    return Math.sqrt(sum);
  }
}

/** Reads the channels of a stereo sound at a moment, for one sample rate. */
export class Meter {
  /** Samples in the long window, which reads below 500 Hz. */
  readonly longSize: number;
  /** Samples in the short window, which reads from 500 Hz up. */
  readonly shortSize: number;
  /** Samples in the onset detector's window. */
  readonly onsetSize: number;
  /** Samples in the 20 ms window of `level` and `width`. */
  readonly levelSize: number;
  readonly #sampleRate: number;
  readonly #light: boolean;
  readonly #long: Window;
  readonly #short: Window;
  readonly #onset: Window;
  readonly #bands: readonly (readonly Share[])[];
  readonly #onsetShares: readonly (readonly Share[])[];
  #spectrumBands: readonly { readonly window: Window; readonly shares: readonly Share[] }[] = [];

  /**
   * Makes the windows and the tables of bands.
   *
   * @param sampleRate Samples a second.
   * @param light Whether the low bands are read from the short window too, which costs a third as much
   *   and tells `sub`, `bass`, and `low` apart only roughly.
   */
  constructor(sampleRate: number, light = false) {
    this.#sampleRate = sampleRate;
    this.#light = light;
    this.longSize = 2 ** Math.round(Math.log2(0.085 * sampleRate));
    this.shortSize = this.longSize / 4;
    this.onsetSize = this.longSize / 2;
    this.levelSize = Math.floor(0.02 * sampleRate + 0.5);
    this.#long = new Window(this.longSize);
    this.#short = new Window(this.shortSize);
    this.#onset = new Window(this.onsetSize);
    this.#bands = BAND_NAMES.map((name) => sharesOf(BANDS[name][0], BANDS[name][1], !light && (name === 'sub' || name === 'bass' || name === 'low') ? this.longSize : this.shortSize, sampleRate));
    const edges = bandEdges(30, 16000, ONSET_BANDS);
    this.#onsetShares = Array.from({ length: ONSET_BANDS }, (_, band) => sharesOf(edges[band] ?? 0, edges[band + 1] ?? 0, this.onsetSize, sampleRate));
  }

  /**
   * Reads a moment.
   *
   * @param left The left channel.
   * @param right The right channel, the left again for a mono sound.
   * @param center The sample the moment is at.
   * @param since The sample of the moment before, after which the peak is looked for.
   * @param until The last sample the peak is looked for at.
   * @param newest One past the last sample there is yet, which no spectrum's window goes past: where
   *   the sound is still coming, each is read as late as it can be.
   * @returns What the sound reads as.
   */
  read(left: ArrayLike<number>, right: ArrayLike<number>, center: number, since: number, until: number, newest = Infinity): Reading {
    let energy = 0;
    let side = 0;
    const start = center - Math.floor(this.levelSize / 2);
    for (let index = Math.max(0, start); index < Math.min(left.length, start + this.levelSize); index += 1) {
      const l = left[index] ?? 0;
      const r = right[index] ?? 0;
      energy += (l * l + r * r) / 2;
      side += ((l - r) / 2) ** 2;
    }
    let peak = 0;
    for (let index = Math.max(0, since + 1); index <= Math.min(left.length - 1, until); index += 1) {
      peak = Math.max(peak, Math.abs(left[index] ?? 0), Math.abs(right[index] ?? 0));
    }
    if (!this.#light) {
      this.#long.read(left, right, Math.min(center - (3 * this.longSize) / 4, newest - this.longSize));
    }
    this.#short.read(left, right, Math.min(center - this.shortSize / 2, newest - this.shortSize));
    const band = (index: number): number => levelOfRms((index < 3 && !this.#light ? this.#long : this.#short).rms(this.#bands[index] ?? []));
    const level = levelOfRms(Math.sqrt(energy / this.levelSize));
    const [bright, noise] = level > 0 ? this.#color() : [null, null];
    return {
      level,
      peak: levelOfRms(peak),
      sub: band(0),
      bass: band(1),
      low: band(2),
      mid: band(3),
      high: band(4),
      air: band(5),
      bright,
      noise,
      width: level > 0 ? side / energy : null,
    };
  }

  /**
   * Reads the centroid and the flatness of the short window, over its bins from 100 Hz to 16 kHz.
   *
   * @returns Both, mapped to 0 to 1.
   */
  #color(): [bright: number, noise: number] {
    const width = this.#sampleRate / this.shortSize;
    const last = Math.min(this.shortSize / 2 - 1, Math.floor(16000 / width));
    let weighted = 0;
    let amplitude = 0;
    let logs = 0;
    let sum = 0;
    let count = 0;
    for (let bin = Math.ceil(100 / width); bin <= last; bin += 1) {
      const power = (this.#short.power[bin] ?? 0) + LEAST_POWER;
      weighted += bin * width * Math.sqrt(power);
      amplitude += Math.sqrt(power);
      logs += Math.log(power);
      sum += power;
      count += 1;
    }
    const flatness = Math.exp(logs / count) / (sum / count);
    return [clamp01(Math.log10(weighted / amplitude / 100) / 2), clamp01(1 + Math.log10(flatness / WHITE_FLATNESS) / 3)];
  }

  /**
   * Chooses the bands {@link Meter.spectrum} writes.
   *
   * A band whose upper edge is at or below 500 Hz is read from the long window, and the others from
   * the short one.
   *
   * @param bands How many there are.
   * @param low The lowest edge in hertz.
   * @param high The highest.
   */
  setSpectrum(bands: number, low: number, high: number): void {
    const edges = bandEdges(low, high, bands);
    this.#spectrumBands = Array.from({ length: bands }, (_, band) => {
      const window = (edges[band + 1] ?? 0) <= SPLIT_HZ && !this.#light ? this.#long : this.#short;
      const size = window === this.#long ? this.longSize : this.shortSize;
      return { window, shares: sharesOf(edges[band] ?? 0, edges[band + 1] ?? 0, size, this.#sampleRate) };
    });
  }

  /**
   * Writes the spectrum of the moment {@link Meter.read} last read.
   *
   * @param into One value a band, on the decibel scale of the channels.
   * @param offset Where its first band goes.
   */
  spectrum(into: Float32Array, offset = 0): void {
    for (const [band, { window, shares }] of this.#spectrumBands.entries()) {
      into[offset + band] = levelOfRms(window.rms(shares));
    }
  }

  /**
   * Reads the amplitudes the onset detector compares.
   *
   * @param left The left channel.
   * @param right The right channel.
   * @param center The sample the moment is at.
   * @param into One amplitude a band.
   * @param offset Where the first goes.
   */
  onsetBands(left: ArrayLike<number>, right: ArrayLike<number>, center: number, into: Float64Array, offset: number): void {
    this.#onset.read(left, right, center - this.onsetSize / 2);
    for (const [band, shares] of this.#onsetShares.entries()) {
      into[offset + band] = this.#onset.rms(shares);
    }
  }
}
