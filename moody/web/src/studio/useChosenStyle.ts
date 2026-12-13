/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Reads a style chosen from the style library for the first question a project of it opens on
 * (`StyleQuestion.tsx`).
 *
 * The library (`styles/catalog.ts`) is loaded only where a style was chosen, so the studio's own
 * code does not carry every style.
 * @module
 */
import { useEffect, useState } from 'react';

/** A style looked up in the style library, with the addresses its poster is shown from. */
export interface ChosenStyle {
  /** The style's name, or `null` where the catalog does not list the one named. */
  name: string | null;
  /** Its one-line description, or the empty string. */
  line: string;
  /** Its poster's address, or `null`. */
  poster: string | null;
  /** Its poster as a CSS image, for the backdrop a tall poster sits on, or `null`. */
  backdrop: string | null;
  /** The poster's width in pixels. */
  width: number;
  /** Its height in pixels. */
  height: number;
}

/** What is shown where the library could not be read or does not list the style: the question alone. */
const UNKNOWN: ChosenStyle = { name: null, line: '', poster: null, backdrop: null, width: 16, height: 9 };

/**
 * Looks a style up in the style library, loading the library only when a style is named.
 *
 * @param id The style's identifier, or `undefined` (or the empty string) for none.
 * @returns The style once the library is read, or `undefined` until then and where none is named.
 */
export function useChosenStyle(id: string | undefined): ChosenStyle | undefined {
  const [chosen, setChosen] = useState<{ id: string; style: ChosenStyle } | undefined>(undefined);
  const wanted = id === undefined || id === '' ? undefined : id;
  useEffect(() => {
    if (wanted === undefined) {
      return undefined;
    }
    let current = true;
    import('../styles/catalog')
      .then((library) => {
        const entry = library.findStyleEntry(wanted);
        if (current) {
          setChosen({
            id: wanted,
            style:
              entry === undefined
                ? UNKNOWN
                : {
                    name: entry.name,
                    line: entry.line,
                    poster: library.mediaUrl(entry.poster),
                    backdrop: library.mediaImage(entry.poster),
                    width: entry.width,
                    height: entry.height,
                  },
          });
        }
      })
      .catch(() => {
        // The library could not be loaded: the question is asked without the style shown.
        if (current) {
          setChosen({ id: wanted, style: UNKNOWN });
        }
      });
    return () => {
      current = false;
    };
  }, [wanted]);
  return chosen !== undefined && chosen.id === wanted ? chosen.style : undefined;
}
