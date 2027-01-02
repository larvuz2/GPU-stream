/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The second file as a classic script: puts what `maps/index.ts` exports on the window's `SoundMap`,
 * whichever of the two files is loaded first.
 * @module
 */
import { isRecord } from '../../lib/narrow';
import * as more from './index';

const held: unknown = Reflect.get(globalThis, 'SoundMap');
Object.assign(globalThis, { SoundMap: Object.assign(isRecord(held) ? held : {}, more) });
