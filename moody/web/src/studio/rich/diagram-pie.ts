/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Mermaid's pie charts, drawn the way the conversation draws the shares of a whole: a segmented
 * bar over a legend, never a pie.
 *
 * Angles are hard to compare and a bar's lengths are not, so a `pie` reads as the cards' share
 * chart does (`ui/components/Chart.tsx`): the parts largest first, at most six, the tail folded
 * into "Other" (`parts` in `ui/chart.ts`), each a step of one lavender ramp, its share printed in
 * it where it fits and in the legend where it does not. `showData` adds each part's value to the
 * legend.
 * @module
 */
import { amount, parts, share, type Point } from '../ui/chart';
import { cleanLabel, finishScene, fitLine, SMALL_SIZE, TEXT_SIZE, textShape, TITLE_SIZE, type Measure, type Scene, type Shape } from './diagram-scene';
import { uncomment } from './diagram-flow-parse';

/** A pie as written. */
export interface Pie {
  title: string | null;
  showData: boolean;
  points: Point[];
}

/** How wide the bar is. */
const BAR_WIDTH = 460;

/** How tall the bar is. */
const BAR_HEIGHT = 28;

/** How wide a part has to be for its share to be printed in it. */
const SHARE_ROOM = 40;

/**
 * Reads a pie chart.
 *
 * @param header The header's words after `pie`.
 * @param lines The lines after the header.
 * @returns The pie.
 */
export function parsePie(header: string, lines: readonly string[]): Pie {
  let title: string | null = /\btitle\s+(.+)$/i.exec(header)?.[1]?.trim() ?? null;
  let showData = /\bshowData\b/i.test(header);
  const points: Point[] = [];
  for (const raw of lines) {
    const line = uncomment(raw).trim();
    const titled = /^title\s+(.+)$/i.exec(line);
    if (titled !== null) {
      title = titled[1] ?? null;
      continue;
    }
    if (/^showData$/i.test(line)) {
      showData = true;
      continue;
    }
    const point = /^"([^"]*)"\s*:\s*(-?[\d.]+(?:e-?\d+)?)\s*$/i.exec(line);
    const value = Number(point?.[2]);
    if (point !== null && Number.isFinite(value)) {
      points.push({ label: cleanLabel(point[1] ?? '').join(' '), value });
    }
  }
  return { title, showData, points };
}

/**
 * Lays a pie chart out as a segmented bar and its legend.
 *
 * @param pie The pie.
 * @param measure Measures text.
 * @param heading The diagram's title from its front matter, or `null`.
 * @returns The scene.
 */
export function layoutPie(pie: Pie, measure: Measure, heading: string | null): Scene {
  const shown = parts(pie.points);
  const whole = shown.reduce((sum, part) => sum + part.value, 0);
  const title = heading ?? pie.title;
  const shapes: Shape[] = [];
  let y = 0;
  if (title !== null && title !== '') {
    shapes.push(textShape(0, 8, [title], { anchor: 'start', size: TITLE_SIZE, weight: 600, className: 'dg-title' }, measure));
    y = 28;
  }
  const room = BAR_WIDTH - 2 * Math.max(0, shown.length - 1);
  let x = 0;
  const printed = shown.map((part) => (whole > 0 ? (part.value / whole) * room : 0) >= SHARE_ROOM);
  shown.forEach((part, at) => {
    const width = Math.max(3, whole > 0 ? (part.value / whole) * room : 0);
    shapes.push({ type: 'rect', x, y, width, height: BAR_HEIGHT, rx: 3, className: `dg-share dg-step-${at}` });
    if (printed[at] === true) {
      shapes.push(
        textShape(x + 7, y + BAR_HEIGHT / 2, [share(part.value, whole)], {
          anchor: 'start',
          size: SMALL_SIZE,
          weight: 600,
          className: at >= 3 ? 'dg-share-text dg-share-text-light' : 'dg-share-text',
        }, measure),
      );
    }
    x += width + 2;
  });
  y += BAR_HEIGHT + 14;
  const columns = shown.length > 3 ? 2 : 1;
  const columnWidth = BAR_WIDTH / columns;
  const rowHeight = 22;
  shown.forEach((part, at) => {
    const column = at % columns;
    const row = Math.floor(at / columns);
    const left = column * columnWidth;
    const middle = y + row * rowHeight + rowHeight / 2;
    const value = [pie.showData ? amount(part.value, null) : null, printed[at] === true && pie.showData ? null : share(part.value, whole)]
      .filter((one) => one !== null)
      .join(' · ');
    const valueWidth = value === '' ? 0 : measure(value, SMALL_SIZE, 400) + 12;
    const label = fitLine(part.label, columnWidth - 18 - valueWidth - 14, measure, TEXT_SIZE);
    shapes.push(
      { type: 'rect', x: left, y: middle - 5, width: 10, height: 10, rx: 2, className: `dg-share dg-step-${at}` },
      textShape(left + 18, middle, [label], { anchor: 'start', size: TEXT_SIZE, className: 'dg-legend-text' }, measure),
    );
    if (value !== '') {
      shapes.push(textShape(left + columnWidth - 14, middle, [value], { anchor: 'end', size: SMALL_SIZE, className: 'dg-legend-value' }, measure));
    }
  });
  const named = shown.map((part) => `${part.label} ${share(part.value, whole)}`).join(', ');
  return finishScene('pie', shapes, `${title === null ? 'Shares' : `Shares of ${title}`}: ${named}`);
}
