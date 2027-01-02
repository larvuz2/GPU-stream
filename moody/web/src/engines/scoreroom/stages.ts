/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The site's own creations for the stage: each one HTML file in `stages/` that draws with plain
 * WebGL, canvas, SVG, or CSS and moves by the music kit alone, so it runs wherever it is taken.
 * They are read as text when one is asked for.
 * @module
 */
import { isString } from '../../lib/narrow';
import type { Template } from './stage';

const PAGES = import.meta.glob('./stages/*.html', { query: '?raw', import: 'default' });

/**
 * Describes one of them.
 *
 * @param id Its file's name.
 * @param name What a person would call it.
 * @param line What it is and suits.
 * @returns It.
 */
function template(id: string, name: string, line: string): Template {
  return {
    id,
    name,
    line,
    read: async () => {
      const text = await PAGES[`./stages/${id}.html`]?.();
      if (!isString(text)) {
        throw new Error(`${name} could not be loaded.`);
      }
      return text;
    },
  };
}

/** The creations, in the order they are offered. */
export const TEMPLATES: readonly Template[] = [
  template('silk', 'Silk', 'Slow folds of light in the dark: a bed under a voice, ambient music'),
  template('swarm', 'Swarm', 'Thousands of grains that breathe with the bass and scatter on a hit'),
  template('words', 'Words', 'Your words, each letter carried by the music: a title, a lyric, a launch'),
  template('terrain', 'Terrain', 'The music as a landscape of lines, each moment a ridge that drifts away'),
  template('product', 'Product light', 'An object in a dark studio, its lights moved by the music'),
  template('echo', 'Image echo', 'Your picture, rippling and echoing with the sound'),
  template('strand', 'Strand', 'Over a film: a title and strands of light across its lower part, with no ground of their own; they flare white, or in the film’s color by values hue (degrees) and color (0 to 1)'),
];
