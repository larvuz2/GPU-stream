/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The decompressor for the module in the page: raw DEFLATE (RFC 1951). The page carries its own rather than asking
 * for `DecompressionStream`, which Safari gained at 16.4, so every browser loads a scene by the same path.
 * @module
 */

/** A canonical Huffman code: how many codes each length has, and the symbols in code order. */
interface Code {
    counts: Uint16Array;
    symbols: Uint16Array;
}

/** The code whose symbol `i` has length `lengths[i]`. */
function code(lengths: Uint8Array): Code {
    const counts = new Uint16Array(16);
    for (const length of lengths) counts[length] = (counts[length] ?? 0) + 1;
    counts[0] = 0;
    const next = new Uint16Array(16);
    for (let bits = 1; bits < 16; bits += 1) next[bits] = (next[bits - 1] ?? 0) + (counts[bits - 1] ?? 0);
    const symbols = new Uint16Array(lengths.length);
    lengths.forEach((length, symbol) => {
        if (length === 0) return;
        const at = next[length] ?? 0;
        symbols[at] = symbol;
        next[length] = at + 1;
    });
    return { counts, symbols };
}

const LENGTH_BASE = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258];
const LENGTH_EXTRA = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
const DISTANCE_BASE = [
    1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193,
    12289, 16385, 24577,
];
const DISTANCE_EXTRA = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];
const ORDER = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];

/**
 * Decompresses a raw DEFLATE stream.
 * @param data The compressed bytes.
 * @param size The length of what they expand to.
 * @returns The bytes.
 * @throws {Error} When the stream is not the DEFLATE of `size` bytes.
 */
export function inflate(data: Uint8Array, size: number): Uint8Array<ArrayBuffer> {
    const out = new Uint8Array(size);
    let written = 0;
    let at = 0;
    let held = 0;
    let count = 0;
    const bits = (n: number): number => {
        while (count < n) {
            if (at >= data.length) throw new Error('compressed data ends early');
            held |= (data[at] ?? 0) << count;
            at += 1;
            count += 8;
        }
        const value = held & ((1 << n) - 1);
        held >>>= n;
        count -= n;
        return value;
    };
    const decode = (from: Code): number => {
        let value = 0;
        let first = 0;
        let index = 0;
        for (let length = 1; length < 16; length += 1) {
            value |= bits(1);
            const here = from.counts[length] ?? 0;
            if (value - first < here) return from.symbols[index + value - first] ?? 0;
            index += here;
            first = (first + here) << 1;
            value <<= 1;
        }
        throw new Error('compressed data holds no such code');
    };
    for (;;) {
        const last = bits(1);
        const kind = bits(2);
        if (kind === 0) {
            held = 0;
            count = 0;
            const length = (data[at] ?? 0) | ((data[at + 1] ?? 0) << 8);
            out.set(data.subarray(at + 4, at + 4 + length), written);
            written += length;
            at += 4 + length;
        } else {
            let literal: Code;
            let distance: Code;
            if (kind === 1) {
                const lengths = new Uint8Array(288);
                lengths.fill(8, 0, 144);
                lengths.fill(9, 144, 256);
                lengths.fill(7, 256, 280);
                lengths.fill(8, 280, 288);
                literal = code(lengths);
                distance = code(new Uint8Array(30).fill(5));
            } else {
                const literals = bits(5) + 257;
                const distances = bits(5) + 1;
                const lengthCodes = bits(4) + 4;
                const small = new Uint8Array(19);
                for (let i = 0; i < lengthCodes; i += 1) small[ORDER[i] ?? 0] = bits(3);
                const meta = code(small);
                const lengths = new Uint8Array(literals + distances);
                for (let i = 0; i < lengths.length;) {
                    const symbol = decode(meta);
                    if (symbol < 16) {
                        lengths[i] = symbol;
                        i += 1;
                        continue;
                    }
                    const value = symbol === 16 ? lengths[i - 1] ?? 0 : 0;
                    const repeat = symbol === 16 ? 3 + bits(2) : symbol === 17 ? 3 + bits(3) : 11 + bits(7);
                    lengths.fill(value, i, i + repeat);
                    i += repeat;
                }
                literal = code(lengths.subarray(0, literals));
                distance = code(lengths.subarray(literals));
            }
            for (;;) {
                const symbol = decode(literal);
                if (symbol === 256) break;
                if (symbol < 256) {
                    out[written] = symbol;
                    written += 1;
                    continue;
                }
                const i = symbol - 257;
                const length = (LENGTH_BASE[i] ?? 0) + bits(LENGTH_EXTRA[i] ?? 0);
                const d = decode(distance);
                const back = (DISTANCE_BASE[d] ?? 0) + bits(DISTANCE_EXTRA[d] ?? 0);
                for (let k = 0; k < length; k += 1) out[written + k] = out[written + k - back] ?? 0;
                written += length;
            }
        }
        if (last === 1) break;
    }
    if (written !== size) throw new Error(`compressed data holds ${written} bytes where ${size} were expected`);
    return out;
}
