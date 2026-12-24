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
  /** What tells it from the others. */
  key: string;
  /** What picking it answers with, where that is not its key: two examples of one style answer alike. */
  answer?: string;
  /** Its name. */
  name: string;
  /** A few words under the name, or `null`. */
  line: string | null;
  /** Whether those words are a sentence, which a card with no room for all of it goes without. */
  sentence?: boolean;
  /** The address of its picture, or `null` for a clip whose own frame stands in, or for words alone. */
  poster: string | null;
  /** The address of its clip, or `null` for a still picture. */
  clip: string | null;
  /** How long the clip lasts, or `null` where that is not known, or there is none. */
  seconds: number | null;
  /** A small copy of its picture, for a card that needs no more: both widths in pixels, and the picture's width over its height. */
  small?: { src: string; width: number; whole: number; aspect: number };
  /** The two colors its frame is painted with before its picture, or for good where that is missing. */
  tint?: readonly [string, string];
  /** Colors shown as a strip under its words, each as wide as its share. */
  swatches?: readonly { hex: string; share: number }[];
  /** Words after its name for assistive technology alone, where two cards share a name. */
  hint?: string;
  /** What it opens as in the viewer, for a file of the person's own project, and where among its set. */
  opens?: { items: readonly ViewerItem[]; index: number };
}

/**
 * What picking a card answers with.
 *
 * @param piece The card.
 * @returns Its answer, or its key where it has none of its own.
 */
export function answerOf(piece: Piece): string {
  return piece.answer ?? piece.key;
}

/** One tab of a showcase. */
export interface ShowcaseTab {
  /** What tells it from the others. */
  id: string;
  /** Its name, which also heads its cards. */
  label: string;
  /** Its cards, in order. */
  pieces: readonly Piece[];
  /** Cards after them, laid out in rows of their own, so none of them stands among the first. */
  rest?: readonly Piece[];
  /** What stands above its cards, such as a search. */
  lead?: ReactNode;
}
