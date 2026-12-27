/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A `path`: a flat ribbon along a smooth curve through a few places, a road, a trail, or a river.
 *
 * The curve is a centripetal Catmull-Rom spline, which neither loops nor overshoots between
 * unevenly spaced places, sampled finely into a {@link Course}: the one list of places the ribbon
 * is built on, a script measures laps and distances along, and a thing that follows it walks.
 * Each side of a strip is mitered at every sample, and where a bend is tighter than the strip is
 * wide the inner side holds still rather than folding back over itself. A `road` adds edge lines
 * and a dashed middle line in its ink; `water` carries the pools' drifting ripples.
 * @module
 */

/** A place in the world, `[x, y, z]`. */
export type Place = [number, number, number];

/** How a path looks. */
export const STYLES = ['plain', 'road', 'water'] as const;

/** Where a place lies against a path. */
export interface Located {
  /** How far along the path the nearest point of its middle is, 0 to 1. */
  share: number;
  /** Meters from the middle there, positive to the right of the way the points run. */
  off: number;
}

/**
 * One centripetal Catmull-Rom span, from `b` to `c`.
 *
 * @param a The place before.
 * @param b The span's start.
 * @param c The span's end.
 * @param d The place after.
 * @param share How far through the span, 0 to 1.
 * @returns The place there.
 */
function spline(a: Place, b: Place, c: Place, d: Place, share: number): Place {
  const knot = (p: Place, q: Place): number => Math.max(1e-4, Math.sqrt(Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2])));
  const t1 = knot(a, b);
  const t2 = t1 + knot(b, c);
  const t3 = t2 + knot(c, d);
  const t = t1 + (t2 - t1) * share;
  const mix = (p: Place, q: Place, from: number, to: number): Place => {
    const w = (t - from) / (to - from);
    return [p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w, p[2] + (q[2] - p[2]) * w];
  };
  const ab = mix(a, b, 0, t1);
  const bc = mix(b, c, t1, t2);
  const cd = mix(c, d, t2, t3);
  return mix(mix(ab, bc, 0, t2), mix(bc, cd, t1, t3), t1, t2);
}

/** The course of each path, built once for each set of its fields. */
const courses = new WeakMap<object, Course>();

/**
 * A path's course.
 *
 * @param path The path's fields; a change to them is a new object.
 * @returns The course, the one built before for the same object.
 */
export function courseOf(path: { readonly points: readonly Place[]; readonly width: number; readonly closed: boolean }): Course {
  let course = courses.get(path);
  if (course === undefined) {
    course = new Course(path.points, path.width, path.closed);
    courses.set(path, course);
  }
  return course;
}

/** A path's curve as fine samples, measured along. */
export class Course {
  /** The samples; a closed course does not repeat its first at its end. */
  readonly samples: Place[];
  /** Meters along the course to each sample, and one more for a closed course's way back. */
  readonly lengths: number[];
  /** Meters in all. */
  readonly length: number;
  readonly closed: boolean;

  /**
   * @param points The places the curve passes through, in order.
   * @param width The path's width, which sets how finely the curve is sampled.
   * @param closed Whether it returns to its start.
   */
  constructor(points: readonly Place[], width: number, closed: boolean) {
    const kept = points.filter((point, i) => i === 0 || point.some((value, axis) => value !== points[i - 1]?.[axis]));
    this.closed = closed && kept.length > 2;
    const count = kept.length;
    const at = (i: number): Place => {
      if (this.closed) {
        return kept[((i % count) + count) % count] ?? [0, 0, 0];
      }
      const [first, second] = i < 0 ? [kept[0], kept[1]] : [kept[count - 1], kept[count - 2]];
      if (i >= 0 && i < count) {
        return kept[i] ?? [0, 0, 0];
      }
      // Past an open end the curve runs straight on.
      const end = first ?? [0, 0, 0];
      const next = second ?? end;
      return [2 * end[0] - next[0], 2 * end[1] - next[1], 2 * end[2] - next[2]];
    };
    const step = Math.max(0.4, Math.min(2, width / 4));
    this.samples = [];
    const spans = this.closed ? count : count - 1;
    for (let i = 0; i < spans; i += 1) {
      const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
      const pieces = Math.max(1, Math.min(64, Math.ceil(Math.hypot(c[0] - b[0], c[2] - b[2]) / step)));
      for (let piece = 0; piece < pieces; piece += 1) {
        this.samples.push(spline(a, b, c, d, piece / pieces));
      }
    }
    if (!this.closed) {
      this.samples.push(at(count - 1));
    }
    this.lengths = [0];
    const ends = this.closed ? this.samples.length : this.samples.length - 1;
    for (let i = 0; i < ends; i += 1) {
      const [p, q] = [this.sample(i), this.sample(i + 1)];
      this.lengths.push((this.lengths[i] ?? 0) + Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]));
    }
    this.length = this.lengths[this.lengths.length - 1] ?? 0;
  }

  /** The sample at an index, round again on a closed course and held to the ends of an open one. */
  sample(i: number): Place {
    const count = this.samples.length;
    const index = this.closed ? ((i % count) + count) % count : Math.max(0, Math.min(count - 1, i));
    return this.samples[index] ?? [0, 0, 0];
  }

  /**
   * The level way the course runs at a sample.
   *
   * @param i The sample.
   * @returns A unit `[x, z]`.
   */
  heading(i: number): [number, number] {
    const [p, q] = [this.sample(i - 1), this.sample(i + 1)];
    const far = Math.hypot(q[0] - p[0], q[2] - p[2]) || 1;
    return [(q[0] - p[0]) / far, (q[2] - p[2]) / far];
  }

  /**
   * A sample moved sideways, mitered so the line beside the course keeps its distance.
   *
   * @param i The sample.
   * @param side Meters to the right of the way it runs.
   * @returns The place.
   */
  beside(i: number, side: number): Place {
    const [x, y, z] = this.sample(i);
    const [dx, dz] = this.heading(i);
    const next = this.sample(i + 1);
    const far = Math.hypot(next[0] - x, next[2] - z);
    const turn = far > 0 ? ((next[0] - x) * dx + (next[2] - z) * dz) / far : 1;
    const miter = side / Math.max(0.5, turn);
    return [x - dz * miter, y, z + dx * miter];
  }

  /**
   * The line beside the course from one end to the other, held still where it would fold back.
   *
   * @param side Meters to the right.
   * @returns A place for each sample, and for a closed course the first again at the end.
   */
  line(side: number): Place[] {
    const count = this.closed ? this.samples.length + 1 : this.samples.length;
    const line: Place[] = [];
    for (let i = 0; i < count; i += 1) {
      const place = this.beside(i, side);
      const last = line[line.length - 1];
      const [dx, dz] = this.heading(i);
      line.push(last !== undefined && (place[0] - last[0]) * dx + (place[2] - last[2]) * dz < 0 ? last : place);
    }
    return line;
  }

  /**
   * The place some meters along.
   *
   * @param meters From the start; round again on a closed course, held to the ends of an open one.
   * @param side Meters to the right of the middle.
   * @returns The place.
   */
  at(meters: number, side = 0): Place {
    const far = this.closed && this.length > 0 ? ((meters % this.length) + this.length) % this.length : Math.max(0, Math.min(this.length, meters));
    let low = 0;
    let high = this.lengths.length - 1;
    while (high - low > 1) {
      const middle = (low + high) >> 1;
      if ((this.lengths[middle] ?? 0) <= far) {
        low = middle;
      } else {
        high = middle;
      }
    }
    const span = (this.lengths[high] ?? 0) - (this.lengths[low] ?? 0);
    const share = span > 0 ? (far - (this.lengths[low] ?? 0)) / span : 0;
    const [p, q] = [this.beside(low, side), this.beside(high, side)];
    return [p[0] + (q[0] - p[0]) * share, p[1] + (q[1] - p[1]) * share, p[2] + (q[2] - p[2]) * share];
  }

  /**
   * The nearest point of the middle to a place, seen from above.
   *
   * @param place The place.
   * @returns How far along it is, and how far off the middle the place lies.
   */
  locate(place: readonly [number, number, number]): Located {
    let best = { distance: Infinity, meters: 0, off: 0 };
    for (let i = 0; i < this.lengths.length - 1; i += 1) {
      const [p, q] = [this.sample(i), this.sample(i + 1)];
      const [dx, dz] = [q[0] - p[0], q[2] - p[2]];
      const square = dx * dx + dz * dz;
      const share = square > 0 ? Math.max(0, Math.min(1, ((place[0] - p[0]) * dx + (place[2] - p[2]) * dz) / square)) : 0;
      const [ox, oz] = [place[0] - p[0] - dx * share, place[2] - p[2] - dz * share];
      const distance = Math.hypot(ox, oz);
      if (distance < best.distance) {
        const right = dx * oz - dz * ox >= 0 ? 1 : -1;
        best = { distance, meters: (this.lengths[i] ?? 0) + Math.sqrt(square) * share, off: right * distance };
      }
    }
    return { share: this.length > 0 ? best.meters / this.length : 0, off: best.off };
  }

  /**
   * The way onward from where a thing stands: the course's places after the nearest one, all the
   * way round a closed course, or to the end of an open one.
   *
   * @param place Where the thing stands.
   * @param side Meters to the right of the middle to keep.
   * @returns The places to walk, in order.
   */
  onward(place: readonly [number, number, number], side: number): Place[] {
    const from = this.locate(place).share * this.length;
    const next = this.lengths.findIndex((meters) => meters > from + 0.05);
    const start = next < 0 ? this.lengths.length - 1 : next;
    const count = this.closed ? this.samples.length : this.samples.length - start;
    return Array.from({ length: Math.max(1, count) }, (_, i) => this.beside(start + i, side));
  }
}
