/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the calming of flashes (`calm.ts`), by counting the flashes of a picture the lanes would
 * light, under Node (`npm test -- soundmap/calm`). A failure throws.
 * @module
 */
import { silentClock } from './clock';
import { Control, CONTROL_FORMAT, encodeChannel, type ControlTrack, type Hit } from './control';
import { check } from './fixtures/check';
import { lookOf } from './presets';
import { Scene, type BindOptions, type SceneOptions } from './scene';
import { Stream } from './stream';
import type { Mapping } from './mapper';

const SECONDS = 12;
const silent: ControlTrack = { format: CONTROL_FORMAT, title: '', seconds: SECONDS, rate: 60, tempo: null, beats: [], channels: {}, events: {}, cues: [] };

/**
 * A scene that is drawn by hand.
 *
 * @param track What its track has beside silence.
 * @param options What it is opened with.
 * @returns The scene.
 */
function scene(track: Partial<ControlTrack>, options: SceneOptions = {}): Scene {
  return new Scene({ clock: silentClock(SECONDS), control: new Control({ ...silent, ...track }), stream: null, samples: null, sampleRate: 48000, hear: null, options });
}

/**
 * Hits at an even pace.
 *
 * @param rate Hits a second.
 * @param from The second of the first.
 * @returns The hits.
 */
function hitsAt(rate: number, from = 0): Hit[] {
  return Array.from({ length: Math.floor((SECONDS - from) * rate) }, (_, index): Hit => [from + index / rate, 1]);
}

/**
 * Counts the flashes of the worst second: pairs of opposite swings of a tenth of the light.
 *
 * @param lights How much light there is on each frame.
 * @param fps Frames a second.
 * @returns The most whole pairs in any second.
 */
function flashes(lights: readonly number[], fps: number): number {
  const swings: number[] = [];
  let way = 0;
  let turn = lights[0] ?? 0;
  for (const [index, light] of lights.entries()) {
    if (way === 0 ? Math.abs(light - turn) >= 0.1 : way * (turn - light) >= 0.1) {
      way = Math.sign(light - turn);
      swings.push(index / fps);
      turn = light;
    } else if (way * (light - turn) > 0) {
      turn = light;
    }
  }
  return Math.max(...swings.map((first) => Math.floor(swings.filter((at) => at >= first && at < first + 1 - 1e-6).length / 2)), 0);
}

/**
 * Draws a near-black picture that one lane lights, one dims, and one inverts.
 *
 * @param sm The scene.
 * @param lanes The lanes, by what each does.
 * @param fps Frames a second.
 * @returns The light of each frame.
 */
function lit(sm: Scene, lanes: Readonly<Partial<Record<'flash' | 'dim' | 'invert', Mapping>>>, fps: number): number[] {
  const picture = { flash: 0, dim: 1, invert: 0 };
  for (const name of ['flash', 'dim', 'invert'] as const) {
    const options: BindOptions = { flash: name === 'invert' ? 'invert' : true };
    if (lanes[name] !== undefined) {
      sm.bind(picture, name, lanes[name], options);
    }
  }
  return Array.from({ length: SECONDS * fps }, (_, n) => {
    sm.frame(n, fps);
    const plain = (0.05 + 0.95 * picture.flash) * picture.dim;
    const shown = plain + (1 - 2 * plain) * picture.invert;
    return shown <= 0.04045 ? shown / 12.92 : ((shown + 0.055) / 1.055) ** 2.4;
  });
}

// kicks and snares that take turns flash a picture no more than three times a second between them, and played as they are they do
for (const rate of [4, 5, 5.67, 6.67, 9]) {
  const events = { kick: hitsAt(rate / 2), snare: hitsAt(rate / 2, 1 / rate) };
  const [flash, invert] = ['flash', 'invert'].map((name) => lookOf('strobe-hits').lanes.find((lane) => lane.drives === name)?.map);
  check(flash !== undefined && invert !== undefined, 'the look has a flash and an inversion');
  if (flash !== undefined && invert !== undefined) {
    for (const fps of [24, 30, 60]) {
      const calm = flashes(lit(scene({ events }), { flash, invert }, fps), fps);
      check(calm === 3 || calm === 2, `${rate} hits a second flash ${calm} times at ${fps} frames a second`);
    }
    check(flashes(lit(scene({ events }, { calm: false }), { flash, invert }, 60), 60) > 3, 'uncalmed they flash more');
  }
}

// a channel that is cut 4 to 8 times a second comes out no more than three times, alone and beside hits, and still moves
for (const rate of [4, 5, 6, 8]) {
  const channels = { level: encodeChannel(Float32Array.from({ length: SECONDS * 60 + 1 }, (_, index) => Number(((index / 60) * rate) % 1 < 0.5))) };
  const alone = lit(scene({ channels }), { flash: { from: 'level' } }, 60);
  check(flashes(alone, 60) <= 3 && Math.max(...alone) > 0.3, `a channel cut ${rate} times a second flashes ${flashes(alone, 60)} times`);
  const both = flashes(lit(scene({ channels, events: { kick: hitsAt(2.5) } }), { flash: { from: 'kick' }, dim: { from: 'level', to: [0.3, 1] } }, 60), 60);
  check(both <= 3, `beside kicks it makes ${both}`);
}

// what goes together passes whole: kicks on the beat, and a light that falls with the beat
{
  const tempo = { bpm: 120, offset: 0, meter: 4, confidence: 1 };
  const given = { tempo, events: { kick: hitsAt(2) } };
  const lanes = { flash: { from: 'kick' }, dim: { from: 'beat', to: [1, 0.3] } } as const;
  const [calm, plain] = [true, false].map((held) => lit(scene(given, { calm: held }), lanes, 60));
  check(calm?.every((light, n) => Math.abs(light - (plain?.[n] ?? 0)) < 0.12) === true, 'the calm picture is the plain one');
}

// with a pulse alone, which has no end, a flash is the same in whatever order its frames are drawn
{
  const pulse = { seconds: 0, tempo: { bpm: 200, offset: 0, meter: 4, confidence: 1 } };
  const draw = (order: readonly number[]): string => {
    const sm = scene(pulse);
    const light = { on: 0, off: 0 };
    sm.bind(light, 'on', 'beat', { flash: true });
    sm.bind(light, 'off', { from: 'lfo', every: 1.5 }, { flash: true });
    const seen = order.map((n) => {
      sm.frame(n, 30);
      return [n, light.on, light.off] as const;
    });
    return JSON.stringify([...seen].sort((one, other) => one[0] - other[0]));
  };
  const frames = Array.from({ length: 200 }, (_, n) => n);
  check(draw(frames) === draw([...frames].reverse()), 'frames drawn backward are those drawn forward');
}

// sound heard as it comes flashes three times a second for as long as it plays, however many hits it has had
for (const rate of [5, 7, 8]) {
  const stream = new Stream();
  const sm = new Scene({ clock: { ...silentClock(Infinity), now: () => at, playing: true }, control: null, stream, samples: null, sampleRate: 48000, hear: null, options: {} });
  const light = { on: 0 };
  sm.bind(light, 'on', { from: 'hat', release: 0.03 }, { flash: true });
  const flashed: number[] = [];
  let at = 0;
  let last = 0;
  for (let n = 0, hit = 0; n < 90 * 60; n += 1) {
    at = n / 60;
    const events = hit / rate <= at ? [{ address: 'hat', hit: [hit / rate, 1] as const }] : [];
    hit += events.length;
    stream.push({ at, channels: {}, stems: {}, events });
    sm.update();
    if (light.on > 0.5 && last <= 0.5) {
      flashed.push(at);
    }
    last = light.on;
  }
  const most = Math.max(...flashed.map((first) => flashed.filter((other) => other >= first && other < first + 0.98).length));
  const late = flashed.filter((second) => second >= 80).length;
  check(most <= 3, `${rate} hats a second flash ${most} times`);
  check(late >= 25, `in the last ten seconds they still flash ${late} times`);
}
