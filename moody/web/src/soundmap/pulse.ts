/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Finds the pulse of a piece from its onset curve and its hits: section 5 of the definition
 * (`analyzer.ts`).
 * @module
 */
import { clamp01, readLinear, type Hit, type Tempo } from './control';

/** The slowest and the fastest pulse looked for, in beats a minute. */
const BPM_RANGE = [50, 220] as const;
/** The ratio between one candidate and the next. */
const BPM_STEP = 1.005;
/** The pulse a listener leans to, and how far from it, in octaves, the lean falls to 0.61. */
const LEAN = { bpm: 120, octaves: 0.9 } as const;
/** Hops either side whose mean is taken out of the curve: 200 ms. */
const MEAN_SPAN = 20;
/** The most beats ahead a candidate is checked at. */
const AHEAD = 4;
/** How much of the half-beat's agreement counts against a candidate. */
const HALF_COST = 0.3;
/** The least confidence a pulse is believed at. */
const LEAST_CONFIDENCE = 0.25;
/** The least share of the beats, between the first hit and the last, that must have a hit on them. */
const LEAST_COVER = 0.4;
/** How far from a beat a hit may be, as a share of the beat and in seconds, to help place the grid. */
const NEAR_BEAT = { share: 0.12, seconds: 0.05 } as const;
/** How heavily a beat away from its expected distance counts where the beats are followed one by one. */
const FOLLOW_COST = 100;
/** How much better the followed beats must fit before they replace the steady grid. */
const FOLLOW_GAIN = 1.25;
/** How much more the kicks must fall on another beat of the bar before the bar starts there. */
const BAR_GAIN = 1.25;

/** What was found of the pulse. */
export interface Pulse {
  readonly tempo: Tempo | null;
  readonly beats: readonly number[];
}

/**
 * Prepares the onset curve: what rises above the mean around it, smoothed over three hops.
 *
 * @param curve The onset curve.
 * @returns The curve the pulse is read from.
 */
function sharpCurve(curve: Float64Array): Float64Array {
  const sums = new Float64Array(curve.length + 1);
  for (const [index, value] of curve.entries()) {
    sums[index + 1] = (sums[index] ?? 0) + value;
  }
  const above = curve.map((value, index) => {
    const from = Math.max(0, index - MEAN_SPAN);
    const to = Math.min(curve.length, index + MEAN_SPAN + 1);
    return Math.max(0, value - ((sums[to] ?? 0) - (sums[from] ?? 0)) / (to - from));
  });
  return above.map((value, index) => 0.25 * (above[index - 1] ?? 0) + 0.5 * value + 0.25 * (above[index + 1] ?? 0));
}

/**
 * How alike the curve is to itself some hops later, 1 being the same.
 *
 * @param curve The curve.
 * @param most The largest lag.
 * @returns One value a lag from 0.
 */
function likeness(curve: Float64Array, most: number): Float64Array {
  const out = new Float64Array(most + 1);
  const own = curve.reduce((sum, value) => sum + value * value, 0) / curve.length;
  for (let lag = 0; lag <= most && own > 0; lag += 1) {
    let sum = 0;
    for (let index = 0; index + lag < curve.length; index += 1) {
      sum += (curve[index] ?? 0) * (curve[index + lag] ?? 0);
    }
    out[lag] = sum / (curve.length - lag) / own;
  }
  return out;
}

/**
 * The mean likeness one, two, three, and four beats ahead, as many as fit in the lags.
 *
 * @param like The likeness.
 * @param beat The beat in hops.
 * @returns The mean.
 */
function agreement(like: Float64Array, beat: number): number {
  let sum = 0;
  let count = 0;
  for (let ahead = 1; ahead <= AHEAD && ahead * beat <= like.length - 1; ahead += 1) {
    sum += readLinear(like, ahead * beat);
    count += 1;
  }
  return count === 0 ? 0 : sum / count;
}

/**
 * Chooses the beat among the candidates.
 *
 * @param like The likeness.
 * @param hopSec Seconds between hops.
 * @returns The beat in seconds.
 */
function chooseBeat(like: Float64Array, hopSec: number): number {
  let best = -Infinity;
  let beat = 0;
  for (let bpm: number = BPM_RANGE[0]; bpm <= BPM_RANGE[1]; bpm *= BPM_STEP) {
    const hops = 60 / bpm / hopSec;
    const lean = Math.exp(-0.5 * (Math.log2(bpm / LEAN.bpm) / LEAN.octaves) ** 2);
    const score = lean * (agreement(like, hops) - HALF_COST * readLinear(like, hops / 2));
    if (score > best) {
      best = score;
      beat = 60 / bpm;
    }
  }
  return beat;
}

/**
 * Narrows the beat to the rate at which the hits themselves turn in step, over the whole piece.
 *
 * @param hits The onsets.
 * @param beat The beat in seconds.
 * @returns The beat, within 2 percent of what was given.
 */
function narrowBeat(hits: readonly Hit[], beat: number): number {
  const span = (hits.at(-1)?.[0] ?? 0) - (hits[0]?.[0] ?? 0);
  const step = 1 / (8 * Math.max(span, 1));
  const reach = Math.ceil(0.02 / beat / step);
  let best = -Infinity;
  let found = beat;
  for (let index = -reach; index <= reach; index += 1) {
    const rate = 1 / beat + index * step;
    let sum = 0;
    for (const harmonic of [1, 2, 4]) {
      let re = 0;
      let im = 0;
      for (const [second, strength] of hits) {
        re += strength * Math.cos(2 * Math.PI * harmonic * rate * second);
        im += strength * Math.sin(2 * Math.PI * harmonic * rate * second);
      }
      sum += Math.hypot(re, im);
    }
    if (sum > best) {
      best = sum;
      found = 1 / rate;
    }
  }
  return found;
}

/**
 * Chooses where in the beat the grid starts: the phase whose beats meet the most of the curve.
 *
 * @param curve The curve, whose hop `n` is at `(n - 1) * hopSec`.
 * @param beat The beat in seconds.
 * @param hopSec Seconds between hops.
 * @returns The first beat's second, below one beat.
 */
function choosePhase(curve: Float64Array, beat: number, hopSec: number): number {
  const steps = Math.ceil(beat / hopSec);
  let best = -Infinity;
  let found = 0;
  for (let step = 0; step < steps; step += 1) {
    const phase = (step * beat) / steps;
    let sum = 0;
    for (let index = 0; (phase + index * beat) / hopSec + 1 < curve.length; index += 1) {
      sum += readLinear(curve, (phase + index * beat) / hopSec + 1);
    }
    if (sum > best) {
      best = sum;
      found = phase;
    }
  }
  return found;
}

/**
 * Lays the grid through the hits near it, by least squares weighted by strength.
 *
 * @param hits The onsets.
 * @param beat The beat in seconds.
 * @param phase A beat's second.
 * @returns The beat and the phase, moved where enough hits say so.
 */
function fitGrid(hits: readonly Hit[], beat: number, phase: number): [beat: number, phase: number] {
  let gap = beat;
  let start = phase;
  for (let round = 0; round < 3; round += 1) {
    let [weight, meanX, meanY] = [0, 0, 0];
    const near = hits.flatMap(([second, strength]) => {
      const index = Math.round((second - start) / gap);
      return Math.abs(second - start - index * gap) <= Math.min(NEAR_BEAT.share * gap, NEAR_BEAT.seconds) ? [{ index, second, strength }] : [];
    });
    for (const { index, second, strength } of near) {
      weight += strength;
      meanX += strength * index;
      meanY += strength * second;
    }
    let [across, both] = [0, 0];
    for (const { index, second, strength } of near) {
      across += strength * (index - meanX / weight) ** 2;
      both += strength * (index - meanX / weight) * (second - meanY / weight);
    }
    if (near.length < 3 || across <= 0) {
      break;
    }
    gap = both / across;
    start = (meanY - gap * meanX) / weight;
  }
  return [gap, start];
}

/**
 * Follows the beats one by one, for a piece that breathes: the chain of hops that meets the most of
 * the curve while keeping near one beat apart.
 *
 * @param curve The curve.
 * @param beat The beat in hops.
 * @returns The hops of the beats.
 */
function followBeats(curve: Float64Array, beat: number): number[] {
  const mean = curve.reduce((sum, value) => sum + value, 0) / curve.length;
  const spread = Math.sqrt(curve.reduce((sum, value) => sum + (value - mean) ** 2, 0) / curve.length);
  const score = new Float64Array(curve.length);
  const from = new Int32Array(curve.length).fill(-1);
  const nearest = Math.max(1, Math.floor(beat / 2));
  const farthest = Math.ceil(beat * 2);
  for (const [index, value] of curve.entries()) {
    let best = 0;
    for (let back = nearest; back <= farthest && index - back >= 0; back += 1) {
      const chained = (score[index - back] ?? 0) - FOLLOW_COST * Math.log(back / beat) ** 2;
      if (chained > best) {
        best = chained;
        from[index] = index - back;
      }
    }
    score[index] = value / spread + best;
  }
  let at = Math.max(0, curve.length - Math.ceil(beat));
  for (let index = at; index < curve.length; index += 1) {
    at = (score[index] ?? 0) > (score[at] ?? 0) ? index : at;
  }
  const beats: number[] = [];
  for (; at >= 0; at = from[at] ?? -1) {
    beats.push(at);
  }
  return beats.reverse();
}

/**
 * How much of the curve a list of beats meets: the mean of its largest value within two hops of each.
 *
 * @param curve The curve.
 * @param hops The beats, in hops.
 * @returns The mean.
 */
function support(curve: Float64Array, hops: readonly number[]): number {
  let sum = 0;
  for (const hop of hops) {
    const center = Math.round(hop);
    let most = 0;
    for (let index = center - 2; index <= center + 2; index += 1) {
      most = Math.max(most, curve[index] ?? 0);
    }
    sum += most;
  }
  return hops.length === 0 ? 0 : sum / hops.length;
}

/**
 * The share of the beats between the first hit and the last that have a hit within 50 ms.
 *
 * @param hits The onsets.
 * @param beats The beats.
 * @returns The share.
 */
function cover(hits: readonly Hit[], beats: readonly number[]): number {
  const first = (hits[0]?.[0] ?? 0) - NEAR_BEAT.seconds;
  const last = (hits.at(-1)?.[0] ?? 0) + NEAR_BEAT.seconds;
  const inside = beats.filter((beat) => beat >= first && beat <= last);
  const met = inside.filter((beat) => hits.some(([second]) => Math.abs(second - beat) <= NEAR_BEAT.seconds));
  return inside.length === 0 ? 0 : met.length / inside.length;
}

/**
 * Chooses the beat of the bar the first bar starts on, from where the kicks fall.
 *
 * @param kicks The kicks.
 * @param beats The beats.
 * @param meter Beats in a bar.
 * @returns A beat's index below the meter.
 */
function barStart(kicks: readonly Hit[], beats: readonly number[], meter: number): number {
  const weights = new Float64Array(meter);
  let at = 0;
  for (const [index, beat] of beats.entries()) {
    while (at < kicks.length && (kicks[at]?.[0] ?? 0) < beat - NEAR_BEAT.seconds) {
      at += 1;
    }
    const kick = kicks[at];
    if (kick !== undefined && kick[0] <= beat + NEAR_BEAT.seconds) {
      weights[index % meter] = (weights[index % meter] ?? 0) + kick[1];
    }
  }
  const best = weights.indexOf(Math.max(...weights));
  return (weights[best] ?? 0) > BAR_GAIN * (weights[0] ?? 0) ? best : 0;
}

/**
 * Finds the pulse.
 *
 * @param novelty The onset curve, all bands and the low ones added.
 * @param hopSec Seconds between its hops.
 * @param onsets The onsets.
 * @param kicks The kicks.
 * @param seconds The length of the piece.
 * @returns The tempo and the beats, or neither where there is no pulse.
 */
export function findPulse(novelty: Float64Array, hopSec: number, onsets: readonly Hit[], kicks: readonly Hit[], seconds: number): Pulse {
  const none: Pulse = { tempo: null, beats: [] };
  const slowest = 60 / BPM_RANGE[0] / hopSec;
  if (onsets.length < 4 || novelty.length < 2 * slowest) {
    return none;
  }
  const curve = sharpCurve(novelty);
  const like = likeness(curve, Math.min(Math.ceil(AHEAD * slowest), Math.floor(curve.length * 0.75)));
  const rough = narrowBeat(onsets, chooseBeat(like, hopSec));
  const confidence = clamp01(agreement(like, rough / hopSec));
  if (confidence < LEAST_CONFIDENCE) {
    return none;
  }
  const [gap, start] = fitGrid(onsets, rough, choosePhase(curve, rough, hopSec));
  const first = start - Math.floor((start + 1e-3) / gap) * gap;
  const grid: number[] = [];
  for (let index = 0; first + index * gap <= seconds; index += 1) {
    grid.push(Math.max(0, first + index * gap));
  }
  const followed = followBeats(curve, gap / hopSec);
  const bends = support(curve, followed) > FOLLOW_GAIN * support(curve, grid.map((at) => at / hopSec + 1));
  const beats = bends ? followed.map((hop) => Math.max(0, (hop - 1) * hopSec)) : grid;
  if (cover(onsets, beats) < LEAST_COVER) {
    return none;
  }
  const meter = 4;
  const span = (beats.at(-1) ?? 0) - (beats[0] ?? 0);
  const bpm = bends ? (60 * (beats.length - 1)) / span : 60 / gap;
  return { tempo: { bpm, offset: beats[barStart(kicks, beats, meter)] ?? 0, meter, confidence }, beats };
}
