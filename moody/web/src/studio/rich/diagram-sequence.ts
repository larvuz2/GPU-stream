/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Sequence diagrams in Mermaid's syntax: who sends what to whom, in order, read and laid out.
 *
 * Reading turns each line into an event: a message (`Alice->>+Bob: Hi`, its arrow saying its
 * stroke and end, a `+` or `-` turning the receiver's or the sender's activation on or off), a
 * note, the start of a frame (`loop`, `alt`, `opt`, `par`, `critical`, `break`, `rect`), a divider
 * inside one (`else`, `and`, `option`), its `end`, or an activation. A participant is declared
 * (`participant A as Alice`, `actor B`) or met first in a message, and keeps that order.
 *
 * Layout has two passes. Across: each participant's lifeline is placed as near the last as its
 * box allows, then pushed out until every message's text fits between its two lifelines, the
 * shortest messages first so a long one only widens the gap it ends at. Down: the events are
 * stacked in order, each as tall as its text, while a frame records the extent of what it holds
 * and the activations their spans. A frame is drawn around what it holds with more room for each
 * frame nested inside it, so nested frames never share an edge.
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
  type Marker,
  type Measure,
  type Scene,
  type Shape,
} from './diagram-scene';
import { uncomment } from './diagram-flow-parse';

/** A participant. */
interface Participant {
  id: string;
  lines: string[];
  actor: boolean;
}

/** An event of the sequence. */
type Event =
  | { type: 'message'; from: string; to: string; lines: string[]; dashed: boolean; head: Marker | null; tail: Marker | null; activate: boolean; deactivate: boolean }
  | { type: 'note'; placement: 'left' | 'right' | 'over'; targets: string[]; lines: string[] }
  | { type: 'open'; kind: string; lines: string[] }
  | { type: 'divide'; kind: string; lines: string[] }
  | { type: 'close' }
  | { type: 'activate'; who: string; on: boolean };

/** A sequence as written. */
export interface Sequence {
  participants: Participant[];
  events: Event[];
  numbered: boolean;
  title: string | null;
}

/** The arrows of a message, longest first, with the stroke and ends each draws. */
const ARROWS: readonly (readonly [string, boolean, Marker | null, Marker | null])[] = [
  ['<<-->>', true, 'arrow', 'arrow'],
  ['<<->>', false, 'arrow', 'arrow'],
  ['-->>', true, null, 'arrow'],
  ['->>', false, null, 'arrow'],
  ['--x', true, null, 'cross'],
  ['-x', false, null, 'cross'],
  ['--)', true, null, 'open'],
  ['-)', false, null, 'open'],
  ['-->', true, null, null],
  ['->', false, null, null],
];

/** A message line: sender, arrow, activation sign, receiver, and text. */
const MESSAGE = /^(.+?)\s*(<<-->>|<<->>|-->>|->>|--x|-x|--\)|-\)|-->|->)\s*([+-]?)\s*([^:]+?)\s*(?::(.*))?$/;

/** How far a message that returns to its own sender loops out. */
const LOOP_WIDTH = 34;

/** How tall that loop is. */
const LOOP_HEIGHT = 18;

/** How wide an activation's bar is. */
const BAR_WIDTH = 10;

/** How tall a participant's box is. */
const BOX_HEIGHT = 36;

/** How tall an actor's figure and name are. */
const ACTOR_HEIGHT = 56;

/**
 * Reads a sequence diagram.
 *
 * @param lines The lines after the header.
 * @returns The sequence.
 */
export function parseSequence(lines: readonly string[]): Sequence {
  const participants: Participant[] = [];
  const known = new Map<string, Participant>();
  const events: Event[] = [];
  const blocks: ('box' | 'frame')[] = [];
  let numbered = false;
  let title: string | null = null;
  const meet = (id: string, label?: string, actor = false): void => {
    const found = known.get(id);
    if (found === undefined) {
      const made = { id, lines: cleanLabel(label ?? id), actor };
      known.set(id, made);
      participants.push(made);
    } else if (label !== undefined) {
      found.lines = cleanLabel(label);
      found.actor = found.actor || actor;
    }
  };
  for (const raw of lines) {
    const line = uncomment(raw).trim();
    if (line === '') {
      continue;
    }
    const declared = /^(?:create\s+)?(participant|actor)\s+(.+?)(?:@\{.*\})?(?:\s+as\s+(.+))?$/i.exec(line);
    if (declared !== null) {
      meet((declared[2] ?? '').trim(), declared[3]?.trim(), declared[1]?.toLowerCase() === 'actor');
      continue;
    }
    if (/^autonumber\b/i.test(line)) {
      numbered = true;
      continue;
    }
    const titled = /^title\s*:?\s*(.+)$/i.exec(line);
    if (titled !== null) {
      title = titled[1] ?? null;
      continue;
    }
    if (/^box\b/i.test(line)) {
      blocks.push('box');
      continue;
    }
    if (/^end$/i.test(line)) {
      if (blocks.pop() === 'frame') {
        events.push({ type: 'close' });
      }
      continue;
    }
    const opened = /^(loop|alt|opt|par|critical|break|rect)\b\s*(.*)$/i.exec(line);
    if (opened !== null) {
      const kind = (opened[1] ?? '').toLowerCase();
      blocks.push('frame');
      events.push({ type: 'open', kind, lines: kind === 'rect' ? [] : cleanLabel(opened[2] ?? '') });
      continue;
    }
    const divided = /^(else|and|option)\b\s*(.*)$/i.exec(line);
    if (divided !== null) {
      events.push({ type: 'divide', kind: (divided[1] ?? '').toLowerCase(), lines: cleanLabel(divided[2] ?? '') });
      continue;
    }
    const activation = /^(activate|deactivate)\s+(.+)$/i.exec(line);
    if (activation !== null) {
      const who = (activation[2] ?? '').trim();
      meet(who);
      events.push({ type: 'activate', who, on: activation[1]?.toLowerCase() === 'activate' });
      continue;
    }
    const note = /^note\s+(left of|right of|over)\s+([^:]+?)\s*:\s*(.*)$/i.exec(line);
    if (note !== null) {
      const targets = (note[2] ?? '').split(',').map((one) => one.trim()).filter((one) => one !== '');
      for (const target of targets) {
        meet(target);
      }
      const where = (note[1] ?? '').toLowerCase();
      events.push({ type: 'note', placement: where === 'left of' ? 'left' : where === 'right of' ? 'right' : 'over', targets, lines: cleanLabel(note[3] ?? '') });
      continue;
    }
    if (/^(destroy|links?|properties|details)\b/i.test(line)) {
      continue;
    }
    const message = MESSAGE.exec(line);
    if (message !== null) {
      const from = (message[1] ?? '').trim();
      const to = (message[4] ?? '').trim();
      const arrow = ARROWS.find(([written]) => written === message[2]);
      if (from === '' || to === '' || arrow === undefined) {
        continue;
      }
      meet(from);
      meet(to);
      events.push({
        type: 'message',
        from,
        to,
        lines: cleanLabel(message[5]?.trim() ?? ''),
        dashed: arrow[1],
        tail: arrow[2],
        head: arrow[3],
        activate: message[3] === '+',
        deactivate: message[3] === '-',
      });
    }
  }
  return { participants, events, numbered, title };
}

/** A frame being laid out: where it starts, what it holds, and how many frames are nested in it. */
interface OpenFrame {
  kind: string;
  lines: string[];
  top: number;
  dividers: { y: number; lines: string[] }[];
  low: number;
  high: number;
  nested: number;
}

/**
 * Lays a sequence out.
 *
 * @param sequence The sequence.
 * @param measure Measures text.
 * @param heading The diagram's title from its front matter, or `null`.
 * @returns The scene.
 */
export function layoutSequence(sequence: Sequence, measure: Measure, heading: string | null): Scene {
  const { participants, events } = sequence;
  const column = new Map(participants.map((participant, at) => [participant.id, at]));
  const names = participants.map((participant) => wrapText(participant.lines, 180, measure, TEXT_SIZE, 600));
  const boxWidths = names.map((lines) => Math.max(widest(lines, measure, TEXT_SIZE, 600) + 24, 96));
  const header = Math.max(
    BOX_HEIGHT,
    ...participants.map((participant, at) =>
      participant.actor ? ACTOR_HEIGHT + linesHeight((names[at] ?? []).length, TEXT_SIZE) - linesHeight(1, TEXT_SIZE) : linesHeight((names[at] ?? []).length, TEXT_SIZE) + 18,
    ),
  );
  const wrapped = events.map((event) => ('lines' in event ? wrapText(event.lines, 260, measure, SMALL_SIZE) : []));
  const textWidths = wrapped.map((lines) => widest(lines, measure, SMALL_SIZE));

  // Across: each gap as small as the boxes allow, then widened until every text fits.
  const gaps = participants.slice(1).map((_, at) => ((boxWidths[at] ?? 0) + (boxWidths[at + 1] ?? 0)) / 2 + 28);
  const needs: { low: number; high: number; room: number }[] = [];
  events.forEach((event, at) => {
    const width = textWidths[at] ?? 0;
    if (event.type === 'message') {
      const a = column.get(event.from) ?? 0;
      const b = column.get(event.to) ?? 0;
      if (a === b) {
        needs.push({ low: a, high: a + 1, room: Math.max(width, LOOP_WIDTH) + 24 });
      } else {
        needs.push({ low: Math.min(a, b), high: Math.max(a, b), room: width + 28 });
      }
    } else if (event.type === 'note') {
      const at0 = column.get(event.targets[0] ?? '') ?? 0;
      if (event.placement === 'right') {
        needs.push({ low: at0, high: at0 + 1, room: width + 40 });
      } else if (event.placement === 'left') {
        needs.push({ low: at0 - 1, high: at0, room: width + 40 });
      }
    }
  });
  needs.sort((one, other) => one.high - one.low - (other.high - other.low));
  for (const need of needs) {
    if (need.low < 0 || need.high >= participants.length) {
      continue;
    }
    let distance = 0;
    for (let at = need.low; at < need.high; at += 1) {
      distance += gaps[at] ?? 0;
    }
    if (distance < need.room) {
      gaps[need.high - 1] = (gaps[need.high - 1] ?? 0) + need.room - distance;
    }
  }
  const xs: number[] = [];
  participants.forEach((_, at) => {
    xs.push(at === 0 ? 0 : (xs[at - 1] ?? 0) + (gaps[at - 1] ?? 0));
  });
  const xOf = (id: string): number => xs[column.get(id) ?? 0] ?? 0;

  // Down: the events in order.
  const shapes: Shape[] = [];
  const back: Shape[] = [];
  const front: Shape[] = [];
  const frames: OpenFrame[] = [];
  const active = new Map<string, number[]>();
  const bars: { who: string; top: number; bottom: number; depth: number }[] = [];
  let y = header + 26;
  let number = 0;
  let lastArrow = y;
  const reach = (low: number, high: number): void => {
    for (const frame of frames) {
      frame.low = Math.min(frame.low, low);
      frame.high = Math.max(frame.high, high);
    }
  };
  const depth = (who: string): number => active.get(who)?.length ?? 0;
  const turnOn = (who: string, at: number): void => {
    active.set(who, [...(active.get(who) ?? []), at]);
  };
  const turnOff = (who: string, at: number): void => {
    const stack = active.get(who) ?? [];
    const top = stack.pop();
    if (top !== undefined) {
      bars.push({ who, top, bottom: at, depth: stack.length + 1 });
    }
  };
  /**
   * Where a message leaves or reaches a lifeline: its bar's edge where it is active.
   *
   * @param who The participant.
   * @param rightward Whether the message runs to the right of this lifeline.
   * @returns The x.
   */
  const edgeOf = (who: string, rightward: boolean): number => {
    const x = xOf(who);
    const levels = depth(who);
    if (levels === 0) {
      return x;
    }
    return rightward ? x + (levels - 1) * 5 + BAR_WIDTH / 2 : x - BAR_WIDTH / 2;
  };

  /** Closes the innermost frame open now, drawing it around what it holds. */
  const closeFrame = (): void => {
    const frame = frames.pop();
    if (frame === undefined) {
      return;
    }
    const parent = frames.at(-1);
    if (parent !== undefined) {
      parent.nested = Math.max(parent.nested, frame.nested + 1);
    }
    const pad = 14 + 8 * frame.nested;
    const low = Number.isFinite(frame.low) ? frame.low : (xs[0] ?? 0);
    const high = Number.isFinite(frame.high) ? frame.high : (xs.at(-1) ?? 0);
    const box = { x: low - pad, y: frame.top, width: high - low + pad * 2, height: y + 4 - frame.top };
    reach(box.x, box.x + box.width);
    if (frame.kind === 'rect') {
      back.push({ type: 'rect', ...box, rx: 4, className: 'dg-frame-fill' });
    } else {
      back.push({ type: 'rect', ...box, rx: 4, className: 'dg-frame' });
      const tabWidth = measure(frame.kind, SMALL_SIZE, 700) + 16;
      back.push(
        {
          type: 'polygon',
          points: [
            [box.x, box.y],
            [box.x + tabWidth, box.y],
            [box.x + tabWidth, box.y + 13],
            [box.x + tabWidth - 6, box.y + 19],
            [box.x, box.y + 19],
          ],
          className: 'dg-frame-tab',
        },
        textShape(box.x + 8, box.y + 10, [frame.kind], { anchor: 'start', size: SMALL_SIZE, weight: 700, className: 'dg-frame-kind' }, measure),
      );
      if (frame.lines.length > 0) {
        back.push(textShape(box.x + tabWidth + 8, box.y + 10, [`[${frame.lines.join(' ')}]`], { anchor: 'start', size: SMALL_SIZE, className: 'dg-frame-text' }, measure));
      }
      for (const divider of frame.dividers) {
        back.push({ type: 'line', x1: box.x, y1: divider.y, x2: box.x + box.width, y2: divider.y, className: 'dg-frame-divider' });
        if (divider.lines.length > 0) {
          back.push(textShape(box.x + 8, divider.y + 12, [`[${divider.lines.join(' ')}]`], { anchor: 'start', size: SMALL_SIZE, className: 'dg-frame-text' }, measure));
        }
      }
    }
    y += 16;
  };

  events.forEach((event, at) => {
    const lines = wrapped[at] ?? [];
    const width = textWidths[at] ?? 0;
    const textHeight = lines.length === 0 ? 0 : linesHeight(lines.length, SMALL_SIZE);
    switch (event.type) {
      case 'message': {
        const arrowY = y + textHeight + (textHeight === 0 ? 0 : 4);
        if (event.activate) {
          turnOn(event.to, arrowY);
        }
        const className = event.dashed ? 'dg-message dg-message-dashed' : 'dg-message';
        if (event.from === event.to) {
          const x = edgeOf(event.from, true);
          shapes.push({
            type: 'path',
            commands: [
              { op: 'M', x, y: arrowY },
              { op: 'C', x1: x + LOOP_WIDTH, y1: arrowY - 2, x2: x + LOOP_WIDTH, y2: arrowY + LOOP_HEIGHT + 2, x, y: arrowY + LOOP_HEIGHT },
            ],
            className,
            start: event.tail,
            end: event.head,
          });
          if (lines.length > 0) {
            front.push(textShape(x + (sequence.numbered ? 14 : 6), y + textHeight / 2, lines, { anchor: 'start', size: SMALL_SIZE, className: 'dg-message-text' }, measure));
          }
          reach(x - 6, x + Math.max(LOOP_WIDTH, width + 6) + 4);
          y = arrowY + LOOP_HEIGHT + 20;
        } else {
          const rightward = xOf(event.to) > xOf(event.from);
          const startX = edgeOf(event.from, rightward);
          const endX = edgeOf(event.to, !rightward);
          shapes.push({
            type: 'path',
            commands: [
              { op: 'M', x: startX, y: arrowY },
              { op: 'L', x: endX, y: arrowY },
            ],
            className,
            start: event.tail,
            end: event.head,
          });
          const middle = (startX + endX) / 2;
          if (lines.length > 0) {
            front.push(textShape(middle, y + textHeight / 2, lines, { size: SMALL_SIZE, className: 'dg-message-text' }, measure));
          }
          reach(Math.min(startX, endX, middle - width / 2), Math.max(startX, endX, middle + width / 2));
          y = arrowY + 20;
        }
        if (sequence.numbered) {
          number += 1;
          const x = event.from === event.to ? edgeOf(event.from, true) : edgeOf(event.from, xOf(event.to) > xOf(event.from));
          front.push(
            { type: 'circle', cx: x, cy: arrowY, r: 8, className: 'dg-number' },
            textShape(x, arrowY, [String(number)], { size: 9.5, weight: 700, className: 'dg-number-text' }, measure),
          );
        }
        if (event.deactivate) {
          turnOff(event.from, arrowY);
        }
        lastArrow = arrowY;
        break;
      }
      case 'note': {
        const first = event.targets[0] ?? '';
        const last = event.targets.at(-1) ?? first;
        const noteWidth = Math.max(width + 20, 80);
        const height = textHeight + 14;
        let left: number;
        let noteRight: number;
        if (event.placement === 'over') {
          const a = Math.min(xOf(first), xOf(last));
          const b = Math.max(xOf(first), xOf(last));
          const spanned = Math.max(noteWidth, b - a + 40);
          left = (a + b) / 2 - spanned / 2;
          noteRight = left + spanned;
        } else if (event.placement === 'right') {
          left = xOf(first) + 10;
          noteRight = left + noteWidth;
        } else {
          noteRight = xOf(first) - 10;
          left = noteRight - noteWidth;
        }
        front.push(
          { type: 'rect', x: left, y, width: noteRight - left, height, rx: 4, className: 'dg-note' },
          textShape((left + noteRight) / 2, y + height / 2, lines, { size: SMALL_SIZE, className: 'dg-note-text' }, measure),
        );
        reach(left, noteRight);
        y += height + 14;
        break;
      }
      case 'open':
        frames.push({ kind: event.kind, lines, top: y, dividers: [], low: Infinity, high: -Infinity, nested: 0 });
        y += event.kind === 'rect' ? 10 : 30;
        break;
      case 'divide': {
        const frame = frames.at(-1);
        if (frame !== undefined) {
          frame.dividers.push({ y, lines });
          y += 28;
        }
        break;
      }
      case 'close':
        closeFrame();
        break;
      case 'activate':
        if (event.on) {
          turnOn(event.who, lastArrow);
        } else {
          turnOff(event.who, Math.max(lastArrow, y - 20));
        }
        break;
    }
  });
  // A frame or an activation left open ends where the sequence does.
  while (frames.length > 0) {
    closeFrame();
  }
  for (const [who, stack] of active) {
    while (stack.length > 0) {
      turnOff(who, y - 10);
    }
  }
  const bottom = y + 4;

  // Lifelines, bars, and the boxes at both ends.
  const lifelines: Shape[] = [];
  const ends: Shape[] = [];
  participants.forEach((participant, at) => {
    const x = xs[at] ?? 0;
    const lines = names[at] ?? [];
    const width = boxWidths[at] ?? 96;
    lifelines.push({ type: 'line', x1: x, y1: participant.actor ? header : linesHeight(lines.length, TEXT_SIZE) + 18, x2: x, y2: bottom, className: 'dg-lifeline' });
    for (const top of [0, bottom]) {
      if (participant.actor) {
        const figureTop = top === 0 ? 0 : bottom + 4;
        ends.push(
          { type: 'circle', cx: x, cy: figureTop + 7, r: 6, className: 'dg-actor' },
          { type: 'line', x1: x, y1: figureTop + 13, x2: x, y2: figureTop + 26, className: 'dg-actor' },
          { type: 'line', x1: x - 9, y1: figureTop + 18, x2: x + 9, y2: figureTop + 18, className: 'dg-actor' },
          { type: 'line', x1: x, y1: figureTop + 26, x2: x - 8, y2: figureTop + 35, className: 'dg-actor' },
          { type: 'line', x1: x, y1: figureTop + 26, x2: x + 8, y2: figureTop + 35, className: 'dg-actor' },
          textShape(x, figureTop + 38 + linesHeight(lines.length, TEXT_SIZE) / 2, lines, { weight: 600, className: 'dg-actor-text' }, measure),
        );
      } else {
        const height = linesHeight(lines.length, TEXT_SIZE) + 18;
        const boxTop = top === 0 ? 0 : bottom;
        ends.push(
          { type: 'rect', x: x - width / 2, y: boxTop, width, height, rx: 4, className: 'dg-participant' },
          textShape(x, boxTop + height / 2, lines, { weight: 600, className: 'dg-participant-text' }, measure),
        );
      }
    }
  });
  const barShapes: Shape[] = bars.map((bar) => ({
    type: 'rect',
    x: xOf(bar.who) - BAR_WIDTH / 2 + (bar.depth - 1) * 5,
    y: bar.top,
    width: BAR_WIDTH,
    height: Math.max(bar.bottom - bar.top, 8),
    rx: 1,
    className: 'dg-activation',
  }));
  const all = [...back.filter((shape) => shape.className === 'dg-frame-fill'), ...lifelines, ...barShapes, ...back.filter((shape) => shape.className !== 'dg-frame-fill'), ...shapes, ...front, ...ends];
  const title = heading ?? sequence.title;
  if (title !== null && title !== '') {
    all.push(textShape(Math.min(...xs.map((x, at) => x - (boxWidths[at] ?? 0) / 2)), -24, [title], { anchor: 'start', size: TITLE_SIZE, weight: 600, className: 'dg-title' }, measure));
  }
  const messages = events.filter((event) => event.type === 'message').length;
  return finishScene(
    'sequence',
    all,
    `Sequence diagram with ${counted(participants.length, 'participant', 'participants')} and ${counted(messages, 'message', 'messages')}`,
  );
}
