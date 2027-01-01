/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The kit as a classic script: puts everything `index.ts` exports on the window as `SoundMap`.
 * @module
 */
import { isRecord } from '../lib/narrow';
import * as kit from './index';

const held: unknown = Reflect.get(globalThis, 'SoundMap');
Object.assign(globalThis, { SoundMap: Object.assign(isRecord(held) ? held : {}, kit) });
