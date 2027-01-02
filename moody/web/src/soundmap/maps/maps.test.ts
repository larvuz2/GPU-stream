/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the functions of the 78 mappings: every number the atlas they come from states, and its
 * five experiments, each on a sound and on a picture (`npm test -- soundmap`). A failure throws.
 * @module
 */
import { check, near } from '../fixtures/check';
import { maps } from './index';

const { each, picture, alongRows, alongColumns, alongTime, noise } = maps;

/** A list as long as asked, each value worked out from its place. */
function list(length: number, value: (index: number) => number): Float64Array {
  return Float64Array.from({ length }, (_, index) => value(index));
}

/** The largest distance between two lists. */
function apart(one: ArrayLike<number>, other: ArrayLike<number>): number {
  return maps.nullTest(one, other).largest;
}

const tone = (length: number, frequency: number): Float64Array => list(length, (index) => maps.wave(index, frequency));

// 1: of every fourth sample the limit is an eighth of a cycle, and 18 kHz folds to 6 kHz at 24 kHz
{
  check(maps.decimate([0, 1, 2, 3, 4, 5, 6, 7], 4).join() === '0,4', 'every fourth is kept');
  check(maps.folded(18000, 24000) === 6000 && maps.folded(1 / 8, 1 / 4) === 1 / 8, 'what is over the limit folds under it');
  const folded = maps.magnitudes(maps.decimate(tone(4096, 18000 / 48000), 2));
  near(folded[Math.round((6000 / 24000) * 2048)] ?? 0, 1, 1e-6, 'the folded tone is as loud as it was');
  near(48000 / 4, 12000, 0, 'one in four of 48,000 is 12,000 a second');
}

// 2: a filtered change of rate loses what the coarser grid cannot hold, and keeps what it can
{
  const kept = maps.resample(tone(4096, 3000 / 48000), 2048);
  const gone = maps.resample(tone(4096, 18000 / 48000), 2048);
  near(maps.magnitudes(kept)[256] ?? 0, 1, 0.01, 'a tone that fits is kept');
  check(maps.rms(gone.subarray(64, 1984)) < 0.02, 'a tone that does not is removed, and not folded');
  const flat = alongColumns(alongRows(picture(16, 12, 3, () => 0.4), (row) => maps.resample(row, 7)), (column) => maps.resample(column, 30));
  check(flat.width === 7 && flat.height === 30 && apart(flat.data, each(flat.data, () => 0.4)) < 1e-6, 'an even picture stays even at any size');
}

// 3: held over four places, a value is read at four times the whole part of a quarter of its place
{
  check(maps.hold([0, 1, 2, 3, 4, 5, 6, 7, 8], 4).join() === '0,0,0,0,4,4,4,4,8', 'values are held');
  near(maps.heldTime(0.49, 12), 5 / 12, 1e-12, 'time is held to twelve frames a second');
}

// 4: a distortion on a finer grid folds less, and a finer shader has softer edges
{
  const hard = (value: number): number => Math.sign(value);
  const signal = tone(2048, 205 / 2048);
  // The ninth harmonic lies at 1845 cycles and folds to 203.
  const alias = (from: Float64Array): number => maps.magnitudes(from)[203] ?? 0;
  check(alias(maps.oversample(signal, hard, 8)) < 0.3 * alias(each(signal, hard)), 'less folds back');
  const edge = maps.supersample(4, 1, (x) => Number(x > 1.5), 4);
  check([...edge.data].join() === '0,0.5,1,1', 'an edge inside a pixel is half of it');
}

// 5: four bits are sixteen values, rounded as round((L - 1) u) / (L - 1)
{
  check(new Set(list(1000, (index) => maps.quantize(index / 999, 4))).size === 16, 'sixteen values are left');
  near(maps.quantize(0.5, 2), 2 / 3, 1e-12, 'a half rounds up to two thirds on two bits');
}

// 6: dither keeps the average of a gray that lies between two steps, and plain rounding does not
{
  const even = new Float64Array(4096).fill(0.43);
  const mean = (values: Float64Array): number => values.reduce((total, value) => total + value, 0) / values.length;
  near(mean(maps.dither(even, 1)), 0.43, 0.03, 'noise keeps it');
  near(mean(maps.dither(even, 1, 'diffusion')), 0.43, 0.001, 'carried errors keep it');
  near(([0, 1, 2, 3].map((row) => mean(maps.dither(even, 1, 'ordered', row))).reduce((total, value) => total + value, 0) / 4), 0.43, 0.05, 'a pattern keeps it over its square');
  check(maps.quantize(0.43, 1) === 0, 'rounding loses it');
}

// 7: a sixteenth of a cycle a pixel is a period of sixteen pixels, and moved 4 pixels a frame at 24 frames a second it is 6 Hz
{
  near(maps.wave(16, 1 / 16), 1, 1e-12, 'sixteen pixels on, the band is the same');
  near(maps.wave(8, 1 / 16), -1, 1e-12, 'eight pixels on, it is the opposite');
  near((4 * 24) / 16, 6, 0, 'the rate of a fixed point');
  const seen = list(96, (frame) => maps.wave(5 - 4 * frame, 1 / 16));
  near(apart(seen, list(96, (frame) => Math.cos(2 * Math.PI * (5 / 16 - (6 * frame) / 24)))), 0, 1e-9, 'a fixed pixel sees 6 Hz');
  near(500 * 0.012, 6, 1e-12, 'six cycles of 500 Hz fit in 12 ms');
  near(maps.across(3, 4, Math.PI / 2), 4, 1e-12, 'bands across a picture follow one another down it');
}

// 8: a sum of sinusoids is clamped nowhere on the way
{
  const partials = [{ frequency: 1, gain: 1 }, { frequency: 3, gain: 1, angle: 0 }, { frequency: 2, gain: -1.5 }];
  near(maps.additive(partials, 0), 0.5, 1e-12, 'the sum passes 1 on the way and comes back');
}

// 9: a table is read at the fraction of its phase, and its end runs into its beginning
{
  const table = [0, 1, 0, -1];
  check(maps.wavetable(table, 0.25) === 1 && maps.wavetable(table, 7.25) === 1, 'whole cycles are dropped');
  near(maps.wavetable(table, 0.875), -0.5, 1e-12, 'the last value runs into the first');
}

// 10: a phase moved by another wave is the plain wave read at a moved place
{
  const modulated = { carrier: 8, modulator: 1, depth: 2.5 };
  for (const p of [0.013, 0.2, 0.71]) {
    near(maps.phaseModulated(p, modulated), maps.wave(p + maps.warp(p, modulated), 8), 1e-9, 'the warp is the modulation');
  }
}

// 11: gratings of 40 and 44 cycles over 1,024 pixels multiply to 4 and 84
{
  const product = maps.magnitudes(maps.ringModulate(tone(1024, 40 / 1024), tone(1024, 44 / 1024)));
  near(product[4] ?? 0, 0.5, 1e-9, 'the difference');
  near(product[84] ?? 0, 0.5, 1e-9, 'the sum');
  near(product[40] ?? 0, 0, 1e-9, 'neither of the two is left');
  near(maps.ringGray(0.5, 0.9), 0.5, 1e-12, 'a middle gray silences the other');
}

// 12: as many grains live at once as are born in a lifetime
{
  const all = maps.grains(20, 0.5, 200);
  const alive = list(190, (second) => all.filter((grain) => maps.grainLevel(grain, second + 5) > 0).length);
  near(alive.reduce((total, count) => total + count, 0) / alive.length, 10, 1, 'twenty a second for half a second');
  near(maps.grainLevel({ at: 1, life: 2, chance: 0 }, 2), 1, 1e-12, 'a grain is loudest in the middle of its life');
}

// 13: an impulse gives the kernel back, twice as loud where it is, and moves with it
{
  const kernel = [1, 0.5, 0.25];
  const at = (place: number, size: number): Float64Array => maps.convolve(list(8, (index) => (index === place ? size : 0)), kernel);
  check(at(0, 1).join() === '1,0.5,0.25,0,0,0,0,0' && at(2, 2).join() === '0,0,2,1,0.5,0,0,0', 'linear, and the same everywhere');
  const point = picture(5, 5, 1, (x, y) => Number(x === 2 && y === 2));
  const star = picture(3, 3, 1, (x, y) => x + 3 * y);
  const spread = maps.convolvePicture(point, star);
  check(spread.data[6] === 0 && spread.data[8] === 2 && spread.data[18] === 8, 'a bright pixel becomes the star');
}

// 14: the average of N values up to now is (N - 1) / 2 later than the one around it, and two passes make a square
{
  const ramp = list(64, (index) => index);
  near(maps.boxBlur(ramp, 5)[30] ?? 0, 30, 1e-9, 'the centered average of a ramp');
  near(maps.boxBlur(ramp, 5, true)[30] ?? 0, 28, 1e-9, 'the causal one is two late');
  const point = picture(9, 9, 1, (x, y) => Number(x === 4 && y === 4));
  const square = alongColumns(alongRows(point, (row) => maps.boxBlur(row, 3)), (column) => maps.boxBlur(column, 3));
  near(square.data.filter((value) => Math.abs(value - 1 / 9) < 1e-6).length, 9, 0, 'nine pixels of a ninth');
}

// 15: a Gaussian leaves exp(-2 pi^2 sigma^2 f^2) of a frequency
{
  const soft = maps.gaussianBlur(tone(1024, 1 / 16), 3, 'wrap');
  near(maps.magnitudes(soft)[64] ?? 0, maps.gaussianGain(3, 1 / 16), 0.002, 'the measured gain');
  near(maps.gaussianGain(3, 1 / 16), Math.exp(-2 * Math.PI ** 2 * 9 / 256), 1e-12, 'the stated one');
}

// 16: a difference has no constant left, and its sign tells a rise from a fall
{
  check(maps.difference([3, 3, 5, 5, 1]).join() === '0,0,2,0,-4', 'the changes alone');
}

// 17: a frequency the blur removes whole comes out doubled at an amount of 1
{
  const sharp = maps.unsharp(tone(1024, 1 / 2), 1, 2);
  near(Math.abs(sharp[512] ?? 0), 2, 1e-3, 'the finest stripes are doubled');
  check(Math.max(...maps.unsharp(list(64, (index) => Number(index >= 32)), 1, 2)) > 1.1, 'an edge passes its range');
}

// 18: a pyramid goes together again to what it was
{
  const next = noise(4);
  const signal = list(200, next);
  const bands = maps.pyramid(signal, 4);
  check(bands.length === 5 && apart(maps.rebuild(bands), signal) < 1e-12, 'nothing is lost');
}

// 19: 2,048 points at 48 kHz are 23.4375 Hz apart, or 1/2,048 cycle a pixel, and a grating has two peaks
{
  check(maps.binFrequency(1, 2048, 48000) === 23.4375 && maps.binFrequency(1, 2048) === 1 / 2048, 'the distance of two bins');
  const grating = maps.spectrum2d(picture(32, 32, 1, (x, y) => maps.gray(maps.wave(maps.across(x, y), 4 / 32))));
  near(grating.data[4] ?? 0, 0.25, 1e-6, 'one peak');
  near(grating.data[28] ?? 0, 0.25, 1e-6, 'its twin');
  near(grating.data[0] ?? 0, 0.5, 1e-6, 'the average');
  check([...grating.data].filter((value) => value > 1e-4).length === 3, 'and nothing else');
}

// 20: a move turns the phase by -2 pi f d, and leaves the magnitude
{
  const signal = list(256, noise(9));
  const moved = maps.shift(signal, 7);
  check(apart(maps.magnitudes(moved), maps.magnitudes(signal)) < 1e-12, 'the magnitudes stay');
  const { re, im } = maps.transform(maps.shift(tone(256, 3 / 256), 7));
  near(Math.atan2(im[3] ?? 0, re[3] ?? 0), maps.shiftPhase(3 / 256, 7), 1e-9, 'the phase turns');
}

// 21 and experiment A: a copy 48 samples late cancels 500 Hz, and one 8 pixels over a 16-pixel grating
{
  check(apart(maps.comb(tone(960, 500 / 48000), 48), new Float64Array(960)) < 1e-12, 'the tone is gone');
  const nulls = maps.combNulls(0.001);
  check(nulls.map((hertz) => Math.round(hertz)).join() === '500,1500,2500', 'the first three nulls of a millisecond');
  const grating = picture(64, 4, 1, (x) => maps.gray(maps.wave(x, 1 / 16)));
  const even = alongRows(grating, (row) => maps.comb(row, 8));
  check([...even.data].every((value) => Math.abs(value - 0.5) < 1e-6), 'the picture is an even gray of a half');
  const fine = picture(64, 4, 1, (x) => maps.gray(maps.wave(x, 1 / 8)));
  check(apart(alongRows(fine, (row) => maps.comb(row, 8)).data, fine.data) < 1e-6, 'a period of 8 pixels comes back whole');
  near(maps.combGain(1 / 16, 8), 0, 1e-12, 'the gain at half a cycle');
  near(maps.combGain(1 / 16, 4), Math.SQRT1_2, 1e-12, 'the gain at a quarter');
}

// 22: a notch takes the hum and its twin, and leaves a tone farther off
{
  const hum = tone(1024, 50 / 1024);
  const music = tone(1024, 200 / 1024);
  check(apart(maps.notch(maps.sum([hum, music]), 50, 2), music) < 1e-9, 'only the music is left');
}

// 23: a longer window tells two near tones apart, and closer hops do not
{
  const pair = maps.sum([tone(4096, 100 / 2048), tone(4096, 104 / 2048)]);
  const dip = (size: number, hop: number): number => {
    const [first] = maps.spectrogram(pair, size, hop);
    const at = (cycles: number): number => first?.[Math.round((cycles * size) / 2048)] ?? 0;
    return at(102) / Math.max(1e-9, Math.min(at(100), at(104)));
  };
  check(dip(2048, 512) < 0.05 && dip(256, 16) > 0.9, 'the window decides');
  check(maps.spectrogram(pair, 1024, 512).length === 7, 'a window every hop');
}

// 24: a blur that is known is undone where there is no noise, and what it removed stays gone
{
  const signal = list(256, (index) => Number(index > 100 && index < 140));
  const kernel = [0.5, 0.3, 0.2];
  const blurred = maps.convolve(signal, kernel, 0, 'wrap');
  check(apart(maps.deconvolve(blurred, kernel, 1e-9), signal) < 1e-5, 'the edges are back');
  const gone = maps.deconvolve(maps.comb(tone(256, 16 / 256), 8), [0.5, 0, 0, 0, 0, 0, 0, 0, 0.5], 1e-6);
  check(maps.rms(gone) < 1e-6, 'a true null stays one');
}

// 25: a stop is 6.0206 dB and doubles 0.18 to 0.36, and a doubled power is 3.0103 dB
{
  near(maps.DB_PER_STOP, 6.0206, 1e-4, 'the decibels of a stop');
  near(0.18 * maps.gainOfStops(1), 0.36, 1e-12, 'one stop up');
  near(0.18 * maps.gainOfDb(6.0206), 0.36, 1e-6, 'the same by a fader');
  near(maps.stopsOfDb(-12.0412), -2, 1e-4, 'twelve decibels down are two stops');
  near(10 * Math.log10(2), 3.0103, 1e-4, 'a doubled power');
}

// 26: a constant changes the average alone
{
  const signal = list(64, noise(2));
  const before = maps.magnitudes(signal);
  const after = maps.magnitudes(each(signal, (value) => maps.offset(value, 0.25)));
  near((after[0] ?? 0) - (before[0] ?? 0), 0.25, 1e-12, 'the average moves');
  check(apart(after.subarray(1), before.subarray(1)) < 1e-12, 'no other bin does');
}

// 27: the negative is the sign turned over, and a middle gray stays
{
  near(maps.invert(0.5), 0.5, 0, 'the middle stays');
  near(maps.invert(maps.gray(0.3)), maps.gray(-0.3), 1e-12, 'the sign turns over');
}

// 28: a clamp keeps what is inside its limits
{
  check([-2, -0.5, 0.3, 4].map((value) => maps.clip(value, 0, 1)).join() === '0,0,0.3,1', 'the rest becomes the limit');
}

// 29 and experiment B: one table of five serves a sound and a picture
{
  const table = [0, 0.1, 0.5, 0.9, 1];
  near(maps.lookup(table, 0.25), 0.1, 1e-12, 'a gray of a quarter');
  near(maps.lookupSigned(table, -0.5), -0.8, 1e-12, 'a sample of minus a half');
  near(maps.lookup(table, 0.125), 0.05, 1e-12, 'halfway between two knots');
  check([-1, -0.5, 0, 0.5, 1].map((sample) => maps.lookupSigned(table, sample).toFixed(1)).join() === '-1.0,-0.8,0.0,0.8,1.0', 'the signed column');
  const curve = maps.toneCurve((sample) => maps.lookupSigned(table, sample));
  near(curve(0.25), 0.1, 1e-12, 'a distortion as a tone curve is the same table');
}

// 30: a soft clip leaves what is under its knee, never reaches its ceiling, and parts loud values less than quiet ones
{
  check(maps.softClip(0.4) === 0.4 && maps.softClip(-3) > -1, 'below the knee and below the ceiling');
  check(maps.softClip(0.9) - maps.softClip(0.8) < 0.1 && maps.softClip(0.9) > maps.softClip(0.8), 'the slope falls');
}

// 31: a bus doubles two like inputs
{
  check(maps.sum([[0.7], [0.7]]).join() === '1.4', 'nothing is limited');
}

// 32: a wet share is an opacity, and a layer multiplied by it already is not multiplied again
{
  near(maps.mix(0.2, 0.8, 0.25), 0.35, 1e-12, 'the blend');
  near(maps.overPremultiplied(0.2, 0.25 * 0.8, 0.25), 0.35, 1e-12, 'the same of a premultiplied layer');
}

// 33: at its middle an equal-power fade lifts two like inputs by 3.01 dB, and a linear one leaves them
{
  const [out, into] = maps.crossfade(0.5);
  near(20 * Math.log10(out + into), 3.01, 0.001, 'the lift');
  near(out * out + into * into, 1, 1e-12, 'the powers sum to one');
  check(maps.crossfade(0.3, 'linear').reduce((total, gain) => total + gain, 0) === 1, 'the linear one sums to one');
}

// 34: a matte dims and a signed control turns over
{
  check(maps.modulate([1, 1, 1], [0.5, 0, -1]).join() === '0.5,0,-1', 'place by place');
}

// 35: a swap exchanges two channels, and twice is none
{
  const swap = [[0, 1], [1, 0]];
  check(maps.channelMatrix(swap, [0.8, 0.2]).join() === '0.2,0.8', 'left is right');
  check(maps.channelMatrix(swap, maps.channelMatrix(swap, [0.8, 0.2])).join() === '0.8,0.2', 'and back');
}

// 36 and experiment C: width and saturation keep the neutral and scale the rest
{
  const shown = (values: readonly number[]): string => values.map((value) => value.toFixed(4)).join();
  check([0, 0.5, 1].map((width) => shown(maps.widen([0.8, 0.2], width))).join(' ') === '0.5000,0.5000 0.6500,0.3500 0.8000,0.2000', 'the stereo pair');
  const red = [0.8, 0.2, 0.2];
  check([0, 0.5, 1].map((width) => shown(maps.widen(red, width))).join(' ') === '0.3278,0.3278,0.3278 0.5639,0.2639,0.2639 0.8000,0.2000,0.2000', 'the color');
  check(apart(maps.widen(maps.widen(red, 0.5), 2), red) < 1e-12, 'a half and then two is one');
  check(shown(maps.widen(maps.widen(red, 0), 2)) === '0.3278,0.3278,0.3278', 'what is lost at none does not come back');
  check(apart(maps.channelMatrix(maps.widthMatrix(0.5), red), maps.widen(red, 0.5)) < 1e-12, 'the matrix does the same');
}

// The same midpoint looks different: half of linear white is 0.735 in code, and half in code is 0.214 of light
{
  near(maps.encodeSrgb(0.5), 0.735, 0.0005, 'half the light in code');
  near(maps.decodeSrgb(0.5), 0.214, 0.0005, 'half the code in light');
}

// 37: at 4 to 1, 12 dB over comes out 3 dB over, and 4 stops over the knee 1 stop
{
  check(maps.compress(-8, -20, 4) === -17 && maps.compress(-30, -20, 4) === -30, 'the decibels');
  near(maps.shoulder(0.5 * 16, 0.5, 4), 1, 1e-12, 'the stops');
}

// 38: a key opens above its threshold, and a gate that remembers does not chatter
{
  check(maps.gate(0.6, 0.5) === 1 && maps.gate(0.4, 0.5) === 0 && maps.gate(0.55, 0.5, 0.1) > 0.49, 'hard, and soft');
  check(maps.gateHeld([0, 0.6, 0.45, 0.55, 0.45, 0.2, 0.2, 0.2], { open: 0.5, close: 0.4, hold: 1 }).join() === '0,1,1,1,1,1,0,0', 'two thresholds and a hold');
}

// 39 and experiment E: a drum's 20 ms level dims the background to 0.625 at 0.11
{
  near(maps.duck(0.11), 0.625, 1e-12, 'the settled gain');
  check(maps.duck(0.01) === 1 && Math.abs(maps.duck(0.5) - 0.25) < 1e-12, 'nothing under the range, all of the depth over it');
  const settled = maps.follow(new Float64Array(200).fill(0.11), 0.01, maps.tauOf90(0.02), maps.tauOf90(0.18));
  near(maps.duck(settled.at(-1) ?? 0), 0.625, 1e-9, 'the gain behind the lag');
  // A 5 ms hit between two frames' 20 ms readings is missed by both, and not by the peak since the last frame.
  const hit = list(4800, (index) => Number(index >= 2150 && index < 2390));
  const at = (frame: number): number => maps.rms(hit.subarray(frame * 2000 - 960, frame * 2000));
  check(at(1) === 0 && at(2) === 0 && Math.max(...hit.subarray(2000, 4000)) === 1, 'the peak since the last frame sees it');
}

// 40: a lag is nine tenths there after 2.303 time constants
{
  const step = maps.follow(new Float64Array(2303).fill(1), 0.001, 1);
  near(step.at(-1) ?? 0, 0.9, 1e-4, 'a step after 2.303 s');
  near(maps.tauOf90(0.18), 0.18 / 2.302585, 1e-7, 'the constant of a 90 % time');
}

// 41: an automatic gain nears its target no faster than it may, and falls faster than it rises
{
  const quiet = maps.adapt(new Float64Array(100).fill(-4), 0.1, { target: 0, up: 1, down: 3 });
  near(quiet[9] ?? 0, 1, 1e-9, 'a stop after a second');
  near(quiet[99] ?? 0, 4, 1e-9, 'all of it after four');
  near(maps.adapt(new Float64Array(10).fill(6), 0.1, { target: 0, up: 1, down: 3 })[9] ?? 0, -3, 1e-9, 'three stops down after a second');
}

// 42: a parallel branch is a straight blend, however bent the branch is
{
  near(maps.parallel(0.5, (value) => value ** 3, 0.5), 0.3125, 1e-12, 'half of each');
}

// 43: at twice the speed it lasts half as long, and is an octave up
{
  const fast = maps.varispeed(tone(2048, 32 / 2048), 2);
  check(fast.length === 1024, 'half the length');
  near(maps.magnitudes(fast)[32] ?? 0, 1, 0.01, 'the same cycles in half the time');
}

// 44: between two anchors the speed is their slope
{
  const anchors = [[0, 0], [2, 4], [4, 5]] as const;
  check([1, 3, 4, 6].map((second) => maps.warpTime(second, anchors)).join() === '2,4.5,5,6', 'twice, and then half as fast');
}

// 45: twice backward is forward
{
  const signal = list(9, (index) => index);
  check(maps.reverse(signal)[0] === 8 && apart(maps.reverse(maps.reverse(signal)), signal) === 0, 'N - 1 - n');
}

// 46: a stretched tone lasts longer at its own pitch
{
  const long = maps.stretch(tone(16384, 1 / 64), 1.5);
  const sizes = maps.magnitudes(long.subarray(4096, 12288));
  check(long.length === 24576 && sizes.indexOf(Math.max(...sizes)) === 128, 'the pitch stays');
}

// 47: 180 degrees at 24 frames a second are 1/48 s, 1,000 samples, and 10 pixels at 480 a second
{
  const open = maps.shutterSeconds(24);
  near(open, 1 / 48, 1e-15, 'the exposure');
  near(open * 48000, 1000, 1e-9, 'in samples');
  near(open * 480, 10, 1e-9, 'in pixels');
  near(maps.shutter((second) => Math.cos(2 * Math.PI * 48 * second), 0.3, open), 0, 1e-9, 'a cycle as long as the exposure averages out');
}

// 48: a frozen stretch goes on sounding, where one held sample would not, and a held frame lets time go on after it
{
  const held = maps.freeze(tone(4096, 1 / 32), 1000, 512, 4096);
  check(held.length === 4096 && maps.rms(held.subarray(3000)) > 0.5, 'the sound goes on');
  check([1, 2.5, 4].map((second) => maps.freezeTime(second, 2, 1)).join() === '1,2,3', 'time stands and goes on');
}

// 49, 50, and experiment D: three taps of 0.5, 0.25, and 0.125 end, and a loop does not
{
  const weights = maps.echoWeights(0.5, 0.5, 3);
  check(weights.join() === '0.5,0.25,0.125', 'the weights');
  const flash = list(48, (index) => Number(index === 0));
  const taps = maps.echo(flash, 6, weights);
  const loop = maps.feedback(flash, 6, 0.5, 0.5);
  check([0, 6, 12, 18].map((index) => taps[index] ?? 0).join() === '0.5,0.25,0.125,0', 'after half a second the taps have ended');
  check([0, 6, 12, 18].map((index) => loop[index] ?? 0).join() === '0.5,0.25,0.125,0.0625', 'the loop goes on');
  const steady = new Float64Array(600).fill(1);
  near(maps.echo(steady, 6, weights).at(-1) ?? 0, 0.875, 1e-12, 'a steady input settles at 0.875 in the taps');
  near(maps.feedback(steady, 6, 0.5, 0.5).at(-1) ?? 0, 1, 1e-9, 'and nears 1 in the loop');
  near((60 / 120 / 2) * 48000, 12000, 1e-9, 'an eighth note at 120 BPM in samples');
  near((60 / 120 / 2) * 24, 6, 1e-12, 'and in frames');
  const film = alongTime(Array.from({ length: 13 }, (_, frame) => picture(2, 1, 1, (x) => Number(frame === 0 && x === 1))), (values) => maps.echo(values, 6, weights));
  check(film[6]?.data[1] === 0.25 && film[6].data[0] === 0, 'the same through the frames of a film, pixel by pixel');
}

// 51: half a second to half is 0.94387 a frame at 24 frames a second, and 0.97716 at 60
{
  near(maps.persistence(1 / 24, 0.5), 0.94387, 5e-6, 'at 24');
  near(maps.persistence(1 / 60, 0.5), 0.97716, 5e-6, 'at 60');
  near(maps.persistence(1 / 24, 0.5) ** 12, maps.persistence(1 / 60, 0.5) ** 30, 1e-12, 'both are half after half a second');
}

// 52: a pixel's own delay picks the frame it is from
{
  const frames = Array.from({ length: 5 }, (_, frame) => picture(4, 1, 1, () => frame));
  check([...maps.slitScan(frames, (x) => x).data].join() === '4,3,2,1', 'each column is a frame older');
  check(apart(maps.modulatedDelay([0, 1, 2, 3, 4], () => 1.5), [0, 0, 0.5, 1.5, 2.5]) < 1e-12, 'a sound between two samples');
}

// 53: an impulse on the left alone comes back right, left, right
{
  const [left, right] = maps.pingPong([1, 0, 0, 0, 0, 0, 0], new Float64Array(7), 2, 0.5);
  check(left.join() === '1,0,0,0,0.25,0,0' && right.join() === '0,0,0.5,0,0,0,0.125', 'from side to side');
}

// 54: a flanger that stands still has nulls 1 / D apart
{
  const still = maps.flanger(tone(1024, 1 / 16), { base: 8, depth: 0, rate: 0 });
  check(maps.rms(still.subarray(16)) < 1e-9, 'a period of twice the distance is removed');
  const [first = 0, second = 0] = maps.combNulls(8);
  near(second - first, 1 / 8, 1e-12, 'the distance of two nulls');
}

// 55: halfway from -60 dB to 0 is 0.0316, and halfway from their gains 0.5005
{
  near(maps.rampDb(-60, 0, 0.5), 0.0316, 0.00005, 'straight in decibels');
  near(maps.ramp(maps.gainOfDb(-60), 1, 0.5), 0.5005, 1e-9, 'straight in gain');
}

// 56: an easing is that of CSS, and two straight handles are a straight line
{
  near(maps.bezier(1 / 3, 1 / 3, 2 / 3, 2 / 3)(0.37), 0.37, 1e-9, 'a straight one');
  near(maps.bezier(0.25, 0.1, 0.25, 1)(0.5), 0.8024, 1e-4, 'the ease of a web page');
  check(maps.bezier(0.42, 0, 1, 1)(0) < 1e-9 && maps.bezier(0.42, 0, 1, 1)(1) > 1 - 1e-9, 'its ends');
}

// 57: a cycle of four beats at 120 BPM is half a hertz
{
  check(maps.lfoHertz(120, 4) === 0.5, 'the frequency');
  near(maps.lfo(0.5, { bpm: 120, beats: 4, base: 1, depth: 0.2 }), 1.2, 1e-12, 'its top a quarter of the way');
}

// 58: a note rises, falls to a level, stays for as long as it is held, and falls from there
{
  const shape = { attack: 0.1, decay: 0.2, sustain: 0.5, release: 0.4 };
  const values = [0.05, 0.1, 0.2, 0.9, 1.2, 1.5].map((second) => maps.adsr(second, 1, shape).toFixed(3));
  check(values.join() === '0.500,1.000,0.750,0.500,0.250,0.000', values.join());
  near(maps.adsr(0.05, 0.05, shape), 0.5, 1e-12, 'let go early, it falls from where it was');
}

// 59: a step is already its own value at its very moment
{
  const steps = [[0, 1], [0.5, 3]] as const;
  check([-1, 0, 0.49, 0.5, 9].map((second) => maps.stepAt(steps, second)).join() === '0,1,1,3,3', 'held until the next');
}

// 60: a knob turns each thing over its own range and by its own law
{
  const made = maps.macro(0.5, { cutoff: { from: 200, to: 12800, law: 'ratio' }, scale: { from: 1, to: 2 }, blur: { from: 10, to: 0 } });
  near(made.cutoff ?? 0, 1600, 1e-9, 'the middle of a frequency by ear');
  check(made.scale === 1.5 && made.blur === 5, 'even, and the other way');
}

// 61: a beat's place in its cycle does not tell which cycle it is
{
  near(maps.beatPhase(9, 4), 0.25, 1e-12, 'the ninth beat of bars of four');
  check(maps.beatPhase(5, 4) === maps.beatPhase(9, 4), 'four beats on, it is the same');
}

// 62: asked for at beat 5.3, a clip on a grid of four starts at 8
{
  check(maps.launchBeat(5.3) === 8 && maps.launchBeat(8) === 8, 'the next boundary, never one that has passed');
}

// 63: at beat 3 of eight a loop is at 37.5 %
{
  check(maps.pickUp(3, 8, 100, 'share') === 37.5 && maps.pickUp(3, 8, 8) === 3, 'its share, and its beat');
  check(maps.pickUp(7, 8, 4) === 3 && maps.pickUp(7, 8, 4, 'share') === 3.5, 'unlike lengths part the two');
}

// 64: one choice, made the same for everything that follows it
{
  check(maps.followClip(3, 4, 'next') === 0 && maps.followClip(0, 4, 'previous') === 3, 'around the ends');
  const picks = Array.from({ length: 200 }, (_, turn) => maps.followClip(1, 4, 'other', turn));
  check(!picks.includes(1) && new Set(picks).size === 3 && maps.followClip(1, 4, 'other', 7) === picks[7], 'any other, the same each time');
}

// 65: at 128 BPM a beat is 11.25 frames of 24, and 64 beats of 11 frames lose 16
{
  near((60 / 128) * 24, 11.25, 0, 'the frames of a beat');
  check(maps.beatFrame(64, 128, 24) - 64 * 11 === 16, 'the drift of a rounded beat');
  for (let beat = 0; beat <= 64; beat += 1) {
    check(Math.abs(maps.beatFrame(beat, 128, 24) - 11.25 * beat) <= 0.5, 'each is within half a frame');
  }
}

// 66: a band reads what is in it, whoever plays it
{
  const both = maps.sum([tone(4096, 64 / 4096), tone(4096, 1024 / 4096)]);
  near(maps.bandRms(both, 48000, 400, 1200), Math.SQRT1_2, 1e-6, 'the low tone alone');
}

// 67, 68, and why order matters: 0.7 and 0.7 clamped together are 1, and clamped first 1.4
{
  const clamp = (signal: ArrayLike<number>): Float64Array => each(signal, (value) => maps.clip(value, 0, 1));
  check(maps.group([[0.7], [0.7]], clamp)[0] === 1, 'the sum clamped');
  check(maps.sum([clamp([0.7]), clamp([0.7])])[0] === 1.4, 'the clamped summed');
  const boost = (signal: ArrayLike<number>): Float64Array => each(signal, (value) => 2 * value);
  const key = (signal: ArrayLike<number>): Float64Array => each(signal, (value) => value * maps.gate(value, 1));
  check(maps.chain(boost, key)([0.7])[0] === 1.4 && maps.chain(key, boost)([0.7])[0] === 0, 'a boost before a threshold, and after');
}

// 69: a return adds its effect once, and never the dry signal a second time
{
  const glow = (signal: ArrayLike<number>): Float64Array => maps.gaussianBlur(signal, 1, 'zero');
  const point = list(16, (index) => Number(index === 8));
  const out = maps.sendReturn([{ signal: point, amount: 0.5 }, { signal: new Float64Array(16), amount: 1 }], glow);
  near(out.reduce((total, value) => total + value, 0), 1.5, 1e-9, 'the dry signal and half of it blurred');
}

// 70: branches side by side are added, each at its gain
{
  check(maps.rack([2], [{ process: (signal) => signal, gain: 0.5 }, { process: (signal) => each(signal, (value) => value * value), gain: 0.25 }])[0] === 2, 'one and one');
}

// 71: a render's diffuse light is its color times both lights
{
  near(maps.rebuildPasses({ color: [0.5], direct: [1], indirect: [0.4] })[0] ?? 0, 0.7, 1e-12, 'as rendered');
  near(maps.rebuildPasses({ color: [0.5], direct: [1], indirect: [0.4] }, { direct: 0, indirect: 2 })[0] ?? 0, 0.4, 1e-12, 'and balanced anew');
}

// 72: a frozen frame is made once, until it is thawed
{
  const made: number[] = [];
  const track = maps.freezeTrack((frame) => {
    made.push(frame);
    return frame * 2;
  });
  check(track.frame(3) === 6 && track.frame(3) === 6 && made.join() === '3', 'once');
  track.thaw();
  track.frame(3);
  check(made.join() === '3,3', 'and again after a change');
}

// 73: shuffled, a picture keeps its histogram
{
  const values = list(500, noise(5));
  const counts = maps.histogram(values, 10);
  check(apart(counts, maps.histogram([...values].sort((one, other) => one - other), 10)) === 0, 'order is not in it');
  check(counts.reduce((total, count) => total + count, 0) === 500 && maps.histogram([1], 4)[3] === 1, 'every value is counted');
}

// 74: mono is an upright line, and every gray the middle
{
  check(maps.goniometer(0.4, 0.4)[0] === 0, 'no side');
  check(maps.vectorscope(0.3, 0.3, 0.3).every((value) => Math.abs(value) < 1e-12), 'no chroma');
  near(maps.vectorscope(0, 0, 1)[0], 0.5, 1e-12, 'pure blue at its end');
}

// 75: a full sine is 0.7071, and a residual takes its reference away first
{
  near(maps.rms(tone(1024, 8 / 1024)), Math.SQRT1_2, 1e-12, 'a tone');
  check(maps.rms([1, 2, 3], [1, 2, 3]) === 0, 'like minus like');
}

// 76: a null test names the largest distance, without its sign
{
  const { distance, largest } = maps.nullTest([0.5, 0.2], [0.25, 0.7]);
  check(distance.join() === '0.25,0.49999999999999994' || distance.join() === '0.25,0.5', distance.join());
  near(largest, 0.5, 1e-12, 'the largest');
}

// 77: 0.75 doubled and halved is 0.75 in floating point, and a half where it is clamped at 1 between
{
  check(maps.throughStages(0.75, [2, 0.5]) === 0.75 && maps.throughStages(0.75, [2, 0.5], 1) === 0.5, 'the headroom');
}

// 78: both coders give back what they took at a fine step, keep fewer numbers at a coarse one, and err no more than the step allows
{
  const smooth = list(64, (index) => 0.5 + 0.3 * Math.cos(((index % 8) + Math.floor(index / 8)) / 5));
  check(apart(maps.codeBlock(smooth, 1e-6).values, smooth) < 1e-5, 'a block comes back');
  const coarse = maps.codeBlock(smooth, 0.1);
  check(coarse.codes.filter((code) => code !== 0).length < 12 && maps.rms(coarse.values, smooth) < 0.05, 'of a smooth block a few numbers are enough');
  const sound = tone(960, 440 / 48000);
  check(apart(maps.codeSound(sound, 120, 1e-6).values, sound) < 1e-4, 'overlapping blocks leave no seam');
  check(maps.codeSound(sound, 120, 0.2).codes.filter((code) => code !== 0).length < 100, 'a tone is a few numbers a block');
}
