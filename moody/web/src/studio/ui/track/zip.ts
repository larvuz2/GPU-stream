/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Writing a zip in the page.
 *
 * A person who takes a piece of music away wants one thing in their downloads, not nine, and a
 * browser asks before it lets a page save several files at once. So the files are put in one
 * archive here: stored as they are, since sound and notes hardly get smaller, in the zip format
 * every system opens (PKWARE's APPNOTE 6.3, its sections 4.3.7, 4.3.12, and 4.3.16), with their
 * names in UTF-8.
 * @module
 */

/** A file to put in a zip. */
export interface ZipEntry {
  /** Its name in the archive. */
  name: string;
  /** What it holds. */
  bytes: ArrayBuffer;
}

/** The checksums of the 256 bytes, which a file's is made from (CRC-32, as zip uses it). */
const TABLE = Uint32Array.from({ length: 256 }, (_unused, byte) => {
  let value = byte;
  for (let bit = 0; bit < 8; bit += 1) {
    value = (value & 1) === 1 ? (value >>> 1) ^ 0xedb88320 : value >>> 1;
  }
  return value;
});

/**
 * Computes a file's checksum.
 *
 * @param bytes The file.
 * @returns Its CRC-32.
 */
function checksum(bytes: Uint8Array): number {
  let sum = 0xffffffff;
  for (const byte of bytes) {
    sum = (sum >>> 8) ^ (TABLE[(sum ^ byte) & 0xff] ?? 0);
  }
  return (sum ^ 0xffffffff) >>> 0;
}

/**
 * Writes a record of the format: its fields in order, little end first.
 *
 * @param fields Each field's width in bytes, 2 or 4, and its value.
 * @returns The record.
 */
function record(fields: readonly (readonly [2 | 4, number])[]): Uint8Array<ArrayBuffer> {
  const bytes = new Uint8Array(fields.reduce((sum, [width]) => sum + width, 0));
  const view = new DataView(bytes.buffer);
  let at = 0;
  for (const [width, value] of fields) {
    if (width === 2) {
      view.setUint16(at, value, true);
    } else {
      view.setUint32(at, value, true);
    }
    at += width;
  }
  return bytes;
}

/**
 * Puts files in one zip.
 *
 * @param entries The files, each under a name of its own.
 * @param made When the archive is made, which every file in it is dated.
 * @returns The archive.
 */
export function zipOf(entries: readonly ZipEntry[], made: Date): Blob {
  const time = (made.getHours() << 11) | (made.getMinutes() << 5) | (made.getSeconds() >> 1);
  const day = ((made.getFullYear() - 1980) << 9) | ((made.getMonth() + 1) << 5) | made.getDate();
  const parts: BlobPart[] = [];
  const listing: BlobPart[] = [];
  let at = 0;
  let listed = 0;
  for (const { name, bytes } of entries) {
    const called = new TextEncoder().encode(name);
    const size = bytes.byteLength;
    // What the file's own header and its line in the listing share, from the version needed to the name's length.
    const facts = [
      [2, 20],
      [2, 0x0800],
      [2, 0],
      [2, time],
      [2, day],
      [4, checksum(new Uint8Array(bytes))],
      [4, size],
      [4, size],
      [2, called.length],
      [2, 0],
    ] as const;
    const header = record([[4, 0x04034b50], ...facts]);
    const line = record([[4, 0x02014b50], [2, 20], ...facts, [2, 0], [2, 0], [2, 0], [4, 0], [4, at]]);
    parts.push(header, called, bytes);
    listing.push(line, called);
    at += header.length + called.length + size;
    listed += line.length + called.length;
  }
  const count = entries.length;
  const end = record([[4, 0x06054b50], [2, 0], [2, 0], [2, count], [2, count], [4, listed], [4, at], [2, 0]]);
  return new Blob([...parts, ...listing, end], { type: 'application/zip' });
}
