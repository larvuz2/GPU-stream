/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The signals a scene can be given without a recording: the built-in loop, which is what plays where a scene brings
 * no sound of its own, and the test signals a check steps through. Each is computed sample by sample, so the loop
 * repeats without a seam and a check hears the same thing every run.
 * @module
 */

/** One named test signal, as `setSound` takes it. */
export type Named = 'beat' | 'quiet' | 'sweep';

const BPM = 112;
const BEATS = 8;

/** The frequency of a MIDI note. */
function pitch(note: number): number {
    return 440 * 2 ** ((note - 69) / 12);
}

/**
 * Two bars in A minor: kick on every beat, snare on two and four, hats in eighths, a bass line, and a held chord.
 * @param rate Samples per second.
 * @returns One period of the loop, mono, peaking below 0.9.
 */
export function loop(rate: number): Float32Array<ArrayBuffer> {
    const beat = Math.round((rate * 60) / BPM);
    const out = new Float32Array(beat * BEATS);
    let seed = 22222;
    const noise = (): number => {
        seed = (Math.imul(seed, 196314165) + 907633515) >>> 0;
        return seed / 2147483648 - 1;
    };
    const add = (start: number, seconds: number, voice: (t: number) => number): void => {
        const length = Math.round(seconds * rate);
        for (let i = 0; i < length; i += 1) {
            const to = (start + i) % out.length;
            out[to] = (out[to] ?? 0) + voice(i / rate);
        }
    };
    for (let b = 0; b < BEATS; b += 1) {
        add(b * beat, 0.3, (t) => 0.55 * Math.sin(2 * Math.PI * (48 * t + 4 * (1 - Math.exp(-t * 30)))) * Math.exp(-t * 14));
        if (b % 2 === 1) {
            add(b * beat, 0.2, (t) => (0.2 * noise() + 0.14 * Math.sin(2 * Math.PI * 185 * t)) * Math.exp(-t * 24));
        }
        for (let eighth = 0; eighth < 2; eighth += 1) {
            let before = 0;
            add(b * beat + eighth * (beat >> 1), 0.06, (t) => {
                const now = noise();
                const high = now - before;
                before = now;
                return (eighth === 1 ? 0.09 : 0.05) * high * Math.exp(-t * 70);
            });
        }
    }
    const bass = [33, 33, 45, 33, 36, 36, 31, 43, 29, 29, 41, 29, 31, 31, 43, 40];
    bass.forEach((note, i) => {
        const f = pitch(note);
        add(i * (beat >> 1), beat / rate / 2, (t) => {
            const wave = Math.sin(2 * Math.PI * f * t) + 0.4 * Math.sin(4 * Math.PI * f * t) + 0.2 * Math.sin(6 * Math.PI * f * t);
            return 0.2 * wave * Math.min(1, t * 200) * Math.exp(-t * 5);
        });
    });
    const chords = [[57, 60, 64], [55, 60, 64], [53, 57, 60], [55, 59, 62]];
    chords.forEach((notes, i) => {
        const seconds = (2 * beat) / rate;
        add(i * 2 * beat, seconds, (t) => {
            const swell = Math.min(1, t * 6, (seconds - t) * 6);
            let sum = 0;
            for (const note of notes) {
                const f = pitch(note);
                sum += Math.sin(2 * Math.PI * f * t) + 0.5 * Math.sin(2 * Math.PI * f * 2.003 * t);
            }
            return 0.028 * sum * swell;
        });
    });
    let peak = 0;
    for (const sample of out) peak = Math.max(peak, Math.abs(sample));
    const gain = 0.85 / peak;
    for (let i = 0; i < out.length; i += 1) out[i] = (out[i] ?? 0) * gain;
    return out;
}

/**
 * The period of a named test signal.
 * @param name Which signal.
 * @param rate Samples per second.
 * @returns `beat` is the loop, `quiet` is silence, and `sweep` rises from 40 Hz to 12 kHz in six seconds.
 */
export function signal(name: Named, rate: number): Float32Array<ArrayBuffer> {
    if (name === 'beat') return loop(rate);
    if (name === 'quiet') return new Float32Array(rate);
    const out = new Float32Array(rate * 6);
    let phase = 0;
    for (let i = 0; i < out.length; i += 1) {
        phase += (2 * Math.PI * 40 * 300 ** (i / out.length)) / rate;
        out[i] = 0.6 * Math.sin(phase);
    }
    return out;
}
