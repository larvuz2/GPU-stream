/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of how Growth's figures read and where its wall and curve fall (`figures.ts`, `planDraft.ts`). Run under Node with no page; the package has no test runner, so the file runs
 * as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/growth/figures.test.ts --file /tmp/growth-figures-test.mjs --platform node
 * node /tmp/growth-figures-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { CurvePoint, GrowthPlan } from '../../lib/growth';
import {
  curveShape,
  dropText,
  laneShare,
  laneText,
  packSquares,
  ratioText,
  staggered,
  theoryCounts,
  tileSpan,
  wallLayout,
} from './figures';
import { autoSentence, draftOf, fieldsOf } from './planDraft';

/**
 * Throws unless two values are written the same.
 *
 * @param got The value.
 * @param want What it should be.
 * @param what What is checked.
 * @throws Error Where they differ.
 */
function same(got: unknown, want: unknown, what: string): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) {
    throw new Error(`${what}: got ${JSON.stringify(got)}, wanted ${JSON.stringify(want)}`);
  }
}

same(dropText({ second: 9, lost: 0.21 }), '21% of those still watching left at 0:09', 'a drop reads in words');
same([ratioText(1.83), ratioText(12.4)], ['1.8x', '12x'], 'ratios');
same([tileSpan(null), tileSpan(1), tileSpan(0.2), tileSpan(4), tileSpan(40)], [3, 3, 2, 6, 6], 'a tile follows its ratio');

const packed = packSquares([6, 3, 3, 2, 3], 9);
same(packed.cells[0], { column: 0, row: 0 }, 'the first tile is at the top left');
const taken = new Set<string>();
for (const [index, { column, row }] of packed.cells.entries()) {
  const span = [6, 3, 3, 2, 3][index] ?? 0;
  for (let y = row; y < row + span; y += 1) {
    for (let x = column; x < column + span; x += 1) {
      same([taken.has(`${x},${y}`), x < 9], [false, true], 'no two tiles overlap or leave the wall');
      taken.add(`${x},${y}`);
    }
  }
}

const ratios = [4, 1, null, 0.4];
const rest = wallLayout(ratios, 900, 0);
const sized = wallLayout(ratios, 900, 1);
same(new Set(rest.boxes.map((box) => box.width)).size, 1, 'at rest every tile is one size');
same(Math.round(sized.boxes[2]?.width ?? 0), Math.round(sized.boxes[1]?.width ?? 0), 'an unjudged tile is the size of a typical one');
same((sized.boxes[0]?.width ?? 0) > (sized.boxes[1]?.width ?? 0), true, 'a winner is bigger');
same((sized.boxes[3]?.width ?? 0) <= (sized.boxes[1]?.width ?? 0), true, 'and a weak one no bigger than a typical one');
same(Math.round(((sized.boxes[0]?.height ?? 0) / (sized.boxes[0]?.width ?? 1)) * 1000), 1778, 'a tile is 9:16');
same(wallLayout(ratios, 358).boxes.every((box) => box.x + box.width <= 358.01), true, 'the wall fits a phone');
const graded = wallLayout([5, 2, 1, 0.4], 900).boxes.map((box) => box.width);
same(graded.every((width, index) => index === 0 || width < (graded[index - 1] ?? 0)), true, '5x is bigger than 2x, than 1x, than 0.4x');
const month = [5, 3.6, 3.3, 2, 1.9, 1.6, 1.3, 1, null, null, null, 1, 1, 0.8, 0.8, 0.7, 0.7, 0.7, 0.6, 0.5];
for (const width of [358, 900, 1248]) {
  const laid = wallLayout(month, width);
  same(laid.boxes.every((box) => box.x + box.width <= width + 0.01), true, `a month fits ${width}`);
  same(laid.boxes.filter((box) => Math.abs(box.y + box.height - laid.height) < 0.5).length > 1, true, `no tile hangs alone at ${width}`);
}

same([staggered(0, 3, 5), staggered(1, 4, 5)], [0, 1], 'a staggered part ends where the whole does');

const curve: CurvePoint[] = [[1, 0.9], [2, 0.8], [3, 0.7], [4, 0.5]];
const half = curveShape(curve, { width: 300, height: 200 }, 0.5);
same(half.points.at(-1), [2.5, 0.75], 'the line is drawn part of the way');
same(curveShape(curve, { width: 300, height: 200 }).points.length, 4, 'and all of it at 1');
same(curveShape(curve, { width: 300, height: 200 }).x(1), 36, 'the first point is at the left edge');

same(laneShare({ share: 0.6, share_before: 0.4 }, 0.5), 0.5, 'a share moves from what it was');
same(laneShare({ share: 0.6, share_before: null }, 0), 0.6, 'and stays where there was none before');
same(laneText({ ratio: 1.8, enough: true }), '1.8x typical', 'a lane against the typical post');
same(laneText({ ratio: 1.8, enough: false }), 'Too few posts yet', 'a lane of few posts');
same(theoryCounts({ with: 1, without: 9, ratio: 0.8, status: 'testing' }), '1 post with it, 9 without', 'a theory under test');

const draft = draftOf(null, ['tiktok']);
same([draft.mode, draft.networks], [null, ['tiktok']], 'a first plan leaves the mode and posts where connected');
const fields = fieldsOf({ ...draft, objective: ' More views ', target: '120,000', lanes: [{ name: ' A ', note: '' }, { name: '', note: 'x' }] });
same('notNumber' in fields ? null : [fields.objective, fields.target, fields.lanes], ['More views', 120000, [{ name: 'A', note: '' }]], 'the form is trimmed');
same(fieldsOf({ ...draft, posts: 'many' }), { notNumber: 'posts' }, 'a word is no number');
same(
  autoSentence({ networks: ['tiktok', 'instagram'], posts: '10', credits: '2000' }),
  'Moody will post publicly in your name on TikTok and Instagram, up to 10 times a week, and spend up to 2,000 credits a week.',
  'turning auto on is said in one sentence',
);
const kept: GrowthPlan = { objective: 'o', metric: 'saves', target: null, networks: [], lanes: [], posts_per_week: 3, credits_per_week: 5, mode: 'auto', paused: true, notes: '', created_at: '', updated_at: '' };
same(draftOf(kept, ['x']).target, '', 'no target is an empty field');
const full = { ...draft, objective: 'o', lanes: [{ name: 'A', note: '' }] };
const untouched = fieldsOf(full);
same('notNumber' in untouched ? null : ['mode' in untouched, 'paused' in untouched], [false, false], 'neither mode nor pause is sent unasked');
const turned = fieldsOf({ ...full, mode: 'auto' });
same('notNumber' in turned ? null : turned.mode, 'auto', 'a mode the person changed is sent');
console.log('growth figures: ok');
