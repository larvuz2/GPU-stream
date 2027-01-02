/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Score Room's bank: film sounds that are recordings, for what its own instruments cannot stand
 * for, real brass, strings, choirs, pianos, and metal.
 *
 * `sounds/bank.json` says all there is to know of them, and `moody/scoreroom/bank/build.py` writes
 * it with the files it speaks of, which `npm run engines` unpacks beside the program. A file is
 * loaded only when its sound is asked for ({@link loaded}).
 *
 * A recording has no notes to move. It is played faster or slower to come into a key or a tempo, as
 * a tape is ({@link tuned}), so that a higher key is shorter as well; the nearest way goes down by
 * seven half steps at most and up by four, since a low sound that is lowered stays what it is and a
 * raised one turns small.
 *
 * As it is, a recording goes to the program as the file it came as. What is turned, what goes round
 * (whose file goes on around the loop, since an encoder leaves a click at a file's ends), or what a
 * browser decoded with some of the silence that an MP3 encoder puts in front of it, goes as a WAV
 * file that begins and ends where the sound does, which is what makes a loop go round and a hit land.
 * @module
 */
import { arrayOf, isNumber, isRecord, isString } from '../../lib/narrow';
import type { ScoreRoomFile } from './contract';
import { field, keyWords, readSounds, stretch, type Key, type Sound } from './sounds';
import bankData from './sounds/bank.json';

/** Where a bank sound comes from, and what goes with it. */
interface Origin {
  /** Its file in the bank. */
  file: string;
  /** Its size in bytes. */
  bytes: number;
  /** The seconds the file goes on around the sound, on both sides; 0 for one that does not go round. */
  around: number;
  /** The sample of the file its front is at, as {@link frontOf} finds it. */
  front: number;
  /** Its key, 0 for C, or `null` for one that has none. */
  root: number | null;
  /** What it is made of, each with its license. */
  sources: string[];
  /** The lines a finished piece with it has to show; most have none. */
  credit: string[];
}

/** A sound of the bank. */
export interface Recording extends Sound {
  recording: Origin;
}

const isRoot = (value: unknown): value is number | null => value === null || isNumber(value);

/** The sounds of the bank. */
export const BANK: readonly Recording[] = readSounds([bankData]).map((sound, index) => {
  const entry: unknown = bankData[index];
  const from = field(isRecord(entry) ? entry : {}, 'recording', isRecord);
  return {
    ...sound,
    recording: {
      file: field(from, 'file', isString),
      bytes: field(from, 'bytes', isNumber),
      around: field(from, 'around', isNumber),
      front: field(from, 'front', isNumber),
      root: field(from, 'root', isRoot),
      sources: field(from, 'sources', arrayOf(isString)),
      credit: field(from, 'credit', arrayOf(isString)),
    },
  };
});

/** Whether a sound is one of the bank. */
export const isRecording = (sound: Sound): sound is Recording => 'recording' in sound;

/** The most half steps a recording is lowered by; it is raised by what is left of an octave. */
const LOWERED = 7;

/** A recording as a piece needs it. */
export interface Tuned {
  /** The entry with the times it has then, for `fitted`. */
  sound: Sound;
  /** How fast it is played: 1 as it is. */
  speed: number;
  halfSteps: number;
}

/**
 * Brings a recording into a piece's key, or its tempo.
 *
 * @param sound The recording.
 * @param key The piece's key, or `null` for the recording's own.
 * @param bpm The piece's tempo, or `null` for the recording's own.
 * @returns The entry, and how fast it has to be played.
 */
export function tuned(sound: Recording, key: Key | null, bpm: number | null): Tuned {
  const { root } = sound.recording;
  const halfSteps = key === null || root === null ? 0 : ((key.root - root + 12 + LOWERED) % 12) - LOWERED;
  const speed = sound.bpm === null || bpm === null ? 2 ** (halfSteps / 12) : 1 / stretch(sound.bpm, bpm);
  const turned = halfSteps === 0 || key === null ? `at ${Math.round((bpm ?? 0) * 10) / 10}` : `in ${keyWords({ root: key.root, scale: null })}`;
  const name = speed === 1 ? sound.name : `${sound.name} ${turned}`;
  const slower = (seconds: number): number => Number((seconds / speed).toFixed(3));
  // `fitted` stretches what is counted in beats itself.
  const times = sound.bpm === null ? slower : (seconds: number): number => seconds;
  const { measured } = sound;
  const durationSec = times(measured.seconds);
  return {
    speed,
    halfSteps,
    sound: {
      ...sound,
      measured: {
        ...measured,
        seconds: durationSec,
        landSec: times(measured.landSec),
        riseSec: slower(measured.riseSec),
        fallSec: slower(measured.fallSec),
      },
      steps: [
        { call: 'add_recording', as: 'recording', args: { id: sound.id, name, speed, durationSec } },
        { call: 'add_strokes', as: null, args: { strokes: [{ soundId: '$recording', startSec: 0, durationSec, row: 0 }] } },
      ],
    },
  };
}

/** Where the bank's files are, beside the program. */
const PLACE = '../scoreroom-bank/';
/** The rate everything is at. */
const RATE = 48000;

/**
 * Finds the front of a sound.
 *
 * @param left The samples of its left side.
 * @returns The first that is over half the loudest.
 */
export function frontOf(left: Float32Array): number {
  const loudest = left.reduce((most, sample) => Math.max(most, Math.abs(sample)), 0);
  return left.findIndex((sample) => Math.abs(sample) > loudest / 2);
}

/**
 * Writes sound as a WAV file, 16 bits.
 *
 * @param channels Its samples, a list for each side.
 * @returns The file.
 */
export function written(channels: readonly Float32Array[]): Uint8Array<ArrayBuffer> {
  const frames = channels[0]?.length ?? 0;
  const width = channels.length * 2;
  const bytes = new Uint8Array(44 + frames * width);
  const view = new DataView(bytes.buffer);
  const word = (at: number, text: string): void => {
    bytes.set(new TextEncoder().encode(text), at);
  };
  word(0, 'RIFF');
  view.setUint32(4, 36 + frames * width, true);
  word(8, 'WAVEfmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, channels.length, true);
  view.setUint32(24, RATE, true);
  view.setUint32(28, RATE * width, true);
  view.setUint16(32, width, true);
  view.setUint16(34, 16, true);
  word(36, 'data');
  view.setUint32(40, frames * width, true);
  channels.forEach((samples, side) => {
    samples.forEach((sample, frame) => {
      view.setInt16(44 + frame * width + side * 2, Math.round(Math.min(1, Math.max(-1, sample)) * 32767), true);
    });
  });
  return bytes;
}

/**
 * Loads a recording of the bank, as fast as it is to be played.
 *
 * @param sound The recording.
 * @param name What the file is called, without an ending.
 * @param speed How fast: 1 as it is.
 * @returns A file the program takes.
 * @throws Error where the bank is not there, or the browser cannot decode it.
 */
export async function loaded(sound: Recording, name: string, speed: number): Promise<ScoreRoomFile> {
  const response = await fetch(new URL(`${PLACE}${sound.recording.file}`, location.href));
  if (!response.ok) {
    throw new Error(`The recording of ${sound.id} could not be loaded (${response.status}).`);
  }
  const bytes = new Uint8Array(await response.arrayBuffer());
  const buffer = await new OfflineAudioContext(2, 1, RATE).decodeAudioData(bytes.slice().buffer);
  const around = sound.recording.around * RATE;
  const first = around + frontOf(buffer.getChannelData(0)) - sound.recording.front;
  if (speed === 1 && first === 0) {
    return { name: `${name}.mp3`, bytes };
  }
  // A resampler starts from silence, so a loop is turned with what is before it, which is cut off then.
  const before = Math.min(first, around);
  const skipped = Math.round(before / speed);
  const context = new OfflineAudioContext(2, skipped + Math.round((sound.measured.seconds * RATE) / speed), RATE);
  const source = new AudioBufferSourceNode(context, { buffer, playbackRate: speed });
  source.connect(context.destination);
  source.start(0, Math.max(0, first - before) / RATE);
  const turned = await context.startRendering();
  return { name: `${name}.wav`, bytes: written([0, 1].map((side) => turned.getChannelData(side).subarray(skipped))) };
}
