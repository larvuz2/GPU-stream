/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Timelines in Mermaid's syntax: periods in order, each with its events, grouped in sections.
 *
 * A line `period : event : event` starts a period, a line `: event` adds to the last one,
 * `section` starts a group, and `title` names the whole. A timeline of a few periods runs across,
 * as written: the periods side by side on one axis, each event a card under its period, a
 * section a tinted band behind its periods. One of many periods would only shrink to fit the
 * conversation's width, so past {@link MOST_ACROSS} periods it runs down instead, an axis on the
 * left and each period's events beside it.
 * @module
 */
import {
  cleanLabel,
  counted,
  finishScene,
  linesHeight,
  SMALL_SIZE,
  TEXT_SIZE,
  textShape,
  TITLE_SIZE,
  widest,
  wrapText,
  type Measure,
  type Scene,
  type Shape,
} from './diagram-scene';
import { uncomment } from './diagram-flow-parse';

/** A period and its events. */
interface Period {
  lines: string[];
  events: string[][];
}

/** A section of periods; the first may have no name. */
interface Section {
  name: string | null;
  periods: Period[];
}

/** A period as laid out across: its column, its wrapped text, and its section. */
interface Column {
  x: number;
  width: number;
  period: Period;
  lines: string[];
  events: string[][];
  section: number;
}

/** A timeline as written. */
export interface Timeline {
  title: string | null;
  sections: Section[];
}

/** The most periods a timeline lays out across before it runs down instead. */
const MOST_ACROSS = 6;

/** How many tints the sections take turns with. */
const SECTION_TINTS = 6;

/**
 * Reads a timeline.
 *
 * @param lines The lines after the header.
 * @returns The timeline.
 */
export function parseTimeline(lines: readonly string[]): Timeline {
  let title: string | null = null;
  const sections: Section[] = [{ name: null, periods: [] }];
  for (const raw of lines) {
    const line = uncomment(raw).trim();
    if (line === '') {
      continue;
    }
    const titled = /^title\s+(.+)$/i.exec(line);
    if (titled !== null) {
      title = titled[1] ?? null;
      continue;
    }
    const section = /^section\s+(.+)$/i.exec(line);
    if (section !== null) {
      sections.push({ name: cleanLabel(section[1] ?? '').join(' '), periods: [] });
      continue;
    }
    const current = sections.at(-1);
    if (current === undefined) {
      continue;
    }
    const parts = line.split(':').map((part) => part.trim());
    const events = parts.slice(1).filter((part) => part !== '').map((part) => cleanLabel(part));
    if (line.startsWith(':')) {
      const last = current.periods.at(-1) ?? sections.flatMap((one) => one.periods).at(-1);
      last?.events.push(...events);
      continue;
    }
    current.periods.push({ lines: cleanLabel(parts[0] ?? ''), events });
  }
  return { title, sections: sections.filter((section) => section.periods.length > 0) };
}

/**
 * Lays a timeline out.
 *
 * @param timeline The timeline.
 * @param measure Measures text.
 * @param heading The diagram's title from its front matter, or `null`.
 * @returns The scene.
 */
export function layoutTimeline(timeline: Timeline, measure: Measure, heading: string | null): Scene {
  const periods = timeline.sections.flatMap((section) => section.periods);
  const title = heading ?? timeline.title;
  const shapes = periods.length > MOST_ACROSS ? down(timeline, measure) : acrossLayout(timeline, measure);
  if (title !== null && title !== '') {
    shapes.push(textShape(0, -22, [title], { anchor: 'start', size: TITLE_SIZE, weight: 600, className: 'dg-title' }, measure));
  }
  const events = periods.reduce((sum, period) => sum + period.events.length, 0);
  return finishScene(
    'timeline',
    shapes,
    `Timeline${title === null ? '' : ` of ${title}`} with ${counted(periods.length, 'period', 'periods')} and ${counted(events, 'event', 'events')}`,
  );
}

/**
 * Lays a timeline out across: periods side by side, their events under them.
 *
 * @param timeline The timeline.
 * @param measure Measures text.
 * @returns The shapes.
 */
function acrossLayout(timeline: Timeline, measure: Measure): Shape[] {
  const named = timeline.sections.some((section) => section.name !== null);
  const bandTop = 0;
  const periodTop = named ? 26 : 0;
  const columns: Column[] = [];
  let x = 0;
  timeline.sections.forEach((section, sectionAt) => {
    if (sectionAt > 0) {
      x += 18;
    }
    section.periods.forEach((period, at) => {
      const lines = wrapText(period.lines, 150, measure, TEXT_SIZE, 600);
      const events = period.events.map((event) => wrapText(event, 150, measure, SMALL_SIZE));
      const width = Math.max(110, widest(lines, measure, TEXT_SIZE, 600) + 24, ...events.map((event) => widest(event, measure, SMALL_SIZE) + 22));
      if (at > 0) {
        x += 10;
      }
      columns.push({ x, width, period, lines, events, section: sectionAt });
      x += width;
    });
  });
  const periodHeight = Math.max(...columns.map((column) => linesHeight(column.lines.length, TEXT_SIZE) + 16));
  const axisY = periodTop + periodHeight + 14;
  const eventsTop = axisY + 16;
  const stackHeights = columns.map((column) =>
    column.events.reduce((sum, event) => sum + linesHeight(event.length, SMALL_SIZE) + 14 + 8, 0),
  );
  const bottom = eventsTop + Math.max(0, ...stackHeights) + 2;
  const shapes: Shape[] = [];
  if (named) {
    timeline.sections.forEach((section, sectionAt) => {
      const own = columns.filter((column) => column.section === sectionAt);
      const first = own[0];
      const last = own.at(-1);
      if (first === undefined || last === undefined) {
        return;
      }
      const left = first.x - 8;
      const right = last.x + last.width + 8;
      shapes.push({ type: 'rect', x: left, y: bandTop, width: right - left, height: bottom + 8 - bandTop, rx: 8, className: `dg-section dg-section-${sectionAt % SECTION_TINTS}` });
      if (section.name !== null) {
        shapes.push(textShape(left + 10, bandTop + 13, [section.name], { anchor: 'start', size: SMALL_SIZE, weight: 600, className: 'dg-section-title' }, measure));
      }
    });
  }
  const firstColumn = columns[0];
  const lastColumn = columns.at(-1);
  if (firstColumn !== undefined && lastColumn !== undefined) {
    shapes.push({
      type: 'path',
      commands: [
        { op: 'M', x: firstColumn.x, y: axisY },
        { op: 'L', x: lastColumn.x + lastColumn.width + 6, y: axisY },
      ],
      className: 'dg-axis',
      start: null,
      end: 'arrow',
    });
  }
  columns.forEach((column, at) => {
    const center = column.x + column.width / 2;
    const stack = stackHeights[at] ?? 0;
    if (stack > 0) {
      shapes.push({ type: 'line', x1: center, y1: axisY, x2: center, y2: eventsTop + stack - 8, className: 'dg-connector' });
    }
    shapes.push(
      { type: 'rect', x: column.x, y: periodTop, width: column.width, height: periodHeight, rx: 6, className: 'dg-period' },
      textShape(center, periodTop + periodHeight / 2, column.lines, { weight: 600, className: 'dg-period-text' }, measure),
      { type: 'circle', cx: center, cy: axisY, r: 4, className: 'dg-axis-dot' },
    );
    let y = eventsTop;
    for (const event of column.events) {
      const height = linesHeight(event.length, SMALL_SIZE) + 14;
      shapes.push(
        { type: 'rect', x: column.x + 4, y, width: column.width - 8, height, rx: 6, className: 'dg-event' },
        textShape(center, y + height / 2, event, { size: SMALL_SIZE, className: 'dg-event-text' }, measure),
      );
      y += height + 8;
    }
  });
  return shapes;
}

/**
 * Lays a timeline out down: an axis on the left, each period beside it with its events under it.
 *
 * @param timeline The timeline.
 * @param measure Measures text.
 * @returns The shapes.
 */
function down(timeline: Timeline, measure: Measure): Shape[] {
  const shapes: Shape[] = [];
  const bands: Shape[] = [];
  const named = timeline.sections.some((section) => section.name !== null);
  const textLeft = 22;
  let y = 0;
  let right = 0;
  const dots: number[] = [];
  timeline.sections.forEach((section, sectionAt) => {
    const sectionTop = y;
    if (named) {
      y += section.name === null ? 8 : 26;
    }
    for (const period of section.periods) {
      const lines = wrapText(period.lines, 260, measure, TEXT_SIZE, 600);
      const height = linesHeight(lines.length, TEXT_SIZE);
      dots.push(y + linesHeight(1, TEXT_SIZE) / 2);
      shapes.push(textShape(textLeft, y + height / 2, lines, { anchor: 'start', weight: 600, className: 'dg-period-text' }, measure));
      right = Math.max(right, textLeft + widest(lines, measure, TEXT_SIZE, 600));
      y += height + 6;
      for (const event of period.events) {
        const wrapped = wrapText(event, 300, measure, SMALL_SIZE);
        const width = widest(wrapped, measure, SMALL_SIZE) + 20;
        const cardHeight = linesHeight(wrapped.length, SMALL_SIZE) + 12;
        shapes.push(
          { type: 'rect', x: textLeft, y, width, height: cardHeight, rx: 6, className: 'dg-event' },
          textShape(textLeft + 10, y + cardHeight / 2, wrapped, { anchor: 'start', size: SMALL_SIZE, className: 'dg-event-text' }, measure),
        );
        right = Math.max(right, textLeft + width);
        y += cardHeight + 6;
      }
      y += 10;
    }
    if (named) {
      bands.push({ type: 'rect', x: -12, y: sectionTop, width: 0, height: y - sectionTop - 4, rx: 8, className: `dg-section dg-section-${sectionAt % SECTION_TINTS}` });
      if (section.name !== null) {
        bands.push(textShape(textLeft, sectionTop + 13, [section.name], { anchor: 'start', size: SMALL_SIZE, weight: 600, className: 'dg-section-title' }, measure));
      }
      y += 6;
    }
  });
  const sized = bands.map((band): Shape => (band.type === 'rect' ? { ...band, width: right + 24 } : band));
  const axis: Shape[] = [
    { type: 'line', x1: 0, y1: (dots[0] ?? 0) - 6, x2: 0, y2: (dots.at(-1) ?? 0) + 6, className: 'dg-connector' },
    ...dots.map((cy): Shape => ({ type: 'circle', cx: 0, cy, r: 4, className: 'dg-axis-dot' })),
  ];
  return [...sized, ...axis, ...shapes];
}
