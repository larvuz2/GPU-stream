/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Writes what the pinned program has of its own, from the program itself:
 * `node --experimental-strip-types --no-warnings library.ts <checkout>`.
 *
 * - `sounds/library.json` is the index `sound.index` answers from: for each purpose the
 *   instruments, each with presets to start from, and the factory sounds of the bank every page
 *   starts with, each with the `soundId` that `add_strokes` takes. The further packs come later and
 *   are named only. What belongs to a purpose is a rule over the
 *   program's own data ({@link PURPOSES}).
 * - `sounds/devices.json` is the presets and the parameters' ranges of every device that a film
 *   sound, a chain, or a film mood names, which the tests hold those against.
 *
 * Run it again when the program is pinned to another commit.
 * @module
 */
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { PAGE, openLiveMix, type Device } from './livemix.ts';

/** The `soundId` of a factory sound is this and its number (`factory-sounds.ts` in the program). */
const SOUND_ID_BASE = 1_000_000_000;

/** The most sounds, instruments, and presets a purpose lists. */
const MOST = { sounds: 16, instruments: 10, presets: 8 } as const;

/** A factory sound, as far as it is read. */
interface FactorySound {
  number: number;
  name: string;
  kind: string;
  description: string;
  durationSec: number;
  /** Set for a sound played on a kit. */
  kit?: unknown;
  /** What it is played on, or the id of the preset that says so. */
  patch: string | { instrument?: { deviceId: string } };
}

/** A preset of the bank: an instrument and its effects under a name. */
interface FactoryPreset {
  id: string;
  category: string;
  instrument: { deviceId: string; preset?: string };
}

/** The program's data. */
interface Bank {
  FACTORY_SOUNDS: readonly FactorySound[];
  FACTORY_PRESETS: readonly FactoryPreset[];
  FACTORY_PACKS: readonly { id: string; name: string; description: string }[];
}

/** What a purpose is, and the rule that says what belongs to it. */
interface Purpose {
  id: string;
  line: string;
  words: string[];
  /** The groups of the bank's presets that its instruments are in. */
  groups: string[];
  kinds: string[];
  /** What the names of its sounds say. With `null`, a sound belongs by its instrument alone. */
  says: RegExp | null;
  /** Whether a sound also belongs because its instrument does. */
  played: boolean;
}

const KINDS = ['pad', 'melodic', 'oneshot', 'beat', 'drone', 'texture'];

/** The purposes, in the order they are listed. */
const PURPOSES: readonly Purpose[] = [
  { id: 'bass', line: 'Low lines and low notes.', words: ['bass', 'low', 'sub', 'groove'], groups: ['bass'], kinds: KINDS, says: /\bbass\b(?! clarinet)|^sub /i, played: true },
  { id: 'pad', line: 'Long chords to lie under a scene.', words: ['pad', 'bed', 'chord', 'warm', 'ambient', 'atmosphere'], groups: ['pad'], kinds: ['pad'], says: /./, played: true },
  { id: 'drone', line: 'One held tone that does not move the harmony.', words: ['drone', 'hum', 'dark', 'tension'], groups: ['drone'], kinds: ['drone'], says: /./, played: false },
  { id: 'strings', line: 'Bowed strings, alone and as a section.', words: ['strings', 'string', 'violin', 'cello', 'viola', 'bowed', 'orchestra'], groups: ['string'], kinds: KINDS, says: /strings|violin|cello|viola\b/i, played: true },
  { id: 'piano', line: 'Pianos, electric pianos, and other keys.', words: ['piano', 'keys', 'felt', 'electric', 'rhodes', 'keyboard'], groups: ['keys'], kinds: KINDS, says: /piano|\btines?\b/i, played: true },
  { id: 'bells', line: 'Bells, glass, mallets, and sparkles.', words: ['bell', 'bells', 'glass', 'chime', 'mallet', 'marimba', 'sparkle', 'music', 'box'], groups: ['bell'], kinds: KINDS, says: /\bbells?\b|chime|marimba|vibraphone|music box/i, played: true },
  { id: 'plucked', line: 'Guitars, harps, and short notes.', words: ['pluck', 'plucked', 'guitar', 'harp', 'pizzicato', 'kalimba'], groups: ['plucked'], kinds: KINDS, says: /pluck|guitar|\bharp\b|kalimba|pizz/i, played: true },
  { id: 'brass-and-wind', line: 'Horns, reeds, and flutes.', words: ['brass', 'horn', 'horns', 'wind', 'flute', 'clarinet', 'sax', 'trumpet'], groups: ['wind'], kinds: KINDS, says: /\bhorns?\b|brass|flute|clarinet|sax|trumpet/i, played: true },
  { id: 'voices', line: 'Choirs and sung vowels.', words: ['voice', 'choir', 'vocal', 'sung', 'vowel', 'human', 'singer'], groups: ['voice'], kinds: KINDS, says: /choir|voice|vowel|vocal/i, played: true },
  { id: 'organ', line: 'Pipe, reed, and combo organs.', words: ['organ', 'church', 'harmonium'], groups: ['organ'], kinds: KINDS, says: /organ|harmonium/i, played: false },
  { id: 'drum-loops', line: 'Whole drum patterns that keep the piece’s tempo.', words: ['drum', 'drums', 'loop', 'beat', 'rhythm', 'groove', 'kick'], groups: ['drum'], kinds: ['beat'], says: null, played: true },
  { id: 'drum-hits', line: 'One drum at a time.', words: ['hit', 'kick', 'snare', 'clap', 'cymbal', 'tom', 'fill', 'percussion'], groups: ['drum'], kinds: ['oneshot'], says: /kick|snare|clap|\bhat|cymbal|crash|\btom\b|\brim|shaker/i, played: true },
  { id: 'nature', line: 'Places: water, weather, and rooms.', words: ['nature', 'water', 'rain', 'wind', 'sea', 'forest', 'birds', 'weather', 'field', 'room', 'place'], groups: [], kinds: ['texture'], says: /rain|wind\b|waves|brook|bird|cricket|wood|falls|thunder|downpour|hearth|sea\b|night|pond|lake|frogs/i, played: false },
  { id: 'texture', line: 'Noise, tape, static, and other grain.', words: ['texture', 'noise', 'grain', 'static', 'vinyl', 'crackle', 'tape', 'glitch', 'digital'], groups: ['texture'], kinds: ['texture'], says: /crackle|radio|noise|hiss|tape|grain|static|cassette|hum\b/i, played: false },
  { id: 'sweeps', line: 'Sounds that lead somewhere: risers, swells, falls, and reverses.', words: ['riser', 'rise', 'sweep', 'swell', 'fall', 'reverse', 'transition', 'whoosh', 'impact'], groups: [], kinds: KINDS, says: /riser|sweep|swell|reverse|whoosh|impact|boom|build/i, played: false },
  { id: 'arpeggios', line: 'Patterns and sequences that keep the piece’s tempo.', words: ['arpeggio', 'arp', 'sequence', 'pattern', 'pulse', 'synth', 'ostinato'], groups: [], kinds: ['beat', 'melodic'], says: /arp|sequence|sixteenth|eighths|pulse|ostinato|run\b|round\b|canon|gated/i, played: false },
];

const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null;
const isBank = (value: unknown): value is Bank =>
  isRecord(value) && Array.isArray(value.FACTORY_SOUNDS) && Array.isArray(value.FACTORY_PRESETS) && Array.isArray(value.FACTORY_PACKS);

/** The first sentence of a description. */
const sentence = (text: string): string => /^.*?[.](?=\s|$)/s.exec(text)?.[0] ?? text;

/** Takes evenly from a list, so that what is kept is of all of it. */
function spread<T>(list: readonly T[], most: number): T[] {
  return list.length <= most ? [...list] : Array.from({ length: most }, (_, index) => list[Math.floor((index * list.length) / most)]).filter((one) => one !== undefined);
}

/** The instruments of some groups of presets, most used first, with the presets those use most. */
function instruments(bank: Bank, devices: ReadonlyMap<string, Device>, groups: readonly string[]): unknown[] {
  const main = groupsOf(bank);
  const used = new Map<string, Map<string, number>>();
  for (const { category, instrument } of bank.FACTORY_PRESETS) {
    if (groups.includes(category) && groups.includes(main.get(instrument.deviceId) ?? '')) {
      const presets = used.get(instrument.deviceId) ?? new Map<string, number>();
      const preset = instrument.preset ?? '';
      presets.set(preset, (presets.get(preset) ?? 0) + 1);
      used.set(instrument.deviceId, presets);
    }
  }
  const total = (presets: ReadonlyMap<string, number>): number => [...presets.values()].reduce((sum, count) => sum + count, 0);
  return [...used]
    .sort(([, one], [, other]) => total(other) - total(one))
    .flatMap(([id, presets]) => {
      const device = devices.get(id);
      const named = [...presets].filter(([preset]) => device !== undefined && preset in device.presets).sort(([, one], [, other]) => other - one);
      return device === undefined || named.length === 0
        ? []
        : [{ deviceId: id, name: device.name, line: sentence(device.description ?? ''), presets: named.slice(0, MOST.presets).map(([preset]) => preset) }];
    })
    .slice(0, MOST.instruments);
}

/** The group most of each instrument's presets are in. */
function groupsOf(bank: Bank): Map<string, string> {
  const counts = new Map<string, Map<string, number>>();
  for (const { category, instrument } of bank.FACTORY_PRESETS) {
    const own = counts.get(instrument.deviceId) ?? new Map<string, number>();
    counts.set(instrument.deviceId, own.set(category, (own.get(category) ?? 0) + 1));
  }
  return new Map([...counts].map(([id, own]) => [id, [...own].sort(([, one], [, other]) => other - one)[0]?.[0] ?? '']));
}

/** Writes one entry of a list a line. */
const lines = (list: readonly unknown[], indent: string): string => (list.length === 0 ? '[]' : `[\n${list.map((one) => `${indent}  ${JSON.stringify(one)}`).join(',\n')}\n${indent}]`);

/** Every device a part of the page's data names, wherever in it. */
function named(data: unknown, into: Set<string>): Set<string> {
  if (Array.isArray(data)) {
    data.forEach((one) => named(one, into));
  } else if (isRecord(data)) {
    if (typeof data.deviceId === 'string') {
      into.add(data.deviceId);
    }
    Object.values(data).forEach((one) => named(one, into));
  }
  return into;
}

const [checkout] = process.argv.slice(2);
if (checkout === undefined) {
  throw new Error('library.ts needs a checkout of the program: library.ts <checkout>');
}
const live = await openLiveMix(checkout);
const bank: unknown = await import(pathToFileURL(path.join(path.resolve(checkout), 'node_modules', '@kieranklaassen', 'live-mix', 'dist', 'dsp', 'index.js')).href);
if (!isBank(bank)) {
  throw new Error(`${checkout} has no bank of sounds.`);
}
const upstream: unknown = JSON.parse(readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), 'upstream.json'), 'utf8'));
const commit = isRecord(upstream) ? upstream.commit : null;

const presets = new Map(bank.FACTORY_PRESETS.map((preset) => [preset.id, preset]));
const groupOf = groupsOf(bank);
const purposes = PURPOSES.map(({ id, line, words, groups, kinds, says, played }) => {
  const sounds = bank.FACTORY_SOUNDS.filter((sound) => {
    const patch = typeof sound.patch === 'string' ? presets.get(sound.patch) : sound.patch;
    const group = sound.kit === undefined ? groupOf.get(patch?.instrument?.deviceId ?? '') : 'drum';
    const drum = group === 'drum' && !groups.includes('drum') && id !== 'sweeps';
    return kinds.includes(sound.kind) && !drum && ((played && groups.includes(group ?? '')) || says?.test(sound.name) === true);
  });
  const rows = spread(sounds, MOST.sounds).map((sound) => ({ soundId: SOUND_ID_BASE + sound.number, name: sound.name, kind: sound.kind, seconds: sound.durationSec, line: sentence(sound.description) }));
  return `    {\n      "id": ${JSON.stringify(id)},\n      "line": ${JSON.stringify(line)},\n      "words": ${JSON.stringify(words)},\n      "total": ${sounds.length},\n      "instruments": ${lines(instruments(bank, live.devices, groups), '      ')},\n      "sounds": ${lines(rows, '      ')}\n    }`;
});
const packs = bank.FACTORY_PACKS.map(({ id, name, description }) => ({ id, name, line: sentence(description) }));
writeFileSync(path.join(PAGE, 'sounds', 'library.json'), `{\n  "commit": ${JSON.stringify(commit)},\n  "purposes": [\n${purposes.join(',\n')}\n  ],\n  "packs": ${lines(packs, '  ')}\n}\n`);

const files = ['hits', 'motion', 'beat', 'beds', 'color', 'small'].map((file) => path.join('sounds', `${file}.json`));
const used = new Set<string>();
for (const file of [...files, 'chains.json', 'moods-film.json']) {
  named(JSON.parse(readFileSync(path.join(PAGE, file), 'utf8')), used);
}
const table = [...used].sort().map((id) => {
  const device = live.devices.get(id);
  if (device === undefined) {
    throw new Error(`The program has no device ${id}.`);
  }
  const params = Object.fromEntries(Object.entries(device.params).map(([name, { min, max }]) => [name, [min, max]]));
  return `    ${JSON.stringify(id)}: ${JSON.stringify({ presets: Object.keys(device.presets), params })}`;
});
writeFileSync(path.join(PAGE, 'sounds', 'devices.json'), `{\n  "commit": ${JSON.stringify(commit)},\n  "devices": {\n${table.join(',\n')}\n  }\n}\n`);
console.log(`${PURPOSES.length} purposes, ${packs.length} packs, and ${table.length} devices at ${String(commit)}`);
