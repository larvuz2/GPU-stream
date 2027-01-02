/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The analyzer: turns finished sound into a control track, by one written definition that the
 * machine's Python twin follows too.
 *
 * ## The definition
 *
 * All arithmetic is in 64-bit floats; `round(x)` is `floor(x + 0.5)`, `log2` ties aside, and a value
 * asked for outside a sound or a curve is 0. `fs` is the sound's own sample rate (nothing is
 * resampled) and `S` its length in samples. A mono sound is its one channel twice; of more than two
 * channels the first two are read. `db(a) = clamp((20 log10(a) + 60) / 60, 0, 1)`, and `db(0) = 0`.
 *
 * **1. Frames.** There are `floor(S * rate / fs) + 1` control frames, and frame `i` is at sample
 * `c[i] = round(i * fs / rate)`.
 *
 * **2. Levels.** `W = round(0.02 * fs)`. Over the `W` samples from `c[i] - floor(W / 2)`:
 * `energy = sum (L^2 + R^2) / 2`, `level = db(sqrt(energy / W))`, and
 * `width = sum ((L - R) / 2)^2 / energy`. `peak` is `db` of the largest `|L|` or `|R|` at the samples
 * from `c[i-1] + 1` to `c[i]`; frame 0 starts at sample 0, and the last frame goes on to the end.
 *
 * **3. Spectra.** `long = 2^round(log2(0.085 * fs))` (4096 at 44.1 kHz and 48 kHz),
 * `short = long / 4`, `onset = long / 2`. A spectrum of `N` samples from `start` multiplies them by
 * `0.5 - 0.5 cos(2 pi n / N)`, takes the transform `Z` of `L + iR`, and gives bins 1 to `N/2 - 1` the
 * power `p[k] = (|Z[k]|^2 + |Z[N-k]|^2) / (2 N * 0.375 N)`, the mean of the two channels' one-sided
 * powers, which add up to the sound's mean square. A band from `a` to `b` hertz has the amplitude
 * `sqrt(sum p[k] * part)`, `part` being how much of `k - 0.5 .. k + 0.5` lies in
 * `a N / fs .. b N / fs`.
 *
 * - The long spectrum starts at `c[i] - 3 long / 4`, so it leads by a quarter of itself and no hit
 *   shows in the low bands before it is heard: `sub` 20-60 Hz, `bass` 60-150, `low` 150-500.
 * - The short spectrum is centered, from `c[i] - short / 2`: `mid` 500-2000 Hz, `high` 2000-6000,
 *   `air` 6000-16000. Each band is `db` of its amplitude.
 * - Over the short spectrum's bins from `ceil(100 short / fs)` to
 *   `min(short / 2 - 1, floor(16000 short / fs))`, with `q = p + 1e-12` and `f = k fs / short`:
 *   `bright = clamp(log10(C / 100) / 2, 0, 1)` where `C = sum(f sqrt q) / sum(sqrt q)`, and
 *   `noise = clamp(1 + log10(F / 0.5615) / 3, 0, 1)` where `F = exp(mean(ln q)) / mean(q)`, so white
 *   noise reads about 1 and a pure tone 0.
 * - Where `level` is 0, `bright`, `noise`, and `width` hold the frame before; frames before the first
 *   sound take the first value there is, and a silent piece has 0.
 * - The **spectrum** has `bands` equal ratios from 40 Hz to 16 kHz, edge `j` at
 *   `40 * 400^(j / bands)`; a band whose upper edge is at most 500 Hz is read from the long spectrum,
 *   and the others from the short one, each as `db`.
 *
 * **4. Hits.** `hop = round(fs / 100)`, and there are `floor(S / hop) + 1` hops. At hop `n` an onset
 * spectrum centered on sample `n * hop` gives the amplitudes `A[n][b]` of 24 equal ratios from 30 Hz
 * to 16 kHz. With `top` the largest of them all, `K = ln(1 + 100 A / top) / ln 101`; where `top` is
 * below 1e-4 every curve is 0. A curve over bands `from` up to but not including `to` is
 * `mean(max(0, K[n][b] - K[n-2][b]))`: **all** 0-24, **low** 0-6, **body** 7-10, **crack** 16-21,
 * **top** 21-24.
 *
 * - A hop is *picked* from a curve at a rise `r`, going forward, where its value is at least `r`, is
 *   above the 3 values before it and not below the 3 after, is at least `r` more than the median of
 *   the 21 values around it (fewer at the ends), and the last pick is at least 5 hops back.
 * - `gain(run, n) = sqrt(sum max(0, A[m][b]^2 - A[n-2][b]^2))` over the run's bands, with
 *   `m = min(n + 1, last hop)`.
 * - **onset**: picks of *all* at 0.035. **kick**: picks of *low* at 0.15 where
 *   `gain(low) >= 0.4 gain(all)`. **snare**: picks of *crack* at 0.2 where the largest of *body* from
 *   2 hops before to 2 after is at least 0.1, `gain(body) >= gain(top)`, and
 *   `gain(body) + gain(top) >= 0.3 gain(low)`: on the scale of `K` the little body of a hat, or of a
 *   kick's beater, passes for a snare's. **hat**: picks of *top* at 0.08 with no snare pick within 5
 *   hops.
 * - The hit's second: `step = round(fs / 1000)`, and `e[j]` sums over each step's samples the squares
 *   of `x[s] - x[s-1]` in both channels, `j` up to `floor(length / step)`, so that the fall to silence
 *   at the sound's end is in it. Around `floor((n - 1) * hop / step)`, the step `j` of the 51
 *   within 25 of it (inside the sound) with the largest
 *   `sum e[j..j+4] - sum e[j-5..j-1]` is the hit, the first of equals, at `j * step / fs`.
 * - Its strength, by its own kind's run (onset *all*, kick *low*, snare *crack*, hat *top*) against
 *   the largest gain picked: `max(0.05, 1 + 20 log10(gain / largest) / 40)`. A hit less than 50 ms
 *   after the last one kept is dropped, and so is one where the sound breaks off, which clicks as a
 *   hit does: where the squares of the samples from 5 to 24 steps after it sum to under a hundredth
 *   of those from 25 to 6 steps before.
 * - **flux** at a frame is the largest of *all* at the hops in `c[i-1] + 1 .. c[i]`, or at the last
 *   hop at or before `c[i]` where there is none, over `max(0.02, P)`, clamped to 1; `P` is the curve's
 *   99th percentile, item `ceil(0.99 n) - 1` of its `n` sorted values.
 *
 * **5. Pulse** (`pulse.ts`). `h = hop / fs` seconds. From `E = all + low`:
 * `U[n] = max(0, E[n] - mean(E[n-20..n+20]))` (fewer at the ends), then
 * `V[n] = 0.25 U[n-1] + 0.5 U[n] + 0.25 U[n+1]`. There is no pulse under 4 onsets, or where the
 * piece has fewer hops than 4 beats of 1.2 s less two: `hops < 2 * 1.2 / h`.
 *
 * - `like[l] = (sum V[n] V[n+l] / (len - l)) / mean(V^2)` for `l` up to
 *   `min(ceil(4.8 / h), floor(0.75 len))`, read between lags on a straight line and held past its end.
 *   `agree(T)` is the mean of `like` at `k T / h`, `k` from 1 to 4, as far as those lie in it.
 * - Candidates go from 50 BPM by ratios of 1.005 while at most 220. Each scores
 *   `exp(-0.5 (log2(bpm / 120) / 0.9)^2) * (agree(T) - 0.3 like(T / 2h))`; the largest, the first of
 *   equals, is `T`.
 * - It is narrowed on the onsets `(t, s)`: of the rates `1/T + j d`, with `d = 1 / (8 max(span, 1))`
 *   (`span` from the first onset to the last) and `|j| <= ceil(0.02 / T / d)`, the one with the largest
 *   `sum over m in {1, 2, 4} of |sum s exp(2 pi i m rate t)|`.
 * - `confidence = clamp(agree(T), 0, 1)`, and below 0.25 there is no pulse.
 * - The phase is the one of `j T / J`, `J = ceil(T / h)`, with the largest sum of `V` at positions
 *   `(phase + k T) / h + 1` below `len`. Then three times: the onsets within
 *   `min(0.12 T, 0.05 s)` of a beat are fitted with `t = phase + k T` by least squares weighted by
 *   strength (left as it is under 3 onsets). The first beat is `phase - floor((phase + 0.001) / T) T`,
 *   and beats go on to the end, a first one below 0 written as 0.
 * - A piece that breathes is followed instead: scores `Q[n] = V[n] / std(V) + max(0, max over b of
 *   Q[n-b] - 100 ln(b h / T)^2)` for `b` from `max(1, floor(T / 2h))` to `ceil(2 T / h)`, traced back
 *   from the largest of the last `ceil(T / h)` hops, a beat at hop `n` being at `(n - 1) h`. These
 *   replace the grid where the mean of the largest `V` within 2 hops of each (`round`ed) beat is over
 *   1.25 times the grid's, and the tempo is then their mean rate.
 * - There is no pulse where under 0.4 of the beats between the first onset and the last (50 ms more at
 *   each end) have an onset within 50 ms.
 * - `meter` is 4, which nothing here measures. Each beat with a kick within 50 ms adds its strength to
 *   its number modulo 4; the bar starts on the largest, if over 1.25 times that of beat 0, and else on
 *   beat 0. `offset` is that beat's second.
 *
 * ## What to expect of it
 *
 * Hits that start sharply are placed within a few milliseconds. A tempo may come out at half or at
 * double what a musician would say (a rock beat at 70 reads as 140), and the bar is a guess from
 * the kicks, so a piece whose tempo is known should be given it ({@link AnalyzeOptions.tempo}). A
 * piece whose tempo moves by a tenth over its length is followed; one that moves by a fifth has none.
 * Kick, snare, and hat are told apart by where the energy is, so a bass note may read as a kick, and a
 * kick with a hard beater as a hat too: a drum stem tells better than a mix. Against the Python twin, on the recipes of `fixtures/`, the
 * channels agree within 0.002, hits within 1 ms and 0.01 of strength, and the tempo within 0.01 BPM.
 * @module
 */
import {
  CHANNEL_NAMES,
  CONTROL_FORMAT,
  CONTROL_RATE,
  encodeChannel,
  toBase64,
  type Channel,
  type ChannelName,
  type ControlTrack,
  type Cue,
  type EventName,
  type Hit,
  type Spectrum,
  type StemTrack,
  type Tempo,
} from './control';
import { BAND_NAMES, Meter, ONSET_BANDS, type Reading } from './meter';
import { findPulse } from './pulse';

/** Samples of sound, one list a channel. */
export type Samples = ArrayLike<number>;

/** What may be asked of the analyzer. */
export interface AnalyzeOptions {
  /** What the piece is called. */
  readonly title?: string;
  /** Control frames a second, 60 when left out. */
  readonly rate?: number;
  /** Bands of the spectrum, 32 when left out, or 0 for a track without one. */
  readonly spectrum?: number;
  /** Named moments to carry into the track. */
  readonly cues?: readonly Cue[];
  /** The pulse where it is known (a piece composed to a tempo), in place of looking for it; `null` for none. */
  readonly tempo?: Tempo | null;
  /** The piece's stems, each its channels at the same sample rate, by name. */
  readonly stems?: Readonly<Record<string, readonly Samples[]>>;
}

/** The onset detector's hops a second. */
const HOPS = 100;
/** How many hops back a hop is compared with. */
const LAG = 2;
/** How far below the loudest band a band still counts, as the factor inside the logarithm. */
export const COMPRESSION = 100;
/** The loudest band amplitude a piece must reach to be listened to for onsets: -80 dBFS. */
export const AUDIBLE = 1e-4;

/** The windows read between two chances for a page to do something else: a few milliseconds. */
const TURN = 64;

/** The onset detector's curves, one value a hop. */
interface Novelty {
  /** Mean rise over all the bands. */
  readonly all: Float64Array;
  /** Mean rise below 144 Hz. */
  readonly low: Float64Array;
  /** Mean rise from 187 Hz to 410 Hz. */
  readonly body: Float64Array;
  /** Mean rise from 1970 Hz to 7285 Hz. */
  readonly crack: Float64Array;
  /** Mean rise from 7285 Hz. */
  readonly top: Float64Array;
  /** The amplitude of each band at each hop, a hop's bands together. */
  readonly bands: Float64Array;
  /** Samples between hops. */
  readonly hop: number;
}

/** The runs of onset bands each curve of {@link Novelty} averages: the first band and the one after the last. */
export const RUNS = { all: [0, 24], low: [0, 6], body: [7, 10], crack: [16, 21], top: [21, 24] } as const;

/**
 * The stereo pair of a sound: a mono sound twice, and of more than two channels the first two.
 *
 * @param channels The channels.
 * @returns The left and the right.
 */
function pairOf(channels: readonly Samples[]): [Samples, Samples] {
  const left = channels[0] ?? [];
  return [left, channels[1] ?? left];
}

/**
 * Measures how the sound rises from hop to hop, giving way every so often.
 *
 * @param meter The meter for the sample rate.
 * @param left The left channel.
 * @param right The right channel.
 * @param sampleRate Samples a second.
 * @yields Nothing, after each stretch of work.
 * @returns The curves.
 */
function* noveltyOf(meter: Meter, left: Samples, right: Samples, sampleRate: number): Generator<undefined, Novelty> {
  const hop = Math.floor(sampleRate / HOPS + 0.5);
  const hops = Math.floor(left.length / hop) + 1;
  const bands = new Float64Array(hops * ONSET_BANDS);
  for (let index = 0; index < hops; index += 1) {
    meter.onsetBands(left, right, index * hop, bands, index * ONSET_BANDS);
    if (index % TURN === 0) {
      yield;
    }
  }
  const loudest = bands.reduce((most, value) => Math.max(most, value), 0);
  const curve = (): Float64Array => new Float64Array(hops);
  const out = { all: curve(), low: curve(), body: curve(), crack: curve(), top: curve(), bands, hop };
  if (loudest < AUDIBLE) {
    return out;
  }
  const scaled = bands.map((value) => Math.log1p((COMPRESSION * value) / loudest) / Math.log1p(COMPRESSION));
  for (let index = 0; index < hops; index += 1) {
    for (const name of ['all', 'low', 'body', 'crack', 'top'] as const) {
      const [from, to] = RUNS[name];
      let sum = 0;
      for (let band = from; band < to; band += 1) {
        sum += Math.max(0, (scaled[index * ONSET_BANDS + band] ?? 0) - (scaled[(index - LAG) * ONSET_BANDS + band] ?? 0));
      }
      out[name][index] = sum / (to - from);
    }
  }
  return out;
}

/** Hops either side a pick must be the largest of: 30 ms. */
const PICK_SPAN = 3;
/** Hops either side whose median a pick must rise above: 100 ms. */
const MEDIAN_SPAN = 10;
/** The fewest hops between two picks: 50 ms. */
const PICK_GAP = 5;

/**
 * The median of a list: the middle value, or the mean of the two middle ones.
 *
 * @param values The list.
 * @returns Its median, and 0 for none.
 */
function median(values: Iterable<number>): number {
  const sorted = Float64Array.from(values).sort();
  const middle = sorted.length >> 1;
  const upper = sorted[middle] ?? 0;
  return sorted.length % 2 === 1 ? upper : ((sorted[middle - 1] ?? 0) + upper) / 2;
}

/**
 * Picks the hops where a curve jumps.
 *
 * @param curve The curve.
 * @param rise How far above the median around it a pick must be.
 * @returns The hops, in order.
 */
function pick(curve: Float64Array, rise: number): number[] {
  const picks: number[] = [];
  for (const [index, value] of curve.entries()) {
    if (value < rise || index - (picks.at(-1) ?? -PICK_GAP) < PICK_GAP) {
      continue;
    }
    const before = curve.subarray(Math.max(0, index - PICK_SPAN), index);
    const after = curve.subarray(index + 1, index + 1 + PICK_SPAN);
    if (before.some((other) => other >= value) || after.some((other) => other > value)) {
      continue;
    }
    if (value >= median(curve.subarray(Math.max(0, index - MEDIAN_SPAN), index + MEDIAN_SPAN + 1)) + rise) {
      picks.push(index);
    }
  }
  return picks;
}

/** The energy of the sound and of its slope in steps of one millisecond, which a hit's own moment is found in. */
interface Slope {
  /** The sum of squares of the differences between neighboring samples, a step. */
  readonly energy: Float64Array;
  /** The sum of squares of the samples themselves, a step. */
  readonly loud: Float64Array;
  /** Samples in a step. */
  readonly step: number;
}

/** Steps searched either side of a picked hop. */
const SEARCH_STEPS = 25;
/** Steps compared on each side of a candidate moment. */
const EDGE_STEPS = 5;

/**
 * Sums the energy of a sound and of its slope in steps of a millisecond, its end, where it falls to
 * silence, among them.
 *
 * @param left The left channel.
 * @param right The right channel.
 * @param sampleRate Samples a second.
 * @returns The steps.
 */
function slopeOf(left: Samples, right: Samples, sampleRate: number): Slope {
  const step = Math.floor(sampleRate / 1000 + 0.5);
  const energy = new Float64Array(Math.floor(left.length / step) + 1);
  const loud = new Float64Array(energy.length);
  for (let index = 0; index <= left.length; index += 1) {
    const [l, r] = [left[index] ?? 0, right[index] ?? 0];
    const at = Math.floor(index / step);
    energy[at] = (energy[at] ?? 0) + (l - (left[index - 1] ?? 0)) ** 2 + (r - (right[index - 1] ?? 0)) ** 2;
    loud[at] = (loud[at] ?? 0) + l * l + r * r;
  }
  return { energy, loud, step };
}

/** How many steps before and after a moment are compared for whether the sound breaks off there. */
const BREAK_STEPS = 25;
/** The share of the energy that is left where a sound breaks off. */
const BREAK_LEFT = 0.01;

/**
 * Whether a sound breaks off at a step, and does not strike.
 *
 * @param slope The sound's energies.
 * @param at The step.
 * @returns Whether what follows has under a hundredth of what was before.
 */
function breaksOff({ loud }: Slope, at: number): boolean {
  let [before, after] = [0, 0];
  for (let step = EDGE_STEPS; step < BREAK_STEPS; step += 1) {
    before += loud[at - 1 - step] ?? 0;
    after += loud[at + step] ?? 0;
  }
  return after < BREAK_LEFT * before;
}

/**
 * Finds the moment of a hit near a picked hop: the step before which the 5 ms hold the least, and
 * after which the 5 ms hold the most.
 *
 * @param slope The sound's slope.
 * @param center The sample the hop is at, less half the lag it is compared over.
 * @param sampleRate Samples a second.
 * @returns The second the hit starts at.
 */
function sharpen(slope: Slope, center: number, sampleRate: number): number {
  const { energy, step } = slope;
  const middle = Math.floor(center / step);
  let best = -Infinity;
  let found = middle;
  for (let at = Math.max(0, middle - SEARCH_STEPS); at <= Math.min(energy.length - 1, middle + SEARCH_STEPS); at += 1) {
    let edge = 0;
    for (let offset = 0; offset < EDGE_STEPS; offset += 1) {
      edge += (energy[at + offset] ?? 0) - (energy[at - 1 - offset] ?? 0);
    }
    if (edge > best) {
      best = edge;
      found = at;
    }
  }
  return (found * step) / sampleRate;
}

/** How far a curve must rise for each kind of event. */
export const RISES: Readonly<Record<EventName, number>> = { onset: 0.035, kick: 0.15, snare: 0.2, hat: 0.08 };
/** How much of a snare there must be in the body, which a hat has none of. */
export const SNARE_BODY = 0.1;
/** The share of a hit's amplitude that must be below 144 Hz for a kick, which a snare's is not. */
export const KICK_SHARE = 0.4;
/** The least of what a snare adds in its body and its top, against what it adds in the lows; a kick with a hard beater has less. */
const SNARE_OVER_LOW = 0.3;
/** The decibels below the strongest hit of its kind at which a hit's strength reaches its floor. */
export const STRENGTH_DB = 40;
/** The least strength a hit is given. */
export const LEAST_STRENGTH = 0.05;
/** The seconds within which two hits of a kind are one. */
const SAME_HIT_SEC = 0.05;

/**
 * How much sound a hit adds within a run of bands: the root of the sum of what each band's power
 * gains from two hops before the pick to one hop after it.
 *
 * @param novelty The curves.
 * @param name The run.
 * @param hop The pick.
 * @returns The amplitude.
 */
function gain(novelty: Novelty, name: keyof typeof RUNS, hop: number): number {
  const { bands } = novelty;
  const [from, to] = RUNS[name];
  const after = Math.min(bands.length / ONSET_BANDS - 1, hop + 1) * ONSET_BANDS;
  const before = (hop - LAG) * ONSET_BANDS;
  let sum = 0;
  for (let band = from; band < to; band += 1) {
    sum += Math.max(0, (bands[after + band] ?? 0) ** 2 - (bands[before + band] ?? 0) ** 2);
  }
  return Math.sqrt(sum);
}

/**
 * Whether what a hit adds is spread as a snare's is, and not as a hat's or a kick's.
 *
 * @param added Reads how much the hit adds within a run of bands.
 * @returns Whether its body outweighs its top, and the two are not lost beside its lows.
 */
export function isSnare(added: (name: 'body' | 'top' | 'low') => number): boolean {
  const [body, top] = [added('body'), added('top')];
  return body >= top && body + top >= SNARE_OVER_LOW * added('low');
}

/**
 * Finds the hits of a sound.
 *
 * @param novelty Its curves.
 * @param left The left channel.
 * @param right The right channel.
 * @param sampleRate Samples a second.
 * @returns The events of each kind.
 */
function eventsOf(novelty: Novelty, left: Samples, right: Samples, sampleRate: number): Record<EventName, Hit[]> {
  const slope = slopeOf(left, right, sampleRate);
  const near = (curve: Float64Array, hop: number): number => curve.subarray(Math.max(0, hop - LAG), hop + LAG + 1).reduce((most, value) => Math.max(most, value), 0);
  const hitsOf = (name: keyof typeof RUNS, hops: readonly number[]): Hit[] => {
    const gains = hops.map((hop) => gain(novelty, name, hop));
    const loudest = gains.reduce((most, value) => Math.max(most, value), 1e-9);
    const hits: Hit[] = [];
    for (const [index, hop] of hops.entries()) {
      const second = sharpen(slope, (hop - LAG / 2) * novelty.hop, sampleRate);
      if (second - (hits.at(-1)?.[0] ?? -1) >= SAME_HIT_SEC && !breaksOff(slope, Math.floor((second * sampleRate) / slope.step + 0.5))) {
        hits.push([second, Math.max(LEAST_STRENGTH, 1 + (20 * Math.log10(Math.max(1e-9, gains[index] ?? 0) / loudest)) / STRENGTH_DB)]);
      }
    }
    return hits;
  };
  const snares = pick(novelty.crack, RISES.snare).filter((hop) => near(novelty.body, hop) >= SNARE_BODY && isSnare((name) => gain(novelty, name, hop)));
  const hats = pick(novelty.top, RISES.hat).filter((hop) => !snares.some((snare) => Math.abs(snare - hop) <= PICK_GAP));
  const kicks = pick(novelty.low, RISES.kick).filter((hop) => gain(novelty, 'low', hop) >= KICK_SHARE * gain(novelty, 'all', hop));
  return { onset: hitsOf('all', pick(novelty.all, RISES.onset)), kick: hitsOf('low', kicks), snare: hitsOf('crack', snares), hat: hitsOf('top', hats) };
}

/** What is measured of one sound. */
interface Measured extends StemTrack {
  readonly novelty: Novelty;
  readonly hits: Readonly<Record<EventName, readonly Hit[]>>;
  readonly spectrum: Float32Array;
}

/** The least the flux is divided by, so that a piece with no change in it does not read as all change. */
export const LEAST_FLUX = 0.02;

/**
 * Lays the onset curve on the control frames.
 *
 * @param novelty The curves.
 * @param centers The sample of each frame.
 * @returns The `flux` channel.
 */
function fluxOf(novelty: Novelty, centers: Int32Array): Float32Array {
  const curve = novelty.all;
  const scale = Math.max(LEAST_FLUX, Float64Array.from(curve).sort()[Math.ceil(0.99 * curve.length) - 1] ?? 0);
  return Float32Array.from(centers, (center, index) => {
    const last = Math.floor(center / novelty.hop);
    const first = index === 0 ? 0 : Math.floor((centers[index - 1] ?? 0) / novelty.hop) + 1;
    let most = curve[last] ?? 0;
    for (let hop = first; hop < last; hop += 1) {
      most = Math.max(most, curve[hop] ?? 0);
    }
    return Math.min(1, most / scale);
  });
}

/**
 * Measures one sound, giving way every so often.
 *
 * @param channels Its channels.
 * @param sampleRate Samples a second.
 * @param rate Control frames a second.
 * @param bands Bands of the spectrum.
 * @yields Nothing, after each stretch of work.
 * @returns Its channels, its hits, and the curves the pulse is read from.
 */
function* measure(channels: readonly Samples[], sampleRate: number, rate: number, bands: number): Generator<undefined, Measured> {
  const [left, right] = pairOf(channels);
  const meter = new Meter(sampleRate);
  meter.setSpectrum(bands, SPECTRUM_LOW, SPECTRUM_HIGH);
  const centers = Int32Array.from({ length: Math.floor((left.length * rate) / sampleRate) + 1 }, (_, index) => Math.floor((index * sampleRate) / rate + 0.5));
  const spectrum = new Float32Array(centers.length * bands);
  const values = new Map<ChannelName, Float32Array>(CHANNEL_NAMES.map((name) => [name, new Float32Array(centers.length)]));
  const keep = (name: ChannelName, index: number, value: number): void => {
    const channel = values.get(name);
    if (channel !== undefined) {
      channel[index] = value;
    }
  };
  const held: Pick<Reading, (typeof HELD)[number]> = { bright: null, noise: null, width: null };
  for (const [index, center] of centers.entries()) {
    const until = index === centers.length - 1 ? left.length - 1 : center;
    const reading = meter.read(left, right, center, centers[index - 1] ?? -1, until);
    meter.spectrum(spectrum, index * bands);
    for (const name of ['level', 'peak', ...BAND_NAMES] as const) {
      keep(name, index, reading[name]);
    }
    for (const name of HELD) {
      if (reading[name] !== null && held[name] === null) {
        values.get(name)?.fill(reading[name], 0, index);
      }
      held[name] = reading[name] ?? held[name];
      keep(name, index, held[name] ?? 0);
    }
    if (index % TURN === 0) {
      yield;
    }
  }
  const novelty = yield* noveltyOf(meter, left, right, sampleRate);
  values.set('flux', fluxOf(novelty, centers));
  const hits = eventsOf(novelty, left, right, sampleRate);
  const coded: Record<string, Channel> = {};
  for (const [name, channel] of values) {
    coded[name] = encodeChannel(channel);
  }
  return { channels: coded, events: hits, hits, novelty, spectrum };
}

/** The channels that hold their last value through silence. */
const HELD = ['bright', 'noise', 'width'] as const;
/** The spectrum's lowest edge, in hertz. */
export const SPECTRUM_LOW = 40;
/** The spectrum's highest edge, in hertz. */
export const SPECTRUM_HIGH = 16000;
/** The bands of a spectrum where no number is asked for. */
export const SPECTRUM_BANDS = 32;

/**
 * Analyzes a piece in stretches, which {@link analyze} runs through and {@link analyzeInTurns} spreads
 * over the page's turns.
 *
 * @param channels The mix's channels.
 * @param sampleRate Samples a second.
 * @param options What may be asked.
 * @yields Nothing, after each stretch of work.
 * @returns The control track.
 */
function* steps(channels: readonly Samples[], sampleRate: number, options: AnalyzeOptions): Generator<undefined, ControlTrack> {
  const rate = options.rate ?? CONTROL_RATE;
  const bands = options.spectrum ?? SPECTRUM_BANDS;
  const seconds = (channels[0]?.length ?? 0) / sampleRate;
  const mix = yield* measure(channels, sampleRate, rate, bands);
  const curve = mix.novelty.all.map((value, index) => value + (mix.novelty.low[index] ?? 0));
  const pulse = options.tempo === undefined ? findPulse(curve, mix.novelty.hop / sampleRate, mix.hits.onset, mix.hits.kick, seconds) : { tempo: options.tempo, beats: beatsOf(options.tempo, seconds) };
  const stems: Record<string, StemTrack> = {};
  for (const [name, stem] of Object.entries(options.stems ?? {})) {
    const { channels: coded, events } = yield* measure(stem, sampleRate, rate, 0);
    stems[name] = { channels: coded, events };
  }
  const spectrum: Spectrum = { bands, low: SPECTRUM_LOW, high: SPECTRUM_HIGH, data: toBase64(Uint8Array.from(mix.spectrum, (value) => Math.floor(value * 255 + 0.5))) };
  return {
    format: CONTROL_FORMAT,
    title: options.title ?? '',
    seconds,
    rate,
    tempo: pulse.tempo,
    beats: pulse.beats,
    channels: mix.channels,
    ...(bands > 0 ? { spectrum } : {}),
    events: mix.events,
    cues: [...(options.cues ?? [])].sort((one, other) => one.at - other.at),
    ...(Object.keys(stems).length > 0 ? { stems } : {}),
  };
}

/**
 * The beats of a known tempo.
 *
 * @param tempo The tempo, or `null`.
 * @param seconds The length of the piece.
 * @returns The seconds of its beats within the piece.
 */
export function beatsOf(tempo: Tempo | null, seconds: number): number[] {
  const beats: number[] = [];
  if (tempo !== null) {
    const gap = 60 / tempo.bpm;
    for (let index = Math.ceil(-tempo.offset / gap - 1e-9); tempo.offset + index * gap <= seconds; index += 1) {
      beats.push(tempo.offset + index * gap);
    }
  }
  return beats;
}

/**
 * Analyzes a piece at once. A minute of stereo sound takes around half a second, so a page on screen
 * asks {@link analyzeInTurns} instead.
 *
 * @param channels The channels, as an `AudioBuffer`'s `getChannelData` answers them.
 * @param sampleRate Samples a second.
 * @param options What may be asked.
 * @returns The control track.
 */
export function analyze(channels: readonly Samples[], sampleRate: number, options: AnalyzeOptions = {}): ControlTrack {
  const work = steps(channels, sampleRate, options);
  for (;;) {
    const turn = work.next();
    if (turn.done === true) {
      return turn.value;
    }
  }
}

/**
 * Analyzes a piece while the page goes on drawing.
 *
 * @param channels The channels.
 * @param sampleRate Samples a second.
 * @param options What may be asked.
 * @returns The control track, the same as {@link analyze} answers.
 */
export async function analyzeInTurns(channels: readonly Samples[], sampleRate: number, options: AnalyzeOptions = {}): Promise<ControlTrack> {
  const work = steps(channels, sampleRate, options);
  let started = performance.now();
  for (;;) {
    const turn = work.next();
    if (turn.done === true) {
      return turn.value;
    }
    if (performance.now() - started > TURN_MS) {
      await new Promise((resolve) => {
        setTimeout(resolve, 0);
      });
      started = performance.now();
    }
  }
}

/** The milliseconds of work between two of a page's turns. */
const TURN_MS = 8;

/**
 * Analyzes one stem alone.
 *
 * @param channels Its channels.
 * @param sampleRate Samples a second.
 * @param rate Control frames a second.
 * @returns Its channels and events, as a track's `stems` holds them.
 */
export function analyzeStem(channels: readonly Samples[], sampleRate: number, rate: number = CONTROL_RATE): StemTrack {
  const { channels: coded, events } = analyze(channels, sampleRate, { rate, spectrum: 0, tempo: null });
  return { channels: coded, events };
}

/**
 * The channels of a decoded sound.
 *
 * @param buffer The sound, as `decodeAudioData` answers it.
 * @returns Its channels.
 */
export function channelsOf(buffer: AudioBuffer): Float32Array[] {
  return Array.from({ length: buffer.numberOfChannels }, (_, index) => buffer.getChannelData(index));
}
