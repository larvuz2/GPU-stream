/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the film sounds, the effect chains, the palettes, the film moods, and the commands that
 * hand them out (`sounds.ts`, `shelf.ts`, and their data), which run under Node with no page
 * (`npm test -- scoreroom`). What the data names is held against `sounds/devices.json`, written from
 * the pinned program by `moody/scoreroom/library.ts`. A failure throws.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import type { Hands } from './part';
import { MOODS } from './moodBook';
import { landings, refitted, retimed, type Step } from './moods';
import { FAMILIES, Shelf } from './shelf';
import { fitted, found, freeRow, pictureOf, readKey, type Wish } from './sounds';
import deviceData from './sounds/devices.json';
import { CHAINS, PALETTES, SOUNDS } from './stock';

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

/** What running something throws, or an empty text. */
function thrown(work: () => unknown): string {
  try {
    work();
    return '';
  } catch (failure) {
    return failure instanceof Error ? failure.message : String(failure);
  }
}

const near = (one: number, other: number, by = 0.002): boolean => Math.abs(one - other) <= by;

/** Everything of a list of values that are records. */
const recordsOf = (value: unknown): Record<string, unknown>[] => (Array.isArray(value) ? value.filter(isRecord) : []);

/**
 * Checks that the program has a device as it is named: the device, its preset, and every parameter
 * within its range.
 */
function known(device: unknown, where: string): void {
  const devices: Record<string, unknown> = deviceData.devices;
  const id = isRecord(device) && isString(device.deviceId) ? device.deviceId : '';
  const has = devices[id];
  check(isRecord(device) && isRecord(has), `${where}: the program has ${id}`);
  if (!isRecord(device) || !isRecord(has)) {
    return;
  }
  const presets: unknown[] = Array.isArray(has.presets) ? has.presets : [];
  check(device.preset === undefined || presets.includes(device.preset), `${where}: ${id} has the preset ${String(device.preset)}`);
  for (const [name, value] of Object.entries(isRecord(device.params) ? device.params : {})) {
    const range = isRecord(has.params) ? has.params[name] : null;
    const [least, most] = Array.isArray(range) ? range.map(Number) : [];
    check(least !== undefined && most !== undefined && isNumber(value) && value >= least && value <= most, `${where}: ${id} takes ${name} ${String(value)}`);
  }
}

/** Checks a recipe: devices that are there, notes within the sound, and strokes of sounds it made, at levels the program takes. */
function sound(steps: readonly Step[], where: string): void {
  const made = new Map<string, number>();
  for (const { call, args, as } of steps) {
    if (call === 'create_sound') {
      const seconds = isNumber(args.durationSec) ? args.durationSec : 0;
      const notes = recordsOf(args.notes);
      known(args.instrument, where);
      recordsOf(args.effects).forEach((effect) => {
        known(effect, where);
      });
      check(isString(args.name) && args.name.length <= 60 && seconds >= 0.25 && seconds <= 60, `${where}: a name and a length the program takes`);
      check(
        (args.loopCrossfadeSec === undefined || (isNumber(args.loopCrossfadeSec) && args.loopCrossfadeSec >= 0.05 && args.loopCrossfadeSec <= 10)) &&
          [args.skipSec, args.fadeOutSec].every((time) => time === undefined || (isNumber(time) && time >= 0 && time <= 30)) &&
          (args.peakDb === undefined || (isNumber(args.peakDb) && args.peakDb >= -30 && args.peakDb <= 0)),
        `${where}: a seam, fades, and a peak the program takes`,
      );
      check(notes.length > 0 && notes.length <= 256 && recordsOf(args.effects).length <= 12, `${where}: no more notes and effects than it takes`);
      check(
        notes.every(({ note, atSec, durSec, gain }) => isNumber(note) && note >= 0 && note <= 127 && isNumber(atSec) && atSec >= 0 && isNumber(durSec) && durSec > 0 && isNumber(gain) && gain > 0 && gain <= 1),
        `${where}: notes the program takes`,
      );
      made.set(`$${as ?? ''}`, seconds);
    }
    if (call === 'add_strokes') {
      const strokes = recordsOf(args.strokes);
      check(strokes.length > 0 && strokes.length <= 64, `${where}: 1 to 64 strokes`);
      for (const stroke of strokes) {
        check(made.has(String(stroke.soundId)), `${where}: ${String(stroke.soundId)} was made`);
        check(stroke.gainDb === undefined || (isNumber(stroke.gainDb) && stroke.gainDb >= -36 && stroke.gainDb <= 6), `${where}: a level from -36 to 6 dB`);
        check(stroke.row === undefined || (isNumber(stroke.row) && stroke.row >= 0 && stroke.row <= 22), `${where}: a row of the field`);
      }
    }
  }
}

const unique = (ids: readonly string[]): boolean => new Set(ids).size === ids.length;
const PLAIN: Wish = { atSec: 0, landOnSec: null, key: null, bpm: null, settings: {}, gainDb: 0, seconds: null, row: null, taken: [], pieceSec: 600 };
const strokesOf = (steps: readonly Step[]): Record<string, unknown>[] => steps.flatMap(({ call, args }) => (call === 'add_strokes' ? recordsOf(args.strokes) : []));
const notesOf = (steps: readonly Step[]): number[] => steps.flatMap(({ args }) => recordsOf(args.notes).map(({ note }) => Number(note)));

// The library.
check(SOUNDS.length >= 90 && unique(SOUNDS.map(({ id }) => id)) && unique(SOUNDS.map(({ name }) => name)), 'ninety sounds or more, each with its own id and name');
for (const family of FAMILIES) {
  check(SOUNDS.filter((one) => one.family === family.id).length >= 4, `${family.id} has four sounds or more`);
}
for (const one of SOUNDS) {
  const { id, measured, settings } = one;
  const plain = fitted(one, PLAIN);
  sound(plain.steps, id);
  check(FAMILIES.some((family) => family.id === one.family) && one.line !== '' && one.when !== '' && one.see !== '' && one.words.length >= 3, `${id} says what it is and when to take it`);
  check(settings.length >= 3 && settings.length <= 5 && unique(settings.map((setting) => setting.id)), `${id} has three settings or more`);
  check(measured.truePeak <= -1 && measured.lufs > -45 && measured.centerHz > 30, `${id} was measured, is heard, and does not clip`);
  check(measured.seconds > 0 && measured.seconds <= plain.endSec + 0.02 && (!one.loop || near(plain.endSec, measured.seconds, 0.02)) && measured.landSec >= 0 && measured.landSec <= measured.seconds, `${id} is heard for as long as it says, and its peak is in it`);
  for (const setting of settings) {
    for (const value of [setting.least, 0.5, 1]) {
      sound(fitted(one, { ...PLAIN, atSec: 30, settings: { [setting.id]: value } }).steps, `${id} at ${setting.id} ${value}`);
    }
  }
  for (const bpm of [60, 86, 113, 150, 175]) {
    sound(fitted(one, { ...PLAIN, bpm }).steps, `${id} at ${bpm} bpm`);
  }
  const family = FAMILIES.find(({ id: name }) => name === one.family);
  const drawn = family === undefined ? [] : pictureOf(one, family);
  check(drawn.length > 0 && drawn.every(({ moves, mapping }) => moves !== '' && isString(mapping.from) && Array.isArray(mapping.to)), `${id} moves a picture`);
}

/** The sound of an id. */
function of(id: string): (typeof SOUNDS)[number] {
  const one = SOUNDS.find((entry) => entry.id === id);
  if (one === undefined) {
    throw new Error(`There is no ${id}.`);
  }
  return one;
}

// Landing.
for (const one of SOUNDS.filter(({ loop }) => !loop)) {
  const landed = fitted(one, { ...PLAIN, atSec: null, landOnSec: 40 });
  check(near(landed.landSec, 40) && near(landed.startSec + one.measured.landSec, 40), `${one.id} lands on the second asked for`);
}
const riser = of('riser-4');
check(riser.lands === 'end' && near(riser.measured.landSec, 4, 0.1), 'a riser of four seconds ends on the moment, four seconds on');
check(thrown(() => fitted(riser, { ...PLAIN, atSec: null, landOnSec: 1 })).includes('needs'), 'one that would begin before the piece is refused');
const cut = fitted(of('impact-trailer'), { ...PLAIN, atSec: null, landOnSec: 8, pieceSec: 9 });
check(cut.cut && near(cut.endSec, 9) && strokesOf(cut.steps).every((stroke) => Number(stroke.startSec) + Number(stroke.durationSec) <= 9.001), 'a tail is cut at the end of the piece');
check(thrown(() => fitted(of('impact-trailer'), { ...PLAIN, seconds: 20 })).includes('no loop'), 'only a loop is given a length');
const long = fitted(of('drone-dark'), { ...PLAIN, atSec: 3, seconds: 40 });
check(strokesOf(long.steps).some((stroke) => near(Number(stroke.durationSec), 40)) && near(long.endSec, 43), 'a loop lasts as long as asked');
check(thrown(() => fitted(riser, { ...PLAIN, settings: { nothing: 1 } })).includes('Its settings are'), 'a setting it does not have is refused, and the ones it has are named');

// Key and tempo.
const key = readKey('F# minor');
check(key.root === 6 && readKey('Bb major').root === 10, 'keys are read as they are written');
const braam = of('braam-classic');
const written = notesOf(fitted(braam, PLAIN).steps);
const turned = notesOf(fitted(braam, { ...PLAIN, key }).steps);
check(fitted(braam, { ...PLAIN, key }).halfSteps === 2 && turned.some((note, index) => note === (written[index] ?? 0) + 2), 'a pitched sound moves to the key by the nearest way');
const drums = of('perc-ensemble');
check(JSON.stringify(notesOf(fitted(drums, { ...PLAIN, key }).steps)) === JSON.stringify(notesOf(fitted(drums, PLAIN).steps)), 'drums stay as they are');
const pulse = of('pulse-low');
const timed = fitted(pulse, { ...PLAIN, bpm: 100 });
const ratio = (pulse.bpm ?? 0) / timed.rate / 100;
check(near(Math.log2(ratio) % 1, 0, 0.001) && timed.rate > 0.7 && timed.rate < 1.42, 'a sound on the beat takes the piece’s tempo, its half, or its double');

// Rows.
check(freeRow(0, [], 0, 4) === 0, 'an empty field gives the row asked for');
const front = (startSec: number, endSec: number): { row: number; rows: number; startSec: number; endSec: number }[] => [{ row: 0, rows: 2, startSec, endSec }];
check(freeRow(0, front(1, 5), 0, 4) >= 2 && freeRow(0, front(4, 6), 0, 4) === 0, 'and a taken one only until it is free');
check(freeRow(0, front(0, 30), 8, 12) === 0 && freeRow(0, front(0, 30), 28, 32) >= 2, 'a hit lies over a bed it does not outlast, as the program fades neither');
check(freeRow(0, front(8, 12), 8, 12) >= 2, 'two that start together do not share a row');
const full = Array.from({ length: 24 }, (_, row) => ({ row, rows: 1, startSec: 2, endSec: row === 7 ? 4.5 : 9 }));
check(freeRow(0, full, 4, 12, 1) === 7, 'with every row taken, it is the one where the fade is the shortest');
for (const one of SOUNDS) {
  const strokes = strokesOf(fitted(one, PLAIN).steps).map(({ row, rows, startSec, durationSec }) => ({ row: Number(row), rows: Number(rows), from: Number(startSec), to: Number(startSec) + Number(durationSec) }));
  const whole = (stroke: (typeof strokes)[number], other: (typeof strokes)[number]): boolean =>
    stroke.row >= other.row + other.rows || other.row >= stroke.row + stroke.rows || stroke.to <= other.from + 0.002 || (stroke.from > other.from && stroke.to <= other.to + 0.002);
  check(strokes.every((stroke, index) => strokes.slice(index + 1).every((other) => whole(stroke, other) || whole(other, stroke))), `${one.id} lays no stroke across another`);
  check(strokes.every(({ row, rows }) => row >= 0 && row + rows <= 24), `${one.id} stays on the field`);
}

const levelOf = ({ gainDb, row, rows }: Record<string, unknown>): number => Number(gainDb) + 6 * Math.log2(Number(rows) / 2) - (Math.max(0, Number(row) + Number(rows) / 2 - 1) * 12) / 22;
const crowd = Array.from({ length: 6 }, (_, index) => ({ row: index * 2, rows: 2, startSec: 2, endSec: 11 }));
const among = strokesOf(fitted(riser, { ...PLAIN, atSec: 8, gainDb: -8, taken: crowd }).steps);
const alone = strokesOf(fitted(riser, { ...PLAIN, atSec: 8, gainDb: -8 }).steps);
check(among.every(({ row }) => Number(row) >= 12) && among.every((stroke, index) => near(levelOf(stroke), levelOf(alone[index] ?? {}), 0.11)), 'what a row takes off a stroke’s level is given back');
const leading = alone.find(({ soundId }) => soundId === '$air');
check(riser.measured.lead.endsWith('air') && leading?.row === 0 && leading.rows === 1, 'the layer that leads is in front, one row thick');

// In the moods, as they are written: how many sounds that land in one still lead with their treble.
const LANDING = new Set(['riser', 'impact', 'braam', 'whoosh', 'logo']);
let [landed, dulled] = [0, 0];
for (const { steps, seconds } of MOODS) {
  const painted = strokesOf(steps).map(({ row, rows, startSec, durationSec }) => ({ row: Number(row), rows: isNumber(rows) ? rows : 2, startSec: Number(startSec), endSec: Number(startSec) + Number(durationSec) }));
  for (const one of SOUNDS.filter(({ family }) => LANDING.has(family))) {
    const { steps: laid } = fitted(one, { ...PLAIN, atSec: null, landOnSec: seconds / 2, taken: [...painted], pieceSec: seconds });
    const layer = laid.find(({ args }) => args.name === one.measured.lead)?.as ?? '';
    const lead = strokesOf(laid).find(({ soundId }) => soundId === `$${layer}`);
    landed += 1;
    // From ten and a half rows back, the field takes off what is over 8 kHz.
    dulled += Number(lead?.row) + Number(lead?.rows) / 2 - 1 > 10.5 ? 1 : 0;
  }
}
check(landed > 600 && dulled / landed < 0.1, `in a mood, fewer than one sound in ten leads from where the field dulls it: ${dulled} of ${landed}`);

// Words.
const first = (words: string): string[] => found(SOUNDS, FAMILIES, words).slice(0, 5).map(({ family }) => family);
check(first('hit when the door opens').some((family) => family === 'impact' || family === 'braam'), 'a hit for a door is a hit');
check(first('build up to the title').includes('riser'), 'what builds up is a riser');
check(first('rain outside the window').includes('nature'), 'rain is a place');
check(first('heartbeat').includes('clock') && found(SOUNDS, FAMILIES, 'zxqv').length === 0, 'a heart is found, and nothing is found for nothing');

// Chains and palettes.
check(CHAINS.length >= 24 && unique(CHAINS.map(({ id }) => id)), 'twenty-four chains or more, each with its own id');
for (const chain of CHAINS) {
  check(chain.effects.length > 0 && chain.line !== '' && chain.when !== '', `${chain.id} says what it does and when to take it`);
  chain.effects.forEach((effect) => {
    known(effect, chain.id);
  });
  check((chain.lufs === null) === (chain.truePeak === null) && (chain.lufs === null || chain.on === 'master'), `${chain.id}: only a master has a loudness`);
}
check(unique(PALETTES.map(({ id }) => id)), 'each palette has its own id');
for (const palette of PALETTES) {
  check(palette.sounds.every(({ id, use }) => SOUNDS.some((one) => one.id === id) && use !== '') && palette.chains.every(({ id }) => CHAINS.some((one) => one.id === id)), `${palette.id} names what there is`);
  check(thrown(() => readKey(palette.key)) === '' && MOODS.some(({ id }) => id === palette.mood), `${palette.id} has a key and a mood there is`);
}

// The moods.
check(unique(MOODS.map(({ id }) => id)) && MOODS.length >= 22, 'each mood has its own id');
for (const mood of MOODS) {
  const ours = mood.steps.some((step) => strokesOf([step]).some(({ lands }) => lands !== undefined));
  if (!ours) {
    continue;
  }
  sound(mood.steps, mood.id);
  const strokes = strokesOf(mood.steps);
  check(strokes.every(({ startSec, durationSec }) => Number(startSec) >= 0 && Number(startSec) + Number(durationSec) <= mood.seconds + 0.01), `${mood.id} ends with its piece`);
}
const event = { strokes: [{ soundId: 1, startSec: 7, durationSec: 5, lands: 1 }, { soundId: 1, startSec: 0, durationSec: 3, lands: 2 }, { soundId: 1, startSec: 30, durationSec: 6, lands: 0 }] };
const map = (at: number): number => Math.min(at, 32) / 2;
check(
  JSON.stringify(retimed(event, map).strokes) ===
    '[{"soundId":1,"startSec":3,"durationSec":5},{"soundId":1,"startSec":0,"durationSec":2,"phaseSec":1},{"soundId":1,"startSec":15,"durationSec":1}]',
  'what happens once lands where its moment went, as long as it was',
);

const close = { strokes: [{ soundId: 1, startSec: 4, durationSec: 4, row: 1, lands: 0 }, { soundId: 2, startSec: 8, durationSec: 4, row: 0, lands: 0 }] };
check(
  JSON.stringify(recordsOf(retimed(close, map).strokes).map(({ startSec, durationSec }) => [startSec, durationSec])) === '[[2,2],[4,4]]',
  'a tail ends where the next hit on its rows begins',
);
const trailer = MOODS.find(({ id }) => id === 'trailer');
check(trailer !== undefined && landings(trailer).get('Classic braam, hit') === 0, 'a mood says what lands of its hits');
const painted32 = [{ strokeId: 'a', name: 'Hit', startSec: 8, durationSec: 5, row: 0 }, { strokeId: 'b', name: 'Bed', startSec: 0, durationSec: 8, row: 4 }];
const again = refitted(painted32, [8], (at) => at, (at) => at * 2, 32, new Map([['Hit', 0]]));
check(again[0]?.startSec === 16 && again[0].durationSec === 5 && again[1]?.durationSec === 16, 'and fitted anew a hit keeps its length where a bed is stretched');

// The commands.
const calls: { name: string; args: unknown }[] = [];
const made: number[] = [];
let listed: unknown[] = [];
const hands: Hands = {
  tool: (name, args) => {
    calls.push({ name, args });
    if (name === 'get_state') {
      return Promise.resolve({ playing: { scaleLock: { on: true, root: 2, scale: 'minor' } } });
    }
    if (name === 'get_channel') {
      return Promise.resolve({ effects: [{ deviceId: 'ambient-eq', params: {} }, { deviceId: 'ambient-limiter', bypass: false, params: { autoGain: 0, gain: 10 } }] });
    }
    if (name === 'list_strokes') {
      return Promise.resolve({ strokes: listed });
    }
    if (name === 'add_strokes' && isRecord(args)) {
      listed = recordsOf(args.strokes).map((stroke) => ({ ...stroke, name: 'Layer', endSec: Number(stroke.startSec) + Number(stroke.durationSec), place: { lowpassHz: 3000 } }));
    }
    if (name === 'list_sounds') {
      return Promise.resolve({ sounds: made.map((soundId) => ({ soundId })) });
    }
    if (name === 'create_sound') {
      made.push(made.length + 1);
      return Promise.resolve({ soundId: made.length });
    }
    return Promise.resolve({});
  },
  sound: () => Promise.reject(new Error('no recordings here')),
  serial: (work) => work(),
  refresh: () => Promise.resolve(),
  piece: () => ({ bpm: 120, barBeats: 4, markers: [], pieceSec: 32, strokes: 0 }),
  film: () => null,
  still: () => Promise.resolve(null),
  revision: () => '',
  edit: () => 0,
  note: () => undefined,
  read: () => Promise.reject(new Error('No file is read.')),
  put: () => undefined,
  place: () => Promise.reject(new Error('no files here')),
  finished: () => Promise.resolve({ path: '/exports/Score.wav', bytes: new Uint8Array(0), seconds: 32, loudnessLufs: -21, truePeakDb: -6, turnedDownDb: 0 }),
  scoreName: () => 'Score',
  bring: () => Promise.reject(new Error('Nothing is brought.')),
  offer: () => undefined,
  changed: () => undefined,
};
const shelf = new Shelf(hands);
const asked = async (method: string, params: Record<string, unknown> = {}): Promise<Record<string, unknown>> => {
  const answer = await shelf.answer(method, params);
  check(isRecord(answer), `${method} answers`);
  return isRecord(answer) ? answer : {};
};
check(recordsOf((await asked('sound.list')).families).length === FAMILIES.length, 'sound.list answers the families');
check(recordsOf((await asked('sound.list', { family: 'riser' })).sounds).every(({ family }) => family === 'riser'), 'or one of them');
check((await asked('sound.palette', { for: 'sci-fi trailer' })).id === 'sci-fi-trailer' && (await asked('sound.palette', { for: 'a horror film' })).id === 'horror-trailer', 'sound.palette finds the set of a genre');
check((await asked('sound.index', { for: 'strings' })).id === 'strings', 'sound.index finds a purpose');
check(recordsOf((await asked('chain.list', { for: 'phone call' })).chains)[0]?.id === 'telephone', 'chain.list finds a chain');
const added = await asked('sound.add', { id: 'impact-trailer', landOnSec: 8 });
const painted = calls.findLast(({ name }) => name === 'add_strokes')?.args;
check(added.landSec === 8 && added.key === 'D minor' && isString(added.level), 'sound.add lands it, in the piece’s key, and says what it took off for the master');
const own = strokesOf(fitted(of('impact-trailer'), PLAIN).steps).map(levelOf);
check(isRecord(painted) && recordsOf(painted.strokes).every((stroke, index) => isNumber(stroke.soundId) && near(levelOf(stroke), (own[index] ?? 0) - 10, 0.11)), 'and paints it that much lower');
check(recordsOf(added.rows).length === own.length && isString(added.far) && added.far.startsWith('Layer:'), 'it answers the rows, and says what came to lie where the field dulls it');
const before = made.length;
await asked('sound.add', { id: 'impact-trailer', landOnSec: 16 });
check(made.length === before, 'the same sound is made once');
await asked('chain.add', { id: 'telephone', soundId: 1 });
check(calls.some(({ name, args }) => name === 'add_effect' && isRecord(args) && args.channel === 'sound' && args.soundId === 1), 'chain.add puts a chain on a sound');
await asked('chain.add', { id: 'master-film' });
const levels = calls.flatMap(({ name, args }) => (name === 'update_effect' && isRecord(args) && isRecord(args.params) ? [args.params.gain] : []));
check(levels[0] === 10 && levels[1] === 13, 'and a master chain makes up what the piece lacks in loudness');
check((await shelf.answer('chain.add', { id: 'telephone' }).then(() => '', String)).includes('soundId'), 'a chain for a sound needs one');
