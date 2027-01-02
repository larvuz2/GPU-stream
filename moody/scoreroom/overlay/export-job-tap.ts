/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The program's export, its files noted as the piece's.
 *
 * The build aliases the live page's import of `./export-job` to this module. The program downloads an
 * export, a take, and a channel's settings alike, and the page around it holds its silences in an
 * export alone, in each of its passes.
 * @module
 */
import { runExport as runProgramExport } from '@/pages/live/export-job';
import { lies } from './files';

export * from '@/pages/live/export-job';

/** The program's own export, each file of it noted with how the piece lies in it. */
export async function runExport(...given: Parameters<typeof runProgramExport>): ReturnType<typeof runProgramExport> {
  const result = await runProgramExport(...given);
  const { passes, shape } = result.settings;
  for (const { blob } of result.files) {
    lies(blob, { passes, shape });
  }
  return result;
}
