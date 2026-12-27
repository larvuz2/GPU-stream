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
 * A creature or a piece of scenery left without a size, health, or pace takes its species' or
 * kind's own (`world.natural`), and a creature is not solid unless asked. A `count` of scenery is
 * scattered over its `spread` by {@link scatterOf}, the same places on every load, which the view
 * draws and {@link solidWorld} collides with.
 *
 * A game's play settings (its action, view, goal, and ambient sound) are read the same way
 * ({@link readPlay}), a setting left out taking the one its action comes with (`world.weapons`).
 *
 * This module imports nothing from three and touches no page, so the simulation that reads it
 * runs under Node.
 * @module
 */
import game from '../../../../game.json' with { type: 'json' };
import type { GameProblem, GameWorld } from '../bridge';
import { courseOf, STYLES, type Place } from './path';
import { FALL_DEPTH, type Column, type Rise, type World } from './world';

/** One field of a table: its type and what bounds it. */
interface FieldSpec {
  type: string;
  default?: unknown;
  min?: number;
  max?: number;
  size?: number;
  /** The fewest and the most places of `points`. */
  count?: readonly number[];
  choices?: readonly string[];
  kinds?: readonly string[];
  shapes?: readonly string[];
}

/** The look settings, as the table types their defaults. */
export type Look = { -readonly [K in keyof typeof game.world.look]: (typeof game.world.look)[K]['default'] };

/** What a thing can be. */
export type Shape = (typeof game.world.thing.shape.choices)[number];

/**
 * The choices of the fields and settings that the view tells apart. JSON reads as plain strings, so
 * they are listed here for the types, and `world.test.ts` holds each list to `game.json`'s.
 */
export const SPECIES = ['deer', 'boar', 'wolf', 'fox', 'rabbit', 'bear', 'bird', 'zombie', 'person', 'cat', 'dog'] as const;
export const BEHAVIORS = ['wander', 'stand', 'flee', 'chase'] as const;
export const KINDS = ['tree', 'pine', 'rock', 'bush', 'grass', 'flowers', 'log', 'stump', 'fence', 'cabin', 'cactus', 'mountain', 'tent', 'crate', 'barrel',
  'car', 'truck', 'boat', 'ship', 'plane', 'fish', 'slime', 'coin', 'gem', 'heart', 'star', 'bomb', 'flag', 'tower', 'cloud',
  'carrot', 'tomato', 'pumpkin', 'wheat', 'sprout', 'pawn', 'rook', 'knight', 'bishop', 'queen', 'king', 'disc'] as const;
export const ACTIONS = ['none', 'rifle', 'shotgun', 'pistol', 'bow', 'blaster', 'water', 'wand', 'camera', 'ball', 'cast'] as const;
export const VIEWS = ['auto', 'first', 'shoulder', 'third', 'top', 'side', 'fixed'] as const;
export const MOVES = ['walk', 'drive', 'fly', 'lanes', 'grid', 'none'] as const;
export const RIDES = ['figure', 'none', 'car', 'truck', 'boat', 'ship', 'plane', 'cat', 'dog', 'fox', 'wolf', 'rabbit', 'bear', 'deer', 'boar', 'bird'] as const;
/** The rides that are vehicles. */
export const VEHICLES = ['car', 'truck', 'boat', 'ship', 'plane'] as const;
/** The rides that are animals, built as the creatures are. */
export const BEASTS = ['cat', 'dog', 'fox', 'wolf', 'rabbit', 'bear', 'deer', 'boar', 'bird'] as const;
export const LANGUAGES = ['en', 'es', 'fr', 'de', 'it', 'pt', 'ja', 'ko', 'zh'] as const;
export const ICONS = ['none', 'circle', 'square', 'triangle', 'diamond', 'star', 'heart', 'drop', 'leaf', 'moon', 'sun', 'bolt', 'fish', 'apple', 'carrot',
  'crown', 'skull', 'coin', 'flower', 'arrow', 'cross', 'check', 'bomb', 'bell', 'cloud', 'gem', 'shield', 'sword', 'music', 'paw'] as const;
export const GOALS = ['none', 'clear'] as const;
export const AMBIENCES = ['none', 'forest', 'night', 'wind', 'rain', 'crowd', 'farm', 'room'] as const;
export const OUTFITS = ['hunter', 'soldier', 'explorer', 'villager', 'zombie', 'robot'] as const;
export const HATS = ['none', 'cap', 'brim', 'helmet', 'beret', 'hood'] as const;
export const HAIRS = ['none', 'short', 'long', 'bun'] as const;
export const BUILDS = ['slim', 'regular', 'sturdy'] as const;
export const FACES = ['person', 'zombie', 'robot'] as const;
export const GORES = ['none', 'little', 'moderate', 'much'] as const;

/** How much a hit throws and leaves. */
export type Gore = (typeof GORES)[number];

/** How a person made by code looks. */
export interface PersonLook {
  /** The jacket's color. */
  top: string;
  trousers: string;
  boots: string;
  hat: (typeof HATS)[number];
  hatColor: string;
  hair: (typeof HAIRS)[number];
  hairColor: string;
  skin: string;
  build: (typeof BUILDS)[number];
  /** Whether it has a person's, a zombie's, or a robot's face. */
  face: (typeof FACES)[number];
}

/** The words the game puts on screen, in the player's language. */
export interface Words {
  /** When something falls, with `{name}` for what. */
  downText: string;
  /** Before the goal's count. */
  scoreText: string;
  /** When the goal is reached, with `{count}` and `{time}`. */
  winText: string;
  /** How to start again; empty for the built-in line. */
  againText: string;
  reloadText: string;
  /** The controls' line; empty for the built-in one. */
  hintText: string;
  /** The touch buttons' labels. */
  fireText: string;
  jumpText: string;
  dashText: string;
  zoomText: string;
}

/** The kit's own words in one language, beside the settings' texts (`world.words`). */
export type KitWords = typeof game.world.words.en;

/** A language the kit speaks. */
export type Language = (typeof LANGUAGES)[number];

/** A picture a tile draws. */
export type Icon = (typeof ICONS)[number];
/** How the player moves. */
export type Move = (typeof MOVES)[number];
/** What the player is. */
export type Ride = (typeof RIDES)[number];
/** Which creature an `animal` is. */
export type Species = (typeof SPECIES)[number];
/** What a creature does by itself. */
export type Behavior = (typeof BEHAVIORS)[number];
export const STANCES = ['none', 'sit', 'lie', 'dive', 'cheer'] as const;
export type Stance = (typeof STANCES)[number];
/** Which piece of scenery. */
export type SceneryKind = (typeof KINDS)[number];
/** What the player does with a click or the Fire button. */
export type Action = (typeof ACTIONS)[number];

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
  /** Degrees it leans forward, the way it faces, and sideways, toward +x when `turn` is 0; drawn only. */
  tilt: number;
  lean: number;
  /** The pose a creature holds in place of moving its limbs. */
  pose: Stance;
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
  /** Which creature an `animal` is. */
  species: Species;
  /** What a `person` wears. */
  outfit: (typeof OUTFITS)[number];
  /** What the game calls it on screen, or `null`. */
  label: string | null;
  /** What a creature does by itself. */
  behavior: Behavior;
  /** A creature's running speed in m/s. */
  pace: number;
  /** The damage it takes before it falls or bursts; 0 cannot be hurt. */
  health: number;
  /** Which piece of `scenery`. */
  kind: SceneryKind;
  /** The picture drawn on a `tile`, and its color or `null` for its own. */
  icon: Icon;
  ink: string | null;
  /** A tile's color face down, or `null` for its `color`. */
  back: string | null;
  /** Words on a `tile`. */
  text: string;
  /** Whether a `tile` shows its back. */
  down: boolean;
  /** How many copies of a piece of scenery are scattered. */
  count: number;
  /** The width and depth a `count` is scattered over. */
  spread: [number, number];
  /** The places a `path` runs through, its width in meters, whether it is a loop, and its look. */
  points: Place[];
  width: number;
  closed: boolean;
  style: (typeof STYLES)[number];
  /** Whether its color was given, which recolors a creature or a piece of scenery. */
  tinted: boolean;
}

/** A game's play settings, every one resolved. */
export interface Play {
  action: Action;
  view: (typeof VIEWS)[number];
  /** A flat view's meters across, its angle down in degrees, and where it looks when nothing moves. */
  span: number | [number, number];
  angle: number;
  center: [number, number, number];
  move: Move;
  /** The mode's top speed in m/s, the mode's own where 0. */
  pace: number;
  lanes: number;
  cell: number;
  bounds: [number, number];
  ride: Ride;
  /** The vehicle's color, or `null` for its own. */
  rideColor: string | null;
  goal: (typeof GOALS)[number];
  ambience: (typeof AMBIENCES)[number];
  /** Shots before reloading; 0 never runs out. */
  ammo: number;
  reload: number;
  cooldown: number;
  /** Meters a second; 0 hits at once. */
  speed: number;
  drop: number;
  spread: number;
  pellets: number;
  range: number;
  damage: number;
  knockback: number;
  zoom: number;
  auto: boolean;
  color: string;
  blood: string;
  gore: Gore;
  /** How the player's figure looks until a character is built. */
  person: PersonLook;
  words: Words;
  /** The language of the kit's own words, and those words. */
  language: Language;
  kit: KitWords;
  /** Whether the player carries a flashlight. */
  torch: boolean;
  /** Whether the line of controls shows; a game that gives an empty `hintText` has none. */
  hint: boolean;
}

/** The fields of a thing the program draws from; the others in the table are the control plane's bookkeeping. */
const DRAWN: ReadonlySet<string> = new Set([
  'id',
  'shape',
  'at',
  'size',
  'turn',
  'tilt',
  'lean',
  'pose',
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
  'species',
  'outfit',
  'label',
  'points',
  'width',
  'closed',
  'style',
  'behavior',
  'pace',
  'health',
  'kind',
  'count',
  'spread',
  'icon',
  'ink',
  'back',
  'text',
  'down',
]);

/** The world's limits. */
export const LIMITS = game.world.limits;

/** The scripts' limits. */
export const SCRIPT_LIMITS = game.scripts.limits;

/** A world read from a manifest: its look, its things, and what could not be read as given. */
export interface ReadWorld {
  look: Look;
  things: Thing[];
  play: Play;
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
    case 'extent': {
      const sides = typeof value === 'number' ? [value, value] : value;
      if (!isNumbers(sides) || sides.length !== 2) {
        return { value: undefined, problem: 'is not a number or [across, up]' };
      }
      const [across = 0, up = 0] = sides.map((item) => bound(spec, item));
      const problem = across === sides[0] && up === sides[1] ? null : `is outside ${spec.min ?? '…'} to ${spec.max ?? '…'}; held to it`;
      return { value: typeof value === 'number' ? across : [across, up], problem };
    }
    case 'points': {
      const [fewest = 2, most = 2] = spec.count ?? [];
      const places = Array.isArray(value) ? value.filter((one): one is number[] => isNumbers(one) && (one.length === 2 || one.length === 3)) : [];
      if (!Array.isArray(value) || places.length !== value.length || places.length < fewest || places.length > most) {
        return { value: undefined, problem: `is not a list of ${fewest} to ${most} places, each [x, z] or [x, y, z]` };
      }
      const held = places.map(([a = 0, b = 0, c]): Place => (c === undefined ? [bound(spec, a), 0, bound(spec, b)] : [bound(spec, a), bound(spec, b), bound(spec, c)]));
      return { value: held, problem: null };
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
  for (const name of ['size', 'health', 'pace'] as const) {
    const own = naturalOf(shape, values)?.[name];
    if (own !== undefined && (given[name] === undefined || given[name] === null)) {
      values[name] = own;
    }
  }
  if (shape === 'path' && values.points === null) {
    problems.push({ where, message: 'A path has no points; left out.' });
    return null;
  }
  if (shape === 'path') {
    // Its points are world meters, so nothing else places or turns the ribbon.
    values.at = [0, 0, 0];
    values.turn = 0;
  }
  if ((shape === 'animal' || shape === 'tile' || shape === 'water' || shape === 'path' || shape === 'sign') && typeof given.solid !== 'boolean') {
    values.solid = false;
  }
  values.tinted = typeof given.color === 'string';
  return toThing(id, shape, values);
}

/** A species' or a kind's own measures. */
interface Natural {
  size: readonly number[];
  health?: number;
  pace?: number;
}

/**
 * The measures a creature, a piece of scenery, a tile, or water has of its own.
 *
 * @param shape The thing's shape.
 * @param values Its fields, defaults filled in.
 * @returns Them, or `undefined` for any other shape.
 */
function naturalOf(shape: Shape, values: Record<string, unknown>): Natural | undefined {
  const species: Readonly<Record<string, Natural>> = game.world.natural.species;
  const kinds: Readonly<Record<string, Natural>> = game.world.natural.kind;
  if (shape === 'animal' && typeof values.species === 'string') {
    return species[values.species];
  }
  if (shape === 'scenery' && typeof values.kind === 'string') {
    return kinds[values.kind];
  }
  const shapes: Readonly<Record<string, Natural>> = game.world.natural.shape;
  return shapes[shape];
}

/**
 * Whether a resolved value is a path's places.
 *
 * @param value The value.
 * @returns `true` for a list of triples.
 */
function isPlaces(value: unknown): value is Place[] {
  return Array.isArray(value) && value.every((one) => isNumbers(one) && one.length === 3);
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
  const choice = <T extends string>(field: string, choices: readonly T[], fallback: T): T =>
    choices.find((one) => one === values[field]) ?? fallback;
  const spread = values.spread;
  return {
    id,
    shape,
    species: choice('species', SPECIES, 'deer'),
    outfit: choice('outfit', OUTFITS, 'villager'),
    label: name('label'),
    points: isPlaces(values.points) ? values.points : [],
    width: number('width'),
    closed: flag('closed'),
    style: choice('style', STYLES, 'plain'),
    behavior: choice('behavior', BEHAVIORS, 'wander'),
    icon: choice('icon', ICONS, 'none'),
    ink: name('ink'),
    back: name('back'),
    text: name('text') ?? '',
    down: flag('down'),
    pace: number('pace'),
    health: number('health'),
    kind: choice('kind', KINDS, 'tree'),
    count: Math.max(1, Math.round(number('count'))),
    spread: isNumbers(spread) ? [spread[0] ?? 0, spread[1] ?? 0] : [0, 0],
    tinted: flag('tinted'),
    at: triple('at'),
    size: triple('size'),
    turn: number('turn'),
    tilt: number('tilt'),
    lean: number('lean'),
    pose: choice('pose', STANCES, 'none'),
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
  const play = readPlay(world?.play ?? {}, problems);
  return { look, things, play, problems };
}

/** How steeply each flat view looks down, in degrees, where the game gives no angle. */
const FLAT_ANGLE: Readonly<Record<string, number>> = { top: 75, side: 6, fixed: 50 };

/** The play table by setting. */
const PLAY_TABLE: Readonly<Record<string, FieldSpec>> = game.world.play;

/**
 * Reads a world's play settings over the ones its action comes with and the table's defaults.
 *
 * @param given The settings the manifest names.
 * @param problems Where what could not be read is named.
 * @returns The play settings.
 */
export function readPlay(given: Record<string, unknown>, problems: GameProblem[] = []): Play {
  const read: Record<string, unknown> = {};
  for (const [name, value] of Object.entries(given)) {
    const spec = PLAY_TABLE[name];
    if (value === null) {
      continue;
    }
    if (spec === undefined) {
      problems.push({ where: name, message: `"${name}" is not a play setting; ignored.` });
      continue;
    }
    const got = readValue(spec, value);
    if (got.value !== undefined) {
      read[name] = got.value;
    }
    if (got.problem !== null) {
      problems.push({ where: name, message: `The play's "${name}" ${got.problem}.` });
    }
  }
  const choice = <T extends string>(name: string, choices: readonly T[], fallback: T): T =>
    choices.find((one) => one === read[name]) ?? fallback;
  const action = choice('action', ACTIONS, 'none');
  const weapons: Readonly<Record<string, Readonly<Record<string, unknown>>>> = game.world.weapons;
  const values: Record<string, unknown> = { ...(weapons[action] ?? weapons.rifle), ...read };
  const number = (name: string): number => {
    const value = values[name];
    return typeof value === 'number' ? value : 0;
  };
  const color = (name: string): string => {
    const value = values[name];
    return typeof value === 'string' ? value : '#ffffff';
  };
  const triple = (value: unknown): [number, number, number] => (isNumbers(value) ? [value[0] ?? 0, value[1] ?? 0, value[2] ?? 0] : [0, 0, 0]);
  const pair = (value: unknown): [number, number] => (isNumbers(value) ? [value[0] ?? 0, value[1] ?? 0] : [0, 0]);
  return {
    action,
    view: choice('view', VIEWS, 'auto'),
    span: isNumbers(values.span) ? [values.span[0] ?? 16, values.span[1] ?? 16] : number('span') || 16,
    angle: typeof read.angle === 'number' ? read.angle : FLAT_ANGLE[choice('view', VIEWS, 'auto')] ?? 50,
    center: triple(read.center),
    move: choice('move', MOVES, 'walk'),
    pace: number('pace'),
    lanes: Math.max(2, Math.round(number('lanes') || 3)),
    cell: number('cell') || 2,
    bounds: pair(read.bounds),
    ride: choice('ride', RIDES, 'figure'),
    rideColor: typeof read.rideColor === 'string' ? read.rideColor : null,
    goal: choice('goal', GOALS, 'none'),
    ambience: choice('ambience', AMBIENCES, 'none'),
    ammo: Math.round(number('ammo')),
    reload: number('reload'),
    cooldown: number('cooldown'),
    speed: number('speed'),
    drop: number('drop'),
    spread: number('spread'),
    pellets: Math.max(1, Math.round(number('pellets'))),
    range: number('range'),
    damage: number('damage'),
    knockback: number('knockback'),
    zoom: Math.max(1, number('zoom')),
    auto: values.auto === true,
    color: color('color'),
    blood: color('blood'),
    gore: GORES.find((one) => one === values.gore) ?? 'moderate',
    person: personLook(read, { ...weapons[action], ...read }),
    words: words(read, { ...weapons[action], ...read }, choice('language', LANGUAGES, 'en'), action),
    language: choice('language', LANGUAGES, 'en'),
    kit: game.world.words[choice('language', LANGUAGES, 'en')],
    torch: values.torch === true,
    hint: read.hintText !== '',
  };
}

/**
 * What an outfit looks like, as `world.outfits` has it.
 *
 * @param outfit Its name.
 * @returns The look, a fresh copy.
 */
export function outfitLook(outfit: (typeof OUTFITS)[number]): PersonLook {
  const own = game.world.outfits[outfit];
  return {
    ...own,
    hat: HATS.find((one) => one === own.hat) ?? 'none',
    hair: HAIRS.find((one) => one === own.hair) ?? 'none',
    build: BUILDS.find((one) => one === own.build) ?? 'regular',
    face: FACES.find((one) => one === own.face) ?? 'person',
  };
}

/**
 * How the player's figure looks: the outfit the game or its action picks, with what the game changes of it.
 *
 * @param read The settings the game names.
 * @param values Them over the ones its action comes with, a game with none having none.
 * @returns The look.
 */
function personLook(read: Record<string, unknown>, values: Record<string, unknown>): PersonLook {
  const outfit = OUTFITS.find((one) => one === (values.outfit ?? PLAY_TABLE.outfit?.default)) ?? 'explorer';
  const own = outfitLook(outfit);
  const color = (name: 'top' | 'trousers' | 'boots' | 'hatColor' | 'hairColor' | 'skin'): string => {
    const value = read[name];
    return typeof value === 'string' ? value : own[name];
  };
  return {
    top: color('top'),
    trousers: color('trousers'),
    boots: color('boots'),
    hat: HATS.find((one) => one === read.hat) ?? own.hat,
    hatColor: color('hatColor'),
    hair: HAIRS.find((one) => one === read.hair) ?? own.hair,
    hairColor: color('hairColor'),
    skin: color('skin'),
    build: BUILDS.find((one) => one === read.build) ?? own.build,
    face: own.face,
  };
}

/**
 * The words on screen: the game's, else the language's for the action or in general, else the action's,
 * else the table's. English has no words of its own in `world.words`, so the last two are its.
 *
 * @param read The settings the game names.
 * @param values Them over the ones its action comes with.
 * @param language The game's language.
 * @param action What the Fire button does.
 * @returns The words.
 */
function words(read: Record<string, unknown>, values: Record<string, unknown>, language: Language, action: Action): Words {
  const tongue: Readonly<Record<string, unknown>> = game.world.words[language];
  const own = tongue[action];
  const local = { ...tongue, ...(isRecord(own) ? own : {}) };
  const word = (name: keyof Words): string => {
    const value = read[name] ?? local[name] ?? values[name] ?? PLAY_TABLE[name]?.default;
    return typeof value === 'string' ? value : '';
  };
  return {
    downText: word('downText'),
    scoreText: word('scoreText'),
    winText: word('winText'),
    againText: word('againText'),
    reloadText: word('reloadText'),
    hintText: word('hintText'),
    fireText: word('fireText'),
    jumpText: word('jumpText'),
    dashText: word('dashText'),
    zoomText: word('zoomText'),
  };
}

/**
 * What the game calls a thing on screen: its `label`, else its species or kind, never its id.
 *
 * @param thing The thing.
 * @param names The species' names in the game's language.
 * @returns A name such as `Deer`, `Pine`, or `Target`.
 */
export function nameOf(thing: Thing, names: KitWords['names'] = game.world.words.en.names): string {
  const own = thing.label ?? (thing.shape === 'animal' ? names[thing.species] : thing.shape === 'scenery' ? thing.kind : names.target);
  return own.charAt(0).toUpperCase() + own.slice(1);
}

/** The share of its width a kind of scenery blocks the way with, so a tree's trunk stops the player and its leaves do not. */
const TRUNKS: Readonly<Partial<Record<SceneryKind, number>>> = { tree: 0.2, pine: 0.2, cactus: 0.35, fence: 1, mountain: 0.7 };
/** The scenery walked through. */
const SOFT: ReadonlySet<SceneryKind> = new Set([
  'bush', 'grass', 'flowers', 'sprout', 'wheat', 'carrot', 'tomato', 'pumpkin', 'coin', 'gem', 'heart', 'star', 'cloud', 'fish', 'flag',
]);
/** How far around the start a scattered copy keeps clear, in meters. */
const CLEAR_START = 4.5;

/** One scattered copy: where it stands, how it is turned (radians), and how it is scaled. */
export interface Copy {
  x: number;
  z: number;
  turn: number;
  scale: number;
}

/**
 * A seeded source of numbers from 0 to 1, so a thing's copies stand in the same places every time.
 *
 * @param text What seeds it.
 * @returns The source.
 */
export function seeded(text: string): () => number {
  let state = 0x811c9dc5;
  for (let i = 0; i < text.length; i += 1) {
    state = Math.imul(state ^ text.charCodeAt(i), 0x01000193);
  }
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** A stretch of ground scattered copies keep off, in world meters. */
export interface Footprint {
  x0: number;
  x1: number;
  z0: number;
  z1: number;
}

/** What each scattered thing keeps off, as {@link keepOff} last found it. */
const KEPT_OFF = new WeakMap<Thing, readonly Footprint[]>();

/** How far above the ground a thing may start and still have scenery cleared from under it. */
const OVERHEAD = 2.5;

/**
 * The ground the placed things take up: each thing but creatures, lights, and scenery scattered
 * itself, and a path all along its way. A thing overhead takes none.
 *
 * @param things The things.
 * @returns Their footprints.
 */
function footprints(things: readonly Thing[]): Footprint[] {
  const taken: Footprint[] = [];
  for (const thing of things) {
    const { shape } = thing;
    if (shape === 'animal' || shape === 'light' || (shape === 'scenery' && thing.count > 1) || thing.at[1] > OVERHEAD) {
      continue;
    }
    if (shape === 'path') {
      const course = courseOf(thing);
      const half = thing.width / 2;
      for (let along = 0; along <= course.length; along += Math.max(0.5, half)) {
        const [x, , z] = course.at(along);
        taken.push({ x0: x - half, x1: x + half, z0: z - half, z1: z + half });
      }
      continue;
    }
    const { x0, x1, z0, z1 } = columnOf(thing, thing.at[0], thing.at[1], thing.at[2], FLOOR_TOP);
    taken.push({ x0, x1, z0, z1 });
  }
  return taken;
}

/**
 * Has every piece of scattered scenery keep off what else was placed, so no flower or tree grows
 * through a board, a road, or a counter. A footprint as large as half of a scatter's own area is
 * what it was scattered on, a floor or a lawn, and is not kept off.
 *
 * @param things Every thing, as it stands.
 * @returns The scattered things whose copies changed.
 */
export function keepOff(things: readonly Thing[]): Thing[] {
  const taken = footprints(things);
  return things.filter((thing) => {
    if (thing.shape !== 'scenery' || thing.count <= 1) {
      return false;
    }
    const half = (thing.spread[0] * thing.spread[1]) / 2;
    const own = taken.filter((rect) => (rect.x1 - rect.x0) * (rect.z1 - rect.z0) < half);
    const before = JSON.stringify(KEPT_OFF.get(thing) ?? []);
    KEPT_OFF.set(thing, own);
    return before !== JSON.stringify(own);
  });
}

/**
 * The places of a thing's copies: the thing's own place for a `count` of 1, else scattered over its
 * `spread` around it, the start kept clear.
 *
 * @param thing The thing.
 * @param spawn Where the player starts, `[x, z]`.
 * @returns The copies, their places relative to the thing's.
 */
export function scatterOf(thing: Thing, spawn: readonly [number, number]): Copy[] {
  const off = KEPT_OFF.get(thing) ?? [];
  const count = Math.min(LIMITS.scattered, thing.count);
  if (count <= 1) {
    return [{ x: 0, z: 0, turn: 0, scale: 1 }];
  }
  const next = seeded(thing.id);
  const [width, depth] = thing.spread;
  const copies: Copy[] = [];
  for (let tries = 0; copies.length < count && tries < count * 8; tries += 1) {
    const x = (next() - 0.5) * width;
    const z = (next() - 0.5) * depth;
    if (Math.hypot(thing.at[0] + x - spawn[0], thing.at[2] + z - spawn[1]) < CLEAR_START) {
      continue;
    }
    copies.push({ x, z, turn: next() * Math.PI * 2, scale: 0.75 + next() * 0.55 });
  }
  // Taken out afterwards, so what stays stands where it did.
  const reach = Math.max(thing.size[0], thing.size[2]) / 2;
  return copies.filter((copy) => !off.some((rect) => {
    const x = thing.at[0] + copy.x;
    const z = thing.at[2] + copy.z;
    const own = reach * copy.scale;
    return x > rect.x0 - own && x < rect.x1 + own && z > rect.z0 - own && z < rect.z1 + own;
  }));
}

/**
 * The upright boxes a solid thing collides by: its own, or one a copy for scattered scenery, the
 * trunk alone for a tree.
 *
 * @param thing The thing.
 * @param place Where its bottom's middle is now.
 * @param spawn Where the player starts.
 * @returns The columns, none for what is walked through.
 */
export function columnsOf(thing: Thing, place: readonly [number, number, number], spawn: readonly [number, number]): Column[] {
  const [x, y, z] = place;
  if (thing.shape !== 'scenery') {
    return [columnOf(thing, x, y, z, FLOOR_TOP)];
  }
  if (SOFT.has(thing.kind)) {
    return [];
  }
  const share = TRUNKS[thing.kind] ?? 0.8;
  const [width, height, depth] = thing.size;
  return scatterOf(thing, spawn).map((copy) => {
    const size: [number, number, number] = [
      width * share * copy.scale,
      height * copy.scale,
      (thing.kind === 'fence' ? depth : depth * share) * copy.scale,
    ];
    return columnOf({ ...thing, size, turn: thing.turn + (copy.turn * 180) / Math.PI }, x + copy.x, y, z + copy.z, FLOOR_TOP);
  });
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
  return thing.solid && thing.shape !== 'light' && thing.shape !== 'path';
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
      columns.push(...columnsOf(thing, place(thing), [spawnX, spawnZ]));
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
  // A color never given stays the creature's or the scenery's own.
  if (!thing.tinted) {
    delete kept.color;
  }
  delete kept.tinted;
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
