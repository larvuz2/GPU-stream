/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the media viewer's zoom and pan arithmetic (`zoom.ts`), which run under Node with no
 * page.
 *
 * They hold what a plausible change could break unseen: a tall picture fits by its height; a zoom
 * about a point keeps the picture's point under it; the picture never leaves a gap at an edge it
 * overflows and stays centered on an axis it does not; the mouse at an edge of the stage shows that
 * edge of the picture, starts from where the picture is after a zoom rather than jumping, and
 * after a sweep is back to its place alone; a pinch keeps the point between the fingers; a wheel
 * flung hard scales by no more than a notch's worth; a double click goes to 100% and back; and a
 * document's zoom keeps the line under the pointer. The package has no test runner, so the file
 * runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/viewer/zoom.test.ts --file /tmp/zoom-test.mjs --platform node
 * node /tmp/zoom-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import {
  biasFor,
  clampView,
  documentZoom,
  DOCUMENT_ZOOM,
  dragBy,
  fitScale,
  followPointer,
  pinchTo,
  pointerOffset,
  scaleRange,
  scrollAfterZoom,
  toggledScale,
  wheelFactor,
  zoomAt,
  type Point,
  type View,
} from './zoom';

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

/**
 * Says whether two numbers are equal to within a hundredth of a pixel.
 *
 * @param a One.
 * @param b The other.
 * @returns Whether they are.
 */
function near(a: number, b: number): boolean {
  return Math.abs(a - b) < 0.01;
}

/** The AIRALO storyboard's own size. */
const BOARD = { width: 2354, height: 4146 };
/** A desktop stage. */
const STAGE = { width: 1400, height: 800 };
const FIT = fitScale(BOARD, STAGE);
const RANGE = scaleRange(FIT);
const FITTED: View = { scale: FIT, x: 0, y: 0 };

/**
 * Where a point of the stage falls on the picture, in the picture's own pixels from its center.
 *
 * @param view The view.
 * @param point The point, from the stage's center.
 * @returns The picture's point.
 */
function onPicture(view: View, point: Point): Point {
  return { x: (point.x - view.x) / view.scale, y: (point.y - view.y) / view.scale };
}

check('a tall picture fits the stage by its height', () => {
  expect(near(FIT, 800 / 4146), `fit ${String(FIT)}`);
  expect(near(fitScale({ width: 0, height: 10 }, STAGE), 1), 'an empty picture fits at 1');
  expect(RANGE.min === FIT && RANGE.max === 4, `range ${JSON.stringify(RANGE)}`);
  const small = scaleRange(fitScale({ width: 200, height: 100 }, STAGE));
  expect(small.min === 1 && near(small.max, 28), `a small picture's range ${JSON.stringify(small)}`);
});

check('a zoom about a point keeps the picture point under it', () => {
  const pointer = { x: 50, y: -200 };
  const before = onPicture(FITTED, pointer);
  const zoomed = zoomAt(FITTED, 1, pointer, BOARD, STAGE, RANGE);
  const after = onPicture(zoomed, pointer);
  expect(near(before.x, after.x) && near(before.y, after.y), `moved from ${JSON.stringify(before)} to ${JSON.stringify(after)}`);
  expect(zoomed.scale === 1, 'scaled to 100%');
  const twice = zoomAt(zoomed, 1.6, pointer, BOARD, STAGE, RANGE);
  const still = onPicture(twice, pointer);
  expect(near(still.x, after.x) && near(still.y, after.y), 'a second zoom keeps it too');
});

check('the scale stays in its range and the picture leaves no gap at an edge', () => {
  const out = zoomAt(FITTED, FIT / 10, { x: 300, y: 300 }, BOARD, STAGE, RANGE);
  expect(out.scale === FIT && out.x === 0 && out.y === 0, `zoomed out past the fit: ${JSON.stringify(out)}`);
  const huge = zoomAt(FITTED, 100, { x: 0, y: 0 }, BOARD, STAGE, RANGE);
  expect(huge.scale === RANGE.max, 'held at the most');
  const far = clampView({ scale: 1, x: 99_999, y: -99_999 }, BOARD, STAGE, RANGE);
  expect(far.x === (2354 - 1400) / 2 && far.y === -(4146 - 800) / 2, `held at the edges: ${JSON.stringify(far)}`);
  const narrow = clampView({ scale: 0.3, x: 50, y: 50 }, BOARD, STAGE, RANGE);
  expect(narrow.x === 0, 'centered across an axis it does not overflow');
});

check('the mouse at an edge of the stage shows that edge of the picture', () => {
  const left = pointerOffset(1, { x: -700, y: -400 }, BOARD, STAGE);
  expect(left.x === (2354 - 1400) / 2 && left.y === (4146 - 800) / 2, `top left: ${JSON.stringify(left)}`);
  const middle = pointerOffset(1, { x: 0, y: 0 }, BOARD, STAGE);
  expect(middle.x === 0 && middle.y === 0, 'the middle shows the middle');
  const past = pointerOffset(1, { x: 5000, y: 0 }, BOARD, STAGE);
  expect(past.x === -(2354 - 1400) / 2, 'a pointer past the edge is held at it');
});

check('the mouse moves the picture from where a zoom left it, then by its place alone', () => {
  const pointer = { x: 200, y: 100 };
  const zoomed = zoomAt(FITTED, 1, pointer, BOARD, STAGE, RANGE);
  const bias = biasFor(zoomed, pointer, BOARD, STAGE);
  const nudge = followPointer(zoomed, bias, { x: 201, y: 100 }, pointer, BOARD, STAGE, RANGE);
  expect(Math.abs(nudge.view.x - zoomed.x) < 3 && Math.abs(nudge.view.y - zoomed.y) < 3, 'no jump on the first move');
  let view = nudge.view;
  let worn = nudge.bias;
  let previous: Point = { x: 201, y: 100 };
  // A sweep to the stage's top-left corner and a little beyond, in small steps.
  for (let step = 1; step <= 60; step += 1) {
    const next = { x: 201 - step * 16, y: 100 - step * 9 };
    const moved = followPointer(view, worn, next, previous, BOARD, STAGE, RANGE);
    view = moved.view;
    worn = moved.bias;
    previous = next;
  }
  expect(worn.x === 0 && worn.y === 0, `the bias is worn away: ${JSON.stringify(worn)}`);
  expect(view.x === (2354 - 1400) / 2 && view.y === (4146 - 800) / 2, `the top left shows: ${JSON.stringify(view)}`);
});

check('a drag moves the picture by the pointer travel, held at the edges', () => {
  const zoomed: View = { scale: 1, x: 0, y: 0 };
  const dragged = dragBy(zoomed, { x: -40, y: 25 }, BOARD, STAGE, RANGE);
  expect(dragged.x === -40 && dragged.y === 25, `dragged ${JSON.stringify(dragged)}`);
  const fitted = dragBy(FITTED, { x: 300, y: 300 }, BOARD, STAGE, RANGE);
  expect(fitted.x === 0 && fitted.y === 0, 'a fitted picture does not move');
});

check('two fingers pinch about their midpoint and carry the picture with them', () => {
  const phone = { width: 390, height: 700 };
  const range = scaleRange(fitScale(BOARD, phone));
  const start: View = { scale: fitScale(BOARD, phone), x: 0, y: 0 };
  const mid = { x: 40, y: -60 };
  const under = onPicture(start, mid);
  const pinched = pinchTo(start, 100, 300, mid, mid, BOARD, phone, range);
  const after = onPicture(pinched, mid);
  expect(near(pinched.scale, start.scale * 3), `scaled ${String(pinched.scale)}`);
  expect(near(under.x, after.x) && near(under.y, after.y), 'the point between the fingers stays');
  const carried = pinchTo(start, 100, 300, mid, { x: 60, y: -40 }, BOARD, phone, range);
  expect(near(carried.x - pinched.x, 20) && near(carried.y - pinched.y, 20), 'moving fingers carry it');
});

check('a wheel notch zooms in or out and a fling is held to one', () => {
  expect(wheelFactor(-100, 0, false) > 1 && wheelFactor(100, 0, false) < 1, 'the direction');
  expect(near(wheelFactor(-3, 1, false), wheelFactor(-48, 0, false)), 'lines count as pixels');
  expect(near(wheelFactor(-5000, 0, false), wheelFactor(-200, 0, false)), 'a fling is held');
  expect(wheelFactor(-10, 0, true) > wheelFactor(-10, 0, false), 'a pinch scales faster per pixel');
});

check('a double click goes to 100% and back to the fit', () => {
  expect(toggledScale(FIT, FIT, RANGE) === 1, 'from the fit to 100%');
  expect(toggledScale(1, FIT, RANGE) === FIT, 'back');
  const small = fitScale({ width: 200, height: 100 }, STAGE);
  expect(toggledScale(small, small, scaleRange(small)) === small * 2, 'a small picture doubles');
});

check('a document zoom keeps the line under the pointer and stays in range', () => {
  expect(documentZoom(1, 1.25) === 1.25 && documentZoom(DOCUMENT_ZOOM.max, 2) === DOCUMENT_ZOOM.max, 'the range');
  // A line 300 pixels down the page, under a pointer 100 pixels into the box, at twice the zoom.
  const scroll = scrollAfterZoom(200, 100, 2);
  expect(scroll + 100 === 600, `scrolled to ${String(scroll)}`);
  expect(scrollAfterZoom(0, 50, 0.5) === 0, 'never above the top');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
