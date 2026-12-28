/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Enough of PNG to look at a screenshot: 8-bit RGB or RGBA without interlacing, which is what a browser writes.
 * @module
 */

import { inflateSync } from 'node:zlib';

/** A decoded picture, `channels` bytes per pixel, rows from the top. */
export interface Picture {
    width: number;
    height: number;
    channels: number;
    pixels: Uint8Array;
}

/**
 * Decodes a screenshot.
 * @param file The PNG's bytes.
 * @returns The picture.
 * @throws {Error} When it is a kind of PNG a browser does not write.
 */
export function decode(file: Buffer): Picture {
    const width = file.readUInt32BE(16);
    const height = file.readUInt32BE(20);
    const color = file[25];
    if (file[24] !== 8 || (color !== 2 && color !== 6) || file[28] !== 0) throw new Error('not an 8-bit color PNG');
    const channels = color === 6 ? 4 : 3;
    const data: Buffer[] = [];
    for (let at = 8; at < file.length; at += file.readUInt32BE(at) + 12) {
        if (file.toString('latin1', at + 4, at + 8) === 'IDAT') data.push(file.subarray(at + 8, at + 8 + file.readUInt32BE(at)));
    }
    const raw = inflateSync(Buffer.concat(data));
    const stride = width * channels;
    const pixels = new Uint8Array(stride * height);
    for (let y = 0; y < height; y += 1) {
        const filter = raw[y * (stride + 1)];
        for (let x = 0; x < stride; x += 1) {
            const value = raw[y * (stride + 1) + 1 + x] ?? 0;
            const left = x >= channels ? pixels[y * stride + x - channels] ?? 0 : 0;
            const up = y > 0 ? pixels[(y - 1) * stride + x] ?? 0 : 0;
            const corner = y > 0 && x >= channels ? pixels[(y - 1) * stride + x - channels] ?? 0 : 0;
            let predicted = 0;
            if (filter === 1) predicted = left;
            else if (filter === 2) predicted = up;
            else if (filter === 3) predicted = (left + up) >> 1;
            else if (filter === 4) {
                const p = left + up - corner;
                const a = Math.abs(p - left);
                const b = Math.abs(p - up);
                const c = Math.abs(p - corner);
                predicted = a <= b && a <= c ? left : b <= c ? up : corner;
            }
            pixels[y * stride + x] = (value + predicted) & 0xff;
        }
    }
    return { width, height, channels, pixels };
}

/** What a picture holds, for telling a frame that drew nothing. */
export interface Content {
    /** The brightest channel of any pixel. */
    brightest: number;
    /** The share of pixels in the most common color, to a sixteenth of each channel. */
    flat: number;
}

/**
 * Summarizes a picture.
 * @param picture What to read.
 * @returns How bright and how uniform it is.
 */
export function content(picture: Picture): Content {
    const counts = new Uint32Array(4096);
    let brightest = 0;
    const { pixels, channels } = picture;
    for (let i = 0; i < pixels.length; i += channels) {
        const r = pixels[i] ?? 0;
        const g = pixels[i + 1] ?? 0;
        const b = pixels[i + 2] ?? 0;
        brightest = Math.max(brightest, r, g, b);
        const key = ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4);
        counts[key] = (counts[key] ?? 0) + 1;
    }
    let common = 0;
    for (const count of counts) common = Math.max(common, count);
    return { brightest, flat: common / (picture.width * picture.height) };
}
