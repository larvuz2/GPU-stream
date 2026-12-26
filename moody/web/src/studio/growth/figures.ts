/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The words and the geometry of the Growth panel and dashboard: how figures read, where each tile of
 * the wall goes, and where a retention curve's points fall.
 *
 * All of it is pure, so the parts that draw it can be driven frame by frame: an animation is a
 * `progress` from 0 to 1 passed in, never a clock read here.
 * @module
 */
import type { Asset } from '../../lib/api';
import { brand, findSocialNetwork } from '../../lib/catalog';
import type {
  CurvePoint,
  Drop,
  GrowthLane,
  GrowthMetric,
  GrowthPlan,
  GrowthPost,
  GrowthTheory,
  PostMetrics,
  TheoryStatus,
} from '../../lib/growth';
import { clock } from '../../lib/format';

/** Each metric's name, as it reads in a sentence. */
export const METRIC_NAMES: Readonly<Record<GrowthMetric, string>> = {
  views: 'Views',
  profile_visits: 'Profile visits',
  followers: 'New followers',
  shares: 'Shares',
  saves: 'Saves',
  comments: 'Comments',
};

/** Each figure of a post, as its tile names it. */
export const POST_METRIC_NAMES: Readonly<Record<keyof PostMetrics, string>> = {
  views: 'Views',
  likes: 'Likes',
  comments: 'Comments',
  shares: 'Shares',
  saves: 'Saves',
  profile_visits: 'Profile visits',
  followers: 'New followers',
  watched_seconds: 'Average watched',
  finished: 'Watched to the end',
  skipped: 'Skipped early',
};

/** Where each theory stands, in the words the page says it in; a verdict is of a few posts, so it is "so far". */
export const THEORY_NAMES: Readonly<Record<TheoryStatus, string>> = {
  testing: 'Testing',
  held: 'Held so far',
  failed: 'Did not hold',
  unclear: 'Unclear so far',
  dropped: 'Dropped',
};

/** The judged posts a lane or a side of a theory needs before the numbers say anything. */
export const ENOUGH_POSTS = 3;

/**
 * Names a social network.
 *
 * @param network The network's identifier.
 * @returns The catalog's name, or the identifier for one it does not list.
 */
export function networkName(network: string): string {
  return findSocialNetwork(network)?.name ?? network;
}

/**
 * Writes a count.
 *
 * @param value The count.
 * @param short Whether to shorten a large one, such as `61.2K`.
 * @returns The words, such as `1,900`.
 */
export function countText(value: number, short = false): string {
  return new Intl.NumberFormat('en-US', {
    notation: short && value >= 10_000 ? 'compact' : 'standard',
    maximumFractionDigits: short && value >= 10_000 ? 1 : 0,
  }).format(value);
}

/**
 * Writes a part of 1 as a percentage.
 *
 * @param part The part.
 * @returns Whole percent, such as `62%`.
 */
export function partText(part: number): string {
  return `${Math.round(part * 100)}%`;
}

/**
 * Writes a second of a video.
 *
 * @param second The second.
 * @returns Such as `0:09`.
 */
export function secondText(second: number): string {
  return clock(second * 1000);
}

/**
 * Writes a ratio to the typical post.
 *
 * @param ratio The ratio.
 * @returns Such as `1.8x`, and `12x` from ten on.
 */
export function ratioText(ratio: number): string {
  return `${ratio >= 10 ? Math.round(ratio) : ratio.toFixed(1)}x`;
}

/**
 * Writes where viewers left.
 *
 * @param drop The drop.
 * @returns The sentence.
 */
export function dropText(drop: Drop): string {
  return `${partText(drop.lost)} of those still watching left at ${secondText(drop.second)}`;
}

/**
 * Writes one figure of a post, or why there is none.
 *
 * @param post The post.
 * @param metric The figure.
 * @returns The value and whether it was given.
 */
export function postFigure(post: GrowthPost, metric: keyof PostMetrics): { text: string; given: boolean } {
  const value = post.metrics[metric];
  if (value === null) {
    return {
      text: post.read_at === null ? 'Not read yet' : `Not given by ${networkName(post.network)}`,
      given: false,
    };
  }
  if (metric === 'finished' || metric === 'skipped') {
    return { text: partText(value), given: true };
  }
  if (metric === 'watched_seconds') {
    return { text: `${value.toFixed(1)} s`, given: true };
  }
  return { text: countText(value), given: true };
}

/**
 * Writes what a post is called.
 *
 * @param post The post.
 * @returns Its title, else its first line, else its caption, else its network's name.
 */
export function postName(post: Pick<GrowthPost, 'title' | 'hook' | 'caption' | 'network'>): string {
  return post.title || post.hook || post.caption || `A post on ${networkName(post.network)}`;
}

/**
 * Says who makes and posts.
 *
 * @param plan The plan.
 * @returns The words.
 */
export function modeText(plan: GrowthPlan): string {
  if (plan.paused) {
    return 'Paused';
  }
  return plan.mode === 'auto' ? `${brand} posts on its own` : 'Asks before each post';
}

/** The picture and the video that stand for a post. */
export interface PostPicture {
  /** A still, or `null` where the library holds none. */
  poster: string | null;
  /** The video, or `null` for a post that carries none. */
  video: string | null;
}

/**
 * Finds a post's picture in the library, by its entry's identifier, else by its tag.
 *
 * @param post The post.
 * @param assets The library's entries.
 * @returns Its still and its video.
 */
export function pictureOf(post: Pick<GrowthPost, 'asset_id' | 'tag'>, assets: readonly Asset[]): PostPicture {
  const entry =
    assets.find((asset) => asset.id === post.asset_id) ??
    (post.tag === null ? undefined : assets.find((asset) => asset.tag === post.tag));
  if (entry === undefined) {
    return { poster: null, video: null };
  }
  const video = entry.media.find((media) => media.kind === 'video');
  return {
    poster: entry.thumbnail_url ?? entry.media.find((media) => media.kind === 'image')?.url ?? null,
    video: video?.url ?? null,
  };
}

/** One post as the wall draws it. */
export interface WallTile {
  id: string;
  /** What it is called. */
  title: string;
  /** Its lane, or the empty string. */
  lane: string;
  /** Its still, or `null`. */
  poster: string | null;
  /** Its ratio to the typical post, or `null` while it is not judged. */
  ratio: number | null;
  status: GrowthPost['status'];
}

/**
 * Orders posts as the wall does: the biggest first, so it reads from what worked to what did not, an
 * unjudged one among the typical, and the newer before the older.
 *
 * @param posts The posts.
 * @returns Them in that order.
 */
export function wallOrder(posts: readonly GrowthPost[]): GrowthPost[] {
  return [...posts].sort((a, b) => (b.ratio ?? 1) - (a.ratio ?? 1) || Date.parse(b.posted_at) - Date.parse(a.posted_at));
}

/**
 * Makes the wall's tiles of posts, in the wall's order.
 *
 * @param posts The posts.
 * @param assets The library's entries, for their stills.
 * @returns The tiles.
 */
export function wallTiles(posts: readonly GrowthPost[], assets: readonly Asset[]): WallTile[] {
  return wallOrder(posts).map((post) => ({
    id: post.id,
    title: postName(post),
    lane: post.lane,
    poster: pictureOf(post, assets).poster,
    ratio: post.ratio,
    status: post.status,
  }));
}

/** The span of a typical post on the wall, in its columns. */
const REST_SPAN = 3;

/**
 * How many columns a tile takes. Its area then follows its ratio, held so that a runaway winner
 * leaves room and a weak post still shows.
 *
 * @param ratio The post's ratio, or `null` while it is not judged.
 * @returns 2 to 6.
 */
export function tileSpan(ratio: number | null): number {
  return ratio === null ? REST_SPAN : Math.min(6, Math.max(2, Math.round(REST_SPAN * Math.sqrt(ratio))));
}

/** Where a square of cells sits. */
interface Cell {
  column: number;
  row: number;
}

/**
 * Packs squares into columns, each where it first fits reading rows from the top, so later small ones
 * fill what earlier large ones leave.
 *
 * @param spans The side of each square, in cells, none wider than the grid.
 * @param columns How many columns there are.
 * @returns Each square's top left cell, and how many rows they use.
 */
export function packSquares(spans: readonly number[], columns: number): { cells: Cell[]; rows: number } {
  const taken = new Set<number>();
  let rows = 0;
  const cells = spans.map((wanted) => {
    const span = Math.min(wanted, columns);
    for (let row = 0; ; row += 1) {
      for (let column = 0; column + span <= columns; column += 1) {
        let free = true;
        for (let y = row; free && y < row + span; y += 1) {
          for (let x = column; free && x < column + span; x += 1) {
            free = !taken.has(y * columns + x);
          }
        }
        if (free) {
          for (let y = row; y < row + span; y += 1) {
            for (let x = column; x < column + span; x += 1) {
              taken.add(y * columns + x);
            }
          }
          rows = Math.max(rows, row + span);
          return { column, row };
        }
      }
    }
  });
  return { cells, rows };
}

/** A tile's box, in pixels from the wall's top left. */
export interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}

/**
 * How far along a part of an animation is, eased out, when its parts start one after another.
 *
 * @param progress The whole animation, 0 to 1.
 * @param index The part.
 * @param count How many there are.
 * @returns 0 to 1.
 */
export function staggered(progress: number, index: number, count: number): number {
  const spread = 0.4;
  const start = count < 2 ? 0 : (index / (count - 1)) * spread;
  const local = Math.min(1, Math.max(0, (progress - start) / (1 - spread)));
  return 1 - (1 - local) ** 3;
}

/** The column counts tried for the wall, as steps from the one its width asks. */
const NEARBY = [0, -1, 1, -2, 2, -3, 3, -4, 4];

/**
 * Packs the wall's squares, in a column count near the one asked where that keeps one tile from hanging
 * alone below all the others.
 *
 * @param spans Each square's side in cells.
 * @param asked The columns asked.
 * @returns The packing and the columns it took, the one asked where none near it avoids that.
 */
function packWall(spans: readonly number[], asked: number): { cells: Cell[]; rows: number; columns: number } {
  for (const step of NEARBY) {
    const columns = asked + step;
    const packed = packSquares(spans, columns);
    const lowest = packed.cells.filter((cell, index) => cell.row + (spans[index] ?? 0) === packed.rows);
    if (lowest.length > 1) {
      return { ...packed, columns };
    }
  }
  return { ...packSquares(spans, asked), columns: asked };
}

/**
 * Lays the wall out: vertical 9:16 tiles whose sizes follow their ratios, between a wall where every
 * post is the typical size and the one the numbers give.
 *
 * @param ratios Each tile's ratio, in the wall's order.
 * @param width The wall's width in pixels.
 * @param progress 0 for every tile at rest, 1 for the sizes the numbers give.
 * @returns Each tile's box and the wall's height.
 */
export function wallLayout(
  ratios: readonly (number | null)[],
  width: number,
  progress = 1,
): { boxes: Box[]; height: number } {
  const columns = width < 560 ? 12 : Math.min(36, Math.max(16, Math.floor(width / 34)));
  const cell = width / columns;
  const tall = (cell * 16) / 9;
  const rest = packSquares(
    ratios.map(() => REST_SPAN),
    columns,
  );
  const sized = packWall(ratios.map(tileSpan), columns);
  const side = width / sized.columns;
  const high = (side * 16) / 9;
  const at = Math.min(1, Math.max(0, progress));
  const mix = (from: number, to: number, part: number): number => from + (to - from) * part;
  const boxes = ratios.map((_, index) => {
    const part = staggered(at, index, ratios.length);
    const cellAt = rest.cells[index] ?? { column: 0, row: 0 };
    const from = { x: cellAt.column * cell, y: cellAt.row * tall, width: REST_SPAN * cell, height: REST_SPAN * tall };
    const cellTo = sized.cells[index];
    const span = tileSpan(ratios[index] ?? null);
    const to =
      cellTo === undefined
        ? from
        : { x: cellTo.column * side, y: cellTo.row * high, width: span * side, height: span * high };
    return {
      x: mix(from.x, to.x, part),
      y: mix(from.y, to.y, part),
      width: mix(from.width, to.width, part),
      height: mix(from.height, to.height, part),
    };
  });
  return { boxes, height: mix(rest.rows * tall, sized.rows * high, at) };
}

/** A retention curve placed in its drawing. */
export interface CurveShape {
  /** The plot's edges. */
  left: number;
  right: number;
  top: number;
  bottom: number;
  /** The first second drawn, the curve's first. */
  start: number;
  /** The last second drawn. */
  seconds: number;
  /** Where a second falls across. */
  x: (second: number) => number;
  /** Where a share falls down. */
  y: (share: number) => number;
  /** The part of the curve drawn so far, as points. */
  points: CurvePoint[];
}

/**
 * Places a curve, drawn up to where the progress says.
 *
 * @param curve The points, in order of second.
 * @param size The drawing's width and height, and the video's length where known.
 * @param progress 0 to 1 of the way across.
 * @returns The shape.
 */
export function curveShape(
  curve: readonly CurvePoint[],
  { width, height, length }: { width: number; height: number; length?: number | null },
  progress = 1,
): CurveShape {
  const left = 36;
  const right = width - 10;
  const top = 26;
  const bottom = height - 22;
  const start = curve[0]?.[0] ?? 0;
  const seconds = Math.max(start + 1, length ?? 0, curve.at(-1)?.[0] ?? 1);
  const x = (second: number): number => left + ((second - start) / (seconds - start)) * (right - left);
  const y = (share: number): number => bottom - Math.min(1, Math.max(0, share)) * (bottom - top);
  const until = start + Math.min(1, Math.max(0, progress)) * (seconds - start);
  const points: CurvePoint[] = [];
  let before: CurvePoint | undefined;
  for (const point of curve) {
    const [second, share] = point;
    if (second <= until) {
      points.push(point);
    } else {
      if (before !== undefined && until > before[0]) {
        const part = (until - before[0]) / (second - before[0]);
        points.push([until, before[1] + (share - before[1]) * part]);
      }
      break;
    }
    before = point;
  }
  return { left, right, top, bottom, start, seconds, x, y, points };
}

/**
 * The share a lane gets, part of the way from what it was given before to what it is given now.
 *
 * @param lane The lane.
 * @param progress 0 to 1.
 * @returns The share, a part of 1.
 */
export function laneShare(lane: Pick<GrowthLane, 'share' | 'share_before'>, progress = 1): number {
  const before = lane.share_before ?? lane.share;
  return before + (lane.share - before) * Math.min(1, Math.max(0, progress));
}

/**
 * Writes what a lane does against the typical post.
 *
 * @param lane The lane.
 * @returns Such as `1.8x typical`, or that there are too few posts.
 */
export function laneText(lane: Pick<GrowthLane, 'ratio' | 'enough'>): string {
  return lane.enough && lane.ratio !== null ? `${ratioText(lane.ratio)} typical` : 'Too few posts yet';
}

/**
 * Writes the counts behind a theory.
 *
 * @param theory The theory.
 * @returns The words.
 */
export function theoryCounts(theory: Pick<GrowthTheory, 'with' | 'without' | 'ratio' | 'status'>): string {
  const counts = `${theory.with} ${theory.with === 1 ? 'post' : 'posts'} with it, ${theory.without} without`;
  return theory.ratio === null || theory.status === 'testing' ? counts : `${counts} · ${ratioText(theory.ratio)} with it`;
}
