/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Moods: whole pieces written as the commands that paint them (`moods.json`), and how one is made
 * to fit a film.
 *
 * A mood is a list of steps, each a command and its arguments. A step may keep the `soundId` its
 * command answered under a name (`as`), and `"$name"` anywhere in a later step's arguments stands
 * for it. A mood is written for a film of {@link Mood.seconds} cut into scenes; {@link timeMap}
 * carries its times to a film of another length, moving its turns to the film's own scene marks
 * where they are near enough. The same steps are what `engine.run` takes.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import { late } from './late';

/** One command of a mood or of `engine.run`. */
export interface Step {
  /** The command. */
  call: string;
  /** Its arguments. */
  args: Record<string, unknown>;
  /** The name its `soundId` is kept under, or `null`. */
  as: string | null;
}

/** A whole piece for a film. */
export interface Mood {
  /** What `mood.paint` names it by. */
  id: string;
  /** What a person reads. */
  name: string;
  /** One line on what it is for. */
  line: string;
  /** The length of the film its times are written for. */
  seconds: number;
  /** Where its turns are. */
  scenes: { atSec: number; name: string }[];
  /** How it is painted. */
  steps: Step[];
}

/** How near a film's mark must be to a turn of the mood's to take it, as a share of the film. */
export const SNAP_SHARE = 0.12;
/** The shortest stroke a retimed mood paints, in seconds. */
const STROKE_LEAST_SEC = 0.1;

/**
 * Reads a list of steps.
 *
 * @param value What was given.
 * @returns The steps.
 * @throws Error naming the first that is not one.
 */
export function readSteps(value: unknown): Step[] {
  if (!Array.isArray(value)) {
    throw new Error('steps must be a list.');
  }
  return value.map((step: unknown, index) => {
    if (!isRecord(step) || !isString(step.call) || (step.args !== undefined && !isRecord(step.args)) || (step.as !== undefined && !isString(step.as))) {
      throw new Error(`Step ${index + 1} must have a call, and may have args (an object) and as (a name).`);
    }
    return { call: step.call, args: isRecord(step.args) ? step.args : {}, as: isString(step.as) ? step.as : null };
  });
}

/** The moods there are (`moodBook.ts`), loaded the first time they are offered or asked for. */
export const allMoods = late(async () => (await import('./moodBook')).MOODS);

/**
 * Reads the moods.
 *
 * @param value What `moods.json` holds.
 * @returns The moods.
 * @throws Error where it is not of that shape.
 */
export function readMoods(value: unknown): Mood[] {
  if (!Array.isArray(value)) {
    throw new Error('The moods are not a list.');
  }
  return value.map((mood: unknown) => {
    if (
      !isRecord(mood) ||
      !isString(mood.id) ||
      !isString(mood.name) ||
      !isString(mood.line) ||
      !isNumber(mood.seconds) ||
      mood.seconds <= 0 ||
      !Array.isArray(mood.scenes)
    ) {
      throw new Error('A mood needs an id, a name, a line, its seconds, scenes, and steps.');
    }
    const scenes = mood.scenes.map((scene: unknown) => {
      if (!isRecord(scene) || !isNumber(scene.atSec) || !isString(scene.name)) {
        throw new Error(`A scene of ${String(mood.id)} needs atSec and a name.`);
      }
      return { atSec: scene.atSec, name: scene.name };
    });
    return { id: mood.id, name: mood.name, line: mood.line, seconds: mood.seconds, scenes, steps: readSteps(mood.steps) };
  });
}

/**
 * Puts the kept values where a step's arguments name them.
 *
 * @param value The arguments, or a part of them.
 * @param names What was kept, by name.
 * @returns A copy with every `"$name"` replaced.
 * @throws Error where a name was never kept.
 */
export function withNames(value: unknown, names: ReadonlyMap<string, unknown>): unknown {
  if (isString(value) && value.startsWith('$')) {
    const name = value.slice(1);
    if (!names.has(name)) {
      throw new Error(`Nothing was kept as ${name}.`);
    }
    return names.get(name);
  }
  if (Array.isArray(value)) {
    return value.map((part) => withNames(part, names));
  }
  return isRecord(value) ? Object.fromEntries(Object.entries(value).map(([key, part]) => [key, withNames(part, names)])) : value;
}

/** A step that failed, and how far the list got. */
export class StepError extends Error {
  /** Its place in the list, from 0. */
  readonly index: number;

  /**
   * @param index Its place, from 0.
   * @param count How many steps there were.
   * @param call Its command.
   * @param why What the command said.
   */
  constructor(index: number, count: number, call: string, why: string) {
    super(`Step ${index + 1} of ${count} (${call}) failed: ${why}`);
    this.index = index;
  }
}

/**
 * Runs steps in order, stopping at the first that fails.
 *
 * Steps next to each other that `together` says may run at once are started at once, so none of
 * them may name what another of them keeps.
 *
 * @param steps The steps.
 * @param call Runs one command.
 * @param names What is kept, added to as the steps answer.
 * @param together Whether a step may run beside its neighbors.
 * @returns What each step answered.
 * @throws StepError for the first that failed.
 */
export async function runSteps(
  steps: readonly Step[],
  call: (name: string, args: Record<string, unknown>) => Promise<unknown>,
  names: Map<string, unknown>,
  together: (step: Step) => boolean = () => false,
): Promise<unknown[]> {
  const results: unknown[] = [];
  const run = async (step: Step, index: number): Promise<void> => {
    try {
      const args = withNames(step.args, names);
      const result = await call(step.call, isRecord(args) ? args : {});
      results[index] = result;
      if (step.as !== null) {
        if (!isRecord(result) || result.soundId === undefined) {
          throw new Error(`It answered no soundId to keep as ${step.as}.`);
        }
        names.set(step.as, result.soundId);
      }
    } catch (failure) {
      throw new StepError(index, steps.length, step.call, isRecord(failure) && isString(failure.message) ? failure.message : String(failure));
    }
  };
  for (let index = 0; index < steps.length; ) {
    let end = index;
    for (let next = steps[end]; next !== undefined && together(next); next = steps[end]) {
      end += 1;
    }
    end = Math.max(end, index + 1);
    const at = index;
    // All are waited for, so that none is still at work when a failure is told.
    const settled = await Promise.allSettled(steps.slice(at, end).map((step, offset) => run(step, at + offset)));
    const failed = settled.find((one) => one.status === 'rejected');
    if (failed !== undefined) {
      throw failed.reason;
    }
    index = end;
  }
  return results;
}

/**
 * Carries a mood's times to a film.
 *
 * The map runs straight between knots: the two ends, and each turn of the mood's. A turn takes
 * the film's mark nearest where it would fall in proportion, when that mark is within
 * {@link SNAP_SHARE} of the film's length and lies between the turn before and where the turn after
 * would fall; else it falls in proportion, so the turns keep their order.
 *
 * @param turns Where the mood's scenes start.
 * @param marks Where the film's scenes start.
 * @param moodSec The length the mood is written for.
 * @param filmSec The film's length.
 * @returns A time of the mood's, to the film's.
 */
export function timeMap(turns: readonly number[], marks: readonly number[], moodSec: number, filmSec: number): (atSec: number) => number {
  const inner = turns.filter((at) => at > 0 && at < moodSec).sort((one, other) => one - other);
  const proportional = (at: number): number => (at / moodSec) * filmSec;
  const knots: [number, number][] = [[0, 0]];
  inner.forEach((turn, index) => {
    const here = proportional(turn);
    const before = knots.at(-1)?.[1] ?? 0;
    const after = proportional(inner[index + 1] ?? moodSec);
    const near = marks
      .filter((mark) => mark > before && mark < after && Math.abs(mark - here) <= SNAP_SHARE * filmSec)
      .sort((one, other) => Math.abs(one - here) - Math.abs(other - here))[0];
    knots.push([turn, near ?? Math.max(here, before)]);
  });
  knots.push([moodSec, filmSec]);
  return (atSec) => {
    const at = Math.min(Math.max(atSec, 0), moodSec);
    const next = knots.findIndex(([from]) => from >= at);
    const [toFrom, to] = knots[Math.max(next, 1)] ?? [moodSec, filmSec];
    const [fromFrom, from] = knots[Math.max(next, 1) - 1] ?? [0, 0];
    return from + ((at - fromFrom) / (toFrom - fromFrom)) * (to - from);
  };
}

/** The rows a stroke of the usual brush covers, and the fade of one cut short. */
const STROKE_ROWS = 2;
const CUT_FADE_SEC = 0.05;

/** Whether a stroke of a mood is a thing that happens once. */
const happensOnce = (stroke: unknown): boolean => isRecord(stroke) && isNumber(stroke.lands);

/**
 * Ends a stroke where the next one on its rows begins. Two that share a row fade into each other for
 * as long as they overlap, which would take the front off the hit that comes.
 *
 * @param stroke The stroke.
 * @param all All of them.
 * @returns It, as long as nothing else begins on its rows.
 */
function cutShort(stroke: unknown, all: readonly unknown[]): unknown {
  if (!isRecord(stroke) || !isNumber(stroke.startSec) || !isNumber(stroke.durationSec)) {
    return stroke;
  }
  const { startSec, durationSec } = stroke;
  const rowOf = (one: Record<string, unknown>): number => (isNumber(one.row) ? one.row : 0);
  const next = all.flatMap((other) =>
    isRecord(other) && isNumber(other.startSec) && Math.abs(rowOf(other) - rowOf(stroke)) < STROKE_ROWS && other.startSec >= startSec + STROKE_LEAST_SEC
      ? [other.startSec]
      : [],
  );
  const length = Math.min(...next) - startSec;
  return length < durationSec ? { ...stroke, durationSec: Math.floor(length * 1000 + 1e-6) / 1000, fadeOutSec: CUT_FADE_SEC } : stroke;
}

/**
 * What lands of each sound of a mood that happens once, by the sound's name, which is what a painted
 * stroke still has of it.
 *
 * @param mood The mood.
 * @returns The second of each such sound that is put on its moment.
 */
export function landings(mood: Mood): Map<string, number> {
  const names = new Map<string, string>(mood.steps.flatMap(({ as, args }) => (as !== null && isString(args.name) ? [[`$${as}`, args.name] as const] : [])));
  const strokes = mood.steps.flatMap(({ args }): unknown[] => (Array.isArray(args.strokes) ? args.strokes : []));
  return new Map(
    strokes.flatMap((stroke) => {
      const name = isRecord(stroke) ? names.get(String(stroke.soundId)) : undefined;
      return isRecord(stroke) && name !== undefined && isNumber(stroke.lands) ? [[name, stroke.lands] as const] : [];
    }),
  );
}

/**
 * The arguments of an `add_strokes` with each stroke moved and stretched to the film, its fades
 * kept within it. Strokes are not snapped to the beat, which would move them off the film's marks.
 *
 * A stroke that says `lands` is a thing that happens once, such as a hit or a riser: it keeps its
 * length, since a stroke longer than its sound plays it again, and the second of it that `lands`
 * names is what is moved. Its tail ends where a shorter film brings the next stroke of its rows
 * sooner.
 *
 * @param args The mood's arguments.
 * @param map The mood's times to the film's ({@link timeMap}).
 * @returns The arguments for the film.
 */
export function retimed(args: Record<string, unknown>, map: (atSec: number) => number): Record<string, unknown> {
  const strokes: unknown[] = Array.isArray(args.strokes) ? args.strokes : [];
  // Down, never up: a stroke a rounding past the end of the piece is refused.
  const thousandths = (value: number): number => Math.floor(value * 1000 + 1e-6) / 1000;
  const laid = strokes.map((stroke) => {
    if (!isRecord(stroke) || !isNumber(stroke.startSec) || !isNumber(stroke.durationSec)) {
      return stroke;
    }
    if (isNumber(stroke.lands)) {
      const once = Object.fromEntries(Object.entries(stroke).filter(([key]) => key !== 'lands'));
      const at = map(stroke.startSec + stroke.lands) - stroke.lands;
      const start = thousandths(Math.max(0, at));
      const room = map(Number.POSITIVE_INFINITY) - start;
      const late = at < 0 ? { phaseSec: thousandths((isNumber(stroke.phaseSec) ? stroke.phaseSec : 0) - at) } : {};
      const length = Math.min(stroke.durationSec + Math.min(0, at), room);
      return { ...once, ...late, startSec: start, durationSec: thousandths(Math.max(STROKE_LEAST_SEC, length)) };
    }
    const start = thousandths(map(stroke.startSec));
    const length = thousandths(Math.max(STROKE_LEAST_SEC, thousandths(map(stroke.startSec + stroke.durationSec)) - start));
    const fades = Object.fromEntries(
      ['fadeInSec', 'fadeOutSec'].flatMap((key) => {
        const fade = stroke[key];
        return isNumber(fade) ? [[key, thousandths(Math.min(fade, length))]] : [];
      }),
    );
    return { ...stroke, ...fades, startSec: start, durationSec: length };
  });
  return { ...args, snap: false, strokes: laid.map((stroke, index) => (happensOnce(strokes[index]) ? cutShort(stroke, laid) : stroke)) };
}

/**
 * Where painted strokes go when a mood is fitted anew: each place of the piece keeps its share of
 * the way between the same two turns. Strokes moved by hand meanwhile move with the turns around
 * them.
 *
 * @param strokes The strokes there are, as `list_strokes` tells them.
 * @param turns The times of the mood that stand for its turns.
 * @param from Where the mood's times were put.
 * @param to Where they belong.
 * @param moodSec The mood's own length.
 * @param once What lands of the sounds that happen once ({@link landings}).
 * @returns The updates for `update_strokes`.
 */
export function refitted(
  strokes: readonly unknown[],
  turns: readonly number[],
  from: (atSec: number) => number,
  to: (atSec: number) => number,
  moodSec: number,
  once: ReadonlyMap<string, number> = new Map(),
): Record<string, unknown>[] {
  const knots: [number, number][] = [[from(0), to(0)]];
  for (const turn of [...turns].sort((one, other) => one - other).concat(moodSec)) {
    if (turn <= moodSec && from(turn) > (knots.at(-1)?.[0] ?? 0)) {
      knots.push([from(turn), to(turn)]);
    }
  }
  const map = (atSec: number): number => {
    const next = Math.max(knots.findIndex(([at]) => at >= atSec), 1);
    const [fromFrom, fromTo] = knots[next - 1] ?? [0, 0];
    const [toFrom, toTo] = knots[next] ?? knots.at(-1) ?? [moodSec, moodSec];
    const at = Math.min(Math.max(atSec, fromFrom), toFrom);
    return fromTo + ((at - fromFrom) / (toFrom - fromFrom || 1)) * (toTo - fromTo);
  };
  // Past the last turn is the piece's end.
  const end = knots.at(-1)?.[0] ?? moodSec;
  const known = strokes.map((stroke) => {
    const lands = isRecord(stroke) ? once.get(String(stroke.name)) : undefined;
    return isRecord(stroke) && lands !== undefined ? { ...stroke, lands } : stroke;
  });
  const moved = retimed({ strokes: known }, (atSec) => map(Math.min(atSec, end))).strokes;
  return (Array.isArray(moved) ? moved : []).flatMap((stroke: unknown) => {
    if (!isRecord(stroke) || typeof stroke.strokeId !== 'string') {
      return [];
    }
    const { strokeId, startSec, durationSec, fadeInSec, fadeOutSec } = stroke;
    return [{ strokeId, startSec, durationSec, fadeInSec, fadeOutSec }];
  });
}
