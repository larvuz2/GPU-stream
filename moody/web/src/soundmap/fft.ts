/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A fast Fourier transform of a complex signal whose length is a power of two, in place.
 *
 * The analyzer and the live ear put the left channel in the real part and the right in the
 * imaginary part, so one transform reads a stereo pair.
 * @module
 */

/** The transform for one length, with its tables worked out once. */
export class Fft {
  /** How many points it transforms. */
  readonly size: number;
  readonly #cos: Float64Array;
  readonly #sin: Float64Array;
  readonly #swap: Uint32Array;

  /**
   * Works out the tables.
   *
   * @param size The length, a power of two.
   * @throws {Error} Where it is not one.
   */
  constructor(size: number) {
    if (size < 2 || (size & (size - 1)) !== 0) {
      throw new Error(`A transform of ${size} points is not a power of two.`);
    }
    this.size = size;
    this.#cos = Float64Array.from({ length: size / 2 }, (_, index) => Math.cos((2 * Math.PI * index) / size));
    this.#sin = Float64Array.from({ length: size / 2 }, (_, index) => -Math.sin((2 * Math.PI * index) / size));
    this.#swap = new Uint32Array(size);
    for (let index = 1; index < size; index += 1) {
      this.#swap[index] = ((this.#swap[index >> 1] ?? 0) >> 1) | ((index & 1) === 1 ? size >> 1 : 0);
    }
  }

  /**
   * Transforms a signal in place: `X[k] = sum of x[n] * exp(-2 pi i k n / size)`.
   *
   * @param re The real parts.
   * @param im The imaginary parts.
   */
  run(re: Float64Array, im: Float64Array): void {
    const { size } = this;
    const [cos, sin, swap] = [this.#cos, this.#sin, this.#swap];
    for (let index = 0; index < size; index += 1) {
      const other = swap[index] ?? 0;
      if (other > index) {
        const heldRe = re[index] ?? 0;
        const heldIm = im[index] ?? 0;
        re[index] = re[other] ?? 0;
        im[index] = im[other] ?? 0;
        re[other] = heldRe;
        im[other] = heldIm;
      }
    }
    for (let half = 1; half < size; half *= 2) {
      const stride = size / (2 * half);
      for (let start = 0; start < size; start += 2 * half) {
        for (let step = 0; step < half; step += 1) {
          const c = cos[step * stride] ?? 0;
          const s = sin[step * stride] ?? 0;
          const a = start + step;
          const b = a + half;
          const bRe = re[b] ?? 0;
          const bIm = im[b] ?? 0;
          const turnedRe = bRe * c - bIm * s;
          const turnedIm = bRe * s + bIm * c;
          const aRe = re[a] ?? 0;
          const aIm = im[a] ?? 0;
          re[b] = aRe - turnedRe;
          im[b] = aIm - turnedIm;
          re[a] = aRe + turnedRe;
          im[a] = aIm + turnedIm;
        }
      }
    }
  }
}
