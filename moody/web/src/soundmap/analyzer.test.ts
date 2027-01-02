/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the analyzer on pieces whose hits and tempo are known, which run under Node with no page
 * (`npm test -- soundmap`). A failure throws.
 * @module
 */
import { analyze, analyzeInTurns, analyzeStem } from './analyzer';
import { Control, type ControlTrack, type Hit } from './control';
import { expectedOf } from './fixtures/expected';
import expected from './fixtures/expected.json';
import { render, RECIPE_NAMES } from './fixtures/recipe';
import { check, near } from './fixtures/check';

/**
 * Renders and analyzes a recipe.
 *
 * @param value The recipe or its name.
 * @returns Its track.
 */
function read(value: unknown): ControlTrack {
  const { channels, sampleRate } = render(value);
  return analyze(channels, sampleRate);
}

/**
 * Checks that every known time has a hit beside it, and that there are no others.
 *
 * @param what What is checked.
 * @param hits The hits found.
 * @param times The known times.
 */
function matches(what: string, hits: readonly Hit[] | undefined, times: readonly number[]): void {
  check(hits?.length === times.length, `${what}: ${hits?.length ?? 0} hits are found of ${times.length}`);
  for (const [index, time] of times.entries()) {
    near(hits?.[index]?.[0] ?? -1, time, 0.003, `${what} ${index}`);
  }
}

/**
 * The times of a repeating hit.
 *
 * @param from The first.
 * @param every The seconds between two.
 * @param count How many.
 * @returns The times.
 */
function times(from: number, every: number, count: number): number[] {
  return Array.from({ length: count }, (_, index) => from + index * every);
}

// clicks at 93.7 BPM are each found within 3 ms, and so is their tempo; bright and with little body, they are hats and no snares
{
  const track = read('clicks-93.7');
  matches('click', track.events.onset, times(0.37, 60 / 93.7, 31));
  matches('hat', track.events.hat, times(0.37, 60 / 93.7, 31));
  matches('snare', track.events.snare, []);
  near(track.tempo?.bpm ?? 0, 93.7, 0.01, 'the tempo of the clicks');
  near(track.tempo?.offset ?? 0, 0.37, 0.003, 'the offset of the clicks');
}

// a drum pattern gives its tempo and tells its kicks, snares, and hats apart
for (const [name, bpm, offset] of [['drums-93.7', 93.7, 0.5], ['drums-128', 128, 0]] as const) {
  const track = read(name);
  const beat = 60 / bpm;
  near(track.tempo?.bpm ?? 0, bpm, 0.01, `the tempo of ${name}`);
  near(track.tempo?.offset ?? 0, offset, 0.003, `the offset of ${name}`);
  matches(`${name} kick`, track.events.kick, times(offset, 2 * beat, 16));
  matches(`${name} snare`, track.events.snare, times(offset + beat, 2 * beat, 16));
  matches(`${name} hat`, track.events.hat, times(offset, beat / 2, 64).filter((_, index) => index % 4 !== 2));
}

// the tempo of a beat on every quarter holds from 60 to 200 BPM
for (const bpm of [60, 84, 93.7, 110.5, 128, 150, 174, 200]) {
  const track = read({ seconds: 20, voices: [{ kind: 'kick', from: 0.2, every: 60 / bpm, until: 19.9, gain: 0.6 }] });
  near(track.tempo?.bpm ?? 0, bpm, 0.05, `a kick at ${bpm}`);
}

// a beatless drone has no tempo and no hits, and hits at random times have no tempo
{
  const drone = read('drone');
  check(drone.tempo === null && drone.beats.length === 0, 'the drone has a tempo');
  check(Object.values(drone.events).every((hits) => hits.length === 0), 'the drone has hits');
  let state = 7;
  const at: number[] = [];
  for (let second = 0.3; second < 30; second += 0.15 + 0.7 * (state / 2 ** 32)) {
    at.push(second);
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
  }
  check(read({ seconds: 30, voices: [{ kind: 'hat', at }] }).tempo === null, 'hits at random times have a tempo');
}

// a pad that breaks off is struck where it begins and not where it stops, in the middle of a sound and at its end; a kick at that moment is heard
for (const [seconds, kicks] of [[5, []], [3.02, []], [5, [3.02]]] as const) {
  const sound = Float32Array.from({ length: seconds * 48000 }, (_, index) => (index >= 24000 && index < 3.02 * 48000 ? 0.4 * Math.sin((2 * Math.PI * 110 * index) / 48000) : 0));
  const [struck] = render({ seconds, voices: [{ kind: 'kick', at: kicks, gain: 0.8 }] }).channels;
  const { events } = analyze([sound.map((value, index) => value + (struck[index] ?? 0))], 48000);
  const late = Object.values(events).flatMap((hits) => hits.filter(([second]) => second > 1));
  check(events.onset?.[0] !== undefined && Math.abs(events.onset[0][0] - 0.5) < 0.01, 'the pad begins with a hit');
  check(kicks.length === 0 ? late.length === 0 : late.some(([second]) => Math.abs(second - 3.02) < 0.01), `of ${seconds} s with ${kicks.length} kicks, the hits later on are ${JSON.stringify(late)}`);
}

// a piece that slows is followed beat by beat
{
  const at: number[] = [];
  for (let second = 0.2, gap = 0.5; second < 29; second += gap, gap *= 1.002) {
    at.push(second);
  }
  const track = read({ seconds: 30, voices: [{ kind: 'kick', at, gain: 0.5 }] });
  const far = at.filter((second) => !track.beats.some((beat) => Math.abs(beat - second) < 0.03));
  check(far.length <= 2, `${far.length} of ${at.length} beats of a slowing piece are missed`);
}

// each channel reads what was put in
{
  const track = new Control(read('tones'));
  near(track.at('level', 1.5), 1 - 3.0103 / 60, 0.001, 'the level of a full-scale sine');
  near(track.at('peak', 1.5), 1, 0.001, 'the peak of a full-scale sine');
  near(track.at('mid', 1.5), 1 - 3.0103 / 60, 0.002, 'the mid band of a 1 kHz sine');
  near(track.at('bright', 1.5), 0.5, 0.01, 'the brightness of a 1 kHz sine');
  near(track.at('sub', 2.5), 1 - 9.03 / 60, 0.005, 'the sub band of a 40 Hz sine at half amplitude');
  check(track.at('noise', 1.5) < 0.05 && track.at('noise', 3.5) > 0.9, 'a sine and a noise read alike');
  check(track.at('width', 1.5) === 0 && track.at('width', 4.5) > 0.999, 'the width of a mono and of an opposed sound');
  near(track.at('rms', 1.5), Math.SQRT1_2, 0.005, 'the amplitude read back from the level');
  check(track.at('level', 0.5) === 0, 'silence has a level');
}

// every recipe still reads as the numbers the Python twin is held to
for (const name of RECIPE_NAMES) {
  const now: unknown = expectedOf(name);
  const then: unknown = new Map<string, unknown>(Object.entries(expected)).get(name);
  check(JSON.stringify(now) === JSON.stringify(then), `${name} no longer reads as fixtures/expected.json says`);
}

// a stem is the same as the mix it was taken from, and in turns is the same as at once
{
  const { channels, sampleRate } = render('tones');
  const track = analyze(channels, sampleRate, { stems: { all: channels } });
  check(JSON.stringify(track.stems?.all) === JSON.stringify(analyzeStem(channels, sampleRate)), 'a stem differs by the way it is analyzed');
  check(track.stems?.all?.channels.level?.data === track.channels.level?.data, 'a stem differs from its mix');
  const turned = await analyzeInTurns(channels, sampleRate, { stems: { all: channels } });
  check(JSON.stringify(turned) === JSON.stringify(track), 'the track differs when it is analyzed in turns');
}
