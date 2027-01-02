/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What lets one function serve a sound and a picture: a signal is a list of numbers along one axis,
 * and a picture is read as many of them, along its rows, its columns, or the same place through a
 * run of frames.
 *
 * ```js
 * const { alongRows, alongColumns, boxBlur } = SoundMap.maps;
 * const soft = alongColumns(alongRows(picture, (row) => boxBlur(row, 9)), (column) => boxBlur(column, 9));
 * ```
 * @module
 */

/** Numbers along one axis: samples in time, or values along a row of pixels. */
export type Signal = ArrayLike<number>;

/** A picture of floating-point values, usually linear light, its channels interleaved. */
export interface Picture {
  readonly width: number;
  readonly height: number;
  /** Values a pixel: 1 for gray, 3 for RGB, 4 with alpha. */
  readonly channels: number;
  readonly data: Float32Array;
}

/**
 * Makes a picture.
 *
 * @param width Pixels across.
 * @param height Pixels down.
 * @param channels Values a pixel.
 * @param shade The value at a pixel's channel; black where left out.
 * @returns The picture.
 */
export function picture(width: number, height: number, channels = 1, shade?: (x: number, y: number, channel: number) => number): Picture {
  const data = new Float32Array(width * height * channels);
  if (shade !== undefined) {
    for (let index = 0; index < data.length; index += 1) {
      const pixel = Math.floor(index / channels);
      data[index] = shade(pixel % width, Math.floor(pixel / width), index % channels);
    }
  }
  return { width, height, channels, data };
}

/**
 * Runs a function over every line of values that lie a fixed step apart.
 *
 * @param from The values.
 * @param starts Where each line starts.
 * @param count Values on a line.
 * @param step The step between two.
 * @param run What is done to a line.
 * @returns Each line as it came out.
 */
function lines(from: Float32Array, starts: readonly number[], count: number, step: number, run: (line: Float64Array) => Signal): Signal[] {
  return starts.map((start) => run(Float64Array.from({ length: count }, (_, index) => from[start + index * step] ?? 0)));
}

/**
 * Runs a signal's function along every row, each channel by itself.
 *
 * @param from The picture.
 * @param run The function. It may answer another length: the picture is then that wide.
 * @returns The picture it makes.
 */
export function alongRows(from: Picture, run: (row: Float64Array) => Signal): Picture {
  const { width, height, channels, data } = from;
  const starts = Array.from({ length: height * channels }, (_, index) => Math.floor(index / channels) * width * channels + (index % channels));
  const rows = lines(data, starts, width, channels, run);
  return picture(rows[0]?.length ?? width, height, channels, (x, y, channel) => rows[y * channels + channel]?.[x] ?? 0);
}

/**
 * Runs a signal's function down every column, each channel by itself.
 *
 * @param from The picture.
 * @param run The function. It may answer another length: the picture is then that high.
 * @returns The picture it makes.
 */
export function alongColumns(from: Picture, run: (column: Float64Array) => Signal): Picture {
  const { width, height, channels, data } = from;
  const starts = Array.from({ length: width * channels }, (_, index) => index);
  const columns = lines(data, starts, height, width * channels, run);
  return picture(width, columns[0]?.length ?? height, channels, (x, y, channel) => columns[x * channels + channel]?.[y] ?? 0);
}

/**
 * Runs a signal's function through time at every place: what an echo or a lag does to a film.
 *
 * @param frames The frames, all of one size.
 * @param run The function. It answers as many values as it is given.
 * @returns The frames it makes.
 */
export function alongTime(frames: readonly Picture[], run: (values: Float64Array) => Signal): Picture[] {
  const made = frames.map(({ width, height, channels }) => picture(width, height, channels));
  for (let index = 0; index < (made[0]?.data.length ?? 0); index += 1) {
    const values = run(Float64Array.from(frames, (frame) => frame.data[index] ?? 0));
    for (const [time, frame] of made.entries()) {
      frame.data[index] = values[time] ?? 0;
    }
  }
  return made;
}

/**
 * Runs a function on every value.
 *
 * @param signal The values.
 * @param run The function.
 * @returns What it makes of each.
 */
export function each(signal: Signal, run: (value: number, index: number) => number): Float64Array<ArrayBuffer> {
  return Float64Array.from({ length: signal.length }, (_, index) => run(signal[index] ?? 0, index));
}

/**
 * White noise that is the same every time.
 *
 * @param seed Another seed gives other noise.
 * @returns Gives the next value, from 0 up to 1.
 */
export function noise(seed = 1): () => number {
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 2 ** 32;
  };
}
