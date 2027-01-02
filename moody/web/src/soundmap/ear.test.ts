/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the live ear on pieces whose hits are known, fed the newest samples at the uneven
 * moments a page's frames come at (`npm test -- soundmap`). A failure throws.
 * @module
 */
import { analyze } from './analyzer';
import { Control } from './control';
import { KEPT, Listener, type Heard } from './ear';
import { check, near } from './fixtures/check';
import { render } from './fixtures/recipe';

/** What a listener heard of a recipe, with what it ended up taking for its pulse. */
interface Listening {
  readonly heard: readonly Heard[];
  readonly bpm: number | null;
}

/**
 * Plays a recipe to a listener.
 *
 * @param recipe The recipe, or its name.
 * @param fps The frames a second, each of which comes up to 40 % early or late.
 * @returns What was heard.
 */
function listen(recipe: Parameters<typeof render>[0], fps: number): Listening {
  const { channels, sampleRate, seconds } = render(recipe);
  const listener = new Listener(sampleRate);
  const [left, right] = [new Float32Array(KEPT), new Float32Array(KEPT)];
  const heard: Heard[] = [];
  let state = 1;
  let at = 0;
  while (at < seconds) {
    state = (state * 1664525 + 1013904223) % 2 ** 32;
    at += (0.6 + (0.8 * state) / 2 ** 32) / fps;
    // The audio thread hands over 128 samples at a time.
    const end = Math.floor((at * sampleRate) / 128) * 128;
    for (let index = 0; index < KEPT; index += 1) {
      left[index] = channels[0][end - KEPT + index] ?? 0;
      right[index] = channels[1][end - KEPT + index] ?? 0;
    }
    heard.push(listener.read(left, right, end / sampleRate));
  }
  return { heard, bpm: listener.tempo?.bpm ?? null };
}

/**
 * Counts the hits of a kind that were heard within 60 ms after they were struck, and the others.
 *
 * @param heard What was heard.
 * @param name The kind.
 * @param struck When each was struck.
 * @returns How many of them were heard, and how many were heard that were not struck.
 */
function count(heard: readonly Heard[], name: string, struck: readonly number[]): { right: number; wrong: number } {
  const told = heard.flatMap(({ events }) => events.filter((event) => event[0] === name).map((event) => event[1]));
  const right = struck.filter((second) => told.some((at) => at - second > -0.005 && at - second < 0.06)).length;
  return { right, wrong: told.length - right };
}

// every kick and snare of a beat is heard within 60 ms at 60 frames a second, but the one at the very start, and its tempo is found
for (const name of ['drums-128', 'drums-93.7']) {
  const { channels, sampleRate } = render(name);
  const track = analyze(channels, sampleRate);
  const { heard, bpm } = listen(name, 60);
  for (const kind of ['kick', 'snare'] as const) {
    const struck = (track.events[kind] ?? []).map((hit) => hit[0]);
    const { right, wrong } = count(heard, kind, struck);
    check(right >= struck.length - 1 && wrong <= 1, `${name}: ${right} ${kind}s of ${struck.length} are heard, and ${wrong} more`);
  }
  near(bpm ?? 0, track.tempo?.bpm ?? 0, 0.3, `the tempo of ${name} heard live`);
}

// a short burst of noise, with something in every band, is a hat live as in a track, and not a snare
{
  const at = Array.from({ length: 20 }, (_, index) => 0.3 + index * 0.4);
  const bursts = { about: 'Bursts of noise.', seconds: 9, voices: [{ kind: 'noise', at, length: 0.05, rise: 0.002, gain: 0.3 }] } as const;
  const { channels, sampleRate } = render(bursts);
  const { hat = [], snare = [] } = analyze(channels, sampleRate).events;
  check(hat.length === at.length && snare.length === 0, `${hat.length} bursts of ${at.length} are hats of the track, and ${snare.length} snares`);
  const { heard } = listen(bursts, 60);
  const [hats, snares] = [count(heard, 'hat', at), count(heard, 'snare', [])];
  check(hats.right >= at.length - 1 && hats.wrong <= 1 && snares.wrong === 0, `${hats.right} bursts of ${at.length} are heard as hats, and ${snares.wrong} as snares`);
}

// a level heard live is the track's of the same samples, 10 ms ago, and the low bands the track's of 21 ms before it says
{
  const { channels, sampleRate } = render('house-44100');
  const control = new Control(analyze(channels, sampleRate));
  const off = { level: 0, bass: 0, high: 0 };
  const { heard } = listen('house-44100', 60);
  for (const { at, channels: now } of heard) {
    off.level += Math.abs(now.level - control.at('level', at - 0.01)) / heard.length;
    off.bass += Math.abs(now.bass - control.at('bass', at - 0.0215)) / heard.length;
    off.high += Math.abs(now.high - control.at('high', at - 0.0115)) / heard.length;
  }
  check(off.level < 0.01 && off.bass < 0.02 && off.high < 0.03, `live and track differ by ${JSON.stringify(off)}`);
}

// a drone has no kick, no snare, and no tempo
{
  const { heard, bpm } = listen('drone', 60);
  check(bpm === null, 'a drone heard live has no tempo');
  check(!heard.some(({ at, events }) => at > 0.1 && events.length > 0), 'nothing is struck in a drone');
}
