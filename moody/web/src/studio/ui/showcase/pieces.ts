/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a showcase shows: pictures and clips under tabs, whatever library or project they come from.
 * @module
 */
import type { ReactNode } from 'react';
import type { ViewerItem } from '../../viewer/items';
import type { Shaped } from './rows';

/** One card's picture or clip. */
export interface Piece extends Shaped {
  /** What tells it from the others, and what picking it answers with. */
  key: string;
  /** Its name. */
  name: string;
  /** A few words under the name, or `null`. */
  line: string | null;
  /** The address of its picture, or `null` for a clip whose own frame stands in, or for words alone. */
  poster: string | null;
  /** The address of its clip, or `null` for a still picture. */
  clip: string | null;
  /** How long the clip lasts, or `null` where that is not known, or there is none. */
  seconds: number | null;
  /** The two colors its frame is painted with before its picture, or for good where that is missing. */
  tint?: readonly [string, string];
  /** What it opens as in the viewer, for a file of the person's own project, and where among its set. */
  opens?: { items: readonly ViewerItem[]; index: number };
}

/** One tab of a showcase. */
export interface ShowcaseTab {
  /** What tells it from the others. */
  id: string;
  /** Its name, which also heads its cards. */
  label: string;
  /** Its cards, in order. */
  pieces: readonly Piece[];
  /** What stands above its cards, such as a search. */
  lead?: ReactNode;
}
