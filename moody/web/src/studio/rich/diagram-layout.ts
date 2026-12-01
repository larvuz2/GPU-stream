/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Diagrams written in Mermaid's syntax, read and laid out here, with no library: what kind a
 * source is, and its scene.
 *
 * The agent writes diagrams the way the web writes them, as a ```` ```mermaid ```` block, and the
 * conversation draws them itself. Drawing runs in three steps:
 *
 * 1. **Parse.** The source's front matter (`---` / `title:` / `---`) and directives (`%%{init}%%`)
 *    are set aside, its header says its kind ({@link diagramKind}), and that kind's reader turns
 *    the rest into plain data: a graph for flowcharts, state diagrams, and mind maps
 *    (`diagram-flow-parse.ts`), events for a sequence (`diagram-sequence.ts`), periods for a
 *    timeline (`diagram-timeline.ts`), and parts for a pie (`diagram-pie.ts`).
 * 2. **Lay out.** The kind's layout places everything, measuring text through the function it
 *    is handed, and returns a scene of plain shapes (`diagram-scene.ts`).
 * 3. **Draw.** The page draws the scene as SVG elements whose text React escapes
 *    (`Diagram.tsx`), so nothing in a source is ever markup.
 *
 * A source is capped before any of that ({@link MOST_SOURCE}, {@link MOST_PARTS}), so a hostile
 * or runaway block costs a bounded amount of work and says why it was not drawn.
 * @module
 */
import { parseFlowchart, parseMindmap, parseState, splitStatements, uncomment } from './diagram-flow-parse';
import { layoutGraph } from './diagram-flow';
import { layoutPie, parsePie } from './diagram-pie';
import type { Failure, Measure, Scene } from './diagram-scene';
import { layoutSequence, parseSequence } from './diagram-sequence';
import { layoutTimeline, parseTimeline } from './diagram-timeline';

/** The longest source drawn, in characters. */
export const MOST_SOURCE = 50_000;

/** The most nodes and links, messages, or events a diagram drawn may have. */
export const MOST_PARTS = 300;

/** The kinds of diagram drawn, by the word their header starts with. */
const KINDS: readonly (readonly [RegExp, string])[] = [
  [/^(?:flowchart|graph)\b/, 'flowchart'],
  [/^stateDiagram(?:-v2)?\b/, 'state'],
  [/^sequenceDiagram\b/, 'sequence'],
  [/^timeline\b/, 'timeline'],
  [/^pie\b/, 'pie'],
  [/^mindmap\b/, 'mindmap'],
];

/** Why a diagram is not drawn. */
const TOO_LARGE = 'This diagram is too large to draw here.';
const EMPTY = 'This diagram has nothing to draw yet.';
const UNKNOWN = 'This kind of diagram isn’t drawn here yet.';

/** A source with its front matter and directives set aside. */
interface Prepared {
  title: string | null;
  /** The header line, trimmed. */
  header: string;
  /** The lines after the header. */
  body: string[];
}

/**
 * Sets a source's front matter, directives, and leading comments aside.
 *
 * @param source The source.
 * @returns Its title, header, and body.
 */
function prepare(source: string): Prepared {
  let lines = source.replaceAll('\r\n', '\n').split('\n');
  let title: string | null = null;
  const firstWritten = lines.findIndex((line) => line.trim() !== '');
  if (firstWritten !== -1 && lines[firstWritten]?.trim() === '---') {
    const close = lines.findIndex((line, at) => at > firstWritten && line.trim() === '---');
    if (close !== -1) {
      for (const line of lines.slice(firstWritten + 1, close)) {
        const titled = /^title\s*:\s*(.+)$/.exec(line.trim());
        if (titled !== null) {
          title = (titled[1] ?? '').replace(/^["'](.*)["']$/, '$1');
        }
      }
      lines = lines.slice(close + 1);
    }
  }
  const kept = lines.filter((line) => !/^\s*%%\{.*\}%%\s*$/.test(line));
  const headerAt = kept.findIndex((line) => uncomment(line).trim() !== '');
  if (headerAt === -1) {
    return { title, header: '', body: [] };
  }
  return { title, header: uncomment(kept[headerAt] ?? '').trim(), body: kept.slice(headerAt + 1) };
}

/**
 * Says what kind of diagram a source is.
 *
 * @param source The source.
 * @returns The kind (`flowchart`, `state`, `sequence`, `timeline`, `pie`, or `mindmap`), or
 *   `null` for a kind not drawn here.
 */
export function diagramKind(source: string): string | null {
  const { header } = prepare(source.slice(0, MOST_SOURCE));
  return KINDS.find(([pattern]) => pattern.test(header))?.[1] ?? null;
}

/**
 * Reads and lays out a diagram.
 *
 * @param source The source, in Mermaid's syntax.
 * @param measure Measures text.
 * @returns The scene, or why it is not drawn.
 */
export function layoutDiagram(source: string, measure: Measure): Scene | Failure {
  if (source.length > MOST_SOURCE) {
    return { failure: TOO_LARGE };
  }
  const { title, header, body } = prepare(source);
  if (header === '') {
    return { failure: EMPTY };
  }
  const kind = KINDS.find(([pattern]) => pattern.test(header))?.[1] ?? null;
  const rest = header.replace(/^\S+\s*/, '');
  switch (kind) {
    case 'flowchart':
    case 'state':
    case 'mindmap': {
      // `graph TD; A-->B` writes its first statements on the header's line.
      const [first = '', ...more] = kind === 'flowchart' ? splitStatements(rest) : [rest];
      const lines = [...more, ...body];
      const graph = kind === 'flowchart' ? parseFlowchart(first, lines) : kind === 'state' ? parseState(lines) : parseMindmap(lines);
      if (graph.nodes.size === 0) {
        return { failure: EMPTY };
      }
      if (graph.nodes.size + graph.edges.length > MOST_PARTS) {
        return { failure: TOO_LARGE };
      }
      return layoutGraph(graph, measure, title);
    }
    case 'sequence': {
      const sequence = parseSequence(body);
      if (sequence.participants.length === 0) {
        return { failure: EMPTY };
      }
      if (sequence.participants.length + sequence.events.length > MOST_PARTS) {
        return { failure: TOO_LARGE };
      }
      return layoutSequence(sequence, measure, title);
    }
    case 'timeline': {
      const timeline = parseTimeline(body);
      const periods = timeline.sections.flatMap((section) => section.periods);
      if (periods.length === 0) {
        return { failure: EMPTY };
      }
      if (periods.reduce((sum, period) => sum + 1 + period.events.length, 0) > MOST_PARTS) {
        return { failure: TOO_LARGE };
      }
      return layoutTimeline(timeline, measure, title);
    }
    case 'pie': {
      const pie = parsePie(rest, body);
      if (pie.points.length === 0 || !pie.points.some((point) => point.value > 0)) {
        return { failure: EMPTY };
      }
      if (pie.points.length > MOST_PARTS) {
        return { failure: TOO_LARGE };
      }
      return layoutPie(pie, measure, title);
    }
    default:
      return { failure: UNKNOWN };
  }
}
