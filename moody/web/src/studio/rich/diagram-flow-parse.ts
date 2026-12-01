/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Reads the graph kinds of Mermaid's syntax into one graph: flowcharts, state diagrams, and mind
 * maps, which all share one layered layout (`diagram-flow.ts`).
 *
 * A flowchart is a header (`flowchart LR`, `graph TD`), then statements, one per line or parted by
 * `;`. A statement is a chain of node groups joined by links (`A & B --> C -->|yes| D`), a
 * `subgraph` that opens a cluster until its `end`, or something that only styles the drawing
 * (`classDef`, `style`, `click`), which is skipped. A node's text and shape come from the brackets
 * after its id; a link's stroke, ends, length, and text from its characters. A link may name a
 * cluster's id as an end, and is drawn to the cluster's border.
 *
 * A state diagram's transitions (`A --> B : label`) are links, `[*]` is the start or the end of
 * the state it is written in, and a composite state (`state X { ... }`) is a cluster. A mind map's
 * indented lines are a tree, drawn left to right from its root.
 *
 * The reading is forgiving, as a reader of a chat would be: a statement it cannot read is
 * skipped and the rest is drawn, and an unclosed bracket takes the rest of its line. Every scan
 * moves forward through its line, so a line costs time in proportion to its length.
 * @module
 */
import { cleanLabel, type Marker } from './diagram-scene';

/** Which way a graph's layers run. */
export type Direction = 'TB' | 'BT' | 'LR' | 'RL';

/** The outline a node is drawn with. */
export type NodeShape =
  | 'rect'
  | 'round'
  | 'stadium'
  | 'subroutine'
  | 'cylinder'
  | 'circle'
  | 'double-circle'
  | 'diamond'
  | 'hexagon'
  | 'flag'
  | 'lean-right'
  | 'lean-left'
  | 'trapezoid'
  | 'trapezoid-alt'
  | 'state'
  | 'start'
  | 'end'
  | 'bar';

/** A node of a graph. */
export interface GraphNode {
  id: string;
  /** Its text, in lines. */
  lines: string[];
  shape: NodeShape;
  /** The index of the cluster it is drawn in, or `null` for none. */
  cluster: number | null;
  /** Whether its text or shape was written, rather than the node only being named in a link. */
  defined: boolean;
}

/** How a link is stroked. */
export type Stroke = 'normal' | 'thick' | 'dotted' | 'invisible';

/** A link of a graph. */
export interface GraphEdge {
  from: string;
  to: string;
  /** Its text, in lines; empty for none. */
  lines: string[];
  stroke: Stroke;
  /** The marker at its start and at its end. */
  tail: Marker | null;
  head: Marker | null;
  /** How many layers it spans at least: longer links are written with more characters. */
  length: number;
}

/** A cluster: a subgraph, or a composite state. */
export interface GraphCluster {
  id: string;
  title: string;
  /** The cluster it is drawn in, or `null` for none. */
  parent: number | null;
}

/** A graph as written. */
export interface Graph {
  kind: 'flowchart' | 'state' | 'mindmap';
  direction: Direction;
  /** The nodes, in the order they were first named. */
  nodes: Map<string, GraphNode>;
  edges: GraphEdge[];
  clusters: GraphCluster[];
}

/** A node's brackets: what opens them, what closes them, and the shape they make. */
const SHAPES: readonly (readonly [string, readonly string[], NodeShape, NodeShape?])[] = [
  ['(((', [')))'], 'double-circle'],
  ['([', ['])'], 'stadium'],
  ['[[', [']]'], 'subroutine'],
  ['[(', [')]'], 'cylinder'],
  ['((', ['))'], 'circle'],
  ['{{', ['}}'], 'hexagon'],
  ['[/', ['/]', '\\]'], 'lean-right', 'trapezoid'],
  ['[\\', ['\\]', '/]'], 'lean-left', 'trapezoid-alt'],
  ['[', [']'], 'rect'],
  ['(', [')'], 'round'],
  ['{', ['}'], 'diamond'],
  ['>', [']'], 'flag'],
];

/** Statements that only style or annotate the drawing. */
const SKIPPED = /^(classDef|class|style|linkStyle|click|accTitle|accDescr|direction|callback|link)\b/;

/**
 * Whether a character may be part of an id.
 *
 * @param character The character.
 * @returns `true` for a letter, a digit, or an underscore.
 */
function isIdCharacter(character: string): boolean {
  return /[\p{L}\p{N}_]/u.test(character);
}

/**
 * Splits a line into statements at `;`, outside quotes and brackets.
 *
 * @param line The line.
 * @returns Its statements, trimmed, without empty ones.
 */
export function splitStatements(line: string): string[] {
  const found: string[] = [];
  let depth = 0;
  let quoted = false;
  let start = 0;
  for (let index = 0; index < line.length; index += 1) {
    const character = line.charAt(index);
    if (character === '"') {
      quoted = !quoted;
    } else if (!quoted && '[({'.includes(character)) {
      depth += 1;
    } else if (!quoted && '])}'.includes(character)) {
      depth = Math.max(0, depth - 1);
    } else if (!quoted && depth === 0 && character === ';') {
      found.push(line.slice(start, index));
      start = index + 1;
    }
  }
  found.push(line.slice(start));
  return found.map((statement) => statement.trim()).filter((statement) => statement !== '');
}

/**
 * Drops a `%%` comment from a line, outside quotes.
 *
 * @param line The line.
 * @returns The line before its comment.
 */
export function uncomment(line: string): string {
  let quoted = false;
  for (let index = 0; index < line.length - 1; index += 1) {
    const character = line.charAt(index);
    if (character === '"') {
      quoted = !quoted;
    } else if (!quoted && character === '%' && line.charAt(index + 1) === '%') {
      return line.slice(0, index);
    }
  }
  return line;
}

/**
 * Reads a direction word.
 *
 * @param word The word, such as `TD` or `LR`.
 * @returns The direction, top to bottom for anything else.
 */
export function readDirection(word: string | undefined): Direction {
  switch ((word ?? '').toUpperCase()) {
    case 'BT':
      return 'BT';
    case 'LR':
      return 'LR';
    case 'RL':
      return 'RL';
    default:
      return 'TB';
  }
}

/** A node as read from a statement. */
interface NodeRead {
  id: string;
  label: string | null;
  shape: NodeShape | null;
  end: number;
}

/** A link as read from a statement. */
interface LinkRead {
  stroke: Stroke;
  tail: Marker | null;
  head: Marker | null;
  label: string;
  length: number;
  end: number;
}

/**
 * Skips spaces.
 *
 * @param text The statement.
 * @param at Where to start.
 * @returns The first place that is not a space.
 */
function skipSpaces(text: string, at: number): number {
  let index = at;
  while (index < text.length && /\s/.test(text.charAt(index))) {
    index += 1;
  }
  return index;
}

/**
 * Reads a node: its id and the brackets after it.
 *
 * @param text The statement.
 * @param at Where the node may start.
 * @returns The node, or `null` where no id starts there.
 */
function readNode(text: string, at: number): NodeRead | null {
  let index = skipSpaces(text, at);
  const start = index;
  while (index < text.length) {
    const character = text.charAt(index);
    if (isIdCharacter(character)) {
      index += 1;
    } else if (
      (character === '-' || character === '.') &&
      index > start &&
      isIdCharacter(text.charAt(index + 1)) &&
      // `A-->B`, `A-.->B` and `A--xB` are links, not ids with a dash.
      !/^[-.]{2}/.test(text.slice(index, index + 2))
    ) {
      index += 1;
    } else {
      break;
    }
  }
  if (index === start) {
    return null;
  }
  const id = text.slice(start, index);
  let label: string | null = null;
  let shape: NodeShape | null = null;
  for (const [open, closes, made, other] of SHAPES) {
    if (!text.startsWith(open, index)) {
      continue;
    }
    // A link starting `>` would be read as a flag; a flag needs its text before any space.
    if (open === '>' && !text.slice(index + 1).includes(']')) {
      continue;
    }
    const body = readBracket(text, index + open.length, closes);
    label = body.label;
    shape = body.closer === 1 && other !== undefined ? other : made;
    index = body.end;
    break;
  }
  if (text.startsWith(':::', index)) {
    index += 3;
    while (index < text.length && /[\w-]/.test(text.charAt(index))) {
      index += 1;
    }
  }
  return { id, label, shape, end: index };
}

/**
 * Reads the text inside a node's brackets.
 *
 * @param text The statement.
 * @param at Where the text starts, just inside the opening bracket.
 * @param closes What may close the brackets.
 * @returns The text, which of the closers closed it, and where reading goes on.
 */
function readBracket(text: string, at: number, closes: readonly string[]): { label: string; closer: number; end: number } {
  let index = skipSpaces(text, at);
  if (text.charAt(index) === '"') {
    const quoteEnd = text.indexOf('"', index + 1);
    if (quoteEnd !== -1) {
      const label = text.slice(index + 1, quoteEnd);
      index = skipSpaces(text, quoteEnd + 1);
      const closer = closes.findIndex((close) => text.startsWith(close, index));
      return { label, closer: Math.max(closer, 0), end: closer === -1 ? index : index + (closes[closer]?.length ?? 0) };
    }
  }
  // An unquoted label may hold brackets of its own kind, so the closer is the one at depth zero.
  const open = closes[0]?.charAt(closes[0].length - 1) === ')' ? '(' : closes[0]?.endsWith(']') === true ? '[' : '{';
  const close = open === '(' ? ')' : open === '[' ? ']' : '}';
  let depth = 0;
  for (let scan = index; scan < text.length; scan += 1) {
    const character = text.charAt(scan);
    const closer = depth === 0 ? closes.findIndex((candidate) => text.startsWith(candidate, scan)) : -1;
    if (closer !== -1) {
      return { label: text.slice(index, scan), closer, end: scan + (closes[closer]?.length ?? 0) };
    }
    if (character === open) {
      depth += 1;
    } else if (character === close) {
      depth = Math.max(0, depth - 1);
    }
  }
  return { label: text.slice(index), closer: 0, end: text.length };
}

/**
 * Reads the marker a link ends on at its head.
 *
 * @param text The statement.
 * @param at Where the marker may be.
 * @returns The marker and its length, or nothing.
 */
function readHead(text: string, at: number): { marker: Marker | null; length: number } {
  const character = text.charAt(at);
  if (character === '>') {
    return { marker: 'arrow', length: 1 };
  }
  if ((character === 'x' || character === 'o') && !isIdCharacter(text.charAt(at + 1))) {
    return { marker: character === 'x' ? 'cross' : 'circle', length: 1 };
  }
  return { marker: null, length: 0 };
}

/**
 * Reads a link: its stroke, its ends, its length, and its text.
 *
 * @param text The statement.
 * @param at Where the link may start.
 * @returns The link, or `null` where none starts there.
 */
function readLink(text: string, at: number): LinkRead | null {
  let index = skipSpaces(text, at);
  let tail: Marker | null = null;
  const first = text.charAt(index);
  const second = text.charAt(index + 1);
  if (first === '<' && '-=.'.includes(second) && second !== '') {
    tail = 'arrow';
    index += 1;
  } else if ((first === 'o' || first === 'x') && '-='.includes(second) && second !== '' && '-=.'.includes(text.charAt(index + 2))) {
    tail = first === 'o' ? 'circle' : 'cross';
    index += 1;
  }
  const stroke = text.charAt(index);
  let label = '';
  let head: Marker | null = null;
  let length = 1;
  let kind: Stroke;
  if (stroke === '~') {
    const run = countRun(text, index, '~');
    if (run < 3) {
      return null;
    }
    index += run;
    kind = 'invisible';
  } else if (stroke === '-' && text.charAt(index + 1) === '.') {
    kind = 'dotted';
    index += 1;
    const dots = countRun(text, index, '.');
    index += dots;
    if (text.charAt(index) === '-') {
      index += 1;
      length = dots;
    } else {
      // `-. text .->`
      const close = text.indexOf('.-', index);
      if (close === -1) {
        return null;
      }
      label = text.slice(index, close).trim();
      index = close;
      length = Math.max(1, countRun(text, index, '.'));
      index += countRun(text, index, '.');
      if (text.charAt(index) !== '-') {
        return null;
      }
      index += 1;
    }
    const ending = readHead(text, index);
    head = ending.marker;
    index += ending.length;
  } else if (stroke === '-' || stroke === '=') {
    kind = stroke === '=' ? 'thick' : 'normal';
    const run = countRun(text, index, stroke);
    if (run < 2) {
      return null;
    }
    index += run;
    const ending = readHead(text, index);
    if (ending.marker !== null) {
      head = ending.marker;
      index += ending.length;
      length = Math.max(1, run - 1);
    } else if (run >= 3) {
      length = Math.max(1, run - 2);
    } else {
      // `-- text -->` or `== text ==>`
      const close = text.indexOf(stroke + stroke, index);
      if (close === -1) {
        return null;
      }
      label = text.slice(index, close).trim();
      index = close;
      const closing = countRun(text, index, stroke);
      index += closing;
      const end = readHead(text, index);
      head = end.marker;
      index += end.length;
      length = Math.max(1, closing - (end.marker === null ? 2 : 1));
    }
  } else {
    return null;
  }
  const afterLink = skipSpaces(text, index);
  if (text.charAt(afterLink) === '|') {
    const close = text.indexOf('|', afterLink + 1);
    if (close !== -1) {
      label = text.slice(afterLink + 1, close);
      index = close + 1;
    }
  }
  return { stroke: kind, tail, head, label: label.replace(/^"(.*)"$/s, '$1'), length, end: index };
}

/**
 * Counts how many times a character repeats.
 *
 * @param text The text.
 * @param at Where to start.
 * @param character The character.
 * @returns How many times it repeats from there.
 */
function countRun(text: string, at: number, character: string): number {
  let index = at;
  while (text.charAt(index) === character) {
    index += 1;
  }
  return index - at;
}

/** What a graph is put together from while its statements are read. */
class GraphBuilder {
  readonly nodes = new Map<string, GraphNode>();
  readonly edges: GraphEdge[] = [];
  readonly clusters: GraphCluster[] = [];
  /** The clusters open now, innermost last. */
  readonly open: number[] = [];

  /**
   * Names a node, giving it text and a shape where they are written.
   *
   * @param id The node's id.
   * @param label Its text, or `null` where none is written.
   * @param shape Its shape, or `null` where none is written.
   */
  name(id: string, label: string | null, shape: NodeShape | null): void {
    const inside = this.open.at(-1) ?? null;
    const found = this.nodes.get(id);
    if (found === undefined) {
      this.nodes.set(id, {
        id,
        lines: cleanLabel(label ?? id),
        shape: shape ?? 'rect',
        cluster: inside,
        defined: label !== null || shape !== null,
      });
      return;
    }
    if (label !== null) {
      found.lines = cleanLabel(label);
      found.defined = true;
    }
    if (shape !== null) {
      found.shape = shape;
      found.defined = true;
    }
    // A node named outside any cluster and then inside one is that cluster's.
    if (found.cluster === null && inside !== null) {
      found.cluster = inside;
    }
  }

  /**
   * Opens a cluster.
   *
   * @param id Its id.
   * @param title Its title.
   */
  openCluster(id: string, title: string): void {
    this.clusters.push({ id, title, parent: this.open.at(-1) ?? null });
    this.open.push(this.clusters.length - 1);
  }

  /**
   * Makes the graph.
   *
   * @param kind The kind of graph.
   * @param direction Which way its layers run.
   * @returns The graph, with the nodes that only stood for a cluster taken out.
   */
  finish(kind: Graph['kind'], direction: Direction): Graph {
    const clusterIds = new Set(this.clusters.map((cluster) => cluster.id));
    for (const [id, node] of this.nodes) {
      if (clusterIds.has(id) && !node.defined) {
        this.nodes.delete(id);
      }
    }
    return { kind, direction, nodes: this.nodes, edges: this.edges, clusters: this.clusters };
  }
}

/**
 * Reads a chain of node groups and links.
 *
 * @param statement The statement.
 * @param graph The graph it adds to.
 */
function readChain(statement: string, graph: GraphBuilder): void {
  let group = readGroup(statement, 0);
  if (group === null) {
    return;
  }
  for (const node of group.nodes) {
    graph.name(node.id, node.label, node.shape);
  }
  // Each pass reads one link and one group, and moves forward, so a statement ends the loop.
  for (;;) {
    const link = readLink(statement, group.end);
    if (link === null) {
      break;
    }
    const next = readGroup(statement, link.end);
    if (next === null) {
      break;
    }
    for (const node of next.nodes) {
      graph.name(node.id, node.label, node.shape);
    }
    for (const from of group.nodes) {
      for (const to of next.nodes) {
        graph.edges.push({
          from: from.id,
          to: to.id,
          lines: link.label.trim() === '' ? [] : cleanLabel(link.label),
          stroke: link.stroke,
          tail: link.tail,
          head: link.head,
          length: link.length,
        });
      }
    }
    group = next;
  }
}

/**
 * Reads a group of nodes joined by `&`.
 *
 * @param statement The statement.
 * @param at Where the group starts.
 * @returns The nodes and where reading goes on, or `null` where no node starts there.
 */
function readGroup(statement: string, at: number): { nodes: NodeRead[]; end: number } | null {
  const first = readNode(statement, at);
  if (first === null) {
    return null;
  }
  const nodes = [first];
  let end = first.end;
  for (;;) {
    const amp = skipSpaces(statement, end);
    if (statement.charAt(amp) !== '&') {
      break;
    }
    const next = readNode(statement, amp + 1);
    if (next === null) {
      break;
    }
    nodes.push(next);
    end = next.end;
  }
  return { nodes, end };
}

/**
 * Reads a subgraph's opening line.
 *
 * @param rest What follows `subgraph`.
 * @param count How many clusters there are so far, for an id where none is written.
 * @returns The cluster's id and title.
 */
function readSubgraph(rest: string, count: number): { id: string; title: string } {
  const titled = /^([\p{L}\p{N}_.-]+)\s*\[\s*"?(.*?)"?\s*\]$/u.exec(rest);
  if (titled !== null) {
    return { id: titled[1] ?? `cluster${count}`, title: titled[2] ?? '' };
  }
  const quoted = /^"(.*)"$/.exec(rest);
  if (quoted !== null) {
    return { id: `cluster${count}`, title: quoted[1] ?? '' };
  }
  return { id: rest === '' ? `cluster${count}` : rest, title: rest };
}

/**
 * Reads a flowchart.
 *
 * @param header The header's words after `flowchart` or `graph`.
 * @param lines The lines after the header.
 * @returns The graph.
 */
export function parseFlowchart(header: string, lines: readonly string[]): Graph {
  const direction = readDirection(header.trim().split(/\s+/)[0]);
  const graph = new GraphBuilder();
  for (const line of lines) {
    for (const statement of splitStatements(uncomment(line))) {
      const subgraph = /^subgraph\b\s*(.*)$/.exec(statement);
      if (subgraph !== null) {
        const { id, title } = readSubgraph((subgraph[1] ?? '').trim(), graph.clusters.length);
        graph.openCluster(id, cleanLabel(title).join(' '));
      } else if (statement === 'end') {
        graph.open.pop();
      } else if (!SKIPPED.test(statement)) {
        readChain(statement, graph);
      }
    }
  }
  return graph.finish('flowchart', direction);
}

/** A transition of a state diagram: `A --> B : label`. */
const TRANSITION = /^(\[\*\]|[\p{L}\p{N}_.-]+)(?::::[\w-]+)?\s*-->\s*(\[\*\]|[\p{L}\p{N}_.-]+)(?::::[\w-]+)?\s*(?::\s*(.*))?$/u;

/**
 * Reads a state diagram.
 *
 * @param lines The lines after the header.
 * @returns The graph.
 */
export function parseState(lines: readonly string[]): Graph {
  const graph = new GraphBuilder();
  let direction: Direction = 'TB';
  let inNote = false;
  /**
   * Names the start or end of the state open now.
   *
   * @param role Whether it is the start or the end.
   * @returns The node's id.
   */
  const pseudo = (role: 'start' | 'end'): string => {
    const scope = graph.open.at(-1);
    const id = `[*]${role}${scope === undefined ? '' : `:${scope}`}`;
    graph.name(id, '', role);
    return id;
  };
  for (const raw of lines) {
    const line = uncomment(raw).trim();
    if (line === '') {
      continue;
    }
    if (inNote) {
      inNote = !/^end\s+note$/i.test(line);
      continue;
    }
    if (/^note\s/i.test(line)) {
      inNote = !line.includes(':');
      continue;
    }
    const turned = /^direction\s+(\w+)$/.exec(line);
    if (turned !== null) {
      if (graph.open.length === 0) {
        direction = readDirection(turned[1]);
      }
      continue;
    }
    if (line === '}') {
      graph.open.pop();
      continue;
    }
    if (line === '--' || SKIPPED.test(line)) {
      continue;
    }
    const aliased = /^state\s+"([^"]*)"\s+as\s+([\p{L}\p{N}_.-]+)\s*(\{)?$/u.exec(line);
    if (aliased !== null) {
      const id = aliased[2] ?? '';
      if (aliased[3] === undefined) {
        graph.name(id, aliased[1] ?? id, 'state');
      } else {
        graph.openCluster(id, aliased[1] ?? id);
      }
      continue;
    }
    const special = /^state\s+([\p{L}\p{N}_.-]+)\s*<<(choice|fork|join)>>$/u.exec(line);
    if (special !== null) {
      graph.name(special[1] ?? '', '', special[2] === 'choice' ? 'diamond' : 'bar');
      continue;
    }
    const composite = /^state\s+([\p{L}\p{N}_.-]+)\s*\{$/u.exec(line);
    if (composite !== null) {
      const id = composite[1] ?? '';
      graph.openCluster(id, id);
      continue;
    }
    const declared = /^state\s+([\p{L}\p{N}_.-]+)$/u.exec(line);
    if (declared !== null) {
      graph.name(declared[1] ?? '', null, 'state');
      continue;
    }
    const transition = TRANSITION.exec(line);
    if (transition !== null) {
      const from = transition[1] === '[*]' ? pseudo('start') : (transition[1] ?? '');
      const to = transition[2] === '[*]' ? pseudo('end') : (transition[2] ?? '');
      // A state named in a transition is not defined by it, so a composite state's id stays its cluster.
      graph.name(from, null, null);
      graph.name(to, null, null);
      const label = transition[3]?.trim() ?? '';
      graph.edges.push({
        from,
        to,
        lines: label === '' ? [] : cleanLabel(label),
        stroke: 'normal',
        tail: null,
        head: 'arrow',
        length: 1,
      });
      continue;
    }
    const described = /^([\p{L}\p{N}_.-]+)\s*:\s*(.+)$/u.exec(line);
    if (described !== null) {
      const id = described[1] ?? '';
      graph.name(id, null, null);
      const node = graph.nodes.get(id);
      if (node !== undefined) {
        node.lines = [...node.lines, ...cleanLabel(described[2] ?? '')];
        node.defined = true;
      }
    }
  }
  // A state named only in a transition is still a state, drawn with its rounded corners.
  for (const node of graph.nodes.values()) {
    if (node.shape === 'rect') {
      node.shape = 'state';
    }
  }
  return graph.finish('state', direction);
}

/**
 * Reads a mind map: an indented outline whose first line is its root.
 *
 * @param lines The lines after the header.
 * @returns The graph, as a tree drawn left to right.
 */
export function parseMindmap(lines: readonly string[]): Graph {
  const graph = new GraphBuilder();
  const stack: { indent: number; id: string }[] = [];
  let count = 0;
  for (const raw of lines) {
    const line = uncomment(raw);
    if (line.trim() === '' || /^\s*::icon\(/.test(line)) {
      continue;
    }
    const indent = line.length - line.trimStart().length;
    const text = line.trim();
    const node = readNode(text, 0);
    const id = `idea${count}`;
    count += 1;
    // A mind map's node may be bare words, or an id with brackets around its text.
    const written = node !== null && node.end >= text.length && node.label !== null;
    graph.name(id, written ? node.label : text, written ? node.shape : count === 1 ? 'round' : 'rect');
    while (stack.length > 0 && (stack.at(-1)?.indent ?? 0) >= indent) {
      stack.pop();
    }
    const parent = stack.at(-1);
    if (parent !== undefined) {
      graph.edges.push({ from: parent.id, to: id, lines: [], stroke: 'normal', tail: null, head: null, length: 1 });
    }
    stack.push({ indent, id });
  }
  return graph.finish('mindmap', 'LR');
}
