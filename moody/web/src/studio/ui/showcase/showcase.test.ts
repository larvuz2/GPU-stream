/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of how a showcase is laid out (`rows.ts`), of which clips it plays (`stage.ts`), and of
 * the tabs the style library gives it (`libraryTabs.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: a row that mixes shapes or leaves a hole, a
 * card that is in no row or in two, a file of the person's own cropped to fill a wide row, a fold
 * that hides everything or cuts a row it counts as in view, more clips at once than a page can
 * decode, a tab with no cards, and a picker that mixes art styles with drawn ones. The package has no test runner, so the file runs as a bundle,
 * with the build's settings, which the library reads its storage's address from, left empty:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/ui/showcase/showcase.test.ts --file /tmp/showcase-test.mjs --platform node --transform.define 'import.meta.env:{}'
 * node /tmp/showcase-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import {
  DRAWN_STYLES,
  exampleOf,
  explainerStyles,
  findStyleEntry,
  isArtStyle,
  lookOf,
  searchStyles,
  STYLE_CATALOG,
  styleKind,
  type StyleEntry,
} from '../../../styles/catalog';
import { artTabs, exampleTabs, offersArt, styleTabs } from './libraryTabs';
import { answerOf } from './pieces';
import { across, cardWidth, fold, GAP, heightOf, PAGE_ROWS, rowsOf, shapeOf, type Layout, type Row, type Shape, type Shaped } from './rows';
import { castOf, MOST_PLAYING } from './stage';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check; it throws where the behavior does not hold.
 */
function check(name: string, body: () => void): void {
  body();
  passed.push(name);
}

/**
 * Fails a check unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function expect(condition: boolean, message: string): asserts condition {
  if (!condition) {
    throw new Error(message);
  }
}

/** A card of a check: its shape, and the name it is told by. */
interface Named extends Shaped {
  name: string;
}

/**
 * Cards of the given shapes, told by a letter of their shape and their place in it (`v0`, `h1`).
 *
 * @param counts How many of each shape.
 * @returns The cards.
 */
function cards(counts: Partial<Record<Shape, number>>): Named[] {
  const shapes: readonly Shape[] = ['vertical', 'horizontal', 'ultrawide'];
  return shapes.flatMap((shape) =>
    Array.from({ length: counts[shape] ?? 0 }, (_, index) => ({ shape, name: `${shape.charAt(0)}${index}` })),
  );
}

/**
 * Writes rows down shortly, such as `vertical:v0 v1 v2 | ultrawide:h0`.
 *
 * @param rows The rows.
 * @returns The text.
 */
function written(rows: readonly Row<Named>[]): string {
  return rows.map((row) => `${row.shape}:${row.pieces.map((piece) => piece.name).join(' ')}`).join(' | ');
}

/** The inside of a card in the conversation's column on a desktop screen, and on a phone. */
const DESK: Layout = { width: 516, framing: 'mixed', borrow: true };
const PHONE: Layout = { width: 300, framing: 'mixed', borrow: true };

check('a row holds one shape, and the shapes take turns', () => {
  expect(
    written(rowsOf(cards({ vertical: 6, horizontal: 6 }), DESK)) ===
      'vertical:v0 v1 v2 | horizontal:h0 h1 | ultrawide:h2 | vertical:v3 v4 v5 | horizontal:h3 h4 | ultrawide:h5',
    'three vertical, two horizontal, and one ultra-wide, twice',
  );
  expect(
    written(rowsOf(cards({ horizontal: 6 }), DESK)) === 'horizontal:h0 h1 | ultrawide:h2 | horizontal:h3 h4 | ultrawide:h5',
    'with no vertical cards the other two go on',
  );
});

check('every card is in exactly one row, whatever the shapes, the width, and the framing', () => {
  for (const width of [220, 300, 516, 760, 1000]) {
    for (const framing of ['mixed', 'vertical', 'horizontal', 'ultrawide'] as const) {
      for (const borrow of [true, false]) {
        for (let count = 0; count < 9; count += 1) {
          const given = cards({ vertical: count % 4, horizontal: count, ultrawide: count % 3 });
          const best = rowsOf(given, { width, framing, borrow, few: true }).flatMap((row) => row.pieces.map((piece) => piece.name));
          expect(best.length === given.length && new Set(best).size === given.length, `a few, ${width} ${framing} ${count}`);
          const rows = rowsOf(given, { width, framing, borrow });
          const laid = rows.flatMap((row) => row.pieces.map((piece) => piece.name));
          expect(laid.length === given.length && new Set(laid).size === given.length, `${width} ${framing} ${count}`);
          expect(
            rows.every((row) => row.pieces.length <= across(row.shape, width) && (framing === 'mixed' || row.shape === framing)),
            `rows of ${framing} at ${width} are full at most`,
          );
        }
      }
    }
  }
});

check('no row shows a hole while there is a card to fill it', () => {
  const lone = rowsOf(cards({ horizontal: 4 }), DESK);
  expect(written(lone) === 'horizontal:h0 h1 | ultrawide:h2 | ultrawide:h3', 'a horizontal card left alone takes the width');
  expect(
    written(rowsOf(cards({ vertical: 1, horizontal: 5 }), DESK)) === 'vertical:v0 h0 h1 | horizontal:h2 h3 | ultrawide:h4',
    'the next horizontal cards stand upright beside a lone vertical one',
  );
  const pair = rowsOf(cards({ vertical: 5 }), DESK).at(-1);
  expect(pair?.across === 3 && pair.pieces.length === 2, 'with nothing to fill it, two vertical cards keep their size');
});

check('an ultra-wide row takes a broad card that is near, and carries none from far away', () => {
  const near = cards({ horizontal: 6 }).map((card, index) => ({ ...card, broad: index === 4 }));
  expect(written(rowsOf(near, DESK)).startsWith('horizontal:h0 h1 | ultrawide:h4'), 'the broad one two places on is taken');
  const far = cards({ horizontal: 20 }).map((card, index) => ({ ...card, broad: index === 18 }));
  expect(written(rowsOf(far, DESK)).startsWith('horizontal:h0 h1 | ultrawide:h2'), 'one far on stays there');
});

check('a file of the person’s own is not cropped to a wide row', () => {
  const rows = rowsOf(cards({ vertical: 1, horizontal: 3 }), { ...DESK, borrow: false });
  expect(written(rows) === 'vertical:v0 | horizontal:h0 h1 | horizontal:h2', 'horizontal files stay horizontal');
});

/** The insides of a card the pickers are shown at, from a wide column to a small phone. */
const PICKER_WIDTHS: readonly number[] = [609, 485, 353, 287, 257];

check('a few cards lie in full rows at every width, the first one leading', () => {
  for (const width of PICKER_WIDTHS) {
    for (const shape of ['vertical', 'horizontal'] as const) {
      for (let count = 5; count <= 8; count += 1) {
        const given = cards({ [shape]: count });
        const rows = rowsOf(given, { width, framing: 'mixed', borrow: true, few: true });
        const told = `${count} ${shape} at ${width}: ${written(rows)}`;
        expect(rows.flatMap((row) => row.pieces).length === count, `every card is laid once, ${told}`);
        expect(rows.every((row) => row.pieces.length === (row.tall ? 5 : row.across)), `no row has a hole, ${told}`);
        expect(rows.every((row) => row.shape === 'ultrawide' || row.pieces.length > 1), `no card is alone but a wide one, ${told}`);
        expect(rows[0]?.pieces[0]?.name === given[0]?.name, `the first card leads, ${told}`);
        const second = rows.flatMap((row) => row.pieces)[1];
        expect(second?.name === given[1]?.name, `the second follows it, ${told}`);
      }
    }
  }
});

check('a few horizontal cards open on a wide one and go three to a row only where their words fit', () => {
  const few = (count: number, width: number): string =>
    written(rowsOf(cards({ horizontal: count }), { width, framing: 'mixed', borrow: true, few: true }));
  expect(few(6, 609) === 'ultrawide:h0 | horizontal:h1 h2 | horizontal:h3 h4 h5', 'six in a wide column');
  expect(few(7, 609) === 'ultrawide:h0 | horizontal:h1 h2 h3 | horizontal:h4 h5 h6', 'seven in a wide column');
  expect(few(6, 485) === 'ultrawide:h0 | horizontal:h1 h2 | ultrawide:h3 | horizontal:h4 h5', 'six in a narrower one');
  expect(few(5, 287) === 'ultrawide:h0 | horizontal:h1 h2 | horizontal:h3 h4', 'five on a phone leave none alone');
  const six = rowsOf(cards({ horizontal: 6 }), { width: 609, framing: 'mixed', borrow: true, few: true });
  expect(fold(six, 609, 0).glimpse === 0, 'all six show without a press');
});

check('five vertical cards make a tall first card beside the other four', () => {
  const [row, ...rest] = rowsOf(cards({ vertical: 5 }), { width: 609, framing: 'mixed', borrow: true, few: true });
  expect(row !== undefined && row.tall && row.across === 4 && row.pieces.length === 5 && rest.length === 0, 'one row of five');
  const card = (609 - 3 * GAP) / 4 / (9 / 16);
  expect(Math.abs(heightOf(row, 609) - (2 * card + GAP)) < 0.01, 'as tall as two cards and the gap between them');
});

check('the cards of a row fill its width, the first of a tall row counting for two', () => {
  for (const width of [480, 900]) {
    const uprights = Array.from({ length: 5 }, (): Shaped => ({ shape: 'vertical' }));
    for (const row of rowsOf(uprights, { width, framing: 'mixed', borrow: true, few: true })) {
      const beside = Array.from({ length: row.across - (row.tall ? 2 : 1) }, () => cardWidth(row, 1, width));
      const filled = beside.reduce((sum, card) => sum + GAP + card, cardWidth(row, 0, width));
      expect(Math.abs(filled - width) < 0.01, `a row of ${String(row.across)} at ${String(width)} is filled`);
    }
  }
});

check('a narrow card holds fewer, a wide one more', () => {
  expect(across('vertical', 300) === 2 && across('vertical', 370) === 3 && across('horizontal', 300) === 2, 'on a phone');
  expect(across('horizontal', 240) === 1, 'a very narrow card has one horizontal to a row');
  expect(across('vertical', 760) === 4 && across('horizontal', 760) === 3 && across('vertical', 1000) === 5, 'in a wide one');
});

check('a shape is told from its proportions', () => {
  expect(shapeOf(9 / 16) === 'vertical' && shapeOf(4 / 5) === 'vertical', 'taller than wide is vertical');
  expect(shapeOf(1) === 'horizontal' && shapeOf(16 / 9) === 'horizontal', 'a square and a wide one are horizontal');
  expect(shapeOf(21 / 9) === 'ultrawide', 'from two to one is ultra-wide');
});

check('a showcase opens folded after whole rows, with a glimpse of the next', () => {
  for (const { width, most } of [
    { width: DESK.width, most: 640 },
    { width: PHONE.width, most: 520 },
  ]) {
    const rows = rowsOf(cards({ vertical: 9, horizontal: 40 }), { ...DESK, width });
    const { whole, glimpse } = fold(rows, width, 0);
    const next = rows[whole];
    expect(whole >= 1 && next !== undefined && glimpse > 0 && glimpse < heightOf(next, width), `a whole row and a part at ${width}`);
    const tall = rows.slice(0, whole).reduce((sum, row) => sum + heightOf(row, width) + GAP, glimpse);
    expect(tall <= most, `folded at ${width} it is ${tall} tall`);
  }
});

check('each press shows a page more, and the fade goes when everything shows', () => {
  const rows = rowsOf(cards({ vertical: 9, horizontal: 40 }), DESK);
  expect(fold(rows, DESK.width, 1).whole === PAGE_ROWS && fold(rows, DESK.width, 1).glimpse > 0, 'the first page, with more under it');
  const all = fold(rows, DESK.width, 9);
  expect(all.whole === rows.length && all.glimpse === 0, 'every row, and no fade');
  const few = rowsOf(cards({ vertical: 3 }), DESK);
  expect(fold(few, DESK.width, 0).glimpse === 0, 'what fits is not folded');
});

check('the clips nearest the middle play, a few at a time, and the held one before them', () => {
  const inView = Array.from({ length: 9 }, (_, index) => ({ seen: 1, distance: index * 100, held: false }));
  const nearest = [...castOf(inView, true)].sort();
  expect(nearest.length === MOST_PLAYING && nearest.every((at, index) => at === index), 'the nearest ones, and no more');
  const rested = inView.map((card, index) => ({ ...card, held: index === 8 }));
  const cast = castOf(rested, true);
  expect(cast.size === MOST_PLAYING && cast.has(8) && cast.has(0), 'the one the person rests on takes a place');
  const half = [{ seen: 0.3, distance: 0, held: false }, { seen: 0, distance: 0, held: true }];
  expect(castOf(half, true).size === 0, 'nothing plays that is mostly or wholly out of view');
  expect([...castOf(rested, false)].join() === '8', 'where clips do not start by themselves, the held one alone');
});

/**
 * Looks styles up.
 *
 * @param ids Their identifiers.
 * @returns The styles, in that order.
 */
function stylesOf(...ids: string[]): StyleEntry[] {
  return ids.flatMap((id) => findStyleEntry(id) ?? []);
}

check('a picker of art styles shows the offered ones, then each group of them, and nothing drawn', () => {
  const offered = stylesOf('mf-hyperreal', 'mf-3d', 'mf-cinematic', 'mf-anime', 'mf-watercolor', 'mf-clay');
  expect(offersArt(offered), 'they are art styles');
  const tabs = artTabs(offered, 'place');
  expect(tabs.map((tab) => tab.label).join() === 'For you,Realistic,Animated,Painted,Handmade', 'the tabs');
  expect(tabs[0]?.pieces.map(answerOf).join() === offered.map((entry) => entry.id).join(), 'the offered ones in the order given');
  for (const tab of tabs) {
    for (const piece of tab.pieces) {
      const entry = findStyleEntry(answerOf(piece));
      expect(entry !== undefined && isArtStyle(entry) && piece.line === entry.line, `${piece.key} is an art style, told by its line`);
    }
  }
});

check('the offered art styles are shown on the scene asked for', () => {
  const offered = stylesOf('mf-hyperreal', 'mf-noir');
  for (const [scene, shape] of [
    ['place', 'horizontal'],
    ['person', 'vertical'],
  ] as const) {
    const pieces = artTabs(offered, scene)[0]?.pieces ?? [];
    expect(pieces.length === 2 && pieces.every((piece) => piece.shape === shape), `${scene} is ${shape}`);
    expect(pieces.every((piece, at) => piece.key === `${offered[at]?.id}/${scene}`), `${scene} is the example's`);
  }
});

check('a group’s tab shows each of its styles on a person and on a place, two cards with one answer', () => {
  const [, ...groups] = artTabs([], 'place');
  expect(groups.length === STYLE_CATALOG.art.length, 'a tab for every group');
  for (const [at, tab] of groups.entries()) {
    const styles = STYLE_CATALOG.styles.filter((entry) => entry.art === STYLE_CATALOG.art[at]?.id);
    expect(styles.length > 0 && tab.pieces.length === 2 * styles.length, `${tab.label} has two cards for each style`);
    expect(new Set(tab.pieces.map((piece) => piece.key)).size === tab.pieces.length, `${tab.label} repeats no card`);
    for (const entry of styles) {
      const shapes = tab.pieces.filter((piece) => answerOf(piece) === entry.id).map((piece) => piece.shape);
      expect(shapes.sort().join() === 'horizontal,vertical', `${entry.id} on both`);
    }
    for (const width of PICKER_WIDTHS) {
      const rows = rowsOf(tab.pieces, { width, framing: 'mixed', borrow: true, few: true });
      expect(rows.every((row) => row.pieces.length === (row.tall ? 5 : row.across)), `${tab.label} has no hole at ${width}`);
      const shapes = new Set(rows.map((row) => row.shape));
      expect(shapes.has('vertical') && shapes.has('ultrawide'), `${tab.label} mixes its shapes at ${width}`);
      expect(width < 282 || shapes.has('horizontal'), `${tab.label} has horizontal rows at ${width}`);
    }
  }
});

check('a picker of drawn styles holds no art style behind any tab or in its search', () => {
  const offered = stylesOf('mo-chart', 'mf-photoreal');
  expect(!offersArt(offered) && !offersArt([]) && !offersArt(stylesOf('mf-3d', 'mo-chart')), 'drawn, none, and a mix');
  const tabs = styleTabs(offered, searchStyles(DRAWN_STYLES, ''));
  for (const tab of tabs) {
    const art = tab.pieces.filter((piece) => findStyleEntry(piece.key)?.art !== undefined);
    expect(art.length === 0, `${tab.label} holds ${art.map((piece) => piece.key).join()}`);
  }
  expect(tabs[2]?.pieces.length === DRAWN_STYLES.length, 'All is every drawn style');
  expect(DRAWN_STYLES.length + STYLE_CATALOG.styles.filter(isArtStyle).length === STYLE_CATALOG.styles.length, 'the two kinds are the library');
  const sizes = tabs.slice(3).map((tab) => tab.pieces.length);
  expect(sizes.every((size, at) => at === 0 || size <= (sizes[at - 1] ?? 0)), 'the visual styles with the most of them first');
});

check('an art style is told by its group, and starts a video with no look or format decided for it', () => {
  const [clay] = stylesOf('mf-clay');
  expect(clay !== undefined && lookOf(clay) === 'Handmade', 'clay is handmade');
  expect(exampleOf(clay, 'person') === clay.person && exampleOf(clay, 'place') === clay, 'its two examples');
  expect(styleKind(clay).discipline === 'media' && styleKind(clay).format === undefined, 'a project of generated media');
});

check('the styles offered come first, and every tab has cards with a name and a clip', () => {
  const offered = stylesOf('mo-chart', 'cf-22');
  const tabs = styleTabs(offered, DRAWN_STYLES);
  expect(tabs.slice(0, 3).map((tab) => tab.label).join() === 'For you,Explainers,All', 'the first three tabs');
  expect(tabs[0]?.pieces.map((piece) => piece.key).join() === 'mo-chart,cf-22', 'the offered ones in the order given');
  for (const tab of [...tabs, ...exampleTabs('light'), ...exampleTabs('camera')]) {
    expect(tab.pieces.length > 0 && tab.pieces.every((piece) => piece.name !== '' && piece.clip !== null), tab.label);
    expect(new Set(tab.pieces.map((piece) => piece.key)).size === tab.pieces.length, `${tab.label} repeats no card`);
  }
});

check('the explainers open with Moody’s own films', () => {
  const styles = explainerStyles(DRAWN_STYLES);
  const own = DRAWN_STYLES.filter((entry) => entry.skill !== 'code-film').length;
  expect(styles.slice(0, own).every((entry) => entry.skill !== 'code-film'), 'its own films first');
  expect(styles.length > own && styles.slice(own).every((entry) => entry.simple), 'then code films with one subject');
});

check('a search finds a style by its name or any of its tags, and needs every word', () => {
  const { styles } = STYLE_CATALOG;
  expect(searchStyles(styles, '  ').length === styles.length, 'no words leave every style');
  expect(searchStyles(styles, 'chart story').some((entry) => entry.id === 'mo-chart'), 'by its name');
  const label = STYLE_CATALOG.filters.mood[0];
  expect(label !== undefined && searchStyles(styles, label.label).length > 0, 'by a mood');
  expect(searchStyles(styles, 'chart zzzz').length === 0, 'every word counts');
});

console.log(`${passed.length} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
