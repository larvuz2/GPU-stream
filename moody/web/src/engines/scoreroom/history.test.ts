/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the one history of edits and silences (`history.ts`, `silence.ts`): random sequences of painting, silences of both
 * kinds, undo, and redo, against a plain list of states, over a stand-in for the program that keeps
 * the history of its own edits (`npm test -- scoreroom/history`). A failure throws.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import { History } from './history';
import type { Hands } from './part';
import { CLOSE_SEC, joined, Silences, type Silence } from './silence';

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

/** A stroke of the stand-in's. */
interface Stroke {
  id: string;
  startSec: number;
  endSec: number;
}

const unused = (): never => {
  throw new Error('not asked for');
};

/** The stand-in program, and the silences over it, as the room puts them together. */
class Bench {
  strokes: readonly Stroke[] = [];
  private readonly done: { mark: number; before: readonly Stroke[]; after: readonly Stroke[] }[] = [];
  private undone: { mark: number; before: readonly Stroke[]; after: readonly Stroke[] }[] = [];
  private seq = 0;
  readonly history: History;
  readonly silences: Silences;

  constructor() {
    this.history = new History(
      () => this.edit(),
      async (way) => {
        await Promise.resolve();
        this.step(way);
        return {};
      },
    );
    const hands: Hands = {
      tool: (name, args) => Promise.resolve(this.tool(name, isRecord(args) ? args : {})),
      sound: unused,
      serial: (work) => work(),
      refresh: () => Promise.resolve(),
      piece: () => ({ bpm: 120, barBeats: 4, markers: [], pieceSec: 10, strokes: this.strokes.length }),
      film: unused,
      still: unused,
      revision: unused,
      edit: () => this.edit(),
      note: (change, from) => {
        this.history.note(change, from);
      },
      read: unused,
      put: unused,
      place: unused,
      finished: unused,
      scoreName: unused,
      bring: unused,
      offer: unused,
      changed: () => undefined,
    };
    this.silences = new Silences(hands, { hold: () => undefined });
  }

  private edit(): number {
    return this.done.at(-1)?.mark ?? 0;
  }

  /** Edits, as anything painted does: what was undone is gone. */
  paint(after: readonly Stroke[]): void {
    this.seq += 1;
    this.done.push({ mark: this.seq, before: this.strokes, after });
    this.undone = [];
    this.strokes = after;
  }

  /** The program's own undo and redo, which its buttons press too. */
  step(way: 'undo' | 'redo'): void {
    // The program numbers what it writes on an undo as well.
    const one = way === 'undo' ? this.done.pop() : this.undone.pop();
    if (one === undefined) {
      throw new Error(`There is nothing to ${way}.`);
    }
    this.seq += 1;
    (way === 'undo' ? this.undone : this.done).push(one);
    this.strokes = way === 'undo' ? one.before : one.after;
  }

  private tool(name: string, args: Record<string, unknown>): unknown {
    if (name === 'list_strokes') {
      return { strokes: this.strokes.map(({ id, startSec, endSec }) => ({ strokeId: id, name: id, startSec, endSec, row: 0 })) };
    }
    if (name === 'edit_span' && isNumber(args.fromSec) && Array.isArray(args.strokeIds)) {
      const { fromSec } = args;
      const ids = args.strokeIds.filter(isString);
      this.paint(this.strokes.map((stroke) => (ids.includes(stroke.id) ? { ...stroke, endSec: fromSec } : stroke)));
      return {};
    }
    throw new Error(`${name} was not expected`);
  }

  state(): string {
    return JSON.stringify([this.strokes, this.silences.all()]);
  }
}

// What a review found: a silence that ended strokes, among edits, undone and redone whole.
const found = new Bench();
found.paint([{ id: 'drone', startSec: 0, endSec: 10 }]);
await found.silences.answer('silence.add', { fromSec: 6, toSec: 7 });
found.paint([...found.strokes, { id: 'impact', startSec: 7, endSec: 9 }]);
const whole = found.state();
for (const way of ['undo', 'undo', 'undo', 'redo', 'redo', 'redo'] as const) {
  await found.history[way]();
}
check(found.state() === whole && found.silences.all().length === 1, `three steps back and three again are where they began: ${found.state()}`);

// The other way round: a silence taken back is given up by the next edit, also once that is undone.
const given = new Bench();
given.paint([{ id: 'drone', startSec: 0, endSec: 10 }]);
await given.silences.answer('silence.add', { fromSec: 6, toSec: 7, resume: true });
await given.history.undo();
given.paint([...given.strokes, { id: 'impact', startSec: 7, endSec: 9 }]);
given.history.look();
await given.history.undo();
await given.history.redo();
check(given.silences.all().length === 0 && given.strokes.length === 2, 'a silence given up does not come back');

/** A number from 0 to 1 after the one before it, the same each run. */
function numbers(seed: number): () => number {
  let state = seed;
  return () => {
    state = (Math.imul(state, 1103515245) + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
}

/** A state of the plain model. */
interface Plain {
  strokes: readonly Stroke[];
  silences: readonly Silence[];
}

let undos = 0;
let redos = 0;
let refusals = 0;
for (let seed = 1; seed <= 600; seed += 1) {
  const next = numbers(seed * 7919);
  const bench = new Bench();
  // The model: every state there was, and which of them it stands at.
  let states: Plain[] = [{ strokes: [], silences: [] }];
  let at = 0;
  const did = (state: Plain): void => {
    states = [...states.slice(0, at + 1), state];
    at += 1;
  };
  const story: string[] = [];
  for (let turn = 0; turn < 30; turn += 1) {
    const now: Plain = states[at] ?? { strokes: [], silences: [] };
    const pick = next();
    const fromSec = Math.round(next() * 80) / 10;
    const toSec = fromSec + 0.5 + Math.round(next() * 10) / 10;
    if (pick < 0.2) {
      const stroke = { id: `${seed}-${turn}`, startSec: fromSec, endSec: fromSec + 1 + next() * 8 };
      story.push('paint');
      bench.paint([...bench.strokes, stroke]);
      // What is painted by hand may be seen only at the next thing asked for.
      if (next() < 0.5) {
        bench.history.look();
      }
      did({ strokes: [...now.strokes, stroke], silences: now.silences });
    } else if (pick < 0.45) {
      const resume = pick < 0.32;
      story.push(resume ? 'silence that resumes' : 'silence');
      await bench.silences.answer('silence.add', { fromSec, toSec, resume });
      const strokes = resume ? now.strokes : now.strokes.map((stroke) => (stroke.startSec < fromSec - 0.1 && stroke.endSec > toSec ? { ...stroke, endSec: fromSec + CLOSE_SEC } : stroke));
      did({ strokes, silences: joined(now.silences, { fromSec, toSec }) });
    } else if (pick < 0.5 && now.silences.length > 0) {
      story.push('remove');
      await bench.silences.answer('silence.remove', {});
      did({ strokes: now.strokes, silences: [] });
    } else {
      const way = pick < 0.77 ? 'undo' : 'redo';
      story.push(way);
      const to = at + (way === 'undo' ? -1 : 1);
      const refused = await bench.history[way]().then(
        () => false,
        () => true,
      );
      check(refused === (to < 0 || to >= states.length), `${story.join(', ')}: the last is ${refused ? 'refused' : 'done'} where the model ${refused ? 'has' : 'does not have'} a step`);
      if (refused) {
        refusals += 1;
      } else {
        at = to;
        undos += way === 'undo' ? 1 : 0;
        redos += way === 'redo' ? 1 : 0;
      }
    }
    const model = JSON.stringify([states[at]?.strokes, states[at]?.silences]);
    check(bench.state() === model, `${story.join(', ')}: ${bench.state()} is not ${model}`);
  }
}
check(undos > 2000 && redos > 1000 && refusals > 500, `the sequences step both ways, and past both ends: ${undos}, ${redos}, ${refusals}`);
