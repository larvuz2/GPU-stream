/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the site says a free account gets, read from the catalog's `free` entry, so a changed number
 * changes every page that says it. A part the catalog switches off (0) is left out of every
 * sentence.
 * @module
 */
import { catalog } from '../../lib/catalog';

const { clips, clip_seconds: seconds, clip_resolution: resolution, engine_minutes: minutes } = catalog.free;

/** The free videos, as a phrase, or `''` for none. */
const CLIPS =
  clips <= 0
    ? ''
    : `${clips === 1 ? 'one short video' : `${clips} short videos`} with sound, up to ${seconds} seconds at ${resolution}`;

/** The free minutes of a live Blender window, as a phrase, or `''` for none. */
const WINDOW = (minutes.blender ?? 0) > 0 ? `${minutes.blender ?? 0} minutes in a live Blender window` : '';

/** Both free parts, as a phrase, or `''` where the catalog switches both off. */
const PARTS = [CLIPS, WINDOW].filter((part) => part !== '').join(', and ');

/** That the free credits also cover the free video and Blender minutes; `''` with neither. */
export const FREE_COVER = PARTS === '' ? '' : `The free credits also cover ${PARTS}.`;

/** What the free credits make, as a phrase. */
export const FREE_MAKES = clips <= 0 ? 'pictures' : `pictures and ${clips === 1 ? 'one short video' : `${clips} short videos`}`;

/** What the free credits make first, as a phrase. */
export const FREE_FIRST = `first ${FREE_MAKES}`;

/** What the free credits are for, after a sentence that names them, where there is room for one line. */
export const FREE_START =
  clips <= 0
    ? `They cover your ${FREE_FIRST}; video comes with a plan.`
    : `They cover your ${FREE_FIRST} with sound; more video comes with a plan.`;

/** How Blender work is made without a machine, which any account has. */
export const AGENT_BLENDER =
  'The agent has Blender on its own computer: it makes and renders 3D work there and gives you the .blend file and pictures, with no machine for you to start.';

/** What a free account gets of video. */
export const FREE_VIDEO =
  CLIPS === ''
    ? 'Video comes with a plan or added credits.'
    : `A free account makes ${CLIPS}; more video comes with a plan or added credits.`;

/** What a free account gets of a live Blender machine. */
export const FREE_MACHINE =
  WINDOW === ''
    ? 'A live machine comes with a plan or added credits.'
    : `A free account gets ${WINDOW}; more machine time comes with a plan or added credits.`;

/** What needs a plan or added credits, for a page that names apps besides Blender. */
export const BEYOND_FREE = `More video, and machine time${WINDOW === '' ? '' : ` beyond the free Blender minutes`}, come with a plan or added credits.`;
