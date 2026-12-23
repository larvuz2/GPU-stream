/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Moody's style library as the tabs of a showcase: the styles a client picks from, and the kinds
 * of light and the camera moves its films show.
 *
 * The styles are of two kinds that answer different questions (`isArtStyle`), so a picker shows one
 * of them, by what it offers ({@link offersArt}), and never the other behind a tab: the art styles
 * ({@link artTabs}), for a video of filmed or animated scenes, or the drawn ones ({@link styleTabs}),
 * for one drawn in code.
 *
 * This is the showcase's only reader of the library (`styles/catalog.ts`), which is too much to
 * load for a card that shows files of its own, so it is imported by the bodies that load with it.
 * @module
 */
import {
  DRAWN_STYLES,
  exampleOf,
  explainerStyles,
  findStyleEntry,
  isArtStyle,
  labelsOf,
  mediaUrl,
  STYLE_CATALOG,
  styleTint,
  type ExampleLibrary,
  type FilterKey,
  type StyleEntry,
  type StyleScene,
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
 * An example of an art style as a card: the look on a place or on a person, with what the look is
 * under its name. The two examples of a style are two cards that answer alike, with the style.
 *
 * @param entry The style.
 * @param scene What the example shows.
 * @returns The card.
 */
export function artPiece(entry: StyleEntry, scene: StyleScene): Piece {
  const example = exampleOf(entry, scene);
  return {
    key: `${entry.id}/${scene}`,
    answer: entry.id,
    name: entry.name,
    line: entry.line,
    sentence: true,
    shape: shapeOf(example.width / example.height),
    poster: mediaUrl(example.poster),
    clip: mediaUrl(example.clip),
    seconds: example.seconds,
    tint: styleTint(entry),
  };
}

/**
 * Whether a picker offers art styles, which decides which kind of style all of its tabs hold.
 *
 * @param offered The styles the card offers.
 * @returns `true` where each of them is an art style; `false` for drawn ones, and for none.
 */
export function offersArt(offered: readonly StyleEntry[]): boolean {
  return offered.length > 0 && offered.every(isArtStyle);
}

/**
 * The tabs an art style is picked from: the ones offered, then one tab for each group of them.
 *
 * The offered ones keep the order they were given in, best first, each shown on the scene nearest
 * what the person asked for. A group's tab holds each of its styles on a person and on a place. The
 * places start halfway through the group, so the first wide cards under the people are of the other
 * looks rather than the same ones again, and the tab shows most of its group before it is unfolded.
 *
 * @param offered The styles the card offers.
 * @param scene What the offered ones are shown on.
 * @returns The tabs, the offered styles' first.
 */
export function artTabs(offered: readonly StyleEntry[], scene: StyleScene): ShowcaseTab[] {
  return [
    { id: 'for-you', label: 'For you', pieces: offered.map((entry) => artPiece(entry, scene)) },
    ...STYLE_CATALOG.art.map((group) => {
      const styles = STYLE_CATALOG.styles.filter((entry) => entry.art === group.id);
      const half = Math.ceil(styles.length / 2);
      const places = [...styles.slice(half), ...styles.slice(0, half)];
      return {
        id: group.id,
        label: group.label,
        pieces: [...styles.map((entry) => artPiece(entry, 'person')), ...places.map((entry) => artPiece(entry, 'place'))],
      };
    }),
  ];
}

/**
 * The tabs a drawn style is picked from: the ones offered, the ones that suit an explainer, every
 * style the search leaves, and one tab for each visual style, those with the most drawn styles
 * first (the catalog's own order counts the art styles too).
 *
 * The offered ones keep the order they were given in, best first, so none of them is brought
 * forward for a wide row. Under a visual style's own tab each card names its mood, since the look
 * is already the tab's name.
 *
 * @param offered The styles the card offers.
 * @param found The drawn styles the search leaves.
 * @returns The tabs, the offered styles' first.
 */
export function styleTabs(offered: readonly StyleEntry[], found: readonly StyleEntry[]): ShowcaseTab[] {
  const looks = STYLE_CATALOG.filters.visual.map((look) => ({
    look,
    styles: DRAWN_STYLES.filter((entry) => entry.visual.includes(look.id)),
  }));
  looks.sort((one, other) => other.styles.length - one.styles.length || one.look.label.localeCompare(other.look.label, 'en'));
  return [
    { id: 'for-you', label: 'For you', pieces: offered.map((entry) => ({ ...pieceOf(entry, 'visual'), broad: false })) },
    { id: 'explainers', label: 'Explainers', pieces: explainerStyles(DRAWN_STYLES).map((entry) => pieceOf(entry, 'visual')) },
    { id: 'all', label: 'All', pieces: found.map((entry) => pieceOf(entry, 'visual')) },
    ...looks.map(({ look, styles }) => ({ id: look.id, label: look.label, pieces: styles.map((entry) => pieceOf(entry, 'mood')) })),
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
