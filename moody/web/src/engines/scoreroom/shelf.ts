/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Score Room's shelf: the commands that find a film sound or an effect chain and put it into
 * the piece ({@link Shelf}, a part of the room).
 *
 * - `sound.list`, `sound.get`, and `sound.palette` read the library (`sounds.ts`,
 *   `sounds/*.json`); `sound.index` reads what the program itself has, by purpose
 *   (`sounds/library.json`, written from the program by `moody/scoreroom/library.ts`).
 * - `sound.add` fits a sound to the piece and runs its steps. The key is the piece's, its tempo is
 *   the piece's, and its strokes keep clear of what is painted. A sound that was made before with the
 *   same recipe is painted again rather than made again. The level a sound has of itself is that of
 *   a finished film score; a mood has its master turn everything up by a fixed amount, so that
 *   amount is taken off, and what comes out is as loud in one piece as in another.
 * - The sounds of the bank (`bank.ts`) are recordings and stand among the others. Their steps have
 *   one command the program does not have, `add_recording`, which loads the file, or finds it among
 *   the piece's own.
 * - `chain.list` and `chain.add` are the effect chains (`chains.json`). A chain that names a
 *   loudness is a master: the piece is rendered, its loudness is read, and the master's limiter is
 *   set to make up the difference, then the piece is rendered again to say where it came out.
 * @module
 */
import { arrayOf, isNumber, isRecord, isString } from '../../lib/narrow';
import { BANK, isRecording, loaded, tuned, type Recording } from './bank';
import chainData from './chains.json';
import { command, object, seconds } from './commands';
import type { ScoreRoomFile, ScoreRoomTool } from './contract';
import { stemNames } from './control';
import { runSteps, type Step } from './moods';
import type { Finished, Hands, Part } from './part';
import {
  field,
  fitted,
  found,
  keyWords,
  matched,
  paintedOf,
  pictureOf,
  readFamilies,
  readKey,
  readSounds,
  records,
  wordsOf,
  type Key,
  type Sound,
  type Weighed,
} from './sounds';
import beat from './sounds/beat.json';
import beds from './sounds/beds.json';
import color from './sounds/color.json';
import familyData from './sounds/families.json';
import hits from './sounds/hits.json';
import library from './sounds/library.json';
import motion from './sounds/motion.json';
import paletteData from './sounds/palettes.json';
import small from './sounds/small.json';

/** The sounds of the library that the program makes. */
export const SOUNDS: readonly Sound[] = readSounds([hits, motion, beat, beds, color, small]);
/** Every sound there is: those, and the recordings of the bank. */
const ALL: readonly Sound[] = [...SOUNDS, ...BANK];
/** Their families. */
export const FAMILIES = readFamilies(familyData);

/** An effect chain. */
export interface Chain {
  id: string;
  name: string;
  /** What sort of change it is: a space, a distance, grit, a medium, width, and so on. */
  kind: string;
  line: string;
  when: string;
  words: string[];
  /** What it is for: a sound, the master, or either. */
  on: 'sound' | 'master' | 'both';
  /** The loudness a master brings the piece to, and the peak it keeps under. */
  lufs: number | null;
  truePeak: number | null;
  /** What it was measured to do to one test sound. */
  measured: Record<string, unknown>;
  effects: Record<string, unknown>[];
}

const isPlace = (value: unknown): value is Chain['on'] => value === 'sound' || value === 'master' || value === 'both';

/** The effect chains. */
export const CHAINS: readonly Chain[] = records(chainData, 'chains').map((chain) => ({
  id: field(chain, 'id', isString),
  name: field(chain, 'name', isString),
  kind: field(chain, 'kind', isString),
  line: field(chain, 'line', isString),
  when: field(chain, 'when', isString),
  words: field(chain, 'words', arrayOf(isString)),
  on: field(chain, 'on', isPlace),
  lufs: isNumber(chain.lufs) ? chain.lufs : null,
  truePeak: isNumber(chain.truePeak) ? chain.truePeak : null,
  measured: field(chain, 'measured', isRecord),
  effects: records(chain.effects, 'effects'),
}));

/** A sound or a chain of a palette, and what it is for there. */
interface Pick {
  id: string;
  use: string;
}

/** A set of sounds and chains for a kind of film. */
export interface Palette {
  id: string;
  name: string;
  line: string;
  words: string[];
  /** The mood to paint first, where the piece is still empty. */
  mood: string;
  key: string;
  bpm: number;
  /** The order the sounds come in. */
  order: string;
  sounds: Pick[];
  chains: Pick[];
}

/** The palettes. */
export const PALETTES: readonly Palette[] = records(paletteData, 'palettes').map((palette) => ({
  id: field(palette, 'id', isString),
  name: field(palette, 'name', isString),
  line: field(palette, 'line', isString),
  words: field(palette, 'words', arrayOf(isString)),
  mood: field(palette, 'mood', isString),
  key: field(palette, 'key', isString),
  bpm: field(palette, 'bpm', isNumber),
  order: field(palette, 'order', isString),
  sounds: records(palette.sounds, 'sounds').map((pick) => ({ id: field(pick, 'id', isString), use: field(pick, 'use', isString) })),
  chains: records(palette.chains, 'chains').map((pick) => ({ id: field(pick, 'id', isString), use: field(pick, 'on', isString) })),
}));

/** The purposes the program's own devices and sounds are listed by. */
const PURPOSES = records(library.purposes, 'purposes').map((purpose) => ({
  id: field(purpose, 'id', isString),
  line: field(purpose, 'line', isString),
  words: field(purpose, 'words', arrayOf(isString)),
  entry: purpose,
}));

const settingsSchema = {
  type: 'object',
  additionalProperties: { type: 'number', minimum: -1, maximum: 1 },
  description: 'The sound’s own settings (sound.get), each from -1 or 0 to 1; 0 is the sound as it is.',
};

/** The commands of the shelf. */
const COMMANDS: readonly ScoreRoomTool[] = [
  command(
    'sound.list',
    'Film sounds',
    'The film sounds there are, in short rows: id, name, family, what it is, seconds, the second its peak falls on, and whether it loops. recorded marks a recording of real instruments; credit is what a piece with it has to show. family keeps to one; word must be in it; for finds by purpose in any words ("hit when the door opens"), the best first. Without any of them it answers the families.',
    true,
    object({ family: { type: 'string', enum: FAMILIES.map((family) => family.id) }, word: { type: 'string' }, for: { type: 'string' }, limit: { type: 'integer', minimum: 1, maximum: 200 } }),
  ),
  command(
    'sound.get',
    'About a film sound',
    'All of one film sound: when to take it, its settings with their ranges (a recording has none, and says what it is made of and under which licenses), what was measured of it, how a picture follows it (mappings with its own numbers), and the steps that make it.',
    true,
    object({ id: { type: 'string' } }, ['id']),
  ),
  command(
    'sound.add',
    'Add a film sound',
    'Makes a film sound in the piece’s key and tempo and paints it. landOnSec puts its peak (a hit, a whoosh) or its end (a riser) on that second, such as a cut; atSec puts its start there. seconds says how long a loop lasts. Its layers take the free rows nearest the front, since the field plays what is further back duller as well as quieter: rows answers each layer’s row and topHz, the treble its row leaves it, and far names those that came to lie dull. rows has each layer’s fades too, where it has any: a bed’s 1.5 s fade out sags ahead of a cut, and update_strokes {"updates": [{"strokeId": …, "fadeOutSec": 0.03}]} holds it up to its end. Answers also the program’s sounds it is made of, where it lies, and how a picture follows it.',
    false,
    object(
      {
        id: { type: 'string', description: 'An id from sound.list.' },
        atSec: seconds,
        landOnSec: { ...seconds, description: 'The second its peak, or the end of a riser, falls on. In place of atSec.' },
        seconds: { type: 'number', minimum: 0.5, description: 'How long a loop lasts; once round where not given.' },
        key: { type: 'string', description: 'Such as F# minor; the piece’s where not given.' },
        settings: settingsSchema,
        gainDb: { type: 'number', minimum: -36, maximum: 12, description: 'Decibels over the level it has of itself.' },
        row: { type: 'integer', minimum: 0, maximum: 22, description: '0 in front, more further back.' },
      },
      ['id'],
    ),
  ),
  command(
    'sound.palette',
    'Sounds for a kind of film',
    'A whole set for a kind of film, such as {"for": "sci-fi trailer"}: the sounds, what each is for, the order they come in, the chains, a key, a tempo, and the mood to paint first. Without for it names the palettes.',
    true,
    object({ for: { type: 'string' } }),
  ),
  command(
    'sound.index',
    'The program’s own sounds',
    'What the program itself has for a purpose (bass, pad, strings, drums, and so on): instruments with the presets worth starting from, and its factory sounds with their soundIds, ready for create_sound and add_strokes. Without for it names the purposes.',
    true,
    object({ for: { type: 'string' } }),
  ),
  command(
    'chain.list',
    'Effect chains',
    'The effect chains there are: id, name, what each does and when to take it, and whether it is for a sound or the master. for finds by purpose in any words.',
    true,
    object({ for: { type: 'string' }, on: { type: 'string', enum: ['sound', 'master'] } }),
  ),
  command(
    'chain.add',
    'Add an effect chain',
    'Puts an effect chain after the effects a sound has (soundId) or on the master (channel: "master"), in front of its limiter. A master chain for film, television, or social renders the piece, brings it to its loudness, and answers what came out; that takes two renders or more, so add it last.',
    false,
    object({ id: { type: 'string', description: 'An id from chain.list.' }, channel: { type: 'string', enum: ['master'] }, soundId: { type: 'integer' } }, ['id']),
  ),
];

/** How long setting the loudness may take, in milliseconds: a call the studio hands over is given up after 110 s. */
const CALL_MS = 90_000;

/** The index of the limiter in a chain of effects, and its settings. */
interface Limiter {
  index: number;
  gain: number;
}

/** Finds the limiter of a channel as the program tells it. */
function limiterOf(channel: unknown): Limiter | null {
  const effects: unknown[] = isRecord(channel) && Array.isArray(channel.effects) ? channel.effects : [];
  const index = effects.findLastIndex((effect) => isRecord(effect) && effect.deviceId === 'ambient-limiter' && effect.bypassed !== true && effect.bypass !== true);
  const effect = effects[index];
  const params = isRecord(effect) && isRecord(effect.params) ? effect.params : {};
  const gain = isNumber(params.gain) ? params.gain : 0;
  // While it finds its own gain there is no fixed amount to take off.
  return index === -1 ? null : { index, gain: params.autoGain === 0 ? gain : 0 };
}

/** Under this top end a bright sound is heard to be dull, in hertz. */
const DULL_HZ = 8000;

const text = (value: unknown): string | null => (isString(value) && value.trim() !== '' ? value : null);
const number = (value: unknown): number | null => (isNumber(value) ? value : null);
const tenths = (value: number): number => Math.round(value * 10) / 10;

/** What a piece with a recording has to show, where it has to show anything. */
const creditOf = ({ recording }: Recording): Record<string, unknown> => (recording.credit.length === 0 ? {} : { credit: recording.credit });

/** How a recording comes into a key. */
function recordedKey({ recording: { root }, bpm }: Recording): string {
  if (root !== null) {
    return `A recording in ${keyWords({ root, scale: null })}; sound.add plays it faster or slower to come into the piece’s key, up to 7 half steps down and 4 up, which makes it longer or shorter as well.`;
  }
  return bpm === null ? 'A recording with no pitch to move: it is the same in every key and tempo.' : 'A recording of one tempo; sound.add plays it faster or slower to keep the piece’s, and it is the same in every key.';
}

/** Under which name {@link Shelf} keeps the file a recording is in, beside the sounds of its steps. */
const FILE = 'file of the recording';

/** A sound in a short row. */
const rowOf = (sound: Sound): Record<string, unknown> => ({
  id: sound.id,
  name: sound.name,
  family: sound.family,
  line: sound.line,
  seconds: sound.measured.seconds,
  ...(sound.loop ? { loop: true } : {}),
  lands: sound.lands,
  landSec: sound.measured.landSec,
  ...(isRecording(sound) ? { recorded: true, ...creditOf(sound) } : {}),
});

/** The sound of an id. */
function soundOf(id: unknown): Sound {
  const sound = ALL.find((one) => one.id === id);
  if (sound === undefined) {
    const near = isString(id) ? found(ALL, FAMILIES, id).slice(0, 5) : [];
    throw new Error(`There is no sound ${String(id)}. ${near.length > 0 ? `Near it: ${near.map((one) => one.id).join(', ')}. ` : ''}sound.list names them.`);
  }
  return sound;
}

/** The best of a list for words, or `null` where none answers them. */
function best<T>(list: readonly T[], texts: (one: T) => Weighed[], asked: string): T | null {
  const words = wordsOf(asked);
  const [first] = list.map((one) => [one, matched(texts(one), words)] as const).sort(([, one], [, other]) => other - one);
  return first !== undefined && first[1] > 0 ? first[0] : null;
}

/** The library of film sounds and effect chains, as a part of the room. */
export class Shelf implements Part {
  readonly name = 'shelf';
  readonly commands = COMMANDS;
  /** The sounds made here, by what they were made of. */
  private readonly made = new Map<string, number>();

  private readonly hands: Hands;
  private readonly load: typeof loaded;

  /**
   * @param hands What the room lends.
   * @param load Loads a recording of the bank.
   */
  constructor(hands: Hands, load: typeof loaded = loaded) {
    this.hands = hands;
    this.load = load;
  }

  answer(method: string, params: Record<string, unknown>): Promise<unknown> {
    switch (method) {
      case 'sound.list':
        return Promise.resolve(this.list(params));
      case 'sound.get':
        return Promise.resolve(this.get(params.id));
      case 'sound.add':
        return this.hands.serial(() => this.add(params));
      case 'sound.palette':
        return Promise.resolve(this.palette(text(params.for)));
      case 'sound.index':
        return Promise.resolve(this.index(text(params.for)));
      case 'chain.list':
        return Promise.resolve(this.chains(text(params.for), params.on));
      case 'chain.add':
        return this.hands.serial(() => this.chain(params));
      default:
        throw new Error(`There is no command ${method}.`);
    }
  }

  private list(params: Record<string, unknown>): unknown {
    const family = text(params.family);
    const word = text(params.word);
    const purpose = text(params.for);
    if (family === null && word === null && purpose === null) {
      return {
        families: FAMILIES.map(({ id, name, line }) => ({ id, name, line, sounds: ALL.filter((sound) => sound.family === id).length })),
        total: ALL.length,
        next: 'sound.list {"for": "hit when the door opens"} or {"family": "riser"}; sound.palette {"for": "sci-fi trailer"}',
      };
    }
    const kept = ALL.filter((sound) => family === null || sound.family === family);
    const held = word === null ? kept : found(kept, FAMILIES, word);
    const rows = purpose === null ? held : found(held, FAMILIES, purpose);
    const limit = number(params.limit) ?? (purpose === null ? 200 : 12);
    return { total: rows.length, sounds: rows.slice(0, limit).map(rowOf) };
  }

  private get(id: unknown): unknown {
    const sound = soundOf(id);
    const family = FAMILIES.find((one) => one.id === sound.family);
    return {
      ...sound,
      settings: sound.settings.map(({ id: name, does, least }) => ({ id: name, does, least, most: 1 })),
      transpose: isRecording(sound)
        ? recordedKey(sound)
        : sound.pitched
        ? `Written in ${sound.mode === null ? 'E' : `E ${sound.mode}`}; sound.add moves it to the piece’s key by the nearest way${sound.fixed.length > 0 ? `, but not its ${sound.fixed.join(', ')}` : ''}.`
        : 'Not pitched: it is the same in every key.',
      ...(family === undefined ? {} : { picture: { see: sound.see, mappings: pictureOf(sound, family) } }),
    };
  }

  private palette(asked: string | null): unknown {
    const palette = asked === null ? null : best(PALETTES, (one) => [[`${one.id} ${one.name}`, 4], [one.words.join(' '), 3], [one.line, 1]], asked);
    if (palette === null) {
      return { palettes: PALETTES.map(({ id, name, line }) => ({ id, name, line })), ...(asked === null ? {} : { note: `None is for ${asked}; these are the nearest there are. sound.list {"for": …} searches the sounds.` }) };
    }
    return {
      ...palette,
      sounds: palette.sounds.map(({ id, use }) => ({ ...rowOf(soundOf(id)), use })),
      chains: palette.chains.map(({ id, use }) => ({ id, on: use, line: CHAINS.find((chain) => chain.id === id)?.line })),
    };
  }

  private index(asked: string | null): unknown {
    const purpose = asked === null ? null : best(PURPOSES, (one) => [[one.id, 4], [one.words.join(' '), 3], [one.line, 1]], asked);
    return purpose === null ? { purposes: PURPOSES.map(({ id, line }) => ({ id, line })) } : purpose.entry;
  }

  private chains(asked: string | null, on: unknown): unknown {
    const words = asked === null ? [] : wordsOf(asked);
    const kept = CHAINS.filter((chain) => on === undefined || chain.on === on || chain.on === 'both')
      .map((chain) => [chain, matched([[`${chain.id} ${chain.name}`, 4], [chain.words.join(' '), 3], [`${chain.kind} ${chain.when}`, 2], [chain.line, 1]], words)] as const)
      .filter(([, score]) => asked === null || score > 0)
      .sort(([, one], [, other]) => other - one);
    return { total: kept.length, chains: kept.map(([{ id, name, kind, line, when, on: place, measured }]) => ({ id, name, kind, line, when, on: place, measured })) };
  }

  /** The piece's key, as the program has it. */
  private async key(): Promise<Key | null> {
    const state = await this.hands.tool('get_state', {});
    const lock = isRecord(state) && isRecord(state.playing) && isRecord(state.playing.scaleLock) ? state.playing.scaleLock : {};
    return isNumber(lock.root) ? { root: lock.root, scale: isString(lock.scale) ? lock.scale : null } : null;
  }

  /** The sounds made here that the program still has as they were made. */
  private async kept(): Promise<Set<number>> {
    if (this.made.size === 0) {
      return new Set();
    }
    const listed = await this.hands.tool('list_sounds', { source: 'made', limit: 200 });
    const sounds: unknown[] = isRecord(listed) && Array.isArray(listed.sounds) ? listed.sounds : [];
    return new Set(sounds.flatMap((sound) => (isRecord(sound) && isNumber(sound.soundId) ? [sound.soundId] : [])));
  }

  /** The piece's own sounds with a name, whatever its ending: their ids and file names. */
  private async owned(name: string): Promise<{ soundId: number; name: string } | null> {
    const listed = await this.hands.tool('list_sounds', { source: 'local', query: name, limit: 200 });
    const sounds: unknown[] = isRecord(listed) && Array.isArray(listed.sounds) ? listed.sounds : [];
    for (const sound of sounds) {
      if (isRecord(sound) && isNumber(sound.soundId) && isString(sound.name) && (sound.name === `${name}.mp3` || sound.name === `${name}.wav`)) {
        return { soundId: sound.soundId, name: sound.name };
      }
    }
    return null;
  }

  /** Carries out `add_recording`: finds the recording among the piece's sounds, or loads it. */
  private async recorded({ id, name, speed }: Record<string, unknown>): Promise<{ soundId: number; name: string }> {
    const sound = BANK.find((one) => one.id === id);
    if (sound === undefined || !isString(name) || !isNumber(speed)) {
      throw new Error(`The bank has no ${String(id)}.`);
    }
    const there = await this.owned(name);
    if (there !== null) {
      return there;
    }
    const file: ScoreRoomFile = await this.load(sound, name, speed);
    return { soundId: (await this.hands.sound(file)).soundId, name: file.name };
  }

  /**
   * Runs the steps of a sound, painting again what was made before.
   *
   * @param steps The steps.
   * @returns The id each kept sound has, and under {@link FILE} the file name of a recording.
   */
  private async paint(steps: readonly Step[]): Promise<Map<string, unknown>> {
    const there = await this.kept();
    const names = new Map<string, unknown>();
    const todo = steps.filter((step) => {
      const soundId = this.made.get(JSON.stringify(step.args));
      if (step.call !== 'create_sound' || step.as === null || soundId === undefined || !there.has(soundId)) {
        return true;
      }
      names.set(step.as, soundId);
      return false;
    });
    const run = async (name: string, args: Record<string, unknown>): Promise<unknown> => {
      if (name !== 'add_recording') {
        return this.hands.tool(name, args);
      }
      const recording = await this.recorded(args);
      names.set(FILE, recording.name);
      return recording;
    };
    await runSteps(todo, run, names);
    for (const step of todo) {
      const soundId = step.as === null ? undefined : names.get(step.as);
      if (isNumber(soundId)) {
        this.made.set(JSON.stringify(step.args), soundId);
      }
    }
    return names;
  }

  private async add(params: Record<string, unknown>): Promise<unknown> {
    const chosen = soundOf(params.id);
    const family = FAMILIES.find((one) => one.id === chosen.family);
    const named = text(params.key);
    const key = named === null ? await this.key() : readKey(named);
    const limiter = limiterOf(await this.hands.tool('get_channel', { channel: 'master' }));
    const taken = paintedOf(await this.hands.tool('list_strokes', {}));
    const gainDb = number(params.gainDb) ?? 0;
    const { bpm, pieceSec } = this.hands.piece();
    const settings = Object.fromEntries(Object.entries(isRecord(params.settings) ? params.settings : {}).flatMap(([id, value]) => (isNumber(value) ? [[id, value]] : [])));
    const less = limiter?.gain ?? 0;
    if (isRecording(chosen) && Object.keys(settings).length > 0) {
      throw new Error(`${chosen.id} is a recording and has no settings. chain.add changes a sound that is there; the seconds, the key, and gainDb may be asked for.`);
    }
    const recorded = isRecording(chosen) ? tuned(chosen, key, bpm) : null;
    const sound = recorded?.sound ?? chosen;
    const row = number(params.row) ?? sound.row;
    const fit = fitted(sound, {
      atSec: number(params.atSec),
      landOnSec: number(params.landOnSec),
      key,
      bpm,
      settings,
      gainDb: gainDb - less,
      seconds: number(params.seconds),
      row,
      taken,
      pieceSec,
    });
    const names = await this.paint(fit.steps);
    await this.hands.refresh();
    const file = names.get(FILE);
    const ours = new Set(names.values());
    const placed = paintedOf(await this.hands.tool('list_strokes', {})).filter(({ soundId, startSec, endSec }) => ours.has(soundId) && startSec >= fit.startSec - 0.01 && endSec <= fit.endSec + 0.01);
    const dull = placed.filter(({ topHz }) => topHz !== null && topHz < DULL_HZ);
    const [lead = sound.measured.lead] = isString(file) ? stemNames([file]) : [];
    const heard: Sound = { ...sound, measured: { ...sound.measured, lead } };
    return {
      id: sound.id,
      sounds: fit.steps.flatMap((step) => (step.as === null ? [] : [{ soundId: names.get(step.as), name: step.args.name }])),
      startSec: fit.startSec,
      landSec: fit.landSec,
      endSec: fit.endSec,
      rows: placed.map(({ strokeId, name, row: at, topHz, fadeInSec, fadeOutSec }) => ({
        strokeId,
        name,
        row: at,
        ...(topHz === null ? {} : { topHz }),
        ...(fadeInSec === 0 ? {} : { fadeInSec }),
        ...(fadeOutSec === 0 ? {} : { fadeOutSec }),
      })),
      ...(dull.length === 0 ? {} : { far: `${[...new Set(dull.map(({ name }) => name))].join(', ')}: the rows in front are taken meanwhile, and further back the field takes the treble over topHz off. Give another second, end what is painted there sooner, or move it with update_strokes to a lower row.` }),
      ...(fit.cut ? { cut: 'Its end is cut at the end of the piece.' } : {}),
      ...(sound.pitched && key !== null ? { key: keyWords(key), halfSteps: recorded?.halfSteps ?? fit.halfSteps } : {}),
      ...(sound.bpm === null ? {} : { bpm: tenths(sound.bpm / fit.rate) }),
      ...(less === 0 ? {} : { level: `Painted ${Math.abs(tenths(less))} dB ${less > 0 ? 'lower' : 'higher'}, since the master turns the piece ${less > 0 ? 'up' : 'down'} by that.` }),
      ...(family === undefined ? {} : { picture: { see: sound.see, mappings: pictureOf(heard, family, gainDb - less, fit.rate, row) } }),
      ...(isRecording(chosen) ? creditOf(chosen) : {}),
    };
  }

  /**
   * Brings the finished piece to a loudness with the master's limiter.
   *
   * What the gain needs is known after one render. It is rendered again to hear what came out, and
   * to put right what the limiter held down, only while that fits into a call's time.
   */
  private async level(target: number, ceiling: number): Promise<Record<string, unknown>> {
    const limiter = limiterOf(await this.hands.tool('get_channel', { channel: 'master' }));
    if (limiter === null) {
      throw new Error('The master has no limiter to set the loudness with.');
    }
    const began = performance.now();
    let gain = limiter.gain;
    let longest = 0;
    const heard = async (): Promise<Finished> => {
      const from = performance.now();
      await this.hands.tool('update_effect', { channel: 'master', index: limiter.index, params: { autoGain: 0, ceiling, gain } });
      await this.hands.refresh();
      const finished = await this.hands.finished(null);
      longest = Math.max(longest, performance.now() - from);
      return finished;
    };
    let last = await heard();
    let sure = true;
    for (let pass = 0; pass < 2 && last.loudnessLufs !== null && Math.abs(target - last.loudnessLufs) > 0.3; pass += 1) {
      gain = tenths(Math.min(24, Math.max(-12, gain + target - last.loudnessLufs)));
      if (performance.now() - began + longest > CALL_MS) {
        await this.hands.tool('update_effect', { channel: 'master', index: limiter.index, params: { gain } });
        await this.hands.refresh();
        sure = false;
        break;
      }
      last = await heard();
    }
    return sure
      ? { loudnessLufs: last.loudnessLufs, truePeakDb: last.truePeakDb, gainDb: gain }
      : { gainDb: gain, note: `Set for ${target} LUFS, but not rendered again, since this piece takes long to render: score.render says what came out.` };
  }

  private async chain(params: Record<string, unknown>): Promise<unknown> {
    const chain = CHAINS.find((one) => one.id === params.id);
    if (chain === undefined) {
      throw new Error(`There is no chain ${String(params.id)}. There are: ${CHAINS.map((one) => one.id).join(', ')}.`);
    }
    const soundId = number(params.soundId);
    const master = soundId === null && (params.channel === 'master' || chain.on === 'master');
    if (soundId === null && !master) {
      throw new Error('chain.add needs the soundId of a sound, or channel: "master".');
    }
    if (chain.on !== 'both' && chain.on !== (master ? 'master' : 'sound')) {
      throw new Error(`${chain.id} is for ${chain.on === 'master' ? 'the master' : 'one sound'}.`);
    }
    const where = master ? { channel: 'master' } : { channel: 'sound', soundId };
    for (const effect of chain.effects) {
      await this.hands.tool('add_effect', { ...where, ...effect });
    }
    await this.hands.refresh();
    const level = chain.lufs === null ? null : await this.level(chain.lufs, chain.truePeak ?? -1.5);
    return { id: chain.id, ...where, effects: chain.effects.map((effect) => effect.deviceId), ...level };
  }
}
