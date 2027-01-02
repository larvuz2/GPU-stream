/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the bank of recordings (`bank.ts`, `sounds/bank.json`) and of the shelf that hands them
 * out beside the library's sounds, which run under Node with no page (`npm test -- bank`). Decoding
 * and turning are the browser's, so the shelf is given a loader of its own here. A failure throws.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import { frontOf, tuned, written } from './bank';
import type { Hands } from './part';
import { FAMILIES, Shelf } from './shelf';
import { readKey } from './sounds';
import { BANK, SOUNDS } from './stock';
import { readSample, wavShape } from './wav';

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

const recordsOf = (value: unknown): Record<string, unknown>[] => (Array.isArray(value) ? value.filter(isRecord) : []);
const near = (one: number, other: number, by = 0.002): boolean => Math.abs(one - other) <= by;

const ids = new Set([...SOUNDS, ...BANK].map((sound) => sound.id));
check(BANK.length >= 40 && BANK.length <= 60 && ids.size === SOUNDS.length + BANK.length, 'the bank has 40 to 60 sounds, of ids nothing else has');
check(new Set([...SOUNDS, ...BANK].map((sound) => sound.name)).size === ids.size, 'and of names nothing else has');
check(BANK.reduce((sum, { recording }) => sum + recording.bytes, 0) < 10_000_000, 'and is under ten megabytes');
for (const sound of BANK) {
  const { recording, measured } = sound;
  check(FAMILIES.some((family) => family.id === sound.family), `${sound.id} is of a family there is`);
  check(new RegExp(`^${sound.id}-[0-9a-f]{8}\\.mp3$`).test(recording.file), `${sound.id} is in a file named after it and what it holds`);
  check(recording.sources.length > 0 && recording.sources.every((source) => /\((ours|CC0-1\.0|MIT|CC-BY-[34]\.0)\)$/.test(source)), `${sound.id} is made of what may be given to anybody`);
  check(recording.credit.length > 0 === recording.sources.some((source) => source.includes('CC-BY')), `${sound.id} says whom to credit where it has to`);
  check(sound.loop === recording.around > 0, `${sound.id} goes on around itself in its file if it goes round`);
  check(Number.isInteger(recording.front) && recording.front >= 0, `${sound.id} says where its front is`);
  check(measured.truePeak <= -0.5 && measured.lufs > -32, `${sound.id} is neither clipped nor faint once decoded`);
  check(measured.landSec < measured.seconds && Object.keys(measured.channels).length >= 10, `${sound.id} was measured`);
  check(sound.pitched === (recording.root !== null) && !(sound.pitched && sound.bpm !== null), `${sound.id} can come into a key or into a tempo, and not be asked for both`);
}

const monolith = BANK.find(({ id }) => id === 'braam-monolith');
const march = BANK.find(({ bpm }) => bpm !== null);
if (monolith === undefined || march === undefined) {
  throw new Error('the bank has a braam in a key and drums in a tempo');
}
check(monolith.recording.root === 2, 'the braam is in D');
check(tuned(monolith, null, 90).speed === 1 && tuned(monolith, readKey('D minor'), 90).sound.measured.seconds === Number(monolith.measured.seconds.toFixed(3)), 'in its own key it is as it is');
check(tuned(monolith, readKey('F#'), null).halfSteps === 4 && tuned(monolith, readKey('G'), null).halfSteps === -7, 'it goes up by four half steps, and down by seven');
const lower = tuned(monolith, readKey('C'), null);
check(near(lower.speed, 2 ** (-2 / 12)) && near(lower.sound.measured.seconds, monolith.measured.seconds / lower.speed), 'and is longer where it is lower');
check(near(lower.sound.measured.landSec, monolith.measured.landSec / lower.speed), 'and lands later in itself');
const quicker = tuned(march, readKey('C'), (march.bpm ?? 0) * 1.1);
check(near(quicker.speed, 1.1) && quicker.halfSteps === 0, 'drums keep the tempo and have no key');

check(frontOf(Float32Array.of(0, 0.1, -0.6, 1)) === 2, 'the front of a sound is where it is half as loud as it gets');
const wav = written([Float32Array.of(0, 1, -2), Float32Array.of(0.5, 0, 0)]);
const shape = wavShape(wav);
check(shape.channels === 2 && shape.rate === 48000 && shape.bits === 16 && shape.frames === 3, 'what is turned is a WAV file');
const sampleAt = (index: number): number => readSample(new DataView(wav.buffer), shape.dataAt + index * 2, 2) / 32767;
check(near(sampleAt(1), 0.5) && sampleAt(2) === 1 && sampleAt(4) === -1, 'of both sides, held to full scale');

const local: { soundId: number; name: string }[] = [];
const calls: { name: string; args: unknown }[] = [];
const loads: string[] = [];
const hands: Hands = {
  tool: (name, args) => {
    calls.push({ name, args });
    switch (name) {
      case 'get_state':
        return Promise.resolve({ playing: { scaleLock: { on: true, root: 2, scale: 'minor' } } });
      case 'get_channel':
        return Promise.resolve({ effects: [] });
      case 'list_strokes':
        return Promise.resolve({ strokes: [] });
      case 'list_sounds':
        return Promise.resolve({ sounds: local });
      default:
        return Promise.resolve({});
    }
  },
  sound: ({ name }) => {
    local.push({ soundId: 100 + local.length, name });
    return Promise.resolve({ soundId: 99 + local.length });
  },
  still: () => Promise.resolve(null),
  serial: (work) => work(),
  refresh: () => Promise.resolve(),
  piece: () => ({ bpm: 120, barBeats: 4, markers: [], pieceSec: 64, strokes: 0 }),
  film: () => null,
  revision: () => '',
  edit: () => 0,
  note: () => undefined,
  read: () => Promise.reject(new Error('no files here')),
  put: () => undefined,
  place: () => Promise.reject(new Error('no files here')),
  finished: () => Promise.reject(new Error('no sound here')),
  scoreName: () => 'Score',
  bring: () => Promise.reject(new Error('no library here')),
  offer: () => undefined,
  changed: () => undefined,
};
const shelf = new Shelf(hands, (sound, name, speed) => {
  loads.push(`${sound.id} ${speed.toFixed(3)}`);
  return Promise.resolve({ name: `${name}.${speed === 1 ? 'mp3' : 'wav'}`, bytes: new Uint8Array() });
});
const asked = async (method: string, params: Record<string, unknown> = {}): Promise<Record<string, unknown>> => {
  const answer = await shelf.answer(method, params);
  return isRecord(answer) ? answer : {};
};
const failed = (method: string, params: Record<string, unknown>): Promise<string> => shelf.answer(method, params).then(() => '', String);

const braams = recordsOf((await asked('sound.list', { family: 'braam' })).sounds);
check(braams.some(({ id, recorded }) => id === 'braam-monolith' && recorded === true) && braams.some(({ id, recorded }) => id === 'braam-far' && recorded === undefined), 'sound.list has the recordings beside the sounds that are made, and marks them');
check((await asked('sound.list')).total === SOUNDS.length + BANK.length, 'and counts both');
const told = await asked('sound.get', { id: 'piano-anchor' });
check(isRecord(told.recording) && String(told.recording.credit).includes('Alexander Holm') && String(told.transpose).includes('recording in D'), 'sound.get says what it is made of, its key, and whom to credit');
check(loads.length === 0, 'nothing is loaded to say so');

const added = await asked('sound.add', { id: 'braam-monolith', landOnSec: 8 });
check(added.landSec === 8 && added.halfSteps === 0 && added.credit === undefined, 'sound.add lands a recording on its second');
const painted = calls.findLast(({ name }) => name === 'add_strokes')?.args;
const [stroke] = recordsOf(isRecord(painted) ? painted.strokes : []);
check(stroke?.soundId === 100 && isNumber(stroke.startSec) && near(stroke.startSec, 8 - monolith.measured.landSec), 'painted from where it has to begin');
const picture = isRecord(added.picture) ? recordsOf(added.picture.mappings) : [];
check(picture.every(({ mapping }) => isRecord(mapping) && isString(mapping.from) && mapping.from.startsWith('Monolith mp3.')), 'the picture follows it by the name its stem has');
await asked('sound.add', { id: 'braam-monolith', landOnSec: 20 });
check(loads.length === 1, 'a recording that is there is painted again and not loaded');
const moved = await asked('sound.add', { id: 'braam-monolith', landOnSec: 32, key: 'C minor' });
check(loads[1] === 'braam-monolith 0.891' && moved.halfSteps === -2 && local[1]?.name === 'Monolith in C.wav', 'in another key it is another sound');
check(String((await asked('sound.add', { id: 'piano-anchor', landOnSec: 40 })).credit).includes('Alexander Holm'), 'what has to be credited is said as it is added');
check((await failed('sound.add', { id: 'braam-monolith', landOnSec: 8, settings: { tone: 1 } })).includes('has no settings'), 'a recording has no settings');
check((await failed('sound.add', { id: 'braam-monolith', atSec: 0, seconds: 3 })).includes('no loop'), 'and lasts as long as it lasts');
