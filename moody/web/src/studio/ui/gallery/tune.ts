/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The piece of music the gallery's track plays: "Low Tide", sixteen bars at 84 beats a minute in D
 * minor, made here from code, so that no sound is carried for it.
 *
 * Five parts are synthesized sample by sample (a struck piano of three partials, a sine bass, a pad
 * of detuned sines, a kick and a hat, and a whale: two sines gliding under a slow tremolo), and the
 * mix is their sum, so that the parts played together are the mix. Each is written as a mono WAV
 * at {@link RATE}. The notes of the piano and the bass are written as a MIDI file too, which any
 * music program opens. The project is a stand-in: a few words of JSON under SoundCraft's ending,
 * there to be downloaded and not to be opened.
 *
 * A file's address is one the page holds, which carries no name, so the name follows a `#`
 * (`endingOf` in `savedName.ts` reads it there).
 * @module
 */
import type { UiMedia } from '../tree';

/** Samples a second: enough for these sounds, and quick to make. */
const RATE = 22_050;

/** Beats a minute, and the seconds of a beat and of a bar of four. */
const TEMPO = 84;
const BEAT = 60 / TEMPO;
const BAR = BEAT * 4;

/** How many bars it is, and its length with the last note's ring, in seconds. */
const BARS = 16;
export const TUNE_SECONDS = 48;

/** A chord a bar, as MIDI notes from the lowest: D minor, B flat, F, and C, over and over. */
const CHORDS = [
  [50, 57, 62, 65],
  [46, 53, 58, 62],
  [41, 53, 57, 60],
  [48, 55, 60, 64],
] as const;

/** The order the piano plays a chord's notes in, an eighth each. */
const FIGURE = [0, 2, 1, 3, 2, 1, 3, 2] as const;

/** One note of a part. */
interface Note {
  /** When it is struck, in seconds. */
  at: number;
  /** How long it is held, in seconds. */
  held: number;
  /** Its pitch as a MIDI note. */
  pitch: number;
}

/** The chord of a bar. */
function chordOf(bar: number): readonly number[] {
  return CHORDS[bar % CHORDS.length] ?? CHORDS[0];
}

/** The piano's notes: a figure of eighths from the first bar to the last. */
const PIANO: readonly Note[] = Array.from({ length: BARS }, (_unused, bar) =>
  FIGURE.map((step, eighth) => ({ at: bar * BAR + (eighth * BEAT) / 2, held: BEAT, pitch: (chordOf(bar)[step] ?? 62) + 12 })),
).flat();

/** The bass's notes: the root of each chord twice a bar, from the fifth bar on. */
const BASS: readonly Note[] = Array.from({ length: BARS - 4 }, (_unused, index) =>
  [0, 2.5].map((beat) => ({ at: (index + 4) * BAR + beat * BEAT, held: BEAT * 1.4, pitch: (chordOf(index + 4)[0] ?? 50) - 12 })),
).flat();

/** The pitch of a MIDI note, in hertz. */
function hertz(pitch: number): number {
  return 440 * 2 ** ((pitch - 69) / 12);
}

/**
 * Adds one sound to a part.
 *
 * @param part The part's samples.
 * @param at When the sound starts, in seconds.
 * @param seconds How long it is.
 * @param sound The sound at a moment of its own, in seconds from its start.
 */
function add(part: Float32Array, at: number, seconds: number, sound: (time: number) => number): void {
  const first = Math.round(at * RATE);
  const count = Math.min(Math.round(seconds * RATE), part.length - first);
  for (let index = 0; index < count; index += 1) {
    part[first + index] = (part[first + index] ?? 0) + sound(index / RATE);
  }
}

/** Plays the piano: three partials, the upper ones gone sooner. */
function piano(part: Float32Array): void {
  for (const { at, pitch } of PIANO) {
    const turn = 2 * Math.PI * hertz(pitch);
    add(part, at, 1.6, (time) => {
      const struck = Math.min(1, time * 250) * Math.exp(-time * 2.8);
      return 0.13 * struck * (Math.sin(turn * time) + 0.45 * Math.exp(-time * 3) * Math.sin(2 * turn * time) + 0.2 * Math.exp(-time * 6) * Math.sin(3 * turn * time));
    });
  }
}

/** Plays the bass. */
function bass(part: Float32Array): void {
  for (const { at, held, pitch } of BASS) {
    const turn = 2 * Math.PI * hertz(pitch);
    add(part, at, held, (time) => {
      const shape = Math.min(1, time * 80) * Math.min(1, (held - time) * 12);
      return 0.2 * shape * (Math.sin(turn * time) + 0.3 * Math.sin(2 * turn * time));
    });
  }
}

/** Plays the pad: each chord held for its bar, swelling and falling, its notes doubled a little apart. */
function pad(part: Float32Array): void {
  for (let bar = 2; bar < BARS; bar += 1) {
    for (const pitch of chordOf(bar).slice(1)) {
      const turn = 2 * Math.PI * hertz(pitch);
      add(part, bar * BAR, BAR * 1.15, (time) => {
        const swell = Math.sin((Math.PI * time) / (BAR * 1.15)) ** 2;
        return 0.035 * swell * (Math.sin(turn * time) + Math.sin(turn * 1.004 * time));
      });
    }
  }
}

/** Plays the drums from the ninth bar: a kick on one and three, and a hat on the offbeats. */
function drums(part: Float32Array): void {
  // A seeded noise, so that every gallery hears the same hat.
  let seed = 7;
  const noise = (): number => {
    seed = (seed * 16_807) % 2_147_483_647;
    return seed / 1_073_741_823.5 - 1;
  };
  for (let beat = 32; beat < BARS * 4; beat += 1) {
    if (beat % 2 === 0) {
      add(part, beat * BEAT, 0.35, (time) => 0.42 * Math.exp(-time * 11) * Math.sin(2 * Math.PI * (48 * time + 5 * (1 - Math.exp(-time * 28)))));
    }
    add(part, (beat + 0.5) * BEAT, 0.08, (time) => 0.09 * Math.exp(-time * 60) * noise());
  }
}

/** Sings the whale: two long calls, gliding up and falling away. */
function whale(part: Float32Array): void {
  for (const at of [12, 33]) {
    let phase = 0;
    add(part, at, 5.5, (time) => {
      phase += (2 * Math.PI * (190 + 90 * Math.sin((Math.PI * time) / 5.5) + 14 * Math.sin(2 * Math.PI * 0.9 * time))) / RATE;
      const breath = Math.sin((Math.PI * time) / 5.5) ** 1.5 * (0.8 + 0.2 * Math.sin(2 * Math.PI * 4.5 * time));
      return 0.17 * breath * (Math.sin(phase) + 0.35 * Math.sin(phase * 1.5));
    });
  }
}

/** The parts, in the order the card lists them: the name its files go by, and what plays it. */
const PARTS: readonly (readonly [string, (part: Float32Array) => void])[] = [
  ['piano', piano],
  ['bass', bass],
  ['pad', pad],
  ['drums', drums],
  ['whale', whale],
];

/**
 * Writes a sound as a WAV file: 16 bits, one channel.
 *
 * @param samples The sound, -1 to 1.
 * @returns The file.
 */
function wav(samples: Float32Array): Blob {
  const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
  const word = (at: number, letters: string): void => {
    new Uint8Array(view.buffer).set(new TextEncoder().encode(letters), at);
  };
  word(0, 'RIFF');
  view.setUint32(4, 36 + samples.length * 2, true);
  word(8, 'WAVEfmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, RATE, true);
  view.setUint32(28, RATE * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  word(36, 'data');
  view.setUint32(40, samples.length * 2, true);
  samples.forEach((sample, index) => {
    view.setInt16(44 + index * 2, Math.round(Math.max(-1, Math.min(1, sample)) * 32_767), true);
  });
  return new Blob([view.buffer], { type: 'audio/wav' });
}

/** The ticks a beat is divided into in the MIDI file. */
const TICKS = 480;

/**
 * Writes a number as MIDI writes a length of time: seven bits a byte, the last byte's top bit clear.
 *
 * @param value The number.
 * @returns Its bytes.
 */
function varying(value: number): number[] {
  const bytes = [value & 0x7f];
  for (let rest = value >> 7; rest > 0; rest >>= 7) {
    bytes.unshift((rest & 0x7f) | 0x80);
  }
  return bytes;
}

/**
 * Writes the notes as a MIDI file of one track: the piano on the first channel, the bass on the second.
 *
 * @returns The file.
 */
function midi(): Blob {
  const events = [PIANO, BASS]
    .flatMap((notes, channel) =>
      notes.flatMap(({ at, held, pitch }) => [
        { tick: Math.round((at / BEAT) * TICKS), bytes: [0x90 | channel, pitch, 88] },
        { tick: Math.round(((at + held) / BEAT) * TICKS), bytes: [0x80 | channel, pitch, 0] },
      ]),
    )
    .toSorted((one, other) => one.tick - other.tick);
  const beat = Math.round(60_000_000 / TEMPO);
  const track = [0, 0xff, 0x51, 3, (beat >> 16) & 0xff, (beat >> 8) & 0xff, beat & 0xff];
  let last = 0;
  for (const { tick, bytes } of events) {
    track.push(...varying(tick - last), ...bytes);
    last = tick;
  }
  track.push(0, 0xff, 0x2f, 0);
  const long = (value: number): number[] => [(value >> 24) & 0xff, (value >> 16) & 0xff, (value >> 8) & 0xff, value & 0xff];
  const letters = (word: string): Uint8Array => new TextEncoder().encode(word);
  return new Blob(
    [
      new Uint8Array([...letters('MThd'), ...long(6), 0, 0, 0, 1, TICKS >> 8, TICKS & 0xff]),
      new Uint8Array([...letters('MTrk'), ...long(track.length), ...track]),
    ],
    { type: 'audio/midi' },
  );
}

/**
 * Makes the piece's files, a part at a time so that the page is not held up while it does.
 *
 * @returns The mix, the parts, the notes, and the project, by the names the card's components use.
 */
async function make(): Promise<UiMedia[]> {
  const held = (name: string, kind: string, ending: string, file: Blob): UiMedia => ({
    name,
    kind,
    url: `${URL.createObjectURL(file)}#low-tide-${name}.${ending}`,
  });
  const mix = new Float32Array(TUNE_SECONDS * RATE);
  const parts: UiMedia[] = [];
  for (const [name, play] of PARTS) {
    const part = new Float32Array(mix.length);
    play(part);
    part.forEach((sample, index) => {
      mix[index] = (mix[index] ?? 0) + sample;
    });
    parts.push(held(name, 'audio', 'wav', wav(part)));
    await new Promise((resolve) => {
      window.setTimeout(resolve);
    });
  }
  const project = new Blob([JSON.stringify({ title: 'Low Tide', tempo: TEMPO, key: 'D minor', tracks: PARTS.map(([name]) => name) })]);
  return [
    held('mix', 'audio', 'wav', wav(mix)),
    ...parts,
    held('notes', 'file', 'mid', midi()),
    held('session', 'file', 'scraft', project),
  ];
}

/** The files once they are asked for, which every card that plays the piece shares. */
let made: Promise<UiMedia[]> | null = null;

/**
 * Gives the piece's files, made the first time a card asks for them.
 *
 * @returns The files as a `ui` event carries them.
 */
export function tuneFiles(): Promise<UiMedia[]> {
  made ??= make();
  return made;
}
