/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The worker of `analysis.ts`: takes one sound, answers its control track, or why there is none.
 * @module
 */
import { analyze, type AnalyzeOptions } from '../../soundmap/analyzer';

/** What `analysis.ts` posts. */
interface Work {
  channels: Float32Array<ArrayBuffer>[];
  rate: number;
  options: AnalyzeOptions;
}

self.addEventListener('message', (event: MessageEvent<Work>) => {
  const { channels, rate, options } = event.data;
  try {
    self.postMessage(analyze(channels, rate, options));
  } catch (failure) {
    self.postMessage({ error: failure instanceof Error ? failure.message : String(failure) });
  }
});
