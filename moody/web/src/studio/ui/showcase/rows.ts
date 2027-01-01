/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How a showcase is laid out: which cards share a row, how tall each row is, and where the
 * showcase is folded.
 *
 * Every row holds cards of one shape, and the shapes take turns: a row of vertical cards, a row of
 * horizontal ones, an ultra-wide one, and again. A card keeps its own shape, so a shape with no
 * cards left loses its turn and the others go on. Where the showcase borrows ({@link Layout.borrow}),
 * a horizontal card stands in for the ultra-wide ones it has none of, cropped to it; a showcase of
 * someone's own files does not, since the crop would cut what they made.
 *
 * A row is filled wherever there is something to fill it with. The last horizontal cards share the
 * whole width between them, and one left alone takes it as an ultra-wide card where the showcase
 * borrows. The last vertical cards keep their size, since two of them across the whole width would
 * be taller than the view: a showcase that borrows fills the places beside them with the next
 * horizontal cards, cropped upright, and any other leaves them at the left.
 *
 * A showcase of a few cards, the best first ({@link Layout.few}), is seen as a whole, so the first
 * card leads it and no row is short. Its first horizontal card has an ultra-wide row to itself.
 * Where three to a row leave each card the width its line of words needs, the others follow in full
 * rows of two or three, so all of them show at once; in a narrower showcase they go two by two, with
 * ultra-wide ones between. Its vertical cards are shared out so that each row is full
 * ({@link sharesOf}): rows of one more rather than a last one with a hole, and five of them as a
 * first card two cards tall beside the other four.
 *
 * A showcase opens folded: as many whole rows as fit its height, then the top of the next one
 * under a fade ({@link fold}). Unfolded it shows whole pages of rows, each still ending on that
 * glimpse of the next while there is one. A row is therefore either wholly in view or wholly
 * under the fade, which is what lets the page keep the keyboard out of the second kind.
 *
 * All of it is arithmetic on the showcase's width, so it runs without a page.
 * @module
 */

/** The shape of a card. */
export type Shape = 'vertical' | 'horizontal' | 'ultrawide';

/** How a showcase frames its cards: each in its own shape, or all of them in one. */
export type Framing = 'mixed' | Shape;

/** What the layout reads of a card. */
export interface Shaped {
  /** Its own shape. */
  shape: Shape;
  /** Whether it is worth the width of an ultra-wide row, which borrows such cards first. */
  broad?: boolean;
}

/** One row of cards. */
export interface Row<T> {
  /** The shape every card of it is framed in. */
  shape: Shape;
  /** How many cards share its width, which is more than it holds where it keeps their size. */
  across: number;
  /** Whether its first card stands two cards tall and wide, with the others beside it two by two. */
  tall: boolean;
  /** Its cards. */
  pieces: readonly T[];
}

/** How rows are filled. */
export interface Layout {
  /** The showcase's width in pixels. */
  width: number;
  /** How its cards are framed. */
  framing: Framing;
  /** Whether a horizontal card may stand in for an ultra-wide one, or beside the last vertical ones. */
  borrow: boolean;
  /** Whether the cards are few and come best first, so the first one leads and every row is full. */
  few?: boolean;
}

/** Each shape as width over height. */
export const RATIOS: Readonly<Record<Shape, number>> = { vertical: 9 / 16, horizontal: 16 / 9, ultrawide: 21 / 9 };

/** The space between two cards, in pixels, which the stylesheet reads as `--sc-gap`. */
export const GAP = 10;

/** The order the shapes take turns in, and the one of a showcase of a few cards, whose first horizontal card is the wide one. */
const TURNS: readonly Shape[] = ['vertical', 'horizontal', 'ultrawide'];
const FEW_TURNS: readonly Shape[] = ['vertical', 'ultrawide', 'horizontal'];

/** The least width of a vertical card where three share a row; narrower, two do. */
const LEAST_VERTICAL = 112;
/** The least width of a horizontal card where two share a row; narrower, each has its own. */
const LEAST_HORIZONTAL = 136;
/** The least width of a horizontal card with a line of words under its name, which the stylesheet hides up to `12rem` inside its borders. */
const LEAST_WORDED = 195;
/** The widths from which a row holds more: four vertical and three horizontal cards, then five vertical ones. */
const ROOMY = 704;
const VAST = 960;

/** How many of the cards still waiting an ultra-wide row looks through for a broad one, so none is carried far from its place. */
const REACH = 8;

/** How many more rows each press shows: three turns of the three shapes. */
export const PAGE_ROWS = 9;

/** The tallest a folded showcase is, in pixels, and the width under which it is the shorter one. */
const FOLDED = 560;
const FOLDED_NARROW = 432;
const NARROW = 432;
/** How far past its height a showcase may run before it is folded: less than this is not worth a press. */
const SLACK = 88;
/** The least and the most of the next row that shows under the fade, in pixels and as a part of its height. */
const LEAST_GLIMPSE = 72;
const MOST_GLIMPSE = 0.62;

/**
 * The shape a picture or a clip has.
 *
 * @param aspect Its width over its height.
 * @returns Ultra-wide from two to one, vertical where it is taller than wide, else horizontal.
 */
export function shapeOf(aspect: number): Shape {
  return aspect >= 2 ? 'ultrawide' : aspect < 1 ? 'vertical' : 'horizontal';
}

/**
 * How many cards of a shape share a row.
 *
 * @param shape The shape.
 * @param width The showcase's width in pixels.
 * @returns The number.
 */
export function across(shape: Shape, width: number): number {
  if (shape === 'ultrawide') {
    return 1;
  }
  if (shape === 'horizontal') {
    return width >= ROOMY ? 3 : (width - GAP) / 2 >= LEAST_HORIZONTAL ? 2 : 1;
  }
  return width >= VAST ? 5 : width >= ROOMY ? 4 : (width - 2 * GAP) / 3 >= LEAST_VERTICAL ? 3 : 2;
}

/** The most horizontal cards that share a row of a few. */
const FEW_ACROSS = 3;
/** How many vertical cards make a row whose first one is two cards tall, and how many share its width. */
const TALL = 5;
const TALL_ACROSS = 4;

/**
 * Shares cards out among as few rows as hold them, as evenly as they go, those with fewer cards first.
 *
 * @param count How many cards there are.
 * @param most The most a row holds.
 * @returns How many each row holds.
 */
function evenly(count: number, most: number): number[] {
  const rows = Math.ceil(count / most);
  return Array.from({ length: rows }, (_, row) => Math.floor((count + row) / rows));
}

/**
 * Shares vertical cards out among rows that are all full, which are what a few of them are laid
 * out in.
 *
 * A row holds the usual number, or one more, which makes its cards a little smaller; the rows with
 * fewer, larger cards come first. Where three to a row is usual, five cards are neither, and make
 * one row of their own: a card two cards tall beside four.
 *
 * @param count How many cards there are.
 * @param usual How many share a row.
 * @returns How many each row has room for. Only fewer cards than one row holds leave room over.
 */
function sharesOf(count: number, usual: number): number[] {
  if (count < usual || count % usual === 0) {
    return Array.from({ length: Math.ceil(count / usual) }, () => usual);
  }
  if (count === TALL && usual === TALL_ACROSS - 1) {
    return [TALL];
  }
  return evenly(count, usual + 1);
}

/**
 * Lays cards out in rows.
 *
 * @param pieces The cards, in their order, which they keep but for the turns their shapes take.
 * @param layout How the rows are filled.
 * @returns The rows, every card in exactly one.
 */
export function rowsOf<T extends Shaped>(pieces: readonly T[], { width, framing, borrow, few = false }: Layout): Row<T>[] {
  const waiting: Record<Shape, T[]> = { vertical: [], horizontal: [], ultrawide: [] };
  for (const piece of pieces) {
    waiting[framing === 'mixed' ? piece.shape : framing].push(piece);
  }
  const rows: Row<T>[] = [];
  const turns = few ? FEW_TURNS : TURNS;
  const shares = few ? sharesOf(waiting.vertical.length, across('vertical', width)) : null;
  const worded = few && framing === 'mixed' && borrow && (width - (FEW_ACROSS - 1) * GAP) / FEW_ACROSS >= LEAST_WORDED;
  let wide: number[] | null = null;
  let led = false;
  let left = pieces.length;
  for (let turn = 0; left > 0; turn += 1) {
    const shape = turns[turn % turns.length] ?? 'horizontal';
    const usual = across(shape, width);
    if (worded && led && shape === 'horizontal') {
      wide ??= evenly(waiting.horizontal.length, FEW_ACROSS);
    }
    const planned = shape === 'vertical' ? shares : shape === 'horizontal' ? wide : null;
    const most = planned === null ? usual : (planned.shift() ?? 0);
    const row = waiting[shape].splice(0, most);
    if (framing === 'mixed' && borrow) {
      // The last few that fill a row of their own are left to it, or one of them would stand alone after the wide one.
      const kept = few && ((worded && led) || waiting.horizontal.length === across('horizontal', width));
      if (shape === 'ultrawide' && row.length === 0 && !kept) {
        const broad = waiting.horizontal.slice(0, REACH).findIndex((piece) => piece.broad === true);
        row.push(...waiting.horizontal.splice(Math.max(0, broad), 1));
      } else if (shape === 'vertical' && row.length > 0) {
        row.push(...waiting.horizontal.splice(0, most - row.length));
      }
    }
    if (row.length > 0) {
      led ||= shape === 'ultrawide';
      const alone = shape === 'horizontal' && row.length === 1 && framing === 'mixed' && borrow;
      const tall = shape === 'vertical' && most > usual + 1;
      rows.push({
        shape: alone ? 'ultrawide' : shape,
        across: tall ? TALL_ACROSS : shape === 'vertical' ? most : row.length,
        tall,
        pieces: row,
      });
      left -= row.length;
    }
  }
  return rows;
}

/**
 * How wide a row makes a card.
 *
 * @param row The row, or what it is laid out by.
 * @param place The card's place in it.
 * @param width The showcase's width in pixels.
 * @returns The width in pixels.
 */
export function cardWidth(row: Pick<Row<unknown>, 'across' | 'tall'>, place: number, width: number): number {
  const card = (width - GAP * (row.across - 1)) / row.across;
  return row.tall && place === 0 ? 2 * card + GAP : card;
}

/**
 * How tall a row is.
 *
 * @param row The row.
 * @param width The showcase's width in pixels.
 * @returns The height in pixels.
 */
export function heightOf(row: Row<unknown>, width: number): number {
  const card = cardWidth({ across: row.across, tall: false }, 0, width) / RATIOS[row.shape];
  return row.tall ? 2 * card + GAP : card;
}

/** Where a showcase is cut. */
export interface Fold {
  /** How many rows are wholly in view. */
  whole: number;
  /** How much of the row after them shows under the fade, in pixels; `0` where there is none. */
  glimpse: number;
}

/**
 * Where a showcase is cut: after as many whole rows as its height or its pages allow, at least one,
 * and part of the way into the next.
 *
 * @param rows The rows.
 * @param width The showcase's width in pixels.
 * @param pages How many pages were asked for; `0` for a showcase as it opens.
 * @param tallest The most height the screen leaves it as it opens, in pixels, where that is less.
 * @returns Where it is cut, which is after the last row where everything shows.
 */
export function fold(rows: readonly Row<unknown>[], width: number, pages: number, tallest = Infinity): Fold {
  const heights = rows.map((row) => heightOf(row, width));
  const limit = Math.min(width < NARROW ? FOLDED_NARROW : FOLDED, tallest);
  let whole = pages * PAGE_ROWS;
  if (pages === 0) {
    const total = heights.reduce((sum, height) => sum + height + GAP, -GAP);
    if (total <= limit + SLACK) {
      return { whole: rows.length, glimpse: 0 };
    }
    let used = heights[0] ?? 0;
    whole = 1;
    for (const height of heights.slice(1)) {
      used += GAP + height;
      if (used + GAP + LEAST_GLIMPSE > limit) {
        break;
      }
      whole += 1;
    }
  }
  const next = heights[whole];
  if (next === undefined) {
    return { whole: rows.length, glimpse: 0 };
  }
  const used = heights.slice(0, whole).reduce((sum, height) => sum + height + GAP, 0);
  const room = pages === 0 ? limit - used : next;
  return { whole, glimpse: Math.round(Math.max(LEAST_GLIMPSE, Math.min(room, next * MOST_GLIMPSE))) };
}
