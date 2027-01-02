/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Cuts a rendered WAV to the length of a film.
 *
 * The program renders a piece with the tail of its last sounds ringing past its end, and a piece
 * may be shorter or longer than the film it is laid under. A film's sound is exactly the film's
 * length, so the render is cut there, faded over its last moments where something was cut off
 * (a sound stopped mid-wave clicks), and padded with silence where it ends early. Only the
 * integer PCM the program writes is read (16, 24, or 32 bits); anything else is refused. The same
 * samples are turned up and down where a finished sound is changed after its render ({@link shaped}).
 * @module
 */

/** How long the fade is where the sound is cut off, in seconds. */
export const CUT_FADE_SEC = 0.03;

/** What a WAV says of its samples, and where they are. */
export interface WavShape {
  /** Frames a second. */
  rate: number;
  /** Channels in a frame. */
  channels: number;
  /** Bits in a sample. */
  bits: number;
  /** The byte the samples start at. */
  dataAt: number;
  /** How many whole frames there are. */
  frames: number;
}

/**
 * Reads the four characters of a RIFF identifier.
 *
 * @param view The file.
 * @param at Where they start.
 * @returns The characters.
 */
function identifier(view: DataView, at: number): string {
  return String.fromCharCode(view.getUint8(at), view.getUint8(at + 1), view.getUint8(at + 2), view.getUint8(at + 3));
}

/**
 * Reads a WAV's format and the place of its samples.
 *
 * @param bytes The file.
 * @returns Its shape.
 * @throws Error where it is not an integer PCM WAV.
 */
export function wavShape(bytes: Uint8Array): WavShape {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (bytes.byteLength < 12 || identifier(view, 0) !== 'RIFF' || identifier(view, 8) !== 'WAVE') {
    throw new Error('The sound is not a WAV file.');
  }
  let format: { rate: number; channels: number; bits: number; code: number } | null = null;
  for (let at = 12; at + 8 <= bytes.byteLength; ) {
    const size = view.getUint32(at + 4, true);
    const chunk = identifier(view, at);
    if (chunk === 'fmt ' && at + 24 <= bytes.byteLength) {
      format = {
        code: view.getUint16(at + 8, true),
        channels: view.getUint16(at + 10, true),
        rate: view.getUint32(at + 12, true),
        bits: view.getUint16(at + 22, true),
      };
    } else if (chunk === 'data' && format !== null) {
      // 1 is plain PCM, and 0xfffe the extensible header the program may write for 24 bits.
      if ((format.code !== 1 && format.code !== 0xfffe) || ![16, 24, 32].includes(format.bits) || format.channels < 1) {
        throw new Error('The sound is a kind of WAV that cannot be cut.');
      }
      const held = Math.min(size, bytes.byteLength - at - 8);
      return {
        rate: format.rate,
        channels: format.channels,
        bits: format.bits,
        dataAt: at + 8,
        frames: Math.floor(held / ((format.channels * format.bits) / 8)),
      };
    }
    // A chunk of an odd size is followed by a byte that belongs to none.
    at += 8 + size + (size % 2);
  }
  throw new Error('The sound has no samples.');
}

/**
 * Makes a WAV exactly as long as asked.
 *
 * @param bytes The WAV.
 * @param seconds The length to give it.
 * @param fadeSec How long the fade is where it is cut.
 * @returns A new WAV of the same rate, channels, and depth.
 * @throws Error where the bytes are not an integer PCM WAV, or the length is not above zero.
 */
export function cutWav(bytes: Uint8Array, seconds: number, fadeSec: number = CUT_FADE_SEC): Uint8Array<ArrayBuffer> {
  const shape = wavShape(bytes);
  if (!(seconds > 0)) {
    throw new Error('The length to cut to is not above zero.');
  }
  const width = shape.bits / 8;
  const frame = width * shape.channels;
  const frames = Math.round(seconds * shape.rate);
  const data = frames * frame;
  const out = new Uint8Array(44 + data + (data % 2));
  const view = new DataView(out.buffer);
  const tag = (at: number, text: string): void => {
    for (let index = 0; index < text.length; index += 1) {
      view.setUint8(at + index, text.charCodeAt(index));
    }
  };
  tag(0, 'RIFF');
  view.setUint32(4, out.byteLength - 8, true);
  tag(8, 'WAVE');
  tag(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, shape.channels, true);
  view.setUint32(24, shape.rate, true);
  view.setUint32(28, shape.rate * frame, true);
  view.setUint16(32, frame, true);
  view.setUint16(34, shape.bits, true);
  tag(36, 'data');
  view.setUint32(40, data, true);
  const kept = Math.min(frames, shape.frames);
  out.set(bytes.subarray(shape.dataAt, shape.dataAt + kept * frame), 44);
  if (shape.frames > frames) {
    const fade = Math.min(frames, Math.round(fadeSec * shape.rate));
    for (let step = 0; step < fade; step += 1) {
      const gain = (fade - 1 - step) / fade;
      const start = 44 + (frames - fade + step) * frame;
      for (let channel = 0; channel < shape.channels; channel += 1) {
        const at = start + channel * width;
        writeSample(view, at, width, Math.round(readSample(view, at, width) * gain));
      }
    }
  }
  return out;
}

/**
 * Turns a WAV up and down over its length.
 *
 * @param bytes The WAV.
 * @param gain What it is turned to at a second.
 * @returns A copy with its samples turned, and nothing else of it changed.
 * @throws Error where the bytes are not an integer PCM WAV.
 */
export function shaped(bytes: Uint8Array, gain: (atSec: number) => number): Uint8Array<ArrayBuffer> {
  const { rate, channels, bits, dataAt, frames } = wavShape(bytes);
  const out = new Uint8Array(bytes);
  const view = new DataView(out.buffer);
  const width = bits / 8;
  for (let frame = 0; frame < frames; frame += 1) {
    const by = gain(frame / rate);
    if (by !== 1) {
      for (let channel = 0; channel < channels; channel += 1) {
        const at = dataAt + (frame * channels + channel) * width;
        writeSample(view, at, width, Math.round(readSample(view, at, width) * by));
      }
    }
  }
  return out;
}

/**
 * Reads one signed little-endian sample.
 *
 * @param view The file.
 * @param at Where it is.
 * @param width Its bytes: 2, 3, or 4.
 * @returns Its value.
 */
export function readSample(view: DataView, at: number, width: number): number {
  if (width === 2) {
    return view.getInt16(at, true);
  }
  if (width === 4) {
    return view.getInt32(at, true);
  }
  return view.getUint16(at, true) + view.getInt8(at + 2) * 65536;
}

/**
 * Writes one signed little-endian sample.
 *
 * @param view The file.
 * @param at Where it goes.
 * @param width Its bytes: 2, 3, or 4.
 * @param value Its value.
 */
function writeSample(view: DataView, at: number, width: number, value: number): void {
  if (width === 2) {
    view.setInt16(at, value, true);
  } else if (width === 4) {
    view.setInt32(at, value, true);
  } else {
    view.setUint16(at, value & 0xffff, true);
    view.setInt8(at + 2, value >> 16);
  }
}
