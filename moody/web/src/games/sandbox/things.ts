/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The world as data: its look settings and its things, read from a manifest's `world` against the
 * tables of `moody/game.json` (`world`), and the solid shape the simulation moves in, made from them.
 *
 * The tables are the one source of every setting's and field's type, range, and default: the
 * control plane refuses the agent's changes in their words, and this module reads a manifest by
 * the same rules, so a value can never mean one thing to one side and another to the other. It
 * reads leniently, since a game must play whatever it is handed: a value of the wrong type is
 * left at its default, a number out of its range is held to it, a thing without a usable `id` or
 * `shape`, or one past the limit, is left out, and each of these is named in a
 * {@link GameProblem} rather than stopping the world. A field the table does not name is ignored
 * and named the same way, and `null` reads as a field left out.
 *
 * A game that never changed its world has `world: null` and plays the table's `base` list with the
 * default look ({@link readWorld}); a changed one carries the whole list. Each thing comes out with
 * every field resolved ({@link Thing}), so the view compares two of them field by field to know
 * what changed, and {@link solidWorld} turns the solid ones into the simulation's columns.
 *
 * This module imports nothing from three and touches no page, so the simulation that reads it
 * runs under Node.
 * @module
 */
import game from '../../../../game.json' with { type: 'json' };
import type { GameProblem, GameWorld } from '../bridge';
import { FALL_DEPTH, type Column, type Rise, type World } from './world';

/** One field of a table: its type and what bounds it. */
interface FieldSpec {
  type: string;
  default?: unknown;
  min?: number;
  max?: number;
  size?: number;
  choices?: readonly string[];
  kinds?: readonly string[];
  shapes?: readonly string[];
}

/** The look settings, as the table types their defaults. */
export type Look = { -readonly [K in keyof typeof game.world.look]: (typeof game.world.look)[K]['default'] };

/** What a thing can be. */
export type Shape = (typeof game.world.thing.shape.choices)[number];

/** A thing with every field resolved: what it is, where, and how it looks and moves. */
export interface Thing {
  id: string;
  shape: Shape;
  /** Where the middle of its bottom stands, `[x, y, z]`. */
  at: [number, number, number];
  /** Its width, height, and depth before {@link Thing.turn}. */
  size: [number, number, number];
  /** Degrees about the upright axis. */
  turn: number;
  /** `#rrggbb`. */
  color: string;
  glow: number;
  metal: number;
  rough: number;
  opacity: number;
  grid: boolean;
  facets: boolean;
  solid: boolean;
  light: number;
  range: number;
  spin: number;
  bob: number;
  /** The name of its model file, or `null`. */
  model: string | null;
  /** The name of its picture file, or `null`. */
  image: string | null;
}

/** The fields of a thing the program draws from; the others in the table are the control plane's bookkeeping. */
const DRAWN: ReadonlySet<string> = new Set([
  'id',
  'shape',
  'at',
  'size',
  'turn',
  'color',
  'glow',
  'metal',
  'rough',
  'opacity',
  'grid',
  'facets',
  'solid',
  'light',
  'range',
  'spin',
  'bob',
  'model',
  'image',
]);

/** The world's limits. */
export const LIMITS = game.world.limits;

/** The scripts' limits. */
export const SCRIPT_LIMITS = game.scripts.limits;

/** A world read from a manifest: its look, its things, and what could not be read as given. */
export interface ReadWorld {
  look: Look;
  things: Thing[];
  problems: GameProblem[];
}

/**
 * Whether a value is a record.
 *
 * @param value The value.
 * @returns `true` for a non-null object that is not an array.
 */
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

/**
 * Whether a value is a list of numbers.
 *
 * @param value The value.
 * @returns `true` for an array of finite numbers.
 */
function isNumbers(value: unknown): value is number[] {
  return Array.isArray(value) && value.every((item) => typeof item === 'number' && Number.isFinite(item));
}

/**
 * Holds a number to a field's range.
 *
 * @param spec The field.
 * @param value The number.
 * @returns The number, within `min` and `max` where the field has them.
 */
function bound(spec: FieldSpec, value: number): number {
  return Math.min(spec.max ?? Infinity, Math.max(spec.min ?? -Infinity, value));
}

/**
 * Reads one value by its field's type.
 *
 * @param spec The field.
 * @param value The value given.
 * @returns The value to use, and why it differs from the one given where it does; `value` is
 *   `undefined` where nothing usable was given.
 */
export function readValue(spec: FieldSpec, value: unknown): { value: unknown; problem: string | null } {
  switch (spec.type) {
    case 'number': {
      if (typeof value !== 'number' || !Number.isFinite(value)) {
        return { value: undefined, problem: 'is not a number' };
      }
      const held = bound(spec, value);
      return { value: held, problem: held === value ? null : `is outside ${spec.min ?? '…'} to ${spec.max ?? '…'}; held to ${held}` };
    }
    case 'vector': {
      if (!isNumbers(value) || value.length !== spec.size) {
        return { value: undefined, problem: `is not a list of ${spec.size ?? 0} numbers` };
      }
      const held = value.map((item) => bound(spec, item));
      return {
        value: held,
        problem: held.every((item, index) => item === value[index]) ? null : `is outside ${spec.min ?? '…'} to ${spec.max ?? '…'}; held to it`,
      };
    }
    case 'color':
      return typeof value === 'string' && /^#[0-9a-fA-F]{6}$/.test(value)
        ? { value: value.toLowerCase(), problem: null }
        : { value: undefined, problem: 'is not a color like "#ff8800"' };
    case 'choice':
      return typeof value === 'string' && (spec.choices ?? []).includes(value)
        ? { value, problem: null }
        : { value: undefined, problem: `is not one of ${(spec.choices ?? []).join(', ')}` };
    case 'flag':
      return typeof value === 'boolean' ? { value, problem: null } : { value: undefined, problem: 'is not true or false' };
    case 'text':
      return typeof value === 'string' && value.length <= (spec.max ?? Infinity)
        ? { value, problem: null }
        : { value: undefined, problem: `is not a text of at most ${spec.max ?? 0} characters` };
    case 'file': {
      const ending = typeof value === 'string' ? (/\.([a-z0-9]+)$/i.exec(value)?.[1]?.toLowerCase() ?? '') : '';
      return typeof value === 'string' && (spec.kinds ?? []).includes(ending)
        ? { value, problem: null }
        : { value: undefined, problem: `is not the name of a ${(spec.kinds ?? []).join(', ')} file` };
    }
    default:
      return { value: undefined, problem: 'has a type the game does not know' };
  }
}

/** The look table by setting. */
const LOOK_TABLE: Readonly<Record<string, FieldSpec>> = game.world.look;
/** The thing table by field. */
const THING_TABLE: Readonly<Record<string, FieldSpec>> = game.world.thing;

/**
 * The look with every setting at its default.
 *
 * @returns A fresh copy, safe to change.
 */
export function defaultLook(): Look {
  const look: Record<string, unknown> = structuredClone(
    Object.fromEntries(Object.entries(game.world.look).map(([name, spec]) => [name, spec.default])),
  );
  if (!isLook(look)) {
    throw new Error('The look table is inconsistent.');
  }
  return look;
}

/**
 * Whether a record holds every look setting with its default's type.
 *
 * @param values The record.
 * @returns `true` for a {@link Look}.
 */
function isLook(values: Record<string, unknown>): values is Look {
  return Object.entries(game.world.look).every(([name, spec]) => typeof values[name] === typeof spec.default);
}

/**
 * Reads look settings over the defaults.
 *
 * @param given The settings the manifest names.
 * @param problems Where what could not be read is named.
 * @returns The look.
 */
function readLook(given: Record<string, unknown>, problems: GameProblem[]): Look {
  const look: Record<string, unknown> = { ...defaultLook() };
  for (const [name, value] of Object.entries(given)) {
    const spec = LOOK_TABLE[name];
    if (value === null) {
      continue;
    }
    if (spec === undefined) {
      problems.push({ where: name, message: `"${name}" is not a look setting; ignored.` });
      continue;
    }
    const read = readValue(spec, value);
    if (read.value !== undefined) {
      look[name] = read.value;
    }
    if (read.problem !== null) {
      problems.push({ where: name, message: `The look's "${name}" ${read.problem}.` });
    }
  }
  if (!isLook(look)) {
    throw new Error('The look table is inconsistent.');
  }
  return look;
}

/**
 * Resolves a thing's fields over the table's defaults.
 *
 * @param given The thing as the manifest holds it.
 * @param problems Where what could not be read is named.
 * @param taken The ids already in the world.
 * @returns The thing, or `null` where it has no usable `id` or `shape`.
 */
export function readThing(given: Record<string, unknown>, problems: GameProblem[], taken: ReadonlySet<string>): Thing | null {
  const rawId = given.id;
  const id = typeof rawId === 'string' && /^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$/.test(rawId) ? rawId : null;
  const where = typeof rawId === 'string' && rawId !== '' ? rawId.slice(0, 40) : 'world';
  if (id === null) {
    problems.push({ where, message: 'A thing has no id of letters, digits, and dashes; left out.' });
    return null;
  }
  if (taken.has(id)) {
    problems.push({ where, message: `Two things share the id "${id}"; the second is left out.` });
    return null;
  }
  const shapeRead = readValue(game.world.thing.shape, given.shape);
  const shape = game.world.thing.shape.choices.find((choice) => choice === shapeRead.value);
  if (shape === undefined) {
    problems.push({ where, message: `Its shape ${shapeRead.problem ?? 'is missing'}; left out.` });
    return null;
  }
  const values: Record<string, unknown> = {};
  for (const [name, spec] of Object.entries(THING_TABLE)) {
    values[name] = spec.default ?? null;
  }
  for (const [name, value] of Object.entries(given)) {
    if (name === 'id' || name === 'shape' || value === null) {
      continue;
    }
    const spec = THING_TABLE[name];
    if (spec === undefined) {
      problems.push({ where, message: `"${name}" is not a field of a thing; ignored.` });
      continue;
    }
    if (spec.shapes !== undefined && !spec.shapes.includes(shape)) {
      problems.push({ where, message: `"${name}" does not apply to a ${shape}; ignored.` });
      continue;
    }
    const read = readValue(spec, value);
    if (read.value !== undefined) {
      values[name] = read.value;
    }
    if (read.problem !== null) {
      problems.push({ where, message: `Its "${name}" ${read.problem}.` });
    }
  }
  return toThing(id, shape, values);
}

/**
 * Reads a resolved record into a {@link Thing}, its fields typed.
 *
 * @param id The thing's id.
 * @param shape Its shape.
 * @param values Every field, defaults filled in.
 * @returns The thing.
 */
function toThing(id: string, shape: Shape, values: Record<string, unknown>): Thing {
  const number = (name: string): number => {
    const value = values[name];
    return typeof value === 'number' ? value : 0;
  };
  const flag = (name: string): boolean => values[name] === true;
  const triple = (name: string): [number, number, number] => {
    const value = values[name];
    return isNumbers(value) ? [value[0] ?? 0, value[1] ?? 0, value[2] ?? 0] : [0, 0, 0];
  };
  const name = (field: string): string | null => {
    const value = values[field];
    return typeof value === 'string' ? value : null;
  };
  return {
    id,
    shape,
    at: triple('at'),
    size: triple('size'),
    turn: number('turn'),
    color: name('color') ?? game.world.thing.color.default,
    glow: number('glow'),
    metal: number('metal'),
    rough: number('rough'),
    opacity: number('opacity'),
    grid: flag('grid'),
    facets: flag('facets'),
    solid: flag('solid'),
    light: number('light'),
    range: number('range'),
    spin: number('spin'),
    bob: number('bob'),
    model: name('model'),
    image: name('image'),
  };
}

/**
 * Whether a thing gives off light: a light alone, or anything with a `light` above 0.
 *
 * @param thing The thing.
 * @returns `true` where it counts toward the lights limit.
 */
export function isLit(thing: Thing): boolean {
  return thing.light > 0;
}

/**
 * Reads the things of a world, leaving out what has no usable id or shape and what is past the limits.
 *
 * @param given The things as the manifest holds them.
 * @param problems Where what could not be read is named.
 * @returns The things, in the order given.
 */
export function readThings(given: readonly unknown[], problems: GameProblem[]): Thing[] {
  const things: Thing[] = [];
  const taken = new Set<string>();
  let lights = 0;
  for (const entry of given) {
    if (!isRecord(entry)) {
      problems.push({ where: 'world', message: 'A thing is not an object; left out.' });
      continue;
    }
    if (things.length >= LIMITS.things) {
      problems.push({ where: 'world', message: `The world holds at most ${LIMITS.things} things; the rest are left out.` });
      break;
    }
    const thing = readThing(entry, problems, taken);
    if (thing === null) {
      continue;
    }
    if (isLit(thing)) {
      if (lights >= LIMITS.lights) {
        problems.push({ where: thing.id, message: `The world has at most ${LIMITS.lights} lights; its light is off.` });
        thing.light = 0;
      } else {
        lights += 1;
      }
    }
    taken.add(thing.id);
    things.push(thing);
  }
  return things;
}

/**
 * Reads a manifest's world: `null` is the base world with the default look.
 *
 * @param world The manifest's world.
 * @returns The look, the things, and what could not be read as given.
 */
export function readWorld(world: GameWorld | null): ReadWorld {
  const problems: GameProblem[] = [];
  const look = readLook(world?.look ?? {}, problems);
  const things = readThings(world?.things ?? game.world.base, problems);
  return { look, things, problems };
}

/** The direction a ramp rises toward by its quarter turns, from none. */
const RISES: readonly Rise[] = ['+z', '+x', '-z', '-x'];

/**
 * The direction a ramp turned by an angle rises toward: its own +z, turned to the nearest quarter.
 *
 * @param turn The ramp's turn in degrees.
 * @returns The direction.
 */
function rampRise(turn: number): Rise {
  const quarter = ((Math.round(turn / 90) % 4) + 4) % 4;
  return RISES[quarter] ?? '+z';
}

/**
 * The upright box a thing collides by, at a height offset (a bob).
 *
 * The box holds the thing's footprint turned by its `turn`, so a thing turned by other than a
 * quarter collides by a box a little larger than it looks; a thing not turned collides by exactly
 * its size.
 *
 * @param thing The thing.
 * @param x Its x now.
 * @param y The height of its bottom now.
 * @param z Its z now.
 * @param floorTop The floor's height, below which a bottom stands on the floor's plane.
 * @returns The column.
 */
export function columnOf(thing: Thing, x: number, y: number, z: number, floorTop: number): Column {
  const angle = (thing.turn * Math.PI) / 180;
  const cos = Math.abs(Math.cos(angle));
  const sin = Math.abs(Math.sin(angle));
  const [width, height, depth] = thing.size;
  const halfX = (cos * width) / 2 + (sin * depth) / 2;
  const halfZ = (sin * width) / 2 + (cos * depth) / 2;
  return {
    x0: x - halfX,
    x1: x + halfX,
    z0: z - halfZ,
    z1: z + halfZ,
    bottom: y,
    top: y + height,
    rises: thing.shape === 'ramp' ? rampRise(thing.turn) : null,
    standing: y <= floorTop,
  };
}

/**
 * Whether a thing is solid to the player: it asks to be, and it is not a light alone.
 *
 * @param thing The thing.
 * @returns `true` where it collides.
 */
export function isSolid(thing: Thing): boolean {
  return thing.solid && thing.shape !== 'light';
}

/** The floor's top: the plane things at a height of 0 stand on. */
export const FLOOR_TOP = 0;

/**
 * The solid shape of a world: its floor and the columns of its solid things.
 *
 * @param look The look, whose `floorSize` and `spawn` it reads.
 * @param things The things.
 * @param place Where each thing is now, where it moves (a bob, a script); its `at` otherwise.
 * @returns The world the simulation moves in.
 */
export function solidWorld(
  look: Look,
  things: readonly Thing[],
  place: (thing: Thing) => readonly [number, number, number] = (thing) => thing.at,
): World {
  const [width = 0, depth = 0] = look.floorSize;
  const [spawnX = 0, spawnZ = 0] = look.spawn;
  const columns: Column[] = [];
  for (const thing of things) {
    if (isSolid(thing)) {
      const [x, y, z] = place(thing);
      columns.push(columnOf(thing, x, y, z, FLOOR_TOP));
    }
  }
  return {
    floor: width > 0 && depth > 0 ? { x0: -width / 2, x1: width / 2, z0: -depth / 2, z1: depth / 2 } : null,
    floorTop: FLOOR_TOP,
    columns,
    spawn: [spawnX, spawnZ],
    killHeight: FLOOR_TOP - FALL_DEPTH,
  };
}

/**
 * Whether two resolved things are the same in every field.
 *
 * @param a One.
 * @param b The other.
 * @returns `true` where nothing differs.
 */
export function sameThing(a: Thing, b: Thing): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}

/**
 * A thing's fields with a change laid over them, ready to be read again.
 *
 * A resolved thing carries every field, those its shape has no use for included (`facets` on a
 * box), and reading those back would name each as not applying. So only the fields that apply to
 * the shape the change leaves are carried over; a field the change itself gives is kept whatever
 * the shape, so one that does not apply is still named.
 *
 * @param thing The thing as it is.
 * @param change The fields to change.
 * @returns The fields to read.
 */
export function changedFields(thing: Thing, change: Record<string, unknown>): Record<string, unknown> {
  const shape = 'shape' in change ? change.shape : thing.shape;
  const kept: Record<string, unknown> = {};
  for (const [name, value] of Object.entries(thing)) {
    const shapes = THING_TABLE[name]?.shapes;
    if (shapes === undefined || shapes.some((one) => one === shape)) {
      kept[name] = value;
    }
  }
  return { ...kept, ...change, id: thing.id };
}

/**
 * The thing fields the table names that the program draws from, for a check that the two agree.
 *
 * @returns The names the table has and the program does not draw from, other than the control plane's bookkeeping.
 */
export function undrawnFields(): string[] {
  return Object.keys(THING_TABLE).filter((name) => !DRAWN.has(name) && !['started', 'finished', 'failed'].includes(name));
}

/** The base world as the simulation moves in it, with the default look. */
export const BASE_WORLD: World = solidWorld(defaultLook(), readWorld(null).things);
