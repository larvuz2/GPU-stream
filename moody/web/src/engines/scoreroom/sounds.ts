/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Score Room's library of film sounds: what an entry is, how one is found by words, and how it
 * is fitted to a piece.
 *
 * **An entry** (`sounds/*.json`) is a sound of one or more layers, each a `create_sound` of the
 * program's, and one `add_strokes` that lays them together from second 0. Around the steps stand
 * the words an agent finds it by, what it is for, the second its peak falls on, the settings it may
 * be turned by, and what `moody/scoreroom/measure.ts` measured of it: nothing there is written by
 * hand. Notes are written around E, which is the key every entry is in.
 *
 * **Fitting** ({@link fitted}) turns an entry into the steps for one place in one piece:
 *
 * - The settings move what the recipe names, from its own value (`mid`) towards an end (`down` or
 *   `up`); in equal ratios where the two are far apart, since pitch, time, and frequency are heard
 *   so. A setting that makes the sound louder takes that back (`trimDb`).
 * - The pitched layers move to the piece's root by the nearest way, and a sound that says major or
 *   minor takes the piece's own third, sixth, and seventh. Drums and noise stay as they are.
 * - A sound on the beat is stretched to the piece's tempo, or to its half or double where that is
 *   nearer, so it is never stretched by more than about 1.4.
 * - Its peak, its end, or its start is put where it is asked for, and it is cut at the end of the
 *   piece.
 * - Its strokes take the nearest rows where no other fades them ({@link freeRow}), the layer that
 *   leads first, one row thick where the level allows, and what the row takes off their level is
 *   given back.
 *
 * **The picture** ({@link pictureOf}) is the family's mappings (`sounds/families.json`) with the
 * numbers measured of the entry written in, naming the layer that leads as the stem to follow.
 * @module
 */
import { isNumber, isRecord, isString, type Guard, arrayOf } from '../../lib/narrow';
import { readSteps, type Step } from './moods';

/** What part a sound plays, which decides how loud it is. */
export type Role = 'hit' | 'rise' | 'accent' | 'pulse' | 'bed' | 'tiny';

/** What a setting does to one number of the recipe. */
export interface Move {
  /** The layer, as its step keeps it. */
  as: string;
  /**
   * The number: a path into the arguments of `create_sound`; or `notes.note` in half steps,
   * `notes.atSec`, `notes.durSec`, and `notes.bend` as factors, and `strokes.gainDb` in decibels
   * more or less.
   */
  at: string;
  /** The value at -1, or `null` where the setting only goes up. */
  down: number | null;
  /** The value at 0, which is the recipe's. */
  mid: number;
  /** The value at 1. */
  up: number;
}

/** Something about a sound an agent may turn. */
export interface Setting {
  id: string;
  /** What it does, in words. */
  does: string;
  /** The least it takes: -1, or 0 for one that only adds. */
  least: number;
  moves: Move[];
  /** The decibels taken back at -1 and at 1, so that it never clips. */
  trimDb: [number, number];
  /** The second the peak falls on at -1 and at 1, or `null` where it stays. */
  landSec: [number, number] | null;
}

/** What was measured of a sound as it stands, in front and alone. */
export interface Measured {
  seconds: number;
  /** The second that is put where it is asked to land. */
  landSec: number;
  /** Seconds from 20 dB under the peak up to it. */
  riseSec: number;
  /** Seconds the sound takes to fall by 8.7 dB after the peak: the release that follows it. */
  fallSec: number;
  lufs: number;
  /** The loudest 0.4 s. */
  momentary: number;
  truePeak: number;
  /** The middle of its energy, in hertz. */
  centerHz: number;
  /** The share of its energy under 60 Hz. */
  subShare: number;
  /** The share of its energy in the difference of the sides. */
  width: number;
  /** The layer that leads, whose channels are below. */
  lead: string;
  /** The range each channel of the lead goes over, in the control track's units. */
  channels: Record<string, [number, number]>;
}

/** A sound of the library. */
export interface Sound {
  id: string;
  name: string;
  family: string;
  /** What it is, in a line. */
  line: string;
  /** When to take it, in the words of a film. */
  when: string;
  words: string[];
  /** What the picture may do with it, in a line. */
  see: string;
  role: Role;
  /** What of it is put on the moment asked for. */
  lands: 'attack' | 'peak' | 'end' | 'start';
  pitched: boolean;
  /** Whether it says major or minor, or neither. */
  mode: 'major' | 'minor' | null;
  /** The layers that are not transposed. */
  fixed: string[];
  loop: boolean;
  /** The tempo it is written in, or `null` for one that keeps no time. */
  bpm: number | null;
  beats: number | null;
  /** The row it is painted on: 0 in front, more further back. */
  row: number;
  settings: Setting[];
  measured: Measured;
  steps: Step[];
}

/** One thing of the picture a family moves, and by what. */
export interface Drive {
  /** What of the picture it moves. */
  moves: string;
  /** The channel or event of the lead it follows. */
  from: string;
  /** Seconds, or `rise`, `fall`, or a number of `beats` of the sound's own. */
  attack: number | string;
  release: number | string;
  curve: string;
  to: [number, number];
  blend: string;
}

/** A family of sounds. */
export interface Family {
  id: string;
  name: string;
  line: string;
  /** Words that mean it, besides its own. */
  words: string[];
  picture: Drive[];
}

/** A key: its root as the program counts it, 0 for C, and the program's name of its scale, or `null` for whichever. */
export interface Key {
  root: number;
  scale: string | null;
}

const ROLES: readonly string[] = ['hit', 'rise', 'accent', 'pulse', 'bed', 'tiny'];
const LANDS: readonly string[] = ['attack', 'peak', 'end', 'start'];
const isRole = (value: unknown): value is Role => isString(value) && ROLES.includes(value);
const isLanding = (value: unknown): value is Sound['lands'] => isString(value) && LANDS.includes(value);
const isMode = (value: unknown): value is Sound['mode'] => value === null || value === 'major' || value === 'minor';
const isPair = (value: unknown): value is [number, number] => Array.isArray(value) && value.length === 2 && value.every(isNumber);
const isStrings: Guard<string[]> = arrayOf(isString);

/**
 * A field of a file's entry, checked.
 *
 * @param from The entry.
 * @param key The field.
 * @param guard What it must be.
 * @returns Its value.
 * @throws Error naming the entry and the field.
 */
export function field<T>(from: Record<string, unknown>, key: string, guard: Guard<T>): T {
  const value = from[key];
  if (!guard(value)) {
    throw new Error(`${isString(from.id) ? from.id : 'An entry'} has no right ${key}.`);
  }
  return value;
}

/** The records of a list in a file. */
export function records(value: unknown, what: string): Record<string, unknown>[] {
  if (!arrayOf(isRecord)(value)) {
    throw new Error(`The ${what} are not a list.`);
  }
  return value;
}

const readMove = (move: Record<string, unknown>): Move => ({
  as: field(move, 'as', isString),
  at: field(move, 'at', isString),
  down: isNumber(move.down) ? move.down : null,
  mid: field(move, 'mid', isNumber),
  up: field(move, 'up', isNumber),
});

const readSetting = (setting: Record<string, unknown>): Setting => ({
  id: field(setting, 'id', isString),
  does: field(setting, 'does', isString),
  least: field(setting, 'least', isNumber),
  moves: records(setting.moves, 'moves').map(readMove),
  trimDb: field(setting, 'trimDb', isPair),
  landSec: isPair(setting.landSec) ? setting.landSec : null,
});

/** The measured part of an entry, checked. */
function readMeasured(from: Record<string, unknown>): Measured {
  const number = (key: string): number => field(from, key, isNumber);
  return {
    seconds: number('seconds'),
    landSec: number('landSec'),
    riseSec: number('riseSec'),
    fallSec: number('fallSec'),
    lufs: number('lufs'),
    momentary: number('momentary'),
    truePeak: number('truePeak'),
    centerHz: number('centerHz'),
    subShare: number('subShare'),
    width: number('width'),
    lead: field(from, 'lead', isString),
    channels: Object.fromEntries(Object.entries(field(from, 'channels', isRecord)).flatMap(([name, range]) => (isPair(range) ? [[name, range]] : []))),
  };
}

/**
 * Reads sounds from their files.
 *
 * @param files What the files say.
 * @returns The sounds, in the files' order.
 * @throws Error naming the entry and the field that is not as it should be.
 */
export function readSounds(files: readonly unknown[]): Sound[] {
  return files
    .flatMap((file) => records(file, 'sounds'))
    .map((sound) => ({
      id: field(sound, 'id', isString),
      name: field(sound, 'name', isString),
      family: field(sound, 'family', isString),
      line: field(sound, 'line', isString),
      when: field(sound, 'when', isString),
      words: field(sound, 'words', isStrings),
      see: field(sound, 'see', isString),
      role: field(sound, 'role', isRole),
      lands: field(sound, 'lands', isLanding),
      pitched: sound.pitched === true,
      mode: field(sound, 'mode', isMode),
      fixed: field(sound, 'fixed', isStrings),
      loop: sound.loop === true,
      bpm: isNumber(sound.bpm) ? sound.bpm : null,
      beats: isNumber(sound.beats) ? sound.beats : null,
      row: field(sound, 'row', isNumber),
      settings: records(sound.settings, 'settings').map(readSetting),
      measured: readMeasured(field(sound, 'measured', isRecord)),
      steps: readSteps(sound.steps),
    }));
}

/**
 * Reads the families from their file.
 *
 * @param file What the file says.
 * @returns The families.
 * @throws Error naming the family and the field that is not as it should be.
 */
export function readFamilies(file: unknown): Family[] {
  const time = (value: unknown): value is number | string => isNumber(value) || isString(value);
  return records(file, 'families').map((family) => ({
    id: field(family, 'id', isString),
    name: field(family, 'name', isString),
    line: field(family, 'line', isString),
    words: field(family, 'words', isStrings),
    picture: records(family.picture, 'mappings').map((drive) => ({
      moves: field(drive, 'moves', isString),
      from: field(drive, 'from', isString),
      attack: field(drive, 'attack', time),
      release: field(drive, 'release', time),
      curve: field(drive, 'curve', isString),
      to: field(drive, 'to', isPair),
      blend: field(drive, 'blend', isString),
    })),
  }));
}

const NOTE_NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B'] as const;
const LETTERS: Readonly<Record<string, number>> = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 };
/** The steps of the program's scales. */
export const SCALES: Readonly<Record<string, readonly number[]>> = {
  major: [0, 2, 4, 5, 7, 9, 11],
  minor: [0, 2, 3, 5, 7, 8, 10],
  dorian: [0, 2, 3, 5, 7, 9, 10],
  lydian: [0, 2, 4, 6, 7, 9, 11],
  mixolydian: [0, 2, 4, 5, 7, 9, 10],
  'major-pentatonic': [0, 2, 4, 7, 9],
  'minor-pentatonic': [0, 3, 5, 7, 10],
  hirajoshi: [0, 2, 3, 7, 8],
  'in-sen': [0, 1, 5, 7, 10],
  'whole-tone': [0, 2, 4, 6, 8, 10],
};

/** The root every entry is written in: E. */
export const WRITTEN_ROOT = 4;

/**
 * Reads a key as a person writes it.
 *
 * @param words Such as `F# minor`, `Bb`, or `d dorian`.
 * @returns The key; without a scale where none is named.
 * @throws Error where it is no key.
 */
export function readKey(words: string): Key {
  const [, letter = '', sign = '', named = ''] = /^\s*([a-g])(#|♯|b|♭)?\s*(.*?)\s*$/i.exec(words) ?? [];
  const root = LETTERS[letter.toLowerCase()];
  const scale = named === '' ? null : named.toLowerCase().replace(/^maj$/, 'major').replace(/^min$/, 'minor').replaceAll(' ', '-');
  if (root === undefined || (scale !== null && SCALES[scale] === undefined)) {
    throw new Error(`${words} is no key. Say a note and a scale, such as F# minor; the scales are ${Object.keys(SCALES).join(', ')}.`);
  }
  const moved = sign === '' ? 0 : sign === '#' || sign === '♯' ? 1 : -1;
  return { root: (root + moved + 12) % 12, scale };
}

/** A key in words. */
export const keyWords = (key: Key): string => `${NOTE_NAMES[key.root] ?? '?'}${key.scale === null ? '' : ` ${key.scale.replaceAll('-', ' ')}`}`;

/** Steps of the scale that change places between major and minor. */
const PAIRS: readonly (readonly [number, number])[] = [
  [3, 4],
  [8, 9],
  [10, 11],
];

/**
 * How far a note of an entry moves for a key.
 *
 * @param note The note as it is written.
 * @param key The piece's key.
 * @param modal Whether its thirds, sixths, and sevenths follow the key's.
 * @returns Half steps.
 */
export function moved(note: number, key: Key, modal: boolean): number {
  const way = ((key.root - WRITTEN_ROOT + 17) % 12) - 5;
  const scale = key.scale === null ? undefined : SCALES[key.scale];
  if (!modal || scale === undefined) {
    return way;
  }
  const step = (((Math.round(note) - WRITTEN_ROOT) % 12) + 12) % 12;
  const pair = PAIRS.find((one) => one.includes(step));
  const other = pair === undefined ? undefined : pair[0] === step ? pair[1] : pair[0];
  return other !== undefined && !scale.includes(step) && scale.includes(other) ? way + other - step : way;
}

/**
 * The factor a sound on the beat is stretched by for a tempo.
 *
 * @param own The tempo it is written in.
 * @param bpm The piece's.
 * @returns From about 0.7 to 1.4: the sound keeps the beat, its half, or its double.
 */
export function stretch(own: number, bpm: number): number {
  const rate = own / bpm;
  return rate / 2 ** Math.round(Math.log2(rate));
}

/**
 * The value a setting gives a number.
 *
 * @param move What the setting does to it.
 * @param value How far it is turned, from -1 to 1.
 * @returns The number.
 */
export function turned(move: Move, value: number): number {
  const end = value < 0 ? (move.down ?? move.mid) : move.up;
  const far = Math.abs(value);
  const ratio = move.mid > 0 && end > 0 ? Math.max(end / move.mid, move.mid / end) : 1;
  return ratio >= 3 ? move.mid * (end / move.mid) ** far : move.mid + (end - move.mid) * far;
}

const rounded = (value: number, places = 4): number => Number(value.toFixed(places));

/**
 * Changes a number inside a step's arguments.
 *
 * @param args The arguments, changed in place.
 * @param path The names and indices to it, with dots between.
 * @param value The number.
 * @throws Error where the path leads nowhere.
 */
export function put(args: Record<string, unknown>, path: string, value: number): void {
  const names = path.split('.');
  const last = names.pop() ?? '';
  let here: unknown = args;
  for (const name of names) {
    here = Array.isArray(here) ? here[Number(name)] : isRecord(here) ? here[name] : undefined;
  }
  if (!isRecord(here)) {
    throw new Error(`There is no ${path} in the recipe.`);
  }
  here[last] = value;
}

/** The records of a list in a step's arguments. */
const listOf = (args: Record<string, unknown>, key: string): Record<string, unknown>[] => (arrayOf(isRecord)(args[key]) ? args[key] : []);

/** Multiplies numbers of a record where it has them. */
function scale(from: Record<string, unknown>, keys: readonly string[], by: number): void {
  for (const key of keys) {
    const value = from[key];
    if (isNumber(value)) {
      from[key] = rounded(value * by);
    }
  }
}

/** Takes one move of a setting to a layer and its strokes. */
function turn(layer: Record<string, unknown>, strokes: readonly Record<string, unknown>[], move: Move, value: number): void {
  const to = turned(move, value);
  const notes = listOf(layer, 'notes');
  switch (move.at) {
    case 'strokes.gainDb':
      for (const stroke of strokes) {
        stroke.gainDb = (isNumber(stroke.gainDb) ? stroke.gainDb : 0) + to;
      }
      return;
    case 'notes.note':
      for (const note of notes) {
        note.note = rounded((isNumber(note.note) ? note.note : 0) + Math.round(to), 2);
      }
      return;
    case 'notes.atSec':
    case 'notes.durSec':
      for (const note of notes) {
        scale(note, [move.at.slice('notes.'.length)], to);
      }
      return;
    case 'notes.bend':
      for (const note of notes) {
        const fingers = isRecord(note.fingers) ? note.fingers : {};
        if (Array.isArray(fingers.bend)) {
          fingers.bend = fingers.bend.map((point: unknown) => (isPair(point) ? [point[0], rounded(point[1] * to, 2)] : point));
        }
      }
      return;
    case 'durationSec': {
      const before = isNumber(layer.durationSec) ? layer.durationSec : 0;
      for (const stroke of strokes) {
        if (isNumber(stroke.durationSec) && stroke.durationSec >= before * 0.98) {
          stroke.durationSec = rounded(stroke.durationSec + to - before);
        }
      }
      layer.durationSec = rounded(to);
      return;
    }
    default:
      put(layer, move.at, rounded(to));
  }
}

/** The times of a layer and of a stroke, which a tempo stretches. */
const LAYER_TIMES = ['durationSec', 'skipSec', 'loopCrossfadeSec'] as const;
const NOTE_TIMES = ['atSec', 'durSec'] as const;
const STROKE_TIMES = ['startSec', 'durationSec', 'phaseSec', 'fadeInSec', 'fadeOutSec'] as const;
/** The shortest crossfade over a loop's seam the program takes. */
const SEAM_LEAST_SEC = 0.05;

/** What a sound is asked to be in a piece. */
export interface Wish {
  /** Where it begins, or `null` where {@link landOnSec} says. */
  atSec: number | null;
  /** Where its peak, or whatever of it lands, falls. */
  landOnSec: number | null;
  key: Key | null;
  /** The piece's tempo, which a sound on the beat keeps. */
  bpm: number | null;
  settings: Readonly<Record<string, number>>;
  /** Decibels over the level it has of itself. */
  gainDb: number;
  /** How long it lasts, for a loop. */
  seconds: number | null;
  /** The row it is painted on or near, or `null` for its own. */
  row: number | null;
  /** What is painted already, which it keeps clear of. */
  taken: readonly Taken[];
  /** How long the piece is: nothing is painted past it. */
  pieceSec: number;
}

/** A sound fitted to a piece. */
export interface Fitted {
  steps: Step[];
  startSec: number;
  landSec: number;
  endSec: number;
  /** Whether its end was cut, at the end of the piece. */
  cut: boolean;
  /** The half steps its root moved. */
  halfSteps: number;
  /** What its time was stretched by. */
  rate: number;
}

/** A stroke of the piece: its rows and its time. */
export interface Taken {
  row: number;
  rows: number;
  startSec: number;
  endSec: number;
}

/** A stroke as the program lists it. */
export interface Painted extends Taken {
  strokeId: string;
  soundId: number | null;
  name: string;
  muted: boolean;
  /** The most treble its place leaves it, in hertz, or `null` in front, where it keeps all. */
  topHz: number | null;
  fadeInSec: number;
  fadeOutSec: number;
}

/**
 * Reads the program's list of strokes.
 *
 * @param listed What `list_strokes` answered.
 * @returns The strokes.
 */
export function paintedOf(listed: unknown): Painted[] {
  const strokes: unknown[] = isRecord(listed) && Array.isArray(listed.strokes) ? listed.strokes : [];
  return strokes.flatMap((stroke) => {
    if (!isRecord(stroke) || !isNumber(stroke.startSec) || !isNumber(stroke.endSec) || !isNumber(stroke.row)) {
      return [];
    }
    const place = isRecord(stroke.place) ? stroke.place : {};
    return [
      {
        row: stroke.row,
        rows: isNumber(stroke.rows) ? stroke.rows : STROKE_ROWS,
        startSec: stroke.startSec,
        endSec: stroke.endSec,
        soundId: isNumber(stroke.soundId) ? stroke.soundId : null,
        name: isString(stroke.name) ? stroke.name : '',
        muted: stroke.muted === true,
        topHz: isNumber(place.lowpassHz) ? place.lowpassHz : null,
        strokeId: isString(stroke.strokeId) ? stroke.strokeId : '',
        fadeInSec: isNumber(stroke.fadeInSec) ? stroke.fadeInSec : 0,
        fadeOutSec: isNumber(stroke.fadeOutSec) ? stroke.fadeOutSec : 0,
      },
    ];
  });
}

/** How many rows the field has, and how many a stroke of the usual brush covers. */
const FIELD_ROWS = 24;
const STROKE_ROWS = 2;
/** What a stroke of one row is quieter by than one of the usual brush, in decibels. */
const THIN_DB = 6;
/** What a row further back takes off a stroke, in decibels. */
const ROW_DB = 12 / 22;
/** What lies a row to the side is worth this many rows further back. */
const SIDE_ROWS = 6;

/** How far back the middle of a stroke lies, in rows: 0 in front. */
const depthOf = (row: number, rows: number): number => Math.max(0, row + rows / 2 - 1);

/**
 * How long two strokes that share a row fade into each other, in seconds.
 *
 * The program fades the earlier one out and the later one in for as long as they overlap, which
 * takes the front off a hit. One that begins after the other and ends with it or before lies inside
 * it and is left whole, as a hit over a bed is.
 */
function faded(one: Taken, other: Taken): number {
  const [first, second] = one.startSec <= other.startSec ? [one, other] : [other, one];
  const shared = one.row < other.row + other.rows && other.row < one.row + one.rows;
  const inside = second.startSec > first.startSec + 1e-3 && second.endSec <= first.endSec;
  const overlap = Math.min(first.endSec, second.endSec) - second.startSec;
  return shared && !inside && overlap > 1e-3 ? overlap : 0;
}

/**
 * The row nearest to one asked for where a stroke is left whole and leaves the others whole.
 *
 * A row further back is duller as well as quieter, down to 2.4 kHz at the last, and only the level
 * can be made up for, so the nearest counts. Rows in the middle of the stereo field (every fourth)
 * are taken before those to its sides.
 *
 * @param base The row asked for.
 * @param taken What is painted.
 * @param start When the stroke starts.
 * @param end When it ends.
 * @param rows How many rows it covers.
 * @returns The row; where there is none, the one where the fades into others are the shortest.
 */
export function freeRow(base: number, taken: readonly Taken[], start: number, end: number, rows: number = STROKE_ROWS): number {
  const places = Array.from({ length: FIELD_ROWS - rows + 1 }, (_, row) => {
    const stroke = { row, rows, startSec: start, endSec: end };
    return {
      row,
      far: Math.abs(row - base) + SIDE_ROWS * Math.abs(Math.sin((2 * Math.PI * row) / 8)) * Math.sqrt(row / FIELD_ROWS),
      lost: taken.reduce((sum, one) => sum + faded(one, stroke), 0),
    };
  });
  return places.sort((one, other) => one.lost - other.lost || one.far - other.far)[0]?.row ?? base;
}

/** The fewest and the most decibels a stroke takes. */
const STROKE_DB: readonly [number, number] = [-36, 6];
/** The fade of a stroke cut short. */
const CUT_FADE_SEC = 0.08;

/**
 * Fits a sound to a place in a piece.
 *
 * @param sound The sound.
 * @param wish Where, and how it is to be.
 * @returns The steps that make and paint it, and where it came to lie.
 * @throws Error where it has no such setting, a setting is past its range, seconds are asked of a
 *   sound that is no loop, or it would have to begin before the piece.
 */
export function fitted(sound: Sound, wish: Wish): Fitted {
  const steps = structuredClone(sound.steps);
  const layers = new Map(steps.flatMap((step) => (step.as === null ? [] : [[step.as, step.args] as const])));
  const strokes = steps.flatMap((step) => (step.call === 'add_strokes' ? listOf(step.args, 'strokes') : []));
  let land = sound.measured.landSec;
  let gain = wish.gainDb;
  for (const [id, value] of Object.entries(wish.settings)) {
    const setting = sound.settings.find((one) => one.id === id);
    if (setting === undefined || value < setting.least || value > 1) {
      const known = sound.settings.map((one) => `${one.id} (${one.least} to 1)`).join(', ');
      throw new Error(`${sound.id} cannot be turned to ${id} ${value}. Its settings are ${known}.`);
    }
    for (const move of setting.moves) {
      const layer = layers.get(move.as);
      if (layer !== undefined) {
        turn(layer, strokes.filter((stroke) => stroke.soundId === `$${move.as}`), move, value);
      }
    }
    const side = value < 0 ? 0 : 1;
    gain += setting.trimDb[side] * Math.abs(value);
    land += setting.landSec === null ? 0 : (setting.landSec[side] - sound.measured.landSec) * Math.abs(value);
  }
  const key = sound.pitched ? wish.key : null;
  if (key !== null) {
    for (const [as, layer] of layers) {
      for (const note of sound.fixed.includes(as) ? [] : listOf(layer, 'notes')) {
        if (isNumber(note.note)) {
          note.note = rounded(note.note + moved(note.note, key, sound.mode !== null), 2);
        }
      }
    }
  }
  const rate = sound.bpm === null || wish.bpm === null ? 1 : stretch(sound.bpm, wish.bpm);
  if (rate !== 1) {
    for (const layer of layers.values()) {
      scale(layer, LAYER_TIMES, rate);
      if (isNumber(layer.loopCrossfadeSec)) {
        layer.loopCrossfadeSec = Math.max(SEAM_LEAST_SEC, layer.loopCrossfadeSec);
      }
      for (const note of listOf(layer, 'notes')) {
        scale(note, NOTE_TIMES, rate);
      }
    }
    for (const stroke of strokes) {
      scale(stroke, STROKE_TIMES, rate);
    }
    land *= rate;
  }
  const startOf = (stroke: Record<string, unknown>): number => (isNumber(stroke.startSec) ? stroke.startSec : 0);
  const lengthOf = (stroke: Record<string, unknown>): number => {
    const whole = layers.get(String(stroke.soundId).slice(1))?.durationSec;
    return isNumber(stroke.durationSec) ? stroke.durationSec : isNumber(whole) ? whole : 0;
  };
  const whole = Math.max(...strokes.map((stroke) => startOf(stroke) + lengthOf(stroke)));
  if (wish.seconds !== null && !sound.loop) {
    throw new Error(`${sound.id} is no loop: it lasts ${rounded(whole, 1)} s.`);
  }
  const seconds = wish.seconds ?? whole;
  const start = wish.landOnSec === null ? (wish.atSec ?? 0) : wish.landOnSec - land;
  if (start < -0.02) {
    throw new Error(`${sound.id} needs ${rounded(land, 2)} s before the moment it lands on, and ${rounded(wish.landOnSec ?? 0, 2)} s is too early. Take a shorter one of its family, or land it later.`);
  }
  const from = Math.max(0, start);
  const base = wish.row ?? sound.row;
  const taken = [...wish.taken];
  const end = Math.min(from + seconds, wish.pieceSec);
  // The layer that leads a sound is heard for its front and its top, so it has the first choice of rows.
  const leads = (stroke: Record<string, unknown>): boolean => layers.get(String(stroke.soundId).slice(1))?.name === sound.measured.lead;
  for (const stroke of [...strokes.filter(leads), ...strokes.filter((one) => !leads(one))]) {
    const at = from + startOf(stroke);
    const looped = sound.loop && startOf(stroke) + lengthOf(stroke) >= whole * 0.98;
    const length = Math.min(looped ? from + seconds - at : lengthOf(stroke), end - at);
    if (length < lengthOf(stroke) - 1e-3) {
      stroke.fadeOutSec = Math.max(isNumber(stroke.fadeOutSec) ? stroke.fadeOutSec : 0, CUT_FADE_SEC);
    }
    stroke.startSec = rounded(at, 3);
    stroke.durationSec = Math.floor(length * 1000 + 1e-6) / 1000;
    for (const fade of ['fadeInSec', 'fadeOutSec']) {
      const value = stroke[fade];
      if (isNumber(value)) {
        stroke[fade] = Math.min(value, Math.max(0, length / 2));
      }
    }
    const levelDb = (isNumber(stroke.gainDb) ? stroke.gainDb : 0) + gain;
    const placed = (rows: number): { row: number; gainDb: number } => {
      const row = freeRow(base, taken, at, at + length, rows);
      const thin = rows === STROKE_ROWS ? 0 : THIN_DB;
      return { row, gainDb: levelDb + thin + (depthOf(row, rows) - depthOf(base, STROKE_ROWS)) * ROW_DB };
    };
    // One row where the level has room for it, so that twice as many sounds find a place near the front.
    const thin = placed(1);
    const rows = thin.gainDb <= STROKE_DB[1] ? 1 : STROKE_ROWS;
    const { row, gainDb } = rows === 1 ? thin : placed(rows);
    taken.push({ row, rows, startSec: at, endSec: at + length });
    stroke.row = row;
    stroke.rows = rows;
    stroke.gainDb = rounded(Math.min(STROKE_DB[1], Math.max(STROKE_DB[0], gainDb)), 1);
  }
  const painted = strokes.filter((stroke) => isNumber(stroke.durationSec) && stroke.durationSec >= 0.05);
  if (painted.length === 0) {
    throw new Error(`The piece ends at ${rounded(wish.pieceSec, 2)} s, before ${sound.id} would be heard.`);
  }
  return {
    steps: steps.map((step) => (step.call === 'add_strokes' ? { ...step, args: { ...step.args, strokes: painted, snap: false } } : step)),
    startSec: rounded(from, 3),
    landSec: rounded(from + land, 3),
    endSec: rounded(end, 3),
    cut: from + seconds > wish.pieceSec + 0.01,
    halfSteps: key === null ? 0 : moved(WRITTEN_ROOT, key, false),
    rate: rounded(rate),
  };
}

/** Channels that are read in decibels, which a gain moves along the scale. */
const DECIBEL_CHANNELS: readonly string[] = ['level', 'peak', 'sub', 'bass', 'low', 'mid', 'high', 'air'];
/** The decibels from 0 to 1 of such a channel. */
const DECIBEL_SPAN = 60;

/**
 * What a picture does with a sound: its family's mappings with its own numbers.
 *
 * @param sound The sound.
 * @param family Its family.
 * @param gainDb The decibels it was painted over its own level.
 * @param rate What its time was stretched by.
 * @param row The row it was painted on.
 * @returns What each mapping moves, and the mapping, for `control` tracks and the stage.
 */
export function pictureOf(sound: Sound, family: Family, gainDb = 0, rate = 1, row = sound.row): { moves: string; mapping: Record<string, unknown> }[] {
  const { measured } = sound;
  const seconds = (time: number | string): number => {
    const beats = isString(time) ? /^beats:([\d.]+)$/.exec(time)?.[1] : undefined;
    if (beats !== undefined) {
      return rounded(((Number(beats) * 60) / (sound.bpm ?? 120)) * rate, 3);
    }
    return rounded(time === 'rise' ? measured.riseSec : time === 'fall' ? measured.fallSec : Number(time), 3);
  };
  return family.picture.map((drive) => {
    const range = measured.channels[drive.from];
    const shift = DECIBEL_CHANNELS.includes(drive.from) ? (gainDb - row * ROW_DB) / DECIBEL_SPAN : 0;
    const within = (value: number): number => rounded(Math.min(1, Math.max(0, value + shift)), 2);
    return {
      moves: drive.moves,
      mapping: {
        from: `${measured.lead}.${drive.from}`,
        ...(range === undefined ? {} : { low: within(range[0]), high: within(range[1]) }),
        attack: seconds(drive.attack),
        release: seconds(drive.release),
        curve: drive.curve,
        to: drive.to,
        blend: drive.blend,
      },
    };
  });
}

/** Words that say nothing of a sound. */
const IDLE = new Set(
  'a an and are as at be but by for from has have i in into is it its like me my no not of on one or our she he so some something sound sounds effect that the their them then there they this to up us want we when where which while who will with you your scene shot film movie video cut need something really very just opens closes goes'.split(
    ' ',
  ),
);

/** What people say for what the entries say. */
const MEANS: Readonly<Record<string, readonly string[]>> = {
  explosion: ['impact', 'boom'],
  explode: ['impact', 'boom'],
  blast: ['impact', 'boom'],
  bang: ['impact'],
  slam: ['impact', 'door'],
  thud: ['impact', 'boom'],
  punch: ['impact', 'hit'],
  crash: ['impact', 'metal'],
  hit: ['impact', 'braam'],
  horn: ['braam', 'brass'],
  inception: ['braam'],
  buildup: ['riser', 'build'],
  build: ['riser', 'tension'],
  uplifter: ['riser'],
  swoosh: ['whoosh'],
  swish: ['whoosh'],
  swipe: ['whoosh', 'transition'],
  pass: ['whoosh'],
  scary: ['horror', 'dread'],
  spooky: ['horror'],
  creepy: ['horror', 'uneasy'],
  jumpscare: ['stinger', 'shock'],
  jump: ['stinger', 'shock'],
  sad: ['grief', 'emotional'],
  cry: ['grief', 'emotional'],
  happy: ['joy', 'hope', 'bright'],
  love: ['tender', 'warm'],
  romantic: ['tender', 'warm'],
  robot: ['machine', 'scifi'],
  computer: ['data', 'machine', 'interface'],
  hacker: ['data', 'glitch'],
  space: ['cosmic'],
  spaceship: ['cosmic', 'machine', 'engine'],
  alien: ['scifi', 'strange'],
  drums: ['percussion'],
  drum: ['percussion'],
  button: ['interface', 'tap', 'click'],
  notification: ['notify'],
  title: ['logo', 'title'],
  ocean: ['sea'],
  storm: ['rain', 'thunder'],
  woods: ['forest'],
  magic: ['magic', 'sparkle'],
  suspense: ['tension'],
  countdown: ['clock', 'tick'],
  time: ['clock', 'time'],
  background: ['bed', 'room'],
  ambience: ['bed', 'room', 'nature'],
  ambient: ['pad', 'drone', 'bed'],
  low: ['sub', 'low'],
  rewind: ['rewind', 'reverse'],
};

/** A word without the ending that says many, or that something is being done. */
const stem = (word: string): string => (word.length > 4 ? word.replace(/(ies)$/, 'y').replace(/(ings?|ed|es|s)$/, '') : word.replace(/s$/, ''));

/**
 * The words of a text, without those that say nothing.
 *
 * @param text What someone wrote.
 * @returns Its words, in small letters.
 */
export function wordsOf(text: string): string[] {
  return text
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter((word) => word.length > 1 && !IDLE.has(word));
}

/** A text and how much a word found in it weighs. */
export type Weighed = readonly [text: string, weight: number];

/**
 * How well texts answer words: for each word the heaviest text that holds it, and less for a text
 * that only holds what it means.
 *
 * @param texts The texts.
 * @param asked The words, of {@link wordsOf}.
 * @returns The sum, 0 where nothing was found.
 */
export function matched(texts: readonly Weighed[], asked: readonly string[]): number {
  const held = texts.map(([text, weight]) => [new Set(wordsOf(text).map(stem)), weight] as const);
  const weigh = (word: string): number => Math.max(0, ...held.map(([words, weight]) => (words.has(stem(word)) ? weight : 0)));
  return asked.reduce((sum, word) => sum + Math.max(weigh(word), 0.6 * Math.max(0, ...(MEANS[word] ?? []).map(weigh))), 0);
}

/**
 * Finds sounds by what they are for.
 *
 * @param sounds The sounds.
 * @param families Their families.
 * @param asked What is sought, in any words; all sounds where it is empty.
 * @returns Those that answer any of the words, the best first.
 */
export function found(sounds: readonly Sound[], families: readonly Family[], asked: string): Sound[] {
  const words = wordsOf(asked);
  if (words.length === 0) {
    return [...sounds];
  }
  return sounds
    .map((sound) => {
      const family = families.find((one) => one.id === sound.family);
      const texts: Weighed[] = [
        [`${sound.name} ${sound.id}`, 4],
        [`${sound.family} ${family?.name ?? ''} ${family?.words.join(' ') ?? ''}`, 3],
        [sound.words.join(' '), 3],
        [sound.when, 2],
        [`${sound.line} ${sound.see}`, 1],
      ];
      return [sound, matched(texts, words)] as const;
    })
    .filter(([, score]) => score > 0)
    .sort(([, one], [, other]) => other - one)
    .map(([sound]) => sound);
}
