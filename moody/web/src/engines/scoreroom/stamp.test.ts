/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the note kept in a saved project (`stamp.ts`), which run under Node with no page (`npm test -- scoreroom`). A failure throws.
 * @module
 */
import { stamped, stampOf } from './stamp';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

/** An empty archive: its end record alone. */
const archive = new Uint8Array(22);
new DataView(archive.buffer).setUint32(0, 0x06054b50, true);

const marked = stamped(archive, { film: 'clip ü.mp4', level: 0.25 });
check(stampOf(marked)?.film === 'clip ü.mp4' && stampOf(marked)?.level === 0.25, 'the note reads back');
check(stampOf(stamped(marked, { film: null, level: 2 }))?.film === null, 'a new note takes the old one’s place');
check(stampOf(stamped(marked, { film: null, level: 2 }))?.level === 1, 'a level is kept within 0 and 1');
check(new DataView(marked.buffer).getUint16(20, true) === marked.length - 22, 'it is the archive’s comment, of the length said');
check(stampOf(stamped(archive, { film: null, level: 1, truePeak: -1.5 }))?.truePeak === -1.5 && stampOf(marked)?.truePeak === undefined, 'what its peak is held to reads back, and is not said of a piece that has none');
check(stampOf(archive) === null, 'an archive with no note has none');
check(stampOf(new Uint8Array([1, 2, 3])) === null && stamped(new Uint8Array([1, 2, 3]), { film: null, level: 1 }).length === 3, 'what is no archive is left as it is');
