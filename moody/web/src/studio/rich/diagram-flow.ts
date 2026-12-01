/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The layered layout of a graph (`diagram-flow-parse.ts`): where every node, link, and cluster of a
 * flowchart, state diagram, or mind map goes.
 *
 * The layout is the Sugiyama method, worked in one frame where layers run down and their order
 * runs across, and turned to the graph's direction at the end:
 *
 * 1. **Cycles.** A depth-first walk in the order the nodes were written turns every link back to a
 *    node still on its path around, so the graph runs one way; a turned link is drawn as written.
 * 2. **Layers.** Each node takes the lowest layer its predecessors allow (the longest path), and a
 *    node nothing leads to moves down next to what it leads to. Every link spans twice its written
 *    length, so a link's text has a layer of its own between the nodes' layers, where it takes
 *    room like a node does and nothing is drawn over it.
 * 3. **Chains.** A link spanning layers becomes a chain of points, one per layer it crosses; the
 *    middle one carries its text. A cluster becomes a left and a right border point in every
 *    layer it spans, which keeps whatever is not in it out of its box.
 * 4. **Order.** Sweeps down and up sort each layer by the mean place of what each point links to
 *    in the layer before, the order with the fewest crossings is kept, and a cluster's members are
 *    kept together, between its borders, at every depth of nesting.
 * 5. **Places.** Each layer is placed at the least squared distance from where its links pull it,
 *    weighted to keep long links straight, under the gaps each pair of neighbors needs (pool
 *    adjacent violators, solved exactly per layer); sweeps alternate down and up. A turned link
 *    pulls less, and two links between the same nodes keep a wider gap, so a link back to the
 *    node before reads as its own arc beside the forward one. The last sweeps pull each cluster's
 *    borders onto one line per side, so its box is straight and boxes beside each other stay apart.
 * 6. **Drawing.** A link is a smooth curve through every point of its chain (a centripetal
 *    Catmull-Rom spline), so its text, on its middle point, sits on the curve. The links on one
 *    side of a node are spread along it in the order of where they come from; a flat side is met
 *    square, a pointed or round outline where the line to the next point crosses it, and a
 *    cluster's border where a link names the cluster.
 *
 * Every pass is bounded by the size of the graph, which the caller has already capped.
 * @module
 */
import type { Direction, Graph, GraphEdge, NodeShape } from './diagram-flow-parse';
import {
  counted,
  finishScene,
  fitLine,
  linesHeight,
  SMALL_SIZE,
  TEXT_SIZE,
  textShape,
  TITLE_SIZE,
  widest,
  wrapText,
  type Measure,
  type PathCommand,
  type Scene,
  type Shape,
} from './diagram-scene';

/** The gap between two nodes of one layer, in pixels. */
const NODE_GAP = 34;

/** The gap between a link and its neighbor in a layer. */
const EDGE_GAP = 14;

/** The gap between two layers; nodes are two layers apart, with a layer for link text between. */
const RANK_GAP = 20;

/** The room inside a cluster's box around its members. */
const CLUSTER_PAD = 14;

/** The gap between a cluster's box and what is beside it. */
const CLUSTER_GAP = 18;

/** The band at the top of a cluster's box that holds its title. */
const TITLE_BAND = 18;

/** How far a link that returns to its own node reaches out. */
const LOOP_REACH = 32;

/** How many sweeps sort the layers' order. */
const ORDER_SWEEPS = 12;

/** How many sweeps place the layers. */
const PLACE_SWEEPS = 18;

/** How many of the last of those pull every cluster's borders straight. */
const STRAIGHT_SWEEPS = 8;

/** How hard a border is pulled to the line of its side of its cluster, against the links' pulls. */
const STRAIGHT_PULL = 60;

/** The gap between two links that join the same two nodes. */
const PAIR_GAP = 24;

/** How hard a turned link pulls its points into line, against the forward links' pull. */
const REVERSED_PULL = 0.25;

/** The shapes whose sides facing the layers are flat, so links can meet them anywhere along them. */
const FLAT_SIDES: ReadonlySet<NodeShape> = new Set(['rect', 'round', 'stadium', 'subroutine', 'cylinder', 'state', 'flag', 'bar']);

/** How many times wider than tall a decision's diamond is. */
const DIAMOND_ASPECT = 2.4;

/** A node's size on screen and its wrapped text. */
interface Sized {
  width: number;
  height: number;
  lines: string[];
}

/** A point of a layer: a node, a point of a link's chain, or a cluster's border. */
interface Item {
  kind: 'node' | 'dummy' | 'border';
  /** The node's index, for a node. */
  node: number;
  /** The link's index, for a point of its chain. */
  edge: number;
  /** The cluster it is in, or `null` for none; for a border, the cluster it bounds. */
  cluster: number | null;
  /** Which border it is: 0 left, 1 right. */
  side: 0 | 1;
  /** Its extent across the layer, and down. */
  size: number;
  depth: number;
  rank: number;
  /** Its index in its layer. */
  pos: number;
  /** Its center across the layer. */
  x: number;
  /** Room it keeps beyond its size before and after it in the layer. */
  before: number;
  after: number;
  /** Whether it carries its link's text. */
  label: boolean;
}

/** A link between points of two neighboring layers, with how hard it pulls them into line. */
interface Segment {
  upper: Item;
  lower: Item;
  weight: number;
}

/** A link as laid out: its ends resolved to nodes, and the cluster it names, if any. */
interface LaidEdge {
  edge: GraphEdge;
  from: number;
  to: number;
  /** The cluster each end names, drawn to its border instead of the node standing for it. */
  fromCluster: number | null;
  toCluster: number | null;
  /** Whether the link was turned to break a cycle. */
  reversed: boolean;
  /** Its text, wrapped, and the pill's size. */
  lines: string[];
  labelWidth: number;
  labelHeight: number;
  chain: Item[];
}

/** A box on screen. */
interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}

/**
 * Sizes a node to its text and shape.
 *
 * @param lines The node's text.
 * @param shape Its shape.
 * @param direction The graph's direction, which turns a fork's bar.
 * @param measure Measures text.
 * @returns Its size and wrapped text.
 */
function sizeNode(lines: readonly string[], shape: NodeShape, direction: Direction, measure: Measure): Sized {
  if (shape === 'start') {
    return { width: 14, height: 14, lines: [] };
  }
  if (shape === 'end') {
    return { width: 18, height: 18, lines: [] };
  }
  if (shape === 'bar') {
    return direction === 'LR' || direction === 'RL' ? { width: 7, height: 64, lines: [] } : { width: 64, height: 7, lines: [] };
  }
  const most = shape === 'diamond' ? 150 : shape === 'circle' || shape === 'double-circle' ? 120 : 220;
  const wrapped = wrapText(lines, most, measure, TEXT_SIZE);
  const textWidth = widest(wrapped, measure, TEXT_SIZE);
  const textHeight = linesHeight(wrapped.length, TEXT_SIZE);
  const height = textHeight + 18;
  switch (shape) {
    case 'circle':
    case 'double-circle': {
      const diameter = Math.max(textWidth + 22, textHeight + 22, 40) + (shape === 'double-circle' ? 8 : 0);
      return { width: diameter, height: diameter, lines: wrapped };
    }
    case 'diamond': {
      if (wrapped.length === 0) {
        return { width: 30, height: 30, lines: wrapped };
      }
      const across = textWidth + 22;
      const down = textHeight + 10;
      const width = Math.max(across + DIAMOND_ASPECT * down, 60);
      return { width, height: Math.max(width / DIAMOND_ASPECT, 40), lines: wrapped };
    }
    case 'stadium':
      return { width: textWidth + height + 4, height, lines: wrapped };
    case 'cylinder':
      return { width: Math.max(textWidth + 28, 50), height: height + 12, lines: wrapped };
    case 'subroutine':
      return { width: Math.max(textWidth + 44, 56), height, lines: wrapped };
    case 'hexagon':
    case 'flag':
    case 'lean-right':
    case 'lean-left':
    case 'trapezoid':
    case 'trapezoid-alt':
      return { width: Math.max(textWidth + 28 + height / 2, 56), height, lines: wrapped };
    default:
      return { width: Math.max(textWidth + 28, 44), height, lines: wrapped };
  }
}

/**
 * The outline of a shape that has corners, as points.
 *
 * @param shape The shape.
 * @param box Its box.
 * @returns Its points, or `null` for a shape drawn without corners.
 */
function outline(shape: NodeShape, box: Box): [number, number][] | null {
  const x0 = box.x;
  const y0 = box.y;
  const x1 = box.x + box.width;
  const y1 = box.y + box.height;
  const cx = box.x + box.width / 2;
  const cy = box.y + box.height / 2;
  const k = box.height / 4;
  switch (shape) {
    case 'diamond':
      return [
        [cx, y0],
        [x1, cy],
        [cx, y1],
        [x0, cy],
      ];
    case 'hexagon':
      return [
        [x0 + k, y0],
        [x1 - k, y0],
        [x1, cy],
        [x1 - k, y1],
        [x0 + k, y1],
        [x0, cy],
      ];
    case 'flag':
      return [
        [x0, y0],
        [x1, y0],
        [x1, y1],
        [x0, y1],
        [x0 + k, cy],
      ];
    case 'lean-right':
      return [
        [x0 + k, y0],
        [x1, y0],
        [x1 - k, y1],
        [x0, y1],
      ];
    case 'lean-left':
      return [
        [x0, y0],
        [x1 - k, y0],
        [x1, y1],
        [x0 + k, y1],
      ];
    case 'trapezoid':
      return [
        [x0 + k, y0],
        [x1 - k, y0],
        [x1, y1],
        [x0, y1],
      ];
    case 'trapezoid-alt':
      return [
        [x0, y0],
        [x1, y0],
        [x1 - k, y1],
        [x0 + k, y1],
      ];
    default:
      return null;
  }
}

/**
 * Finds where a line from a shape's center toward a point leaves the shape.
 *
 * @param shape The shape.
 * @param box Its box.
 * @param tx The point's x.
 * @param ty The point's y.
 * @returns The point on the shape's border.
 */
function borderPoint(shape: NodeShape, box: Box, tx: number, ty: number): [number, number] {
  const cx = box.x + box.width / 2;
  const cy = box.y + box.height / 2;
  const dx = tx - cx;
  const dy = ty - cy;
  if (dx === 0 && dy === 0) {
    return [cx, cy];
  }
  if (shape === 'circle' || shape === 'double-circle' || shape === 'start' || shape === 'end') {
    const length = Math.hypot(dx, dy);
    const r = box.width / 2;
    return [cx + (dx / length) * r, cy + (dy / length) * r];
  }
  const points = outline(shape, box);
  if (points !== null) {
    let best = Infinity;
    for (let index = 0; index < points.length; index += 1) {
      const [ax, ay] = points[index] ?? [0, 0];
      const [bx, by] = points[(index + 1) % points.length] ?? [0, 0];
      // Where the ray from the center meets this side: center + t (dx, dy) = a + s (b - a).
      const ex = bx - ax;
      const ey = by - ay;
      const denominator = dx * ey - dy * ex;
      if (Math.abs(denominator) < 1e-9) {
        continue;
      }
      const t = ((ax - cx) * ey - (ay - cy) * ex) / denominator;
      const s = ((ax - cx) * dy - (ay - cy) * dx) / denominator;
      if (t > 0 && s >= -1e-6 && s <= 1 + 1e-6) {
        best = Math.min(best, t);
      }
    }
    if (Number.isFinite(best)) {
      return [cx + dx * best, cy + dy * best];
    }
  }
  return rectanglePoint(box, dx, dy);
}

/**
 * Finds where a line from a box's center leaves the box.
 *
 * @param box The box.
 * @param dx The line's direction across.
 * @param dy The line's direction down.
 * @returns The point on the box's border.
 */
function rectanglePoint(box: Box, dx: number, dy: number): [number, number] {
  const cx = box.x + box.width / 2;
  const cy = box.y + box.height / 2;
  const scale = Math.min(
    dx === 0 ? Infinity : box.width / 2 / Math.abs(dx),
    dy === 0 ? Infinity : box.height / 2 / Math.abs(dy),
  );
  return [cx + dx * scale, cy + dy * scale];
}

/**
 * Whether a point is inside a box.
 *
 * @param box The box.
 * @param x The point's x.
 * @param y The point's y.
 * @returns `true` inside or on the border.
 */
function inside(box: Box, x: number, y: number): boolean {
  return x >= box.x && x <= box.x + box.width && y >= box.y && y <= box.y + box.height;
}

/**
 * Finds where a segment from inside a box to outside it crosses the box's border.
 *
 * @param box The box.
 * @param from The point inside.
 * @param to The point outside.
 * @returns The crossing.
 */
function boxCrossing(box: Box, from: [number, number], to: [number, number]): [number, number] {
  let low = 0;
  let high = 1;
  // Bisection is plenty for a pixel, and needs no case for each side.
  for (let step = 0; step < 24; step += 1) {
    const middle = (low + high) / 2;
    const x = from[0] + (to[0] - from[0]) * middle;
    const y = from[1] + (to[1] - from[1]) * middle;
    if (inside(box, x, y)) {
      low = middle;
    } else {
      high = middle;
    }
  }
  return [from[0] + (to[0] - from[0]) * high, from[1] + (to[1] - from[1]) * high];
}

/**
 * Counts the crossings between two neighboring layers.
 *
 * @param segments The links from the upper layer to the lower.
 * @returns How many pairs of them cross.
 */
function crossingsBetween(segments: readonly Segment[]): number {
  const sorted = [...segments].sort((one, other) => one.upper.pos - other.upper.pos || one.lower.pos - other.lower.pos);
  const lower = sorted.map((segment) => segment.lower.pos);
  return inversions(lower);
}

/**
 * Counts the pairs of a list that are out of order, by merge sort.
 *
 * @param values The list.
 * @returns How many pairs `i < j` have `values[i] > values[j]`.
 */
function inversions(values: number[]): number {
  if (values.length < 2) {
    return 0;
  }
  const middle = values.length >> 1;
  const left = values.slice(0, middle);
  const right = values.slice(middle);
  let count = inversions(left) + inversions(right);
  let i = 0;
  let j = 0;
  let k = 0;
  while (i < left.length && j < right.length) {
    const a = left[i] ?? 0;
    const b = right[j] ?? 0;
    if (a <= b) {
      values[k] = a;
      i += 1;
    } else {
      values[k] = b;
      j += 1;
      count += left.length - i;
    }
    k += 1;
  }
  while (i < left.length) {
    values[k] = left[i] ?? 0;
    i += 1;
    k += 1;
  }
  while (j < right.length) {
    values[k] = right[j] ?? 0;
    j += 1;
    k += 1;
  }
  return count;
}

/**
 * Places a layer as close as it can be to where it is pulled, keeping each pair of neighbors at
 * least its gap apart: the weighted least-squares fit under order constraints, by pool adjacent
 * violators.
 *
 * @param wanted Where each item is pulled to.
 * @param weights How hard each is pulled.
 * @param gaps The least distance between each item and the next.
 * @returns The places.
 */
function fitLayer(wanted: readonly number[], weights: readonly number[], gaps: readonly number[]): number[] {
  const offsets: number[] = [0];
  for (let index = 1; index < wanted.length; index += 1) {
    offsets.push((offsets[index - 1] ?? 0) + (gaps[index - 1] ?? 0));
  }
  // With y = x - offset, the gaps become y never decreasing: an isotonic fit.
  const blocks: { weight: number; total: number; count: number }[] = [];
  for (let index = 0; index < wanted.length; index += 1) {
    const weight = Math.max(weights[index] ?? 0, 1e-3);
    blocks.push({ weight, total: weight * ((wanted[index] ?? 0) - (offsets[index] ?? 0)), count: 1 });
    for (;;) {
      const top = blocks.at(-1);
      const below = blocks.at(-2);
      if (top === undefined || below === undefined || below.total / below.weight < top.total / top.weight) {
        break;
      }
      blocks.pop();
      blocks.pop();
      blocks.push({ weight: below.weight + top.weight, total: below.total + top.total, count: below.count + top.count });
    }
  }
  const placed: number[] = [];
  for (const block of blocks) {
    const value = block.total / block.weight;
    for (let step = 0; step < block.count; step += 1) {
      placed.push(value + (offsets[placed.length] ?? 0));
    }
  }
  return placed;
}

/**
 * Lays a graph out.
 *
 * @param graph The graph.
 * @param measure Measures text.
 * @param title The diagram's title, drawn above it, or `null`.
 * @returns The scene.
 */
export function layoutGraph(graph: Graph, measure: Measure, title: string | null): Scene {
  const direction = graph.direction;
  const across = direction === 'LR' || direction === 'RL';
  const nodes = [...graph.nodes.values()];
  const index = new Map(nodes.map((node, at) => [node.id, at]));
  const sizes = nodes.map((node) => sizeNode(node.lines, node.shape, direction, measure));

  // Clusters: their ancestry, the nodes in each, and which to draw.
  const clusters = graph.clusters;
  const clusterIndex = new Map(clusters.map((cluster, at) => [cluster.id, at]));
  const chains = clusters.map((_, at) => {
    const chain: number[] = [];
    let current: number | null = at;
    // A cluster's parent was opened before it, so the walk ends at the top.
    while (current !== null && chain.length <= clusters.length) {
      chain.unshift(current);
      current = clusters[current]?.parent ?? null;
    }
    return chain;
  });
  const chainOf = (cluster: number | null): readonly number[] => (cluster === null ? [] : (chains[cluster] ?? []));
  const membersOf = clusters.map((_, at) =>
    nodes.flatMap((node, nodeAt) => (chainOf(node.cluster).includes(at) ? [nodeAt] : [])),
  );
  const common = (one: number | null, other: number | null): number | null => {
    const a = chainOf(one);
    const b = chainOf(other);
    let found: number | null = null;
    for (let depth = 0; depth < Math.min(a.length, b.length) && a[depth] === b[depth]; depth += 1) {
      found = a[depth] ?? null;
    }
    return found;
  };

  // Links: ends resolved, a cluster's end standing in for by one of its nodes.
  const loops: { node: number; lines: string[]; edge: GraphEdge }[] = [];
  const edges: LaidEdge[] = [];
  for (const edge of graph.edges) {
    const fromCluster = index.has(edge.from) ? null : (clusterIndex.get(edge.from) ?? null);
    const toCluster = index.has(edge.to) ? null : (clusterIndex.get(edge.to) ?? null);
    const from = fromCluster === null ? index.get(edge.from) : membersOf[fromCluster]?.at(-1);
    const to = toCluster === null ? index.get(edge.to) : membersOf[toCluster]?.[0];
    if (from === undefined || to === undefined) {
      continue;
    }
    const lines = wrapText(edge.lines, 160, measure, SMALL_SIZE);
    if (from === to) {
      if (fromCluster === null && toCluster === null) {
        loops.push({ node: from, lines, edge });
      }
      continue;
    }
    // A link between a node and a cluster it is in has no border to cross.
    if (
      (fromCluster !== null && chainOf(nodes[to]?.cluster ?? null).includes(fromCluster)) ||
      (toCluster !== null && chainOf(nodes[from]?.cluster ?? null).includes(toCluster))
    ) {
      continue;
    }
    edges.push({
      edge,
      from,
      to,
      fromCluster,
      toCluster,
      reversed: false,
      lines,
      labelWidth: lines.length === 0 ? 0 : widest(lines, measure, SMALL_SIZE) + 12,
      labelHeight: lines.length === 0 ? 0 : linesHeight(lines.length, SMALL_SIZE) + 4,
      chain: [],
    });
  }

  // 1. Cycles: a depth-first walk turns every link back to a node on its path.
  const outgoing = nodes.map((): number[] => []);
  edges.forEach((edge, at) => {
    outgoing[edge.from]?.push(at);
  });
  const state = nodes.map(() => 0);
  for (let start = 0; start < nodes.length; start += 1) {
    if (state[start] !== 0) {
      continue;
    }
    const stack: [number, number][] = [[start, 0]];
    state[start] = 1;
    while (stack.length > 0) {
      const top = stack.at(-1);
      if (top === undefined) {
        break;
      }
      const [node, next] = top;
      const out = outgoing[node] ?? [];
      if (next >= out.length) {
        state[node] = 2;
        stack.pop();
        continue;
      }
      top[1] = next + 1;
      const edge = edges[out[next] ?? -1];
      if (edge === undefined) {
        continue;
      }
      if (state[edge.to] === 1) {
        edge.reversed = true;
      } else if (state[edge.to] === 0) {
        state[edge.to] = 1;
        stack.push([edge.to, 0]);
      }
    }
  }
  const upper = (edge: LaidEdge): number => (edge.reversed ? edge.to : edge.from);
  const lower = (edge: LaidEdge): number => (edge.reversed ? edge.from : edge.to);
  const span = (edge: LaidEdge): number => 2 * Math.max(1, edge.edge.length);

  // 2. Layers: the longest path, with sources moved down next to what they lead to.
  const indegree = nodes.map(() => 0);
  const downward = nodes.map((): number[] => []);
  const upward = nodes.map((): number[] => []);
  edges.forEach((edge, at) => {
    indegree[lower(edge)] = (indegree[lower(edge)] ?? 0) + 1;
    downward[upper(edge)]?.push(at);
    upward[lower(edge)]?.push(at);
  });
  const queue = nodes.flatMap((_, at) => (indegree[at] === 0 ? [at] : []));
  const sorted: number[] = [];
  const remaining = [...indegree];
  // The queue grows as it is read: every node joins it once, when its last predecessor is placed.
  for (const node of queue) {
    sorted.push(node);
    for (const at of downward[node] ?? []) {
      const edge = edges[at];
      if (edge === undefined) {
        continue;
      }
      const target = lower(edge);
      remaining[target] = (remaining[target] ?? 0) - 1;
      if (remaining[target] === 0) {
        queue.push(target);
      }
    }
  }
  const rank = nodes.map(() => 0);
  for (const node of sorted) {
    for (const at of downward[node] ?? []) {
      const edge = edges[at];
      if (edge !== undefined) {
        rank[lower(edge)] = Math.max(rank[lower(edge)] ?? 0, (rank[node] ?? 0) + span(edge));
      }
    }
  }
  for (const node of [...sorted].reverse()) {
    const below = downward[node] ?? [];
    if ((upward[node] ?? []).length === 0 && below.length > 0) {
      rank[node] = Math.min(
        ...below.map((at) => {
          const edge = edges[at];
          return edge === undefined ? Infinity : (rank[lower(edge)] ?? 0) - span(edge);
        }),
      );
    }
  }
  const lowest = Math.min(0, ...rank);
  for (let at = 0; at < rank.length; at += 1) {
    rank[at] = (rank[at] ?? 0) - lowest;
  }
  const layerCount = Math.max(0, ...rank) + 1;

  // 3. Chains: the items of every layer.
  const layers: Item[][] = Array.from({ length: layerCount }, (): Item[] => []);
  const item = (fields: Partial<Item> & Pick<Item, 'kind' | 'rank'>): Item => {
    const made: Item = {
      node: -1,
      edge: -1,
      cluster: null,
      side: 0,
      size: 0,
      depth: 0,
      pos: 0,
      x: 0,
      before: 0,
      after: 0,
      label: false,
      ...fields,
    };
    layers[made.rank]?.push(made);
    return made;
  };
  const nodeItems = nodes.map((node, at) => {
    const size = sizes[at] ?? { width: 0, height: 0, lines: [] };
    return item({
      kind: 'node',
      node: at,
      rank: rank[at] ?? 0,
      cluster: node.cluster,
      size: across ? size.height : size.width,
      depth: across ? size.width : size.height,
    });
  });
  for (const loop of loops) {
    const host = nodeItems[loop.node];
    if (host !== undefined) {
      host.after += LOOP_REACH + (across ? linesHeight(loop.lines.length, SMALL_SIZE) : widest(loop.lines, measure, SMALL_SIZE) + 8);
    }
  }
  const segments: Segment[] = [];
  edges.forEach((edge, at) => {
    const top = nodeItems[upper(edge)];
    const bottom = nodeItems[lower(edge)];
    if (top === undefined || bottom === undefined) {
      return;
    }
    const cluster = common(nodes[edge.from]?.cluster ?? null, nodes[edge.to]?.cluster ?? null);
    const middle = Math.floor((top.rank + bottom.rank) / 2);
    const chain: Item[] = [top];
    for (let layer = top.rank + 1; layer < bottom.rank; layer += 1) {
      const carries = layer === middle && edge.lines.length > 0;
      chain.push(
        item({
          kind: 'dummy',
          edge: at,
          rank: layer,
          cluster,
          label: carries,
          size: carries ? (across ? edge.labelHeight : edge.labelWidth) : 0,
          depth: carries ? (across ? edge.labelWidth : edge.labelHeight) : 0,
        }),
      );
    }
    chain.push(bottom);
    for (let step = 0; step + 1 < chain.length; step += 1) {
      const a = chain[step];
      const b = chain[step + 1];
      if (a !== undefined && b !== undefined) {
        const dummies = Number(a.kind === 'dummy') + Number(b.kind === 'dummy');
        // A turned link pulls less, so the forward link between the same two nodes keeps the straight line.
        const pull = (dummies === 2 ? 8 : dummies === 1 ? 2 : 1) * (edge.reversed ? REVERSED_PULL : 1);
        segments.push({ upper: a, lower: b, weight: pull });
      }
    }
    edge.chain = chain;
  });
  const spans = clusters.map((_, at) => {
    const ranks = (membersOf[at] ?? []).map((node) => rank[node] ?? 0);
    return ranks.length === 0 ? null : { low: Math.min(...ranks), high: Math.max(...ranks) };
  });
  const titleAcross = across;
  const borderSegments: Segment[] = [];
  const borders = clusters.map((_, at) => {
    const found = spans[at];
    const made: [Item, Item][] = [];
    if (found === null || found === undefined) {
      return made;
    }
    for (let layer = found.low; layer <= found.high; layer += 1) {
      const pair: [Item, Item] = [
        item({ kind: 'border', rank: layer, cluster: at, side: 0, after: titleAcross ? TITLE_BAND : 0 }),
        item({ kind: 'border', rank: layer, cluster: at, side: 1 }),
      ];
      const previous = made.at(-1);
      if (previous !== undefined) {
        borderSegments.push({ upper: previous[0], lower: pair[0], weight: 8 }, { upper: previous[1], lower: pair[1], weight: 8 });
      }
      made.push(pair);
    }
    return made;
  });

  // 4. Order: barycenter sweeps, clusters kept together.
  const ups = new Map<Item, Segment[]>();
  const downs = new Map<Item, Segment[]>();
  for (const segment of [...segments, ...borderSegments]) {
    ups.set(segment.lower, [...(ups.get(segment.lower) ?? []), segment]);
    downs.set(segment.upper, [...(downs.get(segment.upper) ?? []), segment]);
  }
  const depthOf = (cluster: number | null): number => chainOf(cluster).length;
  const leftBorder = (cluster: number, layer: number): Item | undefined =>
    borders[cluster]?.find(([left]) => left.rank === layer)?.[0];
  const rightBorder = (cluster: number, layer: number): Item | undefined =>
    borders[cluster]?.find(([, right]) => right.rank === layer)?.[1];

  /**
   * Sorts one layer by keys, keeping every cluster's members together between its borders.
   *
   * @param layer The layer's items.
   * @param key Each item's key.
   * @returns The layer in its new order.
   */
  const arrange = (layer: readonly Item[], key: ReadonlyMap<Item, number>): Item[] => {
    const rankAt = layer[0]?.rank ?? 0;
    const sortScope = (scope: number | null, members: readonly Item[]): Item[] => {
      const scopeDepth = depthOf(scope);
      const units: { value: number; first: number; items: Item[] }[] = [];
      const clusterUnits = new Map<number, Item[]>();
      for (const member of members) {
        if (member.kind === 'border' && member.cluster === scope) {
          continue;
        }
        const chain = chainOf(member.cluster);
        const child = member.kind === 'border' && chain.length === scopeDepth + 1 ? member.cluster : chain[scopeDepth];
        if (child === undefined || child === null || (member.kind !== 'border' && member.cluster === scope)) {
          units.push({ value: key.get(member) ?? member.pos, first: member.pos, items: [member] });
        } else {
          clusterUnits.set(child, [...(clusterUnits.get(child) ?? []), member]);
        }
      }
      for (const [child, items] of clusterUnits) {
        const counted = items.filter((one) => one.kind !== 'border');
        const valued = counted.length > 0 ? counted : items;
        const value = valued.reduce((sum, one) => sum + (key.get(one) ?? one.pos), 0) / valued.length;
        const inner = sortScope(child, items);
        const left = leftBorder(child, rankAt);
        const right = rightBorder(child, rankAt);
        units.push({
          value,
          first: Math.min(...items.map((one) => one.pos)),
          items: [...(left === undefined ? [] : [left]), ...inner, ...(right === undefined ? [] : [right])],
        });
      }
      units.sort((one, other) => one.value - other.value || one.first - other.first);
      return units.flatMap((unit) => unit.items);
    };
    return sortScope(null, layer);
  };

  const renumber = (layer: Item[]): void => {
    layer.forEach((one, at) => {
      one.pos = at;
    });
  };
  for (const layer of layers) {
    const seed = new Map<Item, number>(
      layer.map((one) => [one, one.kind === 'node' ? one.node : one.kind === 'dummy' ? (edges[one.edge]?.from ?? 0) + 0.5 : 0]),
    );
    layer.forEach((one, at) => {
      one.pos = at;
    });
    const arranged = arrange(layer, seed);
    layer.splice(0, layer.length, ...arranged);
    renumber(layer);
  }
  const segmentsBelow = layers.map((_, layer) => segments.filter((segment) => segment.upper.rank === layer));
  const crossings = (): number => segmentsBelow.reduce((sum, below) => sum + crossingsBetween(below), 0);
  let best = layers.map((layer) => [...layer]);
  let fewest = segments.length > 0 ? crossings() : 0;
  for (let sweep = 0; sweep < ORDER_SWEEPS && fewest > 0; sweep += 1) {
    const down = sweep % 2 === 0;
    for (let step = 1; step < layers.length; step += 1) {
      const layerAt = down ? step : layers.length - 1 - step;
      const layer = layers[layerAt];
      if (layer === undefined) {
        continue;
      }
      const key = new Map<Item, number>();
      for (const one of layer) {
        const links = (down ? ups.get(one) : downs.get(one)) ?? [];
        if (links.length > 0) {
          key.set(one, links.reduce((sum, link) => sum + (down ? link.upper.pos : link.lower.pos), 0) / links.length);
        }
      }
      layer.splice(0, layer.length, ...arrange(layer, key));
      renumber(layer);
    }
    const count = crossings();
    // A later order that crosses no more is kept: it has had more sweeps to settle.
    if (count <= fewest) {
      fewest = count;
      best = layers.map((layer) => [...layer]);
    }
  }
  best.forEach((layer, at) => {
    layers[at] = layer;
    renumber(layer);
  });

  // 5. Places: each layer fit to its pulls under its gaps.
  // Two links between the same two nodes, either way, are kept further apart, so each reads as its own arc.
  const pairOf = (at: number): string => {
    const edge = edges[at];
    return edge === undefined ? '' : `${Math.min(edge.from, edge.to)}:${Math.max(edge.from, edge.to)}`;
  };
  const gapBetween = (a: Item, b: Item): number => {
    let gap: number;
    if (a.kind === 'border' && b.kind === 'border') {
      gap = a.side === 1 && b.side === 0 ? CLUSTER_GAP : a.side === b.side ? CLUSTER_PAD : 12;
    } else if (a.kind === 'border') {
      gap = a.side === 0 ? CLUSTER_PAD : CLUSTER_GAP;
    } else if (b.kind === 'border') {
      gap = b.side === 1 ? CLUSTER_PAD : CLUSTER_GAP;
    } else if (a.kind === 'node' && b.kind === 'node') {
      gap = NODE_GAP;
    } else if (a.kind === 'dummy' && b.kind === 'dummy' && pairOf(a.edge) === pairOf(b.edge)) {
      gap = PAIR_GAP;
    } else {
      gap = EDGE_GAP;
    }
    return a.size / 2 + a.after + gap + b.before + b.size / 2;
  };
  for (const layer of layers) {
    let x = 0;
    layer.forEach((one, at) => {
      const previous = layer[at - 1];
      x += previous === undefined ? one.size / 2 : gapBetween(previous, one);
      one.x = x;
    });
  }
  for (let sweep = 0; sweep < PLACE_SWEEPS; sweep += 1) {
    const both = sweep >= PLACE_SWEEPS - 2;
    const down = sweep % 2 === 0;
    // In the last sweeps every border is pulled hard to the mean of its side of the cluster, so the
    // borders meet on one line: a box is drawn straight, and two boxes beside each other in one
    // layer stay apart in every layer.
    const straighten = sweep >= PLACE_SWEEPS - STRAIGHT_SWEEPS;
    const outermost = borders.map((pairs) => ({
      left: pairs.reduce((sum, [left]) => sum + left.x, 0) / Math.max(1, pairs.length),
      right: pairs.reduce((sum, [, right]) => sum + right.x, 0) / Math.max(1, pairs.length),
    }));
    for (let step = 0; step < layers.length; step += 1) {
      const layer = layers[down ? step : layers.length - 1 - step];
      if (layer === undefined || layer.length === 0) {
        continue;
      }
      const wanted: number[] = [];
      const weights: number[] = [];
      for (const one of layer) {
        const extreme = outermost[one.cluster ?? -1];
        if (straighten && one.kind === 'border' && extreme !== undefined) {
          wanted.push(one.side === 0 ? extreme.left : extreme.right);
          weights.push(STRAIGHT_PULL);
          continue;
        }
        const links = [...(down || both ? (ups.get(one) ?? []) : []), ...(!down || both ? (downs.get(one) ?? []) : [])];
        const total = links.reduce((sum, link) => sum + link.weight, 0);
        if (total === 0) {
          wanted.push(one.x);
          weights.push(0.05);
        } else {
          wanted.push(links.reduce((sum, link) => sum + link.weight * (link.upper === one ? link.lower.x : link.upper.x), 0) / total);
          weights.push(total);
        }
      }
      const gaps = layer.slice(1).map((one, at) => gapBetween(layer[at] ?? one, one));
      fitLayer(wanted, weights, gaps).forEach((x, at) => {
        const one = layer[at];
        if (one !== undefined) {
          one.x = x;
        }
      });
    }
  }

  // The layers down: each as deep as its deepest item, with room for the clusters that start or end at it.
  const depths = layers.map((layer) => Math.max(0, ...layer.map((one) => one.depth)));
  const titleLow = direction === 'TB';
  const titleHigh = direction === 'BT';
  const startOffset: number[] = [];
  const endOffset: number[] = [];
  for (let at = clusters.length - 1; at >= 0; at -= 1) {
    const own = spans[at];
    if (own === null || own === undefined) {
      startOffset[at] = 0;
      endOffset[at] = 0;
      continue;
    }
    let innerStart = 0;
    let innerEnd = 0;
    clusters.forEach((cluster, child) => {
      const inner = spans[child];
      if (cluster.parent === at && inner !== null && inner !== undefined) {
        innerStart = inner.low === own.low ? Math.max(innerStart, startOffset[child] ?? 0) : innerStart;
        innerEnd = inner.high === own.high ? Math.max(innerEnd, endOffset[child] ?? 0) : innerEnd;
      }
    });
    startOffset[at] = CLUSTER_PAD + (titleLow ? TITLE_BAND : 0) + innerStart;
    endOffset[at] = CLUSTER_PAD + (titleHigh ? TITLE_BAND : 0) + innerEnd;
  }
  const extraBefore = layers.map(() => 0);
  const extraAfter = layers.map(() => 0);
  spans.forEach((own, at) => {
    if (own !== null) {
      extraBefore[own.low] = Math.max(extraBefore[own.low] ?? 0, startOffset[at] ?? 0);
      extraAfter[own.high] = Math.max(extraAfter[own.high] ?? 0, endOffset[at] ?? 0);
    }
  });
  const tops: number[] = [];
  layers.forEach((_, at) => {
    tops.push(
      at === 0
        ? (extraBefore[0] ?? 0)
        : (tops[at - 1] ?? 0) + (depths[at - 1] ?? 0) + (extraAfter[at - 1] ?? 0) + RANK_GAP + (extraBefore[at] ?? 0),
    );
  });
  const centerOf = (layer: number): number => (tops[layer] ?? 0) + (depths[layer] ?? 0) / 2;

  // 6. Drawing, in the graph's direction.
  const screen = (x: number, y: number): [number, number] => {
    switch (direction) {
      case 'TB':
        return [x, y];
      case 'BT':
        return [x, -y];
      case 'LR':
        return [y, x];
      case 'RL':
        return [-y, x];
    }
  };
  const nodeBox = (at: number): Box => {
    const one = nodeItems[at];
    const size = sizes[at] ?? { width: 0, height: 0, lines: [] };
    const [cx, cy] = screen(one?.x ?? 0, centerOf(one?.rank ?? 0));
    return { x: cx - size.width / 2, y: cy - size.height / 2, width: size.width, height: size.height };
  };
  const clusterBoxes = clusters.map((_, at): Box | null => {
    const own = spans[at];
    const pairs = borders[at] ?? [];
    if (own === null || own === undefined || pairs.length === 0) {
      return null;
    }
    const low = Math.min(...pairs.map(([left]) => left.x));
    const high = Math.max(...pairs.map(([, right]) => right.x));
    const top = (tops[own.low] ?? 0) - (startOffset[at] ?? 0);
    const bottom = (tops[own.high] ?? 0) + (depths[own.high] ?? 0) + (endOffset[at] ?? 0);
    const [ax, ay] = screen(low, top);
    const [bx, by] = screen(high, bottom);
    return { x: Math.min(ax, bx), y: Math.min(ay, by), width: Math.abs(bx - ax), height: Math.abs(by - ay) };
  });

  const shapes: Shape[] = [];
  // Outer clusters first, so an inner one is drawn over its parent's box.
  const clusterOrder = clusters.map((_, at) => at).sort((one, other) => depthOf(one) - depthOf(other));
  for (const at of clusterOrder) {
    const box = clusterBoxes[at];
    if (box === null || box === undefined) {
      continue;
    }
    shapes.push({ type: 'rect', ...box, rx: 6, className: 'dg-cluster' });
    const titleText = fitLine(clusters[at]?.title ?? '', box.width - 20, measure, SMALL_SIZE, 600);
    if (titleText !== '') {
      shapes.push(textShape(box.x + 10, box.y + 13, [titleText], { anchor: 'start', size: SMALL_SIZE, weight: 600, className: 'dg-cluster-title' }, measure));
    }
  }

  // Where links meet nodes: the links on one side of a node are spread along it in the order of
  // where they come from, so they never all meet at one point.
  const ports = new Map<string, number>();
  const sides = new Map<string, { key: string; toward: number; edge: number }[]>();
  const attach = (where: string, entry: { key: string; toward: number; edge: number }): void => {
    sides.set(where, [...(sides.get(where) ?? []), entry]);
  };
  edges.forEach((edge, at) => {
    const first = edge.chain[0];
    const second = edge.chain[1];
    const last = edge.chain.at(-1);
    const before = edge.chain.at(-2);
    if (edge.edge.stroke === 'invisible' || first === undefined || second === undefined || last === undefined || before === undefined) {
      return;
    }
    if ((edge.reversed ? edge.toCluster : edge.fromCluster) === null) {
      attach(`${first.node}:after`, { key: `${at}:upper`, toward: second.x, edge: at });
    }
    if ((edge.reversed ? edge.fromCluster : edge.toCluster) === null) {
      attach(`${last.node}:before`, { key: `${at}:lower`, toward: before.x, edge: at });
    }
  });
  for (const [where, list] of sides) {
    const size = nodeItems[Number(where.split(':')[0])]?.size ?? 0;
    list.sort((one, other) => one.toward - other.toward || one.edge - other.edge);
    const step = list.length > 1 ? Math.min(16, (size * 0.6) / (list.length - 1)) : 0;
    list.forEach((one, order) => {
      ports.set(one.key, (order - (list.length - 1) / 2) * step);
    });
  }
  const rankUnit: [number, number] = direction === 'TB' ? [0, 1] : direction === 'BT' ? [0, -1] : direction === 'LR' ? [1, 0] : [-1, 0];
  /**
   * Finds where a link meets a node.
   *
   * A side that is flat is met square, a little way along it from the middle, so the link leaves
   * or arrives along the layers' flow. A pointed or round shape is met where the line to the next
   * point of the link crosses its outline, and the link leaves along that line.
   *
   * @param nodeAt The node.
   * @param offset How far along the node's side from its middle.
   * @param after Whether the link leaves toward the later layers.
   * @param toward The next point of the link.
   * @returns The point, and whether the link meets it square to the side.
   */
  const port = (nodeAt: number, offset: number, after: boolean, toward: Item): { point: [number, number]; square: boolean } => {
    const one = nodeItems[nodeAt];
    const shape = nodes[nodeAt]?.shape ?? 'rect';
    if (FLAT_SIDES.has(shape)) {
      const center = centerOf(one?.rank ?? 0);
      const half = (one?.depth ?? 0) / 2;
      return { point: screen((one?.x ?? 0) + offset, center + (after ? half : -half)), square: true };
    }
    const [tx, ty] = screen(toward.x + offset, centerOf(toward.rank));
    return { point: borderPoint(shape, nodeBox(nodeAt), tx, ty), square: false };
  };

  const labels: Shape[] = [];
  edges.forEach((edge, at) => {
    if (edge.edge.stroke === 'invisible') {
      return;
    }
    const upperCluster = edge.reversed ? edge.toCluster : edge.fromCluster;
    const lowerCluster = edge.reversed ? edge.fromCluster : edge.toCluster;
    let points = edge.chain.map((one): [number, number] => screen(one.x, centerOf(one.rank)));
    const top = edge.chain[0];
    const bottom = edge.chain.at(-1);
    const second = edge.chain[1];
    const before = edge.chain.at(-2);
    // Where an end meets a flat side, the curve leaves or arrives along the layers' flow.
    let leaves: [number, number] | null = null;
    let arrives: [number, number] | null = null;
    if (upperCluster === null && top !== undefined && second !== undefined) {
      const met = port(top.node, ports.get(`${at}:upper`) ?? 0, true, second);
      points[0] = met.point;
      leaves = met.square ? rankUnit : null;
    }
    if (lowerCluster === null && bottom !== undefined && before !== undefined) {
      const met = port(bottom.node, ports.get(`${at}:lower`) ?? 0, false, before);
      points[points.length - 1] = met.point;
      arrives = met.square ? rankUnit : null;
    }
    points = clipToBoxes(
      points,
      upperCluster === null ? null : (clusterBoxes[upperCluster] ?? null),
      lowerCluster === null ? null : (clusterBoxes[lowerCluster] ?? null),
    );
    if (edge.reversed) {
      points.reverse();
      [leaves, arrives] = [arrives === null ? null : flip(arrives), leaves === null ? null : flip(leaves)];
    }
    const className =
      edge.edge.stroke === 'thick' ? 'dg-edge dg-edge-thick' : edge.edge.stroke === 'dotted' ? 'dg-edge dg-edge-dotted' : 'dg-edge';
    shapes.push({ type: 'path', commands: throughPoints(points, leaves, arrives), className, start: edge.edge.tail, end: edge.edge.head });
    const carrier = edge.chain.find((one) => one.label);
    if (carrier !== undefined) {
      const [cx, cy] = screen(carrier.x, centerOf(carrier.rank));
      labels.push(
        { type: 'rect', x: cx - edge.labelWidth / 2, y: cy - edge.labelHeight / 2, width: edge.labelWidth, height: edge.labelHeight, rx: 4, className: 'dg-edge-label-bg' },
        textShape(cx, cy, edge.lines, { size: SMALL_SIZE, className: 'dg-edge-label' }, measure),
      );
    }
  });
  for (const loop of loops) {
    const box = nodeBox(loop.node);
    const shape = nodes[loop.node]?.shape ?? 'rect';
    const cx = box.x + box.width / 2;
    const cy = box.y + box.height / 2;
    if (across) {
      const start = borderPoint(shape, box, cx - box.width * 0.3, cy + box.height);
      const end = borderPoint(shape, box, cx + box.width * 0.3, cy + box.height);
      const reach = box.y + box.height + LOOP_REACH;
      shapes.push({
        type: 'path',
        commands: [
          { op: 'M', x: start[0], y: start[1] },
          { op: 'C', x1: start[0] - 12, y1: reach, x2: end[0] + 12, y2: reach, x: end[0], y: end[1] },
        ],
        className: 'dg-edge',
        start: loop.edge.tail,
        end: loop.edge.head,
      });
      if (loop.lines.length > 0) {
        labels.push(textShape(cx, reach + linesHeight(loop.lines.length, SMALL_SIZE) / 2, loop.lines, { size: SMALL_SIZE, className: 'dg-edge-label' }, measure));
      }
    } else {
      const start = borderPoint(shape, box, cx + box.width, cy - box.height * 0.6);
      const end = borderPoint(shape, box, cx + box.width, cy + box.height * 0.6);
      const reach = box.x + box.width + LOOP_REACH;
      shapes.push({
        type: 'path',
        commands: [
          { op: 'M', x: start[0], y: start[1] },
          { op: 'C', x1: reach, y1: start[1] - 12, x2: reach, y2: end[1] + 12, x: end[0], y: end[1] },
        ],
        className: 'dg-edge',
        start: loop.edge.tail,
        end: loop.edge.head,
      });
      if (loop.lines.length > 0) {
        labels.push(textShape(reach + 2, cy, loop.lines, { anchor: 'start', size: SMALL_SIZE, className: 'dg-edge-label' }, measure));
      }
    }
  }
  nodes.forEach((node, at) => {
    shapes.push(...drawNode(node.shape, nodeBox(at), sizes[at]?.lines ?? [], measure));
  });
  shapes.push(...labels);

  if (title !== null && title !== '' && shapes.length > 0) {
    const top = Math.min(...shapes.map((shape) => topOf(shape)));
    const left = Math.min(...shapes.map((shape) => leftOf(shape)));
    shapes.push(textShape(left, top - 22, [title], { anchor: 'start', size: TITLE_SIZE, weight: 600, className: 'dg-title' }, measure));
  }
  return finishScene(graph.kind, shapes, summarize(graph));
}

/**
 * The top of a shape, roughly, for placing a title above a drawing.
 *
 * @param shape The shape.
 * @returns Its least y.
 */
function topOf(shape: Shape): number {
  switch (shape.type) {
    case 'rect':
      return shape.y;
    case 'circle':
      return shape.cy - shape.r;
    case 'polygon':
      return Math.min(...shape.points.map(([, y]) => y));
    case 'line':
      return Math.min(shape.y1, shape.y2);
    case 'path':
      return Math.min(...shape.commands.map((command) => (command.op === 'Z' ? Infinity : command.y)));
    case 'text':
      return shape.y - linesHeight(shape.lines.length, shape.size) / 2;
  }
}

/**
 * The left of a shape, roughly.
 *
 * @param shape The shape.
 * @returns Its least x.
 */
function leftOf(shape: Shape): number {
  switch (shape.type) {
    case 'rect':
      return shape.x;
    case 'circle':
      return shape.cx - shape.r;
    case 'polygon':
      return Math.min(...shape.points.map(([x]) => x));
    case 'line':
      return Math.min(shape.x1, shape.x2);
    case 'path':
      return Math.min(...shape.commands.map((command) => (command.op === 'Z' ? Infinity : command.x)));
    case 'text':
      return shape.anchor === 'start' ? shape.x : shape.anchor === 'end' ? shape.x - shape.width : shape.x - shape.width / 2;
  }
}

/**
 * Turns a direction around.
 *
 * @param direction The direction.
 * @returns The opposite direction.
 */
function flip(direction: [number, number]): [number, number] {
  return [-direction[0], -direction[1]];
}

/**
 * Cuts a link's points back to the borders of the clusters it names at its ends.
 *
 * @param points The points, from its upper end to its lower.
 * @param upper The cluster's box its upper end names, or `null` where it ends at a node.
 * @param lower The cluster's box its lower end names, or `null`.
 * @returns The points, starting and ending on those borders.
 */
function clipToBoxes(points: [number, number][], upper: Box | null, lower: Box | null): [number, number][] {
  let kept = [...points];
  if (upper !== null && kept.length >= 2) {
    while (kept.length > 2 && inside(upper, ...(kept[1] ?? [0, 0]))) {
      kept = kept.slice(1);
    }
    kept[0] = boxCrossing(upper, kept[0] ?? [0, 0], kept[1] ?? [0, 0]);
  }
  if (lower !== null && kept.length >= 2) {
    while (kept.length > 2 && inside(lower, ...(kept[kept.length - 2] ?? [0, 0]))) {
      kept = [...kept.slice(0, -2), kept[kept.length - 1] ?? [0, 0]];
    }
    const end = kept.length - 1;
    kept[end] = boxCrossing(lower, kept[end] ?? [0, 0], kept[end - 1] ?? [0, 0]);
  }
  return kept;
}

/**
 * Draws a smooth curve through every one of a link's points: a centripetal Catmull-Rom spline.
 *
 * Passing through the points, rather than near them, puts the curve exactly where the layout
 * made room for it, so a link's text, which sits on one of its points, sits on the curve, and two
 * links between the same nodes are as far apart as their points. The centripetal form never loops
 * or overshoots where points are unevenly spaced.
 *
 * A link that meets a flat side leaves or arrives square to it: its first or last segment is
 * given that direction instead of the one its neighbors would give it.
 *
 * @param points The points.
 * @param leaves The direction the curve leaves its first point in, or `null` for its own.
 * @param arrives The direction the curve arrives at its last point in, or `null` for its own.
 * @returns The path's commands.
 */
function throughPoints(points: readonly [number, number][], leaves: [number, number] | null, arrives: [number, number] | null): PathCommand[] {
  const [first] = points;
  if (first === undefined) {
    return [];
  }
  const commands: PathCommand[] = [{ op: 'M', x: first[0], y: first[1] }];
  for (let at = 0; at + 1 < points.length; at += 1) {
    const p1 = points[at] ?? first;
    const p2 = points[at + 1] ?? p1;
    const p0 = points[at - 1] ?? p1;
    const p3 = points[at + 2] ?? p2;
    // The distances' square roots and the distances themselves, as the centripetal form weights them.
    const l01 = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]);
    const l12 = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
    const l23 = Math.hypot(p3[0] - p2[0], p3[1] - p2[1]);
    const r01 = Math.sqrt(l01);
    const r12 = Math.sqrt(l12);
    const r23 = Math.sqrt(l23);
    let c1: [number, number] = p1;
    let c2: [number, number] = p2;
    if (r01 > 1e-6) {
      const a = 2 * l01 + 3 * r01 * r12 + l12;
      const n = 3 * r01 * (r01 + r12);
      c1 = [(p1[0] * a - p0[0] * l12 + p2[0] * l01) / n, (p1[1] * a - p0[1] * l12 + p2[1] * l01) / n];
    }
    if (r23 > 1e-6) {
      const b = 2 * l23 + 3 * r23 * r12 + l12;
      const m = 3 * r23 * (r23 + r12);
      c2 = [(p2[0] * b + p1[0] * l23 - p3[0] * l12) / m, (p2[1] * b + p1[1] * l23 - p3[1] * l12) / m];
    }
    if (at === 0 && leaves !== null) {
      c1 = [p1[0] + (leaves[0] * l12) / 3, p1[1] + (leaves[1] * l12) / 3];
    }
    if (at + 2 === points.length && arrives !== null) {
      c2 = [p2[0] - (arrives[0] * l12) / 3, p2[1] - (arrives[1] * l12) / 3];
    }
    commands.push({ op: 'C', x1: c1[0], y1: c1[1], x2: c2[0], y2: c2[1], x: p2[0], y: p2[1] });
  }
  return commands;
}

/**
 * Draws a node: its outline and its text.
 *
 * @param shape Its shape.
 * @param box Its box.
 * @param lines Its wrapped text.
 * @param measure Measures text.
 * @returns Its shapes.
 */
function drawNode(shape: NodeShape, box: Box, lines: string[], measure: Measure): Shape[] {
  const cx = box.x + box.width / 2;
  const cy = box.y + box.height / 2;
  const x1 = box.x + box.width;
  const y1 = box.y + box.height;
  const text = (dy = 0): Shape => textShape(cx, cy + dy, lines, { className: 'dg-node-text' }, measure);
  const points = outline(shape, box);
  if (points !== null) {
    return [{ type: 'polygon', points, className: 'dg-node' }, text()];
  }
  switch (shape) {
    case 'circle':
      return [{ type: 'circle', cx, cy, r: box.width / 2, className: 'dg-node' }, text()];
    case 'double-circle':
      return [
        { type: 'circle', cx, cy, r: box.width / 2, className: 'dg-node' },
        { type: 'circle', cx, cy, r: box.width / 2 - 4, className: 'dg-node-line' },
        text(),
      ];
    case 'start':
      return [{ type: 'circle', cx, cy, r: box.width / 2, className: 'dg-start' }];
    case 'end':
      return [
        { type: 'circle', cx, cy, r: box.width / 2, className: 'dg-end' },
        { type: 'circle', cx, cy, r: box.width / 2 - 4, className: 'dg-start' },
      ];
    case 'bar':
      return [{ type: 'rect', ...box, rx: 2, className: 'dg-bar' }];
    case 'cylinder': {
      const ry = 6;
      const rx = box.width / 2;
      return [
        {
          type: 'path',
          commands: [
            { op: 'M', x: box.x, y: box.y + ry },
            { op: 'A', rx, ry, sweep: 1, x: x1, y: box.y + ry },
            { op: 'L', x: x1, y: y1 - ry },
            { op: 'A', rx, ry, sweep: 1, x: box.x, y: y1 - ry },
            { op: 'Z' },
          ],
          className: 'dg-node',
          start: null,
          end: null,
        },
        {
          type: 'path',
          commands: [
            { op: 'M', x: box.x, y: box.y + ry },
            { op: 'A', rx, ry, sweep: 0, x: x1, y: box.y + ry },
          ],
          className: 'dg-node-line',
          start: null,
          end: null,
        },
        text(ry / 2),
      ];
    }
    case 'subroutine':
      return [
        { type: 'rect', ...box, rx: 2, className: 'dg-node' },
        { type: 'line', x1: box.x + 8, y1: box.y, x2: box.x + 8, y2: y1, className: 'dg-node-line' },
        { type: 'line', x1: x1 - 8, y1: box.y, x2: x1 - 8, y2: y1, className: 'dg-node-line' },
        text(),
      ];
    default: {
      const rx = shape === 'stadium' ? box.height / 2 : shape === 'round' ? Math.min(10, box.height / 2) : shape === 'state' ? 8 : 3;
      return [{ type: 'rect', ...box, rx, className: 'dg-node' }, text()];
    }
  }
}

/**
 * Says what a graph is.
 *
 * @param graph The graph.
 * @returns The sentence.
 */
function summarize(graph: Graph): string {
  const real = [...graph.nodes.values()].filter((node) => node.shape !== 'start' && node.shape !== 'end');
  const groups = graph.clusters.length > 0 ? ` in ${counted(graph.clusters.length, 'group', 'groups')}` : '';
  switch (graph.kind) {
    case 'state':
      return `State diagram with ${counted(real.length, 'state', 'states')}${groups}`;
    case 'mindmap':
      return `Mind map with ${counted(real.length, 'idea', 'ideas')}`;
    case 'flowchart':
      return `Flowchart with ${counted(real.length, 'step', 'steps')}${groups}`;
  }
}
