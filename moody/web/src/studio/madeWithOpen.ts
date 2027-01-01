/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How a part of the page opens the settings a file was made with (`MadeWith.tsx`, which provides
 * it): the pencil beside a file, and the menu under one.
 * @module
 */
import { createContext, useContext } from 'react';
import type { Media } from '../lib/api';

/** Opens the settings view of a file; `null` outside an open project, where there is none to read. */
export const MadeWithContext = createContext<((media: Media) => void) | null>(null);

/**
 * Gives a way to open the settings of files, for a menu that offers it beside its other actions.
 *
 * @returns A function that answers a file with what opens its settings, or `null` for a file no
 *   recorded call made and outside an open project.
 */
export function useMadeWith(): (media: Media) => (() => void) | null {
  const show = useContext(MadeWithContext);
  return (media) =>
    show === null || media.made_with === undefined || media.made_with === null || media.made_with === ''
      ? null
      : () => {
          show(media);
        };
}
