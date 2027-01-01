/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Clip launching and live performance (61 to 66).
 * @module
 */
import { magnitudes } from './spectrum';
import { noise, type Signal } from './picture';

/**
 * Where a beat stands in its cycle.
 *
 * @param beat The beat, with its fraction.
 * @param quantum The beats in the cycle.
 * @returns From 0 up to 1.
 */
export function beatPhase(beat: number, quantum = 1): number {
  return beat / quantum - Math.floor(beat / quantum);
}

/**
 * When something asked for now starts on the grid.
 *
 * @param beat The beat it is asked at.
 * @param quantum The grid, in beats.
 * @returns The next boundary; the beat itself where it is one. Never one that has passed.
 */
export function launchBeat(beat: number, quantum = 4): number {
  return Math.ceil(beat / quantum - 1e-9) * quantum;
}

/**
 * Where a loop goes on when it takes over from another.
 *
 * @param place The beat the first stands at.
 * @param from Its length, in beats.
 * @param to The other's length.
 * @param keep `beat`, to stay on the same beat, or `share`, to stay as far through.
 * @returns The beat to start the other at. Both are the same where the lengths are.
 */
export function pickUp(place: number, from: number, to: number, keep: 'beat' | 'share' = 'beat'): number {
  return keep === 'share' ? beatPhase(place, from) * to : beatPhase(place, to) * to;
}

/**
 * Chooses the clip that follows, once, for everything that is to change with it.
 *
 * @param clip The clip that ends.
 * @param count How many there are.
 * @param rule What follows it. `other` is one by chance that is not the same.
 * @param turn How many have been chosen before, which makes the chance the same every time.
 * @returns The clip.
 */
export function followClip(clip: number, count: number, rule: 'next' | 'previous' | 'any' | 'other', turn = 0): number {
  const next = noise(turn * 2654435761 + 1);
  next();
  const chance = next();
  switch (rule) {
    case 'next':
      return (clip + 1) % count;
    case 'previous':
      return (clip + count - 1) % count;
    case 'any':
      return Math.floor(chance * count);
    default:
      return count < 2 ? clip : (clip + 1 + Math.floor(chance * (count - 1))) % count;
  }
}

/**
 * The frame a beat is cut on.
 *
 * @param beat The beat, counted from 0.
 * @param bpm Beats a minute.
 * @param fps Frames a second.
 * @param offset The second beat 0 is at.
 * @returns The nearest frame, a half rounded up. Each is rounded by itself, so they never drift.
 */
export function beatFrame(beat: number, bpm: number, fps: number, offset = 0): number {
  return Math.floor((offset + (60 * beat) / bpm) * fps + 0.5);
}

/**
 * How strong a band of frequencies is in a moment of sound.
 *
 * @param signal The moment, a power of two samples.
 * @param sampleRate Samples a second.
 * @param low The band's lower edge, in hertz.
 * @param high Its upper.
 * @returns The RMS of what is inside it. Whatever instrument plays there counts.
 */
export function bandRms(signal: Signal, sampleRate: number, low: number, high: number): number {
  let sum = 0;
  for (const [bin, size] of magnitudes(signal).entries()) {
    const hertz = (bin * sampleRate) / signal.length;
    sum += hertz >= low && hertz < high ? (size * size) / 2 : 0;
  }
  return Math.sqrt(sum);
}
