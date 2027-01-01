/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The program's local folders, with its way of taking audio files kept at hand.
 *
 * The build aliases the live page's import of `./use-local-folders` to this module, so `addSound`
 * hands a file to the same function the Add files button does, with no dialog and no patch.
 * @module
 */
import { useLocalFolders as usePageFolders, type LocalFolders } from '@/pages/live/use-local-folders';

export * from '@/pages/live/use-local-folders';

/** The page's `addFiles` as last drawn. */
let adding: LocalFolders['addFiles'] | null = null;

/** The program's own hook, remembering its way of adding files. */
export function useLocalFolders(...surroundings: Parameters<typeof usePageFolders>): LocalFolders {
  const folders = usePageFolders(...surroundings);
  adding = folders.addFiles;
  return folders;
}

/**
 * Adds audio files to the program's local sounds.
 *
 * @param files The files.
 * @throws Error before the page has drawn.
 */
export function addLocalFiles(files: readonly File[]): void {
  if (adding === null) {
    throw new Error('The Score Room is still opening.');
  }
  adding(files);
}
