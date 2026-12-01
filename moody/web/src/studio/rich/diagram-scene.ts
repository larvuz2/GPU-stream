/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a laid-out diagram is: a list of plain shapes in one coordinate space, and the text helpers
 * every kind lays its labels out with.
 *
 * Each kind of diagram (`diagram-flow.ts`, `diagram-sequence.ts`, `diagram-timeline.ts`,
 * `diagram-pie.ts`) parses its source and lays it out into a {@link Scene}: rectangles, circles,
 * polygons, paths, lines, and text, each with the class that styles it (`diagram.css`) and its
 * geometry already computed. Nothing here touches the page, so a scene is the same in a test and
 * in the browser; the page measures text ({@link Measure}) and draws the shapes as SVG elements
 * (`Diagram.tsx`). A path is a list of commands rather than a string, so a whole scene can be moved
 * by a margin ({@link finishScene}) without parsing anything back.
 *
 * Labels arrive in Mermaid's own markup: `<br>` and a written `\n` break a line, `**strong**` and
 * other emphasis are kept as their words, and any other tag is dropped. A label wider than its
 * kind allows is wrapped at word boundaries ({@link wrapText}), and a single word longer than the
 * line is cut where it must be.
 * @module
 */

/** How wide a run of text is, in pixels, at a font size and weight. */
export type Measure = (text: string, size: number, weight: number) => number;

/** An end of a line or a path: an arrowhead, an open arrowhead, a dot, or a cross. */
export type Marker = 'arrow' | 'open' | 'circle' | 'cross';

/** One command of a path. */
export type PathCommand =
  | { op: 'M' | 'L'; x: number; y: number }
  | { op: 'C'; x1: number; y1: number; x2: number; y2: number; x: number; y: number }
  | { op: 'A'; rx: number; ry: number; sweep: 0 | 1; x: number; y: number }
  | { op: 'Z' };

/** A shape of a scene, with the class that styles it. */
export type Shape =
  | { type: 'rect'; x: number; y: number; width: number; height: number; rx: number; className: string }
  | { type: 'circle'; cx: number; cy: number; r: number; className: string }
  | { type: 'polygon'; points: readonly (readonly [number, number])[]; className: string }
  | { type: 'line'; x1: number; y1: number; x2: number; y2: number; className: string }
  | { type: 'path'; commands: PathCommand[]; className: string; start: Marker | null; end: Marker | null }
  | {
      type: 'text';
      x: number;
      y: number;
      lines: string[];
      anchor: 'start' | 'middle' | 'end';
      size: number;
      weight: number;
      /** The widest line's width, which the scene's bounds read. */
      width: number;
      className: string;
    };

/** A laid-out diagram. */
export interface Scene {
  /** The kind of diagram, as `diagramKind` names it. */
  kind: string;
  /** The scene's width and height, in pixels, from a margin at the origin. */
  width: number;
  height: number;
  /** The shapes, in the order they are drawn: later ones over earlier ones. */
  shapes: Shape[];
  /** A sentence that says what the diagram is, for assistive technology and the frame's title. */
  summary: string;
}

/** Why a source was not drawn, in words for the person. */
export interface Failure {
  failure: string;
}

/** The font size of a node's or an actor's label, in pixels. */
export const TEXT_SIZE = 13;

/** The font size of an edge's label, a frame's tab, and other small text, in pixels. */
export const SMALL_SIZE = 11.5;

/** The font size of a diagram's title, in pixels. */
export const TITLE_SIZE = 14;

/** How far apart the lines of a label are, as a multiple of its font size. */
export const LINE_HEIGHT = 1.35;

/** The clear band around a whole scene, in pixels. */
const SCENE_MARGIN = 10;

/** The most lines one label is given; the rest of the text is cut and ends in an ellipsis. */
const MOST_LINES = 8;

/** The named characters a label may carry, written out. */
const ENTITIES: Readonly<Record<string, string>> = {
  amp: '&',
  lt: '<',
  gt: '>',
  quot: '"',
  apos: "'",
  nbsp: ' ',
  '#39': "'",
  '#34': '"',
  '#59': ';',
};

/**
 * Turns a label in Mermaid's markup into plain lines.
 *
 * @param raw The label as written, without the brackets or quotes around it.
 * @returns Its lines, each trimmed, with the markup dropped.
 */
export function cleanLabel(raw: string): string[] {
  const broken = raw
    .replace(/<br\s*\/?>/gi, '\n')
    .replaceAll('\\n', '\n')
    .replace(/<\/?[A-Za-z][^<>]{0,200}>/g, '')
    .replace(/(?:&|#)(amp|lt|gt|quot|apos|nbsp|#39|#34|#59);/g, (match: string, name: string) => ENTITIES[name] ?? match)
    .replace(/\bfa:fa-[\w-]+\s*/g, '')
    .replace(/\*\*|__|`/g, '')
    .replace(/(^|\s)[*_]([^*_\s][^*_]*?)[*_](?=\s|$|[.,;:!?])/g, '$1$2');
  return broken
    .split('\n')
    .map((line) => line.replace(/\s+/g, ' ').trim())
    .filter((line, index, all) => line !== '' || (index > 0 && index < all.length - 1));
}

/**
 * Wraps lines so that none is wider than a width.
 *
 * @param lines The lines, as written.
 * @param most The widest a line may be, in pixels.
 * @param measure Measures text.
 * @param size The font size.
 * @param weight The font weight.
 * @returns The wrapped lines, at most {@link MOST_LINES} of them.
 */
export function wrapText(lines: readonly string[], most: number, measure: Measure, size: number, weight = 400): string[] {
  const wrapped: string[] = [];
  for (const line of lines) {
    if (wrapped.length >= MOST_LINES) {
      break;
    }
    if (measure(line, size, weight) <= most) {
      wrapped.push(line);
      continue;
    }
    let current = '';
    for (const word of line.split(' ')) {
      const tried = current === '' ? word : `${current} ${word}`;
      if (measure(tried, size, weight) <= most) {
        current = tried;
        continue;
      }
      if (current !== '') {
        wrapped.push(current);
      }
      current = cutToWidth(word, most, measure, size, weight, wrapped);
    }
    if (current !== '') {
      wrapped.push(current);
    }
  }
  if (wrapped.length > MOST_LINES) {
    wrapped.length = MOST_LINES;
    wrapped[MOST_LINES - 1] = `${(wrapped[MOST_LINES - 1] ?? '').replace(/.$/u, '')}…`;
  }
  return wrapped;
}

/**
 * Cuts a word longer than a line into pieces that fit, keeping the last for the next words.
 *
 * @param word The word.
 * @param most The widest a line may be.
 * @param measure Measures text.
 * @param size The font size.
 * @param weight The font weight.
 * @param into The lines so far, which the full pieces join.
 * @returns The piece of the word that is left.
 */
function cutToWidth(word: string, most: number, measure: Measure, size: number, weight: number, into: string[]): string {
  let rest = word;
  while (rest.length > 1 && measure(rest, size, weight) > most && into.length < MOST_LINES) {
    let fits = 1;
    while (fits < rest.length && measure(rest.slice(0, fits + 1), size, weight) <= most) {
      fits += 1;
    }
    into.push(rest.slice(0, fits));
    rest = rest.slice(fits);
  }
  return rest;
}

/**
 * Cuts one line of text to fit a width.
 *
 * @param text The line.
 * @param room How wide it may be, in pixels.
 * @param measure Measures text.
 * @param size The font size.
 * @param weight The font weight.
 * @returns The line, ending in an ellipsis where it was cut, or nothing where not even that fits.
 */
export function fitLine(text: string, room: number, measure: Measure, size: number, weight = 400): string {
  if (measure(text, size, weight) <= room) {
    return text;
  }
  let kept = text;
  while (kept.length > 1 && measure(`${kept}…`, size, weight) > room) {
    kept = kept.slice(0, -1);
  }
  return kept.length > 1 ? `${kept.trimEnd()}…` : '';
}

/**
 * Measures the widest of some lines.
 *
 * @param lines The lines.
 * @param measure Measures text.
 * @param size The font size.
 * @param weight The font weight.
 * @returns The widest line's width, in pixels.
 */
export function widest(lines: readonly string[], measure: Measure, size: number, weight = 400): number {
  return lines.reduce((most, line) => Math.max(most, measure(line, size, weight)), 0);
}

/**
 * How tall some lines are.
 *
 * @param count How many lines.
 * @param size The font size.
 * @returns The height, in pixels.
 */
export function linesHeight(count: number, size: number): number {
  return Math.max(1, count) * size * LINE_HEIGHT;
}

/**
 * Makes a text shape.
 *
 * @param x Where its anchor is, across.
 * @param y Where its lines' middle is, down.
 * @param lines Its lines.
 * @param options Its anchor, font, and class.
 * @param measure Measures text, for the shape's width.
 * @returns The shape.
 */
export function textShape(
  x: number,
  y: number,
  lines: string[],
  options: { anchor?: 'start' | 'middle' | 'end'; size?: number; weight?: number; className: string },
  measure: Measure,
): Shape {
  const size = options.size ?? TEXT_SIZE;
  const weight = options.weight ?? 400;
  return {
    type: 'text',
    x,
    y,
    lines,
    anchor: options.anchor ?? 'middle',
    size,
    weight,
    width: widest(lines, measure, size, weight),
    className: options.className,
  };
}

/**
 * Writes a path's commands as SVG path data.
 *
 * @param commands The commands.
 * @returns The data, with every number to one decimal.
 */
export function pathData(commands: readonly PathCommand[]): string {
  const n = (value: number): string => value.toFixed(1);
  return commands
    .map((command) => {
      switch (command.op) {
        case 'M':
        case 'L':
          return `${command.op}${n(command.x)} ${n(command.y)}`;
        case 'C':
          return `C${n(command.x1)} ${n(command.y1)} ${n(command.x2)} ${n(command.y2)} ${n(command.x)} ${n(command.y)}`;
        case 'A':
          return `A${n(command.rx)} ${n(command.ry)} 0 0 ${command.sweep} ${n(command.x)} ${n(command.y)}`;
        case 'Z':
          return 'Z';
      }
    })
    .join(' ');
}

/**
 * The box a shape covers.
 *
 * @param shape The shape.
 * @returns Its least and greatest x and y.
 */
function bounds(shape: Shape): [number, number, number, number] {
  switch (shape.type) {
    case 'rect':
      return [shape.x, shape.y, shape.x + shape.width, shape.y + shape.height];
    case 'circle':
      return [shape.cx - shape.r, shape.cy - shape.r, shape.cx + shape.r, shape.cy + shape.r];
    case 'polygon': {
      const xs = shape.points.map(([x]) => x);
      const ys = shape.points.map(([, y]) => y);
      return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
    }
    case 'line':
      return [
        Math.min(shape.x1, shape.x2),
        Math.min(shape.y1, shape.y2),
        Math.max(shape.x1, shape.x2),
        Math.max(shape.y1, shape.y2),
      ];
    case 'path': {
      const xs: number[] = [];
      const ys: number[] = [];
      for (const command of shape.commands) {
        if (command.op === 'Z') {
          continue;
        }
        xs.push(command.x);
        ys.push(command.y);
        if (command.op === 'C') {
          xs.push(command.x1, command.x2);
          ys.push(command.y1, command.y2);
        }
      }
      // An end marker reaches a few pixels past the path's own points.
      const reach = shape.start !== null || shape.end !== null ? 6 : 0;
      return [Math.min(...xs) - reach, Math.min(...ys) - reach, Math.max(...xs) + reach, Math.max(...ys) + reach];
    }
    case 'text': {
      const height = linesHeight(shape.lines.length, shape.size);
      const left = shape.anchor === 'start' ? shape.x : shape.anchor === 'end' ? shape.x - shape.width : shape.x - shape.width / 2;
      return [left, shape.y - height / 2, left + shape.width, shape.y + height / 2];
    }
  }
}

/**
 * Moves a shape by an offset.
 *
 * @param shape The shape.
 * @param dx How far across.
 * @param dy How far down.
 * @returns The moved shape.
 */
function moved(shape: Shape, dx: number, dy: number): Shape {
  switch (shape.type) {
    case 'rect':
      return { ...shape, x: shape.x + dx, y: shape.y + dy };
    case 'circle':
      return { ...shape, cx: shape.cx + dx, cy: shape.cy + dy };
    case 'polygon':
      return { ...shape, points: shape.points.map(([x, y]): [number, number] => [x + dx, y + dy]) };
    case 'line':
      return { ...shape, x1: shape.x1 + dx, y1: shape.y1 + dy, x2: shape.x2 + dx, y2: shape.y2 + dy };
    case 'path':
      return {
        ...shape,
        commands: shape.commands.map((command): PathCommand => {
          switch (command.op) {
            case 'Z':
              return command;
            case 'C':
              return {
                ...command,
                x1: command.x1 + dx,
                y1: command.y1 + dy,
                x2: command.x2 + dx,
                y2: command.y2 + dy,
                x: command.x + dx,
                y: command.y + dy,
              };
            default:
              return { ...command, x: command.x + dx, y: command.y + dy };
          }
        }),
      };
    case 'text':
      return { ...shape, x: shape.x + dx, y: shape.y + dy };
  }
}

/**
 * Makes a scene of shapes laid out anywhere: moves them to start at the margin and sizes the
 * scene to them.
 *
 * @param kind The kind of diagram.
 * @param shapes The shapes.
 * @param summary What the diagram is, in a sentence.
 * @returns The scene.
 */
export function finishScene(kind: string, shapes: Shape[], summary: string): Scene {
  if (shapes.length === 0) {
    return { kind, width: SCENE_MARGIN * 2, height: SCENE_MARGIN * 2, shapes, summary };
  }
  let left = Infinity;
  let top = Infinity;
  let right = -Infinity;
  let bottom = -Infinity;
  for (const shape of shapes) {
    const [x0, y0, x1, y1] = bounds(shape);
    left = Math.min(left, x0);
    top = Math.min(top, y0);
    right = Math.max(right, x1);
    bottom = Math.max(bottom, y1);
  }
  const dx = SCENE_MARGIN - left;
  const dy = SCENE_MARGIN - top;
  return {
    kind,
    width: Math.ceil(right - left + SCENE_MARGIN * 2),
    height: Math.ceil(bottom - top + SCENE_MARGIN * 2),
    shapes: shapes.map((shape) => moved(shape, dx, dy)),
    summary,
  };
}

/**
 * Says how many of a thing there are, in words.
 *
 * @param count How many.
 * @param one The word for one.
 * @param many The word for more than one.
 * @returns The count and the word.
 */
export function counted(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`;
}
