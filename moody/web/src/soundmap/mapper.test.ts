/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the control track and the mappings read from it, which run under Node with no page
 * (`npm test -- soundmap`). A failure throws.
 * @module
 */
import { beatAt, bentBeats, CONTROL_FORMAT, Control, decodeChannel, encodeChannel, openControl, readControl, rmsOfLevel, type ControlTrack } from './control';
import { check, near } from './fixtures/check';
import { curveOf, evaluate, Mapper, readerOf, readMapping, type Mapping } from './mapper';

/** A piece of four seconds at 100 frames a second: a step at 1 s, kicks, a cue, and a pulse of 120. */
const track: ControlTrack = {
  format: CONTROL_FORMAT,
  title: 'step',
  seconds: 4,
  rate: 100,
  tempo: { bpm: 120, offset: 0, meter: 4, confidence: 1 },
  beats: Array.from({ length: 9 }, (_, index) => index / 2),
  channels: {
    level: encodeChannel(Array.from({ length: 401 }, (_, index) => (index >= 100 && index < 300 ? 1 : 0))),
    // One frame alone, which a picture at 24 frames a second would step over.
    peak: encodeChannel(Array.from({ length: 401 }, (_, index) => (index === 210 ? 0.8 : 0))),
  },
  events: { kick: [[1, 1], [1.1, 0.2], [3, 0.5]] },
  cues: [
    { at: 1, name: 'door' },
    { at: 2, name: 'whale' },
    { at: 3, name: 'door' },
  ],
  stems: { 'Wonder bed': { channels: { level: encodeChannel([0, 0.5, 1]) }, events: { note: [[0.5, 1]] } } },
};
const control = new Control(track);

/**
 * Evaluates a mapping of the piece.
 *
 * @param mapping The mapping.
 * @param second The moment.
 * @param base The value already there.
 * @returns The value.
 */
function at(mapping: Mapping, second: number, base = 0): number {
  return evaluate(control, mapping, second, base);
}

// a channel comes back from its code within half a step, whatever its range
{
  const values = [-2, -1.3, 0, 0.7, 3];
  const back = decodeChannel(encodeChannel(values, -2, 3));
  for (const [index, value] of values.entries()) {
    near(back[index] ?? 0, value, 5 / 65535, 'a coded value');
  }
  check(encodeChannel([0.5]).data === 'AIA=', 'one half is not written as 0x8000, low byte first');
}

// a track survives its file, and what is not one is refused with a reason
{
  check(JSON.stringify(readControl(JSON.parse(JSON.stringify(track)))) === JSON.stringify(track), 'a track changes when it is written and read');
  for (const wrong of [null, {}, { format: 'moody.control/2' }, { ...track, rate: 0 }, { ...track, cues: [{}] }, { ...track, events: { kick: [['x']] } }]) {
    let refused = false;
    try {
      openControl(wrong);
    } catch {
      refused = true;
    }
    check(refused, `${JSON.stringify(wrong).slice(0, 60)} is taken for a control track`);
  }
}

// a channel is read on a line between its frames, held past the ends, and by its stem
near(control.at('level', 0.995), 0.5, 1e-4, 'the level between two frames');
check(control.at('level', -3) === 0 && control.at('peak', 99) === 0 && control.at('nothing', 1) === 0, 'a channel is read past its ends');
near(control.at('Wonder bed.level', 0.01), 0.5, 1e-4, 'a stem whose name has a space');
near(rmsOfLevel(0.5), 10 ** (-30 / 20), 1e-12, 'the amplitude of level 0.5');

// a hit between two pictures is found by the peak since the last, and missed by a plain reading
{
  const pictures = Array.from({ length: 96 }, (_, index) => index / 24);
  check(Math.max(...pictures.map((second) => control.at('peak', second))) < 0.5, 'the lone frame is not between two pictures');
  near(Math.max(...pictures.map((second) => control.peak('peak', second - 1 / 24, second))), 0.8, 1e-4, 'the peak since the last picture');
}

// the lag reaches 63 percent after its time constant and 90 after 2.303 of them
{
  const lag: Mapping = { from: 'level', attack: 0.1, release: 0.2 };
  near(at(lag, 1.09), 1 - Math.exp(-1), 1e-3, 'the attack after one time constant');
  near(at(lag, 0.99 + 0.2303), 0.9, 2e-3, 'the attack after 2.303 time constants');
  near(at(lag, 3.19), Math.exp(-1), 1e-3, 'the release after one time constant');
}

// a moment reads the same whatever was asked before it
{
  const mapping: Mapping = { from: 'level', attack: 0.05, release: 0.4, curve: 'smooth', to: [2, -1] };
  const seconds = [3.3, 0.2, 1.01, 3.3, 2.9, 1.02, 0];
  const forward = new Mapper(readerOf(new Control(track)));
  const sorted = new Map([...seconds].sort((one, other) => one - other).map((second) => [second, forward.value(mapping, second)]));
  check(seconds.every((second) => at(mapping, second) === sorted.get(second)), 'a value depends on the order it is asked in');
}

// an event rings from its strength, and a soft hit does not cut a loud one short
near(at({ from: 'kick', release: 0.2 }, 1), 1, 1e-12, 'a kick at its hit');
near(at({ from: 'kick', release: 0.2 }, 1.1), Math.exp(-0.5), 1e-12, 'a loud kick under a soft one');
near(at({ from: 'kick', attack: 0.1, release: 0.2 }, 3.05), 0.25, 1e-12, 'a kick half way up its attack');
check(at({ from: 'kick' }, 0.99) === 0, 'a kick sounds before it is struck');
near(at({ from: 'Wonder bed.note' }, 0.75), Math.exp(-1), 1e-12, 'the event of a stem');

// the beat, the bar, and the slow wave run on the pulse; a cue stays on
near(at({ from: 'beat' }, 0.625), 0.25, 1e-12, 'the beat');
near(at({ from: 'bar' }, 3), 0.5, 1e-12, 'the bar');
near(at({ from: 'beat', every: 3, phase: 0.5 }, 0.5), 1 / 3 + 0.5, 1e-12, 'a cycle of three beats started half way');
near(at({ from: 'lfo', every: 4 }, 0.5), 1, 1e-12, 'the top of a wave of four beats');
check(at({ from: 'cue:whale' }, 1.99) === 0 && at({ from: 'cue:whale' }, 2) === 1, 'the cue does not step');
near(at({ from: 'cue:whale', attack: 0.5 }, 2.5), 1 - Math.exp(-1), 1e-12, 'a cue that eases in');

// the way to a cue climbs to 1 at it and is gone, the way on from it climbs and stays, and a strike dies away, at each cue of the name
{
  const until = (second: number): number => at({ from: 'until:door', over: 0.5 }, second);
  check([0, 0.5, 0.75, 1, 1.5, 2.5, 2.75, 3, 4].map(until).join() === '0,0,0.5,0,0,0,0.5,0,0', 'the way there');
  near(until(1 - 1e-6), 1, 1e-5, 'the last moment before it');
  near(at({ from: 'until:whale' }, 1), 0.75, 1e-12, 'four seconds where no length is given');
  const since = (second: number): number => at({ from: 'since:door', over: 0.5 }, second);
  check([0.9, 1, 1.25, 1.5, 2.9, 3, 3.25, 4].map(since).join() === '0,0,0.5,1,1,0,0.5,1', 'the way on');
  check(at({ from: 'until:door', over: 0.5, attack: 9, release: 9 }, 0.75) === 0.5, 'neither is lagged');
  check(at({ from: 'hit:door', release: 0.5 }, 0.9) === 0 && at({ from: 'hit:door', release: 0.5 }, 3) === 1, 'a strike is nothing before and whole at it');
  near(at({ from: 'hit:door', release: 0.5 }, 1.5), Math.exp(-1), 1e-12, 'a strike dies away');
  check(at({ from: 'until:nobody', to: [3, 4] }, 1) === 3, 'a cue that is not there reads 0');
  near(at({ from: 'until:door', over: 0.5, curve: 'pow:2', to: [1, 3] }, 0.75), 1.5, 1e-12, 'the curve and the output apply');
}
near(at({ from: 'time', high: 4, to: [0, 100] }, 1), 25, 1e-12, 'the time');
check(at({ from: 'nowhere', to: [5, 9] }, 1) === 5, 'a source that is not there does not read as 0');

// without a pulse the beat stands still and the slow wave counts seconds
{
  const still = new Control({ ...track, tempo: null, beats: [] });
  check(evaluate(still, { from: 'beat' }, 1.3) === 0, 'a piece with no pulse has beats');
  near(evaluate(still, { from: 'lfo', every: 4 }, 1), 1, 1e-12, 'a wave of four seconds');
}

// a piece that breathes counts its own beats
{
  const tempo = { bpm: 100, offset: 1, meter: 4, confidence: 1 };
  const beats = [0.5, 1, 1.6, 2.3];
  check(bentBeats(tempo, beats).length === 4 && bentBeats({ ...tempo, bpm: 120 }, [1, 1.5, 2]).length === 0, 'the beats are not told from a grid');
  near(beatAt(tempo, beats, 1.3) ?? 0, 0.5, 1e-9, 'half way from the first beat of the bar');
  near(beatAt(tempo, beats, 3) ?? 0, 3, 1e-9, 'a beat past the last');
  near(beatAt(tempo, beats, 0.75) ?? 0, -0.5, 1e-9, 'a beat before the bar');
}

// each curve runs from 0 to 1, and the output may run backward and meet a base
for (const name of ['linear', 'smooth', 'ease-in', 'ease-out', 'pow:2.5', 'db', 'steps:4']) {
  check(curveOf(name)(0) === 0 && curveOf(name)(1) === 1, `${name} does not run from 0 to 1`);
}
near(curveOf('db')(0.5), 0.0316, 1e-4, 'half way in decibels');
near(curveOf('steps:4')(0.5), 2 / 3, 1e-12, 'the third of four steps');
check(at({ from: 'level', to: [1, 0.25] }, 2) === 0.25 && at({ from: 'level', to: [1, 0.25] }, 0.5) === 1, 'the output does not run backward');
check(at({ from: 'level', to: [0, 2], blend: 'add' }, 2, 3) === 5 && at({ from: 'level', to: [1, 2], blend: 'multiply' }, 2, 3) === 6, 'a base is not met');

// a mapping that cannot be meant is refused, and a name alone is one
check(readMapping('kick').from === 'kick', 'a name is not a mapping');
for (const wrong of [null, {}, { from: 'level', curve: 'wavy' }, { from: 'level', to: [1] }, { from: 'level', blend: 'over' }, { from: 'beat', every: 0 }, { from: 'level', attack: -1 }]) {
  let refused = false;
  try {
    readMapping(wrong);
  } catch {
    refused = true;
  }
  check(refused, `${JSON.stringify(wrong)} is taken for a mapping`);
}

// heard as it comes, the lag steps to the same place as it does over the track
{
  const mapping: Mapping = { from: 'level', attack: 0.08, release: 0.3 };
  const live = new Mapper({ ...readerOf(control), rate: null });
  for (let index = 0; index <= 350; index += 1) {
    near(live.value(mapping, index / 100), at(mapping, index / 100), 1e-9, `the lag at frame ${index}`);
  }
  check(live.value(mapping, 0.5) === 0, 'a seek back keeps the lag it had');
}

// with a pulse alone, which has no last frame, a beat with a lag goes on
{
  const alone = new Mapper(readerOf(new Control({ ...track, seconds: 0, tempo: { bpm: 120, offset: 0, meter: 4, confidence: 1 }, beats: [], channels: {}, events: {} })));
  const late = alone.value({ from: 'beat', release: 0.05 }, 30.45);
  near(alone.value({ from: 'beat', release: 0.05 }, 2.45), 0.9, 0.01, 'asked for after a later one');
  near(late, 0.9, 0.01, 'the end of a beat half a minute in');
}
