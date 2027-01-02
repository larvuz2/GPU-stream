/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Measures the Score Room's film sounds, says what is wrong with one, and writes what it measured
 * into their files.
 *
 * Every sound of `moody/web/src/engines/scoreroom/sounds/*.json` is rendered with the program's own
 * engine (`livemix.ts`), as it stands and with each setting turned to each end, and measured: its
 * length, when its peak falls, loudness and true peak, the middle of its energy, the share under 60
 * Hz, its width, and the range of every channel of the control track (the page's own analyzer) for
 * the layer that leads. With `--write` those numbers replace the entry's `measured`, and each
 * setting's `trimDb` and `landSec`.
 *
 * The effect chains (`chains.json`, by the word `chains`) are each heard on one reference sound, and
 * keep what they do to its level, its middle, its width, and its tail.
 *
 * It fails on what an ear would hear as broken: silence, a true peak over -1 dBTP, a click at the
 * start, the end, or a loop's seam, a loop with a hole, a sub sound without sub, a hit without a front, a riser that
 * does not get brighter and louder, energy nobody can hear, a setting that changes nothing or goes
 * the wrong way, and two sounds that are nearly the same.
 *
 * ```bash
 * node --experimental-strip-types measure.ts <checkout> [file or id …] [--write] [--quick]
 * ```
 *
 * `checkout` is the program at the pinned commit with its packages installed (`build.ts --work`
 * leaves one). Words after it keep the run to those files or ids. `--quick` leaves the settings out.
 * @module
 */
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { parseArgs } from 'node:util';

import type { Setting, Sound, Wish } from '../web/src/engines/scoreroom/sounds.ts';
import { mixed, openLiveMix, PAGE, pageModules, RATE, type LiveMix, type Stereo } from './livemix.ts';

pageModules();
const { fitted, readSounds } = await import('../web/src/engines/scoreroom/sounds.ts');
const { analyzeStem } = await import('../web/src/soundmap/analyzer.ts');
const { CHANNEL_NAMES, decodeChannel } = await import('../web/src/soundmap/control.ts');

const FOLDER = path.join(PAGE, 'sounds');
/** The files of the folder that hold sounds. */
const FILES = ['hits', 'motion', 'beat', 'beds', 'color', 'small'];

/** The size of a spectrum, and the edges of the bands shares are given for. */
const SIZE = 4096;
const SUB_HZ = 60;
/** Under this nobody hears a tone, and few loudspeakers make one. */
const DEAF_HZ = 33;
/** The parts a sound is cut into to see it change. */
const PARTS = 12;
/** The half-octave bands a part's spectrum is put into to compare two sounds. */
const BANDS = 20;

const decibels = (power: number): number => (power > 0 ? 10 * Math.log10(power) : -120);
const rounded = (value: number, places: number): number => Number(value.toFixed(places));

const WINDOW = Float64Array.from({ length: SIZE }, (_, index) => 0.5 - 0.5 * Math.cos((2 * Math.PI * index) / SIZE));

/** The Fourier transform of `SIZE` complex numbers, in place. */
function transform(real: Float64Array, imaginary: Float64Array): void {
  for (let index = 1, other = 0; index < SIZE; index += 1) {
    let bit = SIZE >> 1;
    for (; (other & bit) !== 0; bit >>= 1) {
      other ^= bit;
    }
    other ^= bit;
    if (index < other) {
      [real[index], real[other]] = [real[other] ?? 0, real[index] ?? 0];
      [imaginary[index], imaginary[other]] = [imaginary[other] ?? 0, imaginary[index] ?? 0];
    }
  }
  for (let length = 2; length <= SIZE; length *= 2) {
    const half = length / 2;
    for (let step = 0; step < half; step += 1) {
      const turn = (-2 * Math.PI * step) / length;
      const cosine = Math.cos(turn);
      const sine = Math.sin(turn);
      for (let start = step; start < SIZE; start += length) {
        const far = start + half;
        const a = (real[far] ?? 0) * cosine - (imaginary[far] ?? 0) * sine;
        const b = (real[far] ?? 0) * sine + (imaginary[far] ?? 0) * cosine;
        real[far] = (real[start] ?? 0) - a;
        imaginary[far] = (imaginary[start] ?? 0) - b;
        real[start] = (real[start] ?? 0) + a;
        imaginary[start] = (imaginary[start] ?? 0) + b;
      }
    }
  }
}

/** The powers of both sides over each part of a sound, by frequency. */
function spectra([left, right]: Stereo): Float64Array[] {
  const parts = Array.from({ length: PARTS }, () => new Float64Array(SIZE / 2));
  const hop = Math.max(1024, Math.floor(left.length / 300));
  for (let start = -SIZE / 2; start < left.length - SIZE / 2; start += hop) {
    const real = Float64Array.from({ length: SIZE }, (_, index) => (left[start + index] ?? 0) * (WINDOW[index] ?? 0));
    const imaginary = Float64Array.from({ length: SIZE }, (_, index) => (right[start + index] ?? 0) * (WINDOW[index] ?? 0));
    transform(real, imaginary);
    const part = parts[Math.min(PARTS - 1, Math.max(0, Math.floor(((start + SIZE / 2) / left.length) * PARTS)))];
    for (let bin = 1; part !== undefined && bin < SIZE / 2; bin += 1) {
      const other = SIZE - bin;
      const power = (real[bin] ?? 0) ** 2 + (imaginary[bin] ?? 0) ** 2 + (real[other] ?? 0) ** 2 + (imaginary[other] ?? 0) ** 2;
      part[bin] = (part[bin] ?? 0) + power / 2;
    }
  }
  return parts;
}

/** The middle of a spectrum's energy on a scale of octaves, in hertz. */
function middle(powers: Float64Array): number {
  let sum = 0;
  let weighed = 0;
  powers.forEach((power, bin) => {
    if (bin > 1) {
      sum += power;
      weighed += power * Math.log2(bin);
    }
  });
  return sum > 0 ? (2 ** (weighed / sum) * RATE) / SIZE : 0;
}

/** The share of a spectrum's energy under a frequency. */
function under(powers: Float64Array, hertz: number): number {
  const edge = (hertz * SIZE) / RATE;
  const all = powers.reduce((sum, power) => sum + power, 0);
  return all > 0 ? powers.reduce((sum, power, bin) => sum + (bin < edge ? power : 0), 0) / all : 0;
}

/** What is measured of one rendering. */
interface Heard {
  seconds: number;
  attackSec: number;
  peakSec: number;
  offSec: number;
  endsSec: number;
  riseSec: number;
  fallSec: number;
  /** Seconds from 20 dB under the front to 6 dB under it: how hard it begins. */
  frontSec: number;
  lufs: number;
  momentary: number;
  truePeak: number;
  /** Peak over loudness: what distortion takes away. */
  crest: number;
  centerHz: number;
  /** The middle of the energy of each part. */
  centers: number[];
  subShare: number;
  deafShare: number;
  width: number;
  /** The level at the very first and last sample, in decibels. */
  edges: [number, number];
  /** The spectrum over time, for comparing. */
  shape: number[];
}

/** Listens to a sound. */
function hear(live: LiveMix, sound: Stereo): Heard {
  const [left, right] = sound;
  const hop = RATE / 200;
  const frames = Math.floor(left.length / hop);
  const powers = Float64Array.from({ length: frames }, (_, frame) => {
    let sum = 0;
    for (let index = frame * hop; index < (frame + 1) * hop; index += 1) {
      sum += (left[index] ?? 0) ** 2 + (right[index] ?? 0) ** 2;
    }
    return sum / (2 * hop);
  });
  const wide = powers.map((_, frame) => {
    const near = powers.subarray(Math.max(0, frame - 5), frame + 5);
    return near.reduce((sum, power) => sum + power, 0) / near.length;
  });
  const most = Math.max(...wide);
  const sharpest = Math.max(...powers);
  const at = (frame: number): number => (frame * hop) / RATE;
  const peak = wide.indexOf(most);
  const attack = powers.findIndex((power) => power >= sharpest / 4);
  const off = wide.findLastIndex((power) => power >= most / 4);
  const quiet = wide.subarray(0, peak).findLastIndex((power) => power < most / 100);
  const fallen = wide.findIndex((power, frame) => frame > peak && power < most / 100);
  const parts = spectra(sound);
  const all = parts.reduce((sum, part) => sum.map((power, bin) => power + (part[bin] ?? 0)), new Float64Array(SIZE / 2));
  let middles = 0;
  let sides = 0;
  for (let index = 0; index < left.length; index += 3) {
    middles += ((left[index] ?? 0) + (right[index] ?? 0)) ** 2;
    sides += ((left[index] ?? 0) - (right[index] ?? 0)) ** 2;
  }
  const bands = parts.flatMap((part) => {
    const sums = new Array<number>(BANDS).fill(0);
    part.forEach((power, bin) => {
      const band = Math.floor(Math.log2(Math.max(1, bin * RATE) / SIZE / 20) * 2);
      if (band >= 0 && band < BANDS) {
        sums[band] = (sums[band] ?? 0) + power;
      }
    });
    return sums.map(decibels);
  });
  const loudest = Math.max(...bands);
  const loudness = live.measure(sound);
  const edge = (index: number): number => 2 * decibels(Math.max(Math.abs(left[index] ?? 0), Math.abs(right[index] ?? 0)));
  const momentary = loudness.maxMomentaryLufs ?? -120;
  return {
    seconds: left.length / RATE,
    attackSec: at(attack),
    peakSec: at(peak),
    offSec: at(off),
    endsSec: at(powers.findLastIndex((power) => power > sharpest * 1e-6) + 1),
    riseSec: at(peak - Math.max(0, quiet)),
    fallSec: at((fallen === -1 ? frames : fallen) - peak) / 2.3,
    frontSec: at(attack - 1 - powers.subarray(0, attack).findLastIndex((power) => power < sharpest / 100)),
    lufs: loudness.integratedLufs ?? momentary,
    momentary,
    truePeak: loudness.truePeakDbtp,
    crest: loudness.truePeakDbtp - momentary,
    centerHz: middle(all),
    centers: parts.map(middle),
    subShare: under(all, SUB_HZ),
    deafShare: under(all, DEAF_HZ),
    width: sides / (middles + sides || 1),
    edges: [edge(0), edge(left.length - 1)],
    shape: bands.map((level) => Math.max(-50, level - loudest)),
  };
}

const PLAIN: Wish = { atSec: 0, landOnSec: null, key: null, bpm: null, settings: {}, gainDb: 0, seconds: null, row: 0, taken: [], pieceSec: 3600 };

/** The second of a rendering that is put where a sound is asked to land. */
const landing = (sound: Sound, heard: Heard): number => ({ attack: heard.attackSec, peak: heard.peakSec, end: heard.offSec, start: 0 })[sound.lands];

/** What is wrong with a sound as it stands. */
function faults(sound: Sound, heard: Heard): string[] {
  const { family, role } = sound;
  const first = heard.centers.find((center) => center > 0) ?? 0;
  const climb = Math.max(...heard.centers.slice(PARTS / 2)) / first;
  const tests: [boolean, string][] = [
    [heard.momentary < -50, 'silent'],
    [heard.truePeak > -1, `peaks at ${heard.truePeak.toFixed(1)} dBTP`],
    [heard.edges[0] > -45 && !['attack', 'end'].includes(sound.lands), `starts at ${heard.edges[0].toFixed(0)} dB`],
    [heard.edges[1] > -45, `ends at ${heard.edges[1].toFixed(0)} dB`],
    [sound.loop && heard.seconds - heard.endsSec > 1.5, `is silent for its last ${(heard.seconds - heard.endsSec).toFixed(1)} s`],
    [family === 'sub' && heard.subShare < 0.5, `has ${Math.round(heard.subShare * 100)}% under 60 Hz`],
    [heard.deafShare > 0.15, `has ${Math.round(heard.deafShare * 100)}% under 33 Hz`],
    [family === 'impact' && sound.lands === 'attack' && role === 'hit' && heard.frontSec > 0.03, `begins in ${Math.round(heard.frontSec * 1000)} ms`],
    [family === 'braam' && heard.frontSec > 0.4, `begins in ${Math.round(heard.frontSec * 1000)} ms`],
    [family === 'riser' && climb < 1.3, `gets ${climb.toFixed(2)} times as bright`],
    [family === 'riser' && heard.riseSec < 0.5, 'does not rise in level'],
  ];
  return tests.flatMap(([wrong, words]) => (wrong ? [words] : []));
}

/** How far apart two renderings are: decibels a band and part, on the average, and their lengths. */
function apart(one: Heard, other: Heard): number {
  const sum = one.shape.reduce((total, level, index) => total + Math.abs(level - (other.shape[index] ?? 0)), 0);
  return sum / one.shape.length + 4 * Math.abs(Math.log2(one.seconds / other.seconds));
}

/** What a setting's name says must become of the sound as it goes up, as a number that must grow. */
const GROWS: Readonly<Record<string, (heard: Heard) => number>> = {
  tone: (heard) => heard.centerHz,
  sub: (heard) => heard.subShare,
  weight: (heard) => 1 / heard.centerHz,
  tail: (heard) => heard.fallSec + heard.endsSec / 10,
  color: (heard) => heard.centerHz,
};
/** The least two ends of a setting must be apart, in decibels a band. */
const LEAST_CHANGE = 0.35;

/** Turns a setting to both its ends: what that does, what has to be taken back, and what is wrong. */
async function turned(live: LiveMix, sound: Sound, plain: Heard, setting: Setting): Promise<{ trimDb: [number, number]; landSec: [number, number] | null; wrong: string[]; says: string }> {
  const bare: Sound = { ...sound, settings: sound.settings.map((one) => ({ ...one, trimDb: [0, 0], landSec: null })) };
  const end = async (value: number): Promise<Heard> => hear(live, await mixed(live, fitted(bare, { ...PLAIN, settings: { [setting.id]: value } }).steps));
  const up = await end(1);
  const down = setting.least < 0 ? await end(-1) : plain;
  const trim = (heard: Heard): number => rounded(Math.min(0, -1.1 - heard.truePeak), 1);
  const lands = [landing(sound, down), landing(sound, up)] as const;
  const moves = lands.some((second) => Math.abs(second - landing(sound, plain)) > 0.03);
  const grows = GROWS[setting.id];
  const change = apart(down, up);
  const wrong = [
    ...(change < LEAST_CHANGE ? [`${setting.id} changes nearly nothing (${change.toFixed(2)})`] : []),
    ...(grows !== undefined && grows(up) <= grows(down) * 1.03 ? [`${setting.id} goes from ${grows(down).toPrecision(3)} to ${grows(up).toPrecision(3)}`] : []),
  ];
  const says = `${setting.id} ${Math.round(down.centerHz)}-${Math.round(up.centerHz)} Hz, ${down.endsSec.toFixed(1)}-${up.endsSec.toFixed(1)} s, ${change.toFixed(1)} apart`;
  return { trimDb: [trim(down), trim(up)], landSec: moves ? [rounded(lands[0], 3), rounded(lands[1], 3)] : null, wrong, says };
}

/** The layer that leads: the loudest alone. */
async function leadOf(live: LiveMix, sound: Sound): Promise<{ name: string; sound: Stereo }> {
  const layers = await Promise.all(
    sound.steps
      .filter((step) => step.call === 'create_sound')
      .map(async (step) => {
        const alone = await mixed(live, sound.steps, step.as);
        return { name: String(step.args.name), sound: alone, loud: live.measure(alone).maxMomentaryLufs ?? -120 };
      }),
  );
  const [first] = layers.sort((one, other) => other.loud - one.loud);
  if (first === undefined) {
    throw new Error(`${sound.id} has no layer.`);
  }
  return first;
}

/** The range each channel of the control track goes over in a sound: from its lowest tenth to its most, where it sounds. */
function ranges(sound: Stereo): Record<string, [number, number]> {
  const track = analyzeStem(sound, RATE);
  const level = track.channels.level === undefined ? [] : [...decodeChannel(track.channels.level)];
  const most = Math.max(...level);
  const sounding = level.flatMap((value, index) => (value > most - 0.5 && value > 0.02 ? [index] : []));
  return Object.fromEntries(
    CHANNEL_NAMES.flatMap((name) => {
      const channel = track.channels[name];
      if (channel === undefined) {
        return [];
      }
      const all = decodeChannel(channel);
      const values = sounding.map((index) => all[index] ?? 0).sort((one, other) => one - other);
      const low = rounded(values[Math.floor(values.length * 0.1)] ?? 0, 2);
      const high = rounded(values[Math.floor(values.length * 0.98)] ?? 0, 2);
      return high - low >= 0.02 ? [[name, [low, high]]] : [];
    }),
  );
}

/** An entry as the files keep it: a field a line, and a setting and a step a line. */
function written(entry: Record<string, unknown>): string {
  const { settings, steps, ...rest } = entry;
  const lines = (list: unknown): string => (Array.isArray(list) ? list.map((one) => `      ${JSON.stringify(one)}`).join(',\n') : '');
  const fields = Object.entries(rest).map(([key, value]) => `    ${JSON.stringify(key)}: ${JSON.stringify(value)}`);
  return `  {\n${fields.join(',\n')},\n    "settings": [\n${lines(settings)}\n    ],\n    "steps": [\n${lines(steps)}\n    ]\n  }`;
}

const isRecords = (value: unknown): value is Record<string, unknown>[] => Array.isArray(value) && value.every((one) => typeof one === 'object' && one !== null);

/** What an entry has before it was ever measured. */
const UNMEASURED = { seconds: 0, landSec: 0, riseSec: 0, fallSec: 0, lufs: 0, momentary: 0, truePeak: 0, centerHz: 0, subShare: 0, width: 0, lead: '', channels: {} };

/** What every chain is heard on: three short chords on a saw pad from E1 up, and the time for what stays of them. */
const REFERENCE = {
  name: 'Reference',
  instrument: { deviceId: 'ember', params: { cutoff: 3500, unisonVoices: 4, filterEnvAmount: 0.3, ampAttack: 0.005, ampDecay: 0.4, ampSustain: 0.5, ampRelease: 0.3 } },
  notes: [0, 1.5, 3].flatMap((atSec) => [28, 40, 52, 59, 64, 67].map((note) => ({ note: note + (atSec === 1.5 ? 5 : 0), atSec, durSec: 1, gain: 0.8 }))),
  durationSec: 24,
};

/** How much of a sound is not the one it was made from, at the best level of that one, in decibels under it. */
function residue(from: Stereo, to: Stereo): number {
  const sum = (one: Stereo, other: Stereo): number => one[0].reduce((total, value, index) => total + value * (other[0][index] ?? 0) + (one[1][index] ?? 0) * (other[1][index] ?? 0), 0);
  const whole = sum(to, to);
  return decibels((whole - sum(from, to) ** 2 / sum(from, from)) / whole);
}

/** Renders every chain over the reference, and says and writes what it does to it: level, middle, width, and the seconds it rings on to 60 dB under its peak. */
async function measureChains(live: LiveMix, write: boolean): Promise<number> {
  const target = path.join(PAGE, 'chains.json');
  const chains: unknown = JSON.parse(readFileSync(target, 'utf8'));
  if (!isRecords(chains)) {
    throw new Error(`${target} is no list.`);
  }
  const plain = await live.raw(REFERENCE);
  const dry = hear(live, plain);
  let wrong = 0;
  for (const chain of chains) {
    const wet = await live.raw({ ...REFERENCE, effects: chain.effects });
    const heard = hear(live, wet);
    const changeDb = residue(plain, wet);
    chain.measured = {
      gainDb: rounded(heard.momentary - dry.momentary, 1),
      centerHz: [Math.round(dry.centerHz), Math.round(heard.centerHz)],
      width: [rounded(dry.width, 2), rounded(heard.width, 2)],
      tailSec: rounded(Math.max(0, heard.endsSec - dry.endsSec), 1),
    };
    const faint = Math.abs(heard.momentary - dry.momentary) > 6 || changeDb < -25;
    wrong += faint ? 1 : 0;
    console.log(`${String(chain.id).padEnd(20)} ${JSON.stringify(chain.measured)}  ${changeDb.toFixed(1)} dB changed${faint ? '  WRONG: too quiet, too loud, or nothing' : ''}`);
  }
  if (write) {
    const one = ({ effects, ...rest }: Record<string, unknown>): string => {
      const fields = Object.entries(rest).map(([key, value]) => `    ${JSON.stringify(key)}: ${JSON.stringify(value)}`);
      const list = isRecords(effects) ? effects.map((effect) => `      ${JSON.stringify(effect)}`) : [];
      return `  {\n${fields.join(',\n')},\n    "effects": [\n${list.join(',\n')}\n    ]\n  }`;
    };
    writeFileSync(target, `[\n${chains.map(one).join(',\n')}\n]\n`);
  }
  return wrong;
}

const { values: options, positionals } = parseArgs({ allowPositionals: true, options: { write: { type: 'boolean' }, quick: { type: 'boolean' } } });
const [checkout, ...words] = positionals;
if (checkout === undefined) {
  throw new Error('Name a checkout of the program.');
}
const live = await openLiveMix(checkout);
const known: { id: string; heard: Heard }[] = [];
let wrongs = words.length === 0 || words.includes('chains') ? await measureChains(live, options.write === true) : 0;
for (const file of FILES.filter((name) => readdirSync(FOLDER).includes(`${name}.json`))) {
  const target = path.join(FOLDER, `${file}.json`);
  const entries: unknown = JSON.parse(readFileSync(target, 'utf8'));
  if (!isRecords(entries)) {
    throw new Error(`${target} is no list.`);
  }
  let changed = false;
  for (const entry of entries) {
    const wanted = words.length === 0 || words.includes(file) || words.some((word) => String(entry.id).startsWith(word));
    if (!wanted) {
      continue;
    }
    const settings = isRecords(entry.settings) ? entry.settings : [];
    const bare = { ...entry, measured: entry.measured ?? UNMEASURED, settings: settings.map((setting) => ({ trimDb: [0, 0], ...setting })) };
    const [sound] = readSounds([[bare]]);
    if (sound === undefined) {
      continue;
    }
    const heard = hear(live, await mixed(live, sound.steps));
    const lead = await leadOf(live, sound);
    const wrong = faults(sound, heard);
    const says: string[] = [];
    if (options.quick !== true) {
      for (const [index, setting] of sound.settings.entries()) {
        const ends = await turned(live, sound, heard, setting);
        wrong.push(...ends.wrong);
        says.push(ends.says);
        settings[index] = { ...settings[index], trimDb: ends.trimDb, landSec: ends.landSec };
      }
    }
    const places = (value: number): number => rounded(value, 2);
    entry.settings = settings;
    entry.measured = {
      seconds: places(sound.loop ? heard.seconds : Math.min(heard.seconds, heard.endsSec + 0.05)),
      landSec: rounded(landing(sound, heard), 3),
      riseSec: rounded(heard.riseSec, 3),
      fallSec: rounded(heard.fallSec, 3),
      lufs: rounded(heard.lufs, 1),
      momentary: rounded(heard.momentary, 1),
      truePeak: rounded(heard.truePeak, 1),
      centerHz: Math.round(heard.centerHz),
      subShare: places(heard.subShare),
      width: places(heard.width),
      lead: lead.name,
      channels: ranges(lead.sound),
    };
    changed = true;
    known.push({ id: sound.id, heard });
    wrongs += wrong.length;
    console.log(
      `${sound.id.padEnd(20)} ${heard.seconds.toFixed(1).padStart(5)} s  lands ${landing(sound, heard).toFixed(2).padStart(5)}  ${heard.lufs.toFixed(1)} LUFS  ${heard.momentary.toFixed(1)} M  ${heard.truePeak.toFixed(1)} TP  ${Math.round(heard.centerHz)} Hz  sub ${Math.round(heard.subShare * 100)}%  width ${heard.width.toFixed(2)}${wrong.length > 0 ? `  WRONG: ${wrong.join('; ')}` : ''}`,
    );
    for (const line of says) {
      console.log(`    ${line}`);
    }
  }
  if (changed && options.write === true) {
    writeFileSync(target, `[\n${entries.map(written).join(',\n')}\n]\n`);
  }
}
const pairs = known.flatMap((one, index) => known.slice(index + 1).map((other) => ({ one: one.id, other: other.id, apart: apart(one.heard, other.heard) })));
const nearest = pairs.sort((one, other) => one.apart - other.apart).slice(0, 8);
for (const pair of nearest) {
  console.log(`${pair.one} and ${pair.other}: ${pair.apart.toFixed(1)} dB apart`);
  wrongs += pair.apart < 3 ? 1 : 0;
}
console.log(`${known.length} sounds, ${wrongs} wrong`);
process.exitCode = wrongs === 0 ? 0 : 1;
