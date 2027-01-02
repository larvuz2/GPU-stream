/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */


/**
 * Checks of what a film drawn by the frame shows of hits, cues, and beats, under Node with no page
 * and no sound (`npm test -- soundmap`). A failure throws.
 * @module
 */
import { analyze } from './analyzer';
import { silentClock } from './clock';
import { Control, type ControlTrack } from './control';
import { check, near } from './fixtures/check';
import { render } from './fixtures/recipe';
import { Scene } from './scene';

const RATES = [24, 25, 30000 / 1001, 30, 60];
const drums = render('drums-128');
const read = analyze(drums.channels, drums.sampleRate);

/**
 * A scene of the drums with other hits, cues, or beats.
 *
 * @param changes What is put in place of the track's.
 * @returns The scene.
 */
function scene(changes: Partial<ControlTrack> = {}): Scene {
  const track = { ...read, ...changes };
  return new Scene({ clock: silentClock(track.seconds), control: new Control(track), stream: null, samples: null, sampleRate: 48000, hear: null, options: {} });
}

// at any rate each hit shows on its nearest frame at its full strength, is told there once, and a render in reverse is the same
for (const fps of RATES) {
  const hits = Array.from({ length: 30 }, (_, index) => [0.013 + index * 0.4137, 1] as const);
  const sm = scene({ events: { ...read.events, kick: hits } });
  const told: number[] = [];
  sm.onEvent('kick', () => told.push(Math.round(sm.time * fps)));
  const frames = Array.from({ length: Math.floor(13 * fps) }, (_, n) => n);
  const forward = frames.map((n) => sm.frame(n, fps).value({ from: 'kick', release: 0.1 }));
  const wanted = hits.map(([at]) => Math.floor(at * fps + 0.5));
  check(told.join() === wanted.join(), `at ${fps} frames a second hits are told on ${told.join()} and not on ${wanted.join()}`);
  check(
    wanted.every((n) => forward[n] === 1),
    `at ${fps} frames a second every hit is whole`,
  );
  const backward = frames.reverse().map((n) => sm.frame(n, fps).value({ from: 'kick', release: 0.1 }));
  check(backward.reverse().join() === forward.join(), 'frames drawn backward are those drawn forward');
}

// a cue beside a drum lets go on the drum's frame, and a way on that is shorter than a frame is a step there
{
  const sm = scene({ events: { ...read.events, onset: [[2.007, 1]], kick: [[2.007, 1]] }, cues: [{ at: 1.97, name: 'late' }, { at: 2, name: 'drop' }] });
  const at = (n: number): number[] => ['kick', 'until:drop', 'hit:drop'].map((from) => sm.frame(n, 24).value(from)).concat(sm.value({ from: 'since:drop', over: 0.01 }));
  const before = at(47);
  check(before[0] === 0 && (before[1] ?? 0) > 0.98 && before[2] === 0 && before[3] === 0, `the frame before the drop reads ${before.join()}`);
  check(at(48).join() === '1,0,1,1', `the drop's frame reads ${at(48).join()}`);
  check(sm.frame(46, 24).value('cue:late') === 0 && sm.frame(47, 24).value('cue:late') === 1, 'a cue further off goes to its own nearest frame');
}

// a beat starts over on the frame of a drum that is struck on it, halves of a frame included
for (const fps of RATES) {
  for (const offset of [0, 0.2]) {
    const beats = Array.from({ length: 24 }, (_, index) => offset + (index * 60) / 128);
    const sm = scene({ tempo: { bpm: 128, offset, meter: 4, confidence: 1 }, beats, events: { ...read.events, kick: beats.map((second) => [second, 1] as const) } });
    const told = { kick: '', beat: '', zero: '' };
    sm.onEvent('kick', () => (told.kick += ` ${Math.round(sm.time * fps)}`));
    sm.onBeat(() => (told.beat += ` ${Math.round(sm.time * fps)}`));
    for (let n = 0; n < 11 * fps; n += 1) {
      sm.frame(n, fps);
      if (sm.value('beat') === 0) {
        told.zero += ` ${n}`;
        check(Number.isInteger(sm.beat), 'the beat number is whole where the beat starts');
      }
    }
    check(told.beat === told.kick && told.zero === told.kick, `at ${fps} frames a second beats are on ${told.beat} and read 0 on ${told.zero}, and drums are on ${told.kick}`);
  }
}

// a second that a renderer rounded is its frame, and a second that is no frame of a film is read as it is
{
  const sm = scene({ events: { ...read.events, kick: [[2.007, 1]] } });
  const mapping = { from: 'kick', release: 0.1 };
  const whole = sm.frame(61, 30).value(mapping);
  check(sm.draw(2.033, 30).value(mapping) === whole && whole < 1, 'a rounded second is its frame');
  near(sm.draw(2.03).value(mapping), Math.exp(-0.23), 1e-9, 'a hit at a second of its own');
  check(sm.draw(2).value(mapping) === 0, 'no hit before it is struck');
}

// what flashes on frames is thinned where it is shown: four strikes over a whole second are all kept, whatever the seconds' last bits
for (const fps of [24, 30, 60]) {
  const sm = scene({ events: { ...read.events, kick: Array.from({ length: 31 }, (_, index) => [index / 3, 1] as const) } });
  const veil = { opacity: 0 };
  sm.bind(veil, 'opacity', { from: 'kick', release: 0.01 }, { flash: true });
  let whole = 0;
  for (let n = 0; n <= 10 * fps; n += 1) {
    sm.frame(n, fps);
    whole += Number(veil.opacity === 1);
  }
  check(whole === 31, `at ${fps} frames a second ${whole} strikes of 31 are kept`);
}
