/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the silences (`silence.ts`): what the gain is over one, what it does to a render, and that it is set on the sound's clock as the music starts, stops, and is moved (`npm test -- scoreroom`). A failure throws.
 * @module
 */
import { isNumber, isRecord } from '../../lib/narrow';
import { History } from './history';
import type { Hands } from './part';
import { CLOSE_SEC, gainAt, gainOver, Gates, joined, OPEN_SEC, Silences, type Silence } from './silence';
import { cutWav, readSample, wavShape } from './wav';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

// The gain.
const one: Silence[] = [{ fromSec: 2, toSec: 2.5 }];
check(gainAt(one, 2) === 1 && gainAt(one, 2.5) === 1 && gainAt(one, 1) === 1 && gainAt(one, 3) === 1, 'outside a silence, and on both its ends, all is heard');
check(gainAt(one, 2 + CLOSE_SEC) < 1e-9 && gainAt(one, 2.3) === 0 && gainAt(one, 2.5 - OPEN_SEC) < 1e-9, 'in it, nothing');
check(Math.abs(gainAt(one, 2 + CLOSE_SEC / 2) - 0.5) < 1e-9, 'with a fade between');
check(JSON.stringify(joined(one, { fromSec: 2.4, toSec: 3 })) === '[{"fromSec":2,"toSec":3}]' && joined(one, { fromSec: 1, toSec: 1.5 })[0]?.fromSec === 1, 'two that meet are one, and they stay in order');

// The commands, and the render.
const held: (readonly Silence[])[] = [];
let changes = 0;
const unused = (): never => {
  throw new Error('not asked for');
};
const asked: { name: string; args: unknown }[] = [];
/** The program's own history: how many edits there were, and the one undo takes back next. */
let edits = 0;
let edit = 0;
const hands: Hands = {
  tool: (name, args) => {
    asked.push({ name, args });
    if (name === 'edit_span') {
      edits += 1;
      edit = edits;
    } else if (name === 'undo' || name === 'redo') {
      edit += name === 'undo' ? -1 : 1;
    }
    const stroke = (strokeId: string, startSec: number, endSec: number): unknown => ({ strokeId, name: strokeId, startSec, endSec, row: 0 });
    return Promise.resolve(name === 'list_strokes' ? { strokes: [stroke('Bed', 0, 8), stroke('Ends in it', 1, 2.2), stroke('Hit', 2.5, 4), stroke('Before', 0, 1)] } : {});
  },
  sound: unused,
  serial: (work) => work(),
  refresh: () => Promise.resolve(),
  piece: () => ({ bpm: 120, barBeats: 4, markers: [], pieceSec: 8, strokes: 1 }),
  film: unused,
  still: unused,
  revision: unused,
  edit: () => edit,
  note: (change, from) => {
    history.note(change, from);
  },
  read: unused,
  put: unused,
  place: unused,
  finished: unused,
  scoreName: unused,
  bring: unused,
  offer: unused,
  changed: () => {
    changes += 1;
  },
};
const history = new History(
  () => edit,
  async (way) => {
    await hands.tool(way, {});
    return {};
  },
);
const silences = new Silences(hands, { hold: (all) => held.push(all) });
check(silences.finishing() === null && silences.saved() === undefined, 'with none, the render is left as it is');
await silences.answer('silence.add', { fromSec: 2, toSec: 2.5, resume: true });
check(asked.length === 0, 'with resume, no stroke is touched');
await silences.answer('silence.remove', {});
const added = await silences.answer('silence.add', { fromSec: 2, toSec: 2.5 });
check(isRecord(added) && JSON.stringify(added.ended) === '["Bed"]', 'what would sound on past it is ended, and named');
check(JSON.stringify(asked.at(-1)) === '{"name":"edit_span","args":{"action":"delete","fromSec":2.03,"toSec":8,"strokeIds":["Bed"]}}', `in one step, where the silence has closed: ${JSON.stringify(asked.at(-1))}`);
check(held.at(-1)?.length === 1 && changes === 3, 'one added is held, and is a change to save');
for (const wrong of [{ fromSec: 3, toSec: 3 }, { fromSec: 9, toSec: 10 }, { fromSec: 3 }]) {
  let refused = '';
  try {
    await silences.answer('silence.add', wrong);
  } catch (failure) {
    refused = String(failure);
  }
  check(refused !== '', `${JSON.stringify(wrong)} is refused`);
}

const rate = 48000;
const empty = new Uint8Array(48);
const header = new DataView(empty.buffer);
empty.set(new TextEncoder().encode('RIFF'), 0);
empty.set(new TextEncoder().encode('WAVEfmt '), 8);
header.setUint32(16, 16, true);
header.setUint16(20, 1, true);
header.setUint16(22, 1, true);
header.setUint32(24, rate, true);
header.setUint16(34, 16, true);
empty.set(new TextEncoder().encode('data'), 36);
header.setUint32(40, 2, true);
const wav = cutWav(empty, 4);
const view = new DataView(wav.buffer);
for (let at = 44; at < wav.length; at += 2) {
  view.setInt16(at, 20000, true);
}
const quiet = silences.finishing()?.over(wav) ?? wav;
const { dataAt, frames } = wavShape(quiet);
const sampleAt = (atSec: number): number => readSample(new DataView(quiet.buffer), dataAt + Math.round(atSec * rate) * 2, 2);
check(frames === 4 * rate && sampleAt(1.99) === 20000 && sampleAt(2.5) === 20000, 'a render keeps its length, and its sound to either end');
check([2.031, 2.2, 2.4, 2.4965].every((atSec) => sampleAt(atSec) === 0), 'and holds nothing at all between');
let step = 0;
for (let frame = 1; frame < frames; frame += 1) {
  step = Math.max(step, Math.abs(sampleAt(frame / rate) - sampleAt((frame - 1) / rate)));
}
check(step < 200, `without a click: the largest step is ${step} of 20000`);
const [stem] = silences.within([{ rate: 1000, channels: [new Float32Array(4000).fill(1)] }]);
check(stem?.channels[0]?.[2200] === 0 && stem.channels[0][1999] === 1 && stem.channels[0][2500] === 1, 'nor do the sounds rendered one by one');

const kept = silences.saved();
await silences.answer('silence.remove', { atSec: 2.2 });
check(silences.finishing() === null, 'one is taken away by a second in it');
await silences.restore(kept);
check(held.at(-1)?.[0]?.toSec === 2.5, 'and a saved piece has its own again');
await silences.restore(undefined);
check(held.at(-1)?.length === 0, 'where another has none');

// What was saved and cannot be read stays as it was written, until the silences are changed.
const later = [{ fromSec: 1, toSec: 2, depth: 0.5 }, { at: 'the hit' }];
await silences.restore(later);
check(silences.saved() === later && silences.all().length === 1, 'a saved entry this page reads in part is saved again whole');
await silences.answer('silence.add', { fromSec: 5, toSec: 6, resume: true });
check(JSON.stringify(silences.saved()) === '[{"fromSec":1,"toSec":2},{"fromSec":5,"toSec":6}]', 'and gives way to what is set since');

// A silence belongs to its piece, and is a step of its history.
silences.begin();
history.clear();
check(silences.all().length === 0 && held.at(-1)?.length === 0 && silences.saved() === undefined && (await history.undoOwn()) === null, 'a fresh piece begins with none, and nothing to take back');
const undone = (): number => asked.filter(({ name }) => name === 'undo').length;
await silences.answer('silence.add', { fromSec: 2, toSec: 2.5, resume: true });
check((await history.undoOwn()) !== null && silences.all().length === 0 && undone() === 0, 'one that ended nothing is taken back alone, and no work before it');
check('silences' in (await history.redo()) && silences.all().length === 1, 'and comes again');
edits += 1;
edit = edits;
check((await history.undoOwn()) === null && silences.all().length === 1, 'an edit made after it is taken back ahead of it');
edit -= 1;
check((await history.undoOwn()) !== null && silences.all().length === 0, 'then it is its turn');
await silences.answer('silence.add', { fromSec: 2, toSec: 2.5 });
check((await history.undoOwn()) !== null && silences.all().length === 0 && undone() === 1, 'the strokes one ended come back with it, in one step');
check('silences' in (await history.redo()) && silences.all().length === 1 && asked.at(-1)?.name === 'redo', 'and end again with it');
await silences.answer('silence.remove', {});
check((await history.undoOwn()) !== null && silences.all().length === 1, 'one taken away is a step too');

// An export holds them in every pass.
const pass = { passes: 3, shape: 'one-shot' } as const;
check([2.2, 10.2, 18.2].every((atSec) => gainOver(one, atSec, 8, pass) === 0) && [1, 9, 26.2].every((atSec) => gainOver(one, atSec, 8, pass) === 1), 'each pass holds the silence, and what rings on after the last does not');
check(gainOver(one, 26.2, 8, { ...pass, shape: 'fade-out' }) === 0, 'while the piece goes on, fading out, it holds it again');
check(gainOver([{ fromSec: 7.5, toSec: 9 }], 8, 8, pass) === 1 && gainOver([{ fromSec: 7.5, toSec: 9 }], 8.5, 8, { ...pass, passes: 1 }) === 0, 'and one past the piece’s end reaches into what rings on, not into the next pass');

// Live: a stand-in for the gain and its clock.
const set: string[] = [];
const context = { currentTime: 100 };
const gain = {
  cancelScheduledValues: () => set.push('clear'),
  setValueAtTime: (value: number, at: number) => set.push(`${value.toFixed(2)}@${at.toFixed(3)}`),
  linearRampToValueAtTime: (value: number, at: number) => set.push(`to ${value.toFixed(2)}@${at.toFixed(3)}`),
};
const clock = { playing: false, positionSec: 0 };
const node: unknown = { context, gain };
const isGain = (value: unknown): value is GainNode => isRecord(value) && isRecord(value.context) && isNumber(value.context.currentTime);
check(isGain(node), 'the stand-in is there');
if (isGain(node)) {
  const gates = new Gates({ gate: () => ({ node, beganAt: () => (clock.playing ? context.currentTime - clock.positionSec : null) }) });
  gates.keep();
  check(set.length === 0, 'with no silence the gain is never touched');
  gates.hold(one);
  check(set.join() === 'clear,1.00@100.000', 'while the music stands it is open');
  clock.playing = true;
  clock.positionSec = 1;
  gates.keep();
  check(set.slice(2).join() === 'clear,1.00@100.000,1.00@101.000,to 0.00@101.030,0.00@101.497,to 1.00@101.500', `playing, it is set ahead on the sound’s clock: ${set.slice(2).join()}`);
  context.currentTime += 0.05;
  clock.positionSec += 0.0505;
  const before = set.length;
  gates.keep();
  check(set.length === before, 'and left alone while the music runs on');
  clock.positionSec = 2.2;
  gates.keep();
  check(set.slice(before).join() === 'clear,0.00@100.050,0.00@100.347,to 1.00@100.350', `moved into it, it starts closed: ${set.slice(before).join()}`);
  clock.playing = false;
  gates.keep();
  check(set.at(-1) === '1.00@100.050', 'stopped, it is open again');
}
