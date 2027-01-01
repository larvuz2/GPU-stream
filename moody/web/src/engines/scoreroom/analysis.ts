/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The analyzer on a thread of its own, so that reading a whole piece holds up neither the picture
 * nor what the page is pressed for. The samples are handed over, not copied, and it ends with its
 * one piece of work.
 * @module
 */
import { isRecord, isString } from '../../lib/narrow';
import { readControl } from '../../soundmap/control';
import type { Analyzing } from './control';

/** Analyzes a sound in a worker (`analysisWorker.ts`). */
export const analyzeApart: Analyzing = (channels, rate, options) =>
  new Promise((resolve, reject) => {
    const worker = new Worker(new URL('./analysisWorker.ts', import.meta.url), { type: 'module' });
    const fail = (words: string): void => {
      worker.terminate();
      reject(new Error(`The sound could not be analyzed: ${words}`));
    };
    worker.addEventListener('error', (event) => {
      fail(event.message);
    });
    worker.addEventListener('message', (event: MessageEvent<unknown>) => {
      const answer = event.data;
      if (isRecord(answer) && isString(answer.error)) {
        fail(answer.error);
        return;
      }
      worker.terminate();
      resolve(readControl(answer));
    });
    worker.postMessage(
      { channels, rate, options },
      channels.map((samples) => samples.buffer),
    );
  });
