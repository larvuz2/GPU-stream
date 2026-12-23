/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Moody's style library as the tabs of a showcase: the styles a client picks from, and the kinds
 * of light and the camera moves its films show.
 *
 * This is the showcase's only reader of the library (`styles/catalog.ts`), which is too much to
 * load for a card that shows files of its own, so it is imported by the bodies that load with it.
 * @module
 */
import {
  explainerStyles,
  findStyleEntry,
  labelsOf,
  mediaUrl,
  STYLE_CATALOG,
  styleTint,
  type ExampleLibrary,
  type FilterKey,
  type StyleEntry,
} from '../../../styles/catalog';
import type { Piece, ShowcaseTab } from './pieces';
import { shapeOf } from './rows';

/** The looks that fill an ultra-wide row best: a whole scene rather than one thing on a clear ground. */
const BROAD_LOOKS: ReadonlySet<string> = new Set(['cinematic', 'naturalistic']);

/**
 * A style as a card of a showcase.
 *
 * @param entry The style.
 * @param tagged Which of its tags stands under its name.
 * @returns The card.
 */
function pieceOf(entry: StyleEntry, tagged: FilterKey): Piece {
  return {
    key: entry.id,
    name: entry.name,
    line: labelsOf(entry, tagged)[0] ?? null,
    shape: shapeOf(entry.width / entry.height),
    broad: entry.visual.some((look) => BROAD_LOOKS.has(look)),
    poster: mediaUrl(entry.poster),
    clip: mediaUrl(entry.clip),
    seconds: entry.seconds,
    tint: styleTint(entry),
  };
}

/**
 * The tabs a style is picked from: the ones offered, the ones that suit an explainer, every style
 * the search leaves, and one tab for each visual style.
 *
 * The offered ones keep the order they were given in, best first, so none of them is brought
 * forward for a wide row. Under a visual style's own tab each card names its mood, since the look
 * is already the tab's name.
 *
 * @param offered The styles the card offers.
 * @param found The styles the search leaves of the whole library.
 * @returns The tabs, the offered styles' first.
 */
export function styleTabs(offered: readonly StyleEntry[], found: readonly StyleEntry[]): ShowcaseTab[] {
  const { styles, filters } = STYLE_CATALOG;
  return [
    { id: 'for-you', label: 'For you', pieces: offered.map((entry) => ({ ...pieceOf(entry, 'visual'), broad: false })) },
    { id: 'explainers', label: 'Explainers', pieces: explainerStyles(styles).map((entry) => pieceOf(entry, 'visual')) },
    { id: 'all', label: 'All', pieces: found.map((entry) => pieceOf(entry, 'visual')) },
    ...filters.visual.map((look) => ({
      id: look.id,
      label: look.label,
      pieces: styles.filter((entry) => entry.visual.includes(look.id)).map((entry) => pieceOf(entry, 'mood')),
    })),
  ];
}

/**
 * The tabs of an example library: every kind side by side, each with the film that shows it best,
 * then a tab for each kind with the rest of its films.
 *
 * A kind's card answers with the kind's identifier, and a film behind a kind's tab with the kind's
 * and its own, `backlit/cf-614`, so the agent knows both the light and the film it was seen in.
 *
 * @param library The library.
 * @returns The tabs, the one of every kind first.
 */
export function exampleTabs(library: ExampleLibrary): ShowcaseTab[] {
  const kinds = STYLE_CATALOG.libraries[library].map((kind) => ({
    ...kind,
    films: kind.styles.flatMap((id) => findStyleEntry(id) ?? []),
  }));
  return [
    {
      id: 'all',
      label: 'All',
      pieces: kinds.flatMap((kind) =>
        kind.films.slice(0, 1).map((film) => ({ ...pieceOf(film, 'visual'), key: kind.id, name: kind.label, line: kind.line })),
      ),
    },
    ...kinds.map((kind) => ({
      id: kind.id,
      label: kind.label,
      pieces: kind.films.map((film) => ({ ...pieceOf(film, 'visual'), key: `${kind.id}/${film.id}` })),
    })),
  ];
}
