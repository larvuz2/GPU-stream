/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the page loads only once it is asked for: the library of sounds, the moods, and the parts of
 * commands alone.
 *
 * Together they are several times the size of the page itself, which has to open before anyone can ask
 * for a sound, and most openings are to play what is there.
 * @module
 */

/**
 * Has something loaded once, the first time it is asked for.
 *
 * @param load Loads it.
 * @returns What gives it; a load that failed, as where the connection was gone, is tried again at the next asking.
 */
export function late<T>(load: () => Promise<T>): () => Promise<T> {
  let loading: Promise<T> | null = null;
  return async () => {
    loading ??= load();
    try {
      return await loading;
    } catch (failure) {
      loading = null;
      throw failure;
    }
  };
}
