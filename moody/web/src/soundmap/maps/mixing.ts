/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Mixing, channels, and compositing (31 to 36).
 * @module
 */
import { each, type Signal } from './picture';

/**
 * Adds signals, each at its gain, and limits nothing: a bus, or layers in Add mode.
 *
 * @param signals The signals.
 * @param gains Each one's gain, 1 where left out.
 * @returns The sum, as long as the first.
 */
export function sum(signals: readonly Signal[], gains: readonly number[] = []): Float64Array {
  return each(signals[0] ?? [], (_, index) => signals.reduce((total, signal, which) => total + (gains[which] ?? 1) * (signal[index] ?? 0), 0));
}

/**
 * Blends a processed signal into the dry one: a wet knob, or a layer's opacity over an opaque one.
 *
 * @param dry The dry value, or the background.
 * @param wet The processed one, or the layer, not multiplied by its opacity.
 * @param amount From 0 to 1.
 * @returns The blend.
 */
export function mix(dry: number, wet: number, amount: number): number {
  return (1 - amount) * dry + amount * wet;
}

/**
 * The same where the layer was multiplied by its opacity already, as in most of a video's textures.
 *
 * @param background The background.
 * @param layer The layer times its opacity.
 * @param opacity The opacity.
 * @returns The blend.
 */
export function overPremultiplied(background: number, layer: number, opacity: number): number {
  return layer + (1 - opacity) * background;
}

/**
 * The two gains of a fade from one signal to another.
 *
 * @param u How far it is, from 0 to 1.
 * @param law `power`, which keeps two unlike sounds equally loud; or `linear`, which keeps two like
 *   pictures equally bright.
 * @returns The gain of what leaves, and of what comes.
 */
export function crossfade(u: number, law: 'power' | 'linear' = 'power'): [out: number, into: number] {
  return law === 'linear' ? [1 - u, u] : [Math.cos((Math.PI * u) / 2), Math.sin((Math.PI * u) / 2)];
}

/**
 * Multiplies a signal by another, place by place: a tremolo, or a matte.
 *
 * @param signal The signal.
 * @param control The control: from 0 to 1 it dims, and below 0 it turns over.
 * @returns The product.
 */
export function modulate(signal: Signal, control: Signal): Float64Array {
  return each(signal, (value, index) => value * (control[index] ?? 0));
}

/**
 * Makes each output channel a weighted sum of the inputs.
 *
 * @param rows A row of weights for each output.
 * @param channels The inputs: left and right, or red, green, and blue.
 * @returns The outputs.
 */
export function channelMatrix(rows: readonly (readonly number[])[], channels: readonly number[]): number[] {
  return rows.map((row) => row.reduce((total, weight, index) => total + weight * (channels[index] ?? 0), 0));
}

/** The weights of stereo's neutral: the mid. */
export const MID = [0.5, 0.5] as const;
/** The weights of light's neutral, as the web's own saturation filter has them. */
export const LUMA = [0.213, 0.715, 0.072] as const;

/**
 * Keeps the neutral part of some channels and scales what is left: stereo width with {@link MID},
 * saturation with {@link LUMA}.
 *
 * @param channels Left and right, or linear red, green, and blue.
 * @param width 0 leaves the neutral alone, 1 leaves all as it is, and more is wider.
 * @param weights The neutral's weights, which sum to 1.
 * @returns The channels.
 */
export function widen(channels: readonly number[], width: number, weights: readonly number[] = channels.length === 2 ? MID : LUMA): number[] {
  const neutral = channels.reduce((total, value, index) => total + value * (weights[index] ?? 0), 0);
  return channels.map((value) => neutral + width * (value - neutral));
}

/**
 * The matrix of {@link widen}, for a program that takes one: SVG's `feColorMatrix`, a channel mixer.
 *
 * @param width The width.
 * @param weights The neutral's weights.
 * @returns The rows.
 */
export function widthMatrix(width: number, weights: readonly number[] = LUMA): number[][] {
  return weights.map((_, row) => weights.map((weight, column) => (1 - width) * weight + (row === column ? width : 0)));
}

/**
 * Linear light as the code value a screen is given.
 *
 * @param light From 0 to 1.
 * @returns From 0 to 1.
 */
export function encodeSrgb(light: number): number {
  return light <= 0.0031308 ? 12.92 * light : 1.055 * light ** (1 / 2.4) - 0.055;
}

/**
 * A code value as the linear light a screen gives.
 *
 * @param code From 0 to 1.
 * @returns From 0 to 1.
 */
export function decodeSrgb(code: number): number {
  return code <= 0.04045 ? code / 12.92 : ((code + 0.055) / 1.055) ** 2.4;
}
