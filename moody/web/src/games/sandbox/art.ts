/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The low-poly shapes the game makes by code: parts colored by vertex and merged into one geometry,
 * so a whole animal or tree costs a draw call or a few and needs no file.
 *
 * Every part is placed in meters, y up, facing +z, and keeps flat faces, which is what reads as
 * low-poly under the sun.
 * @module
 */
import {
  BoxGeometry,
  Color,
  ConeGeometry,
  CylinderGeometry,
  Float32BufferAttribute,
  IcosahedronGeometry,
  Quaternion,
  Vector3,
  type BufferGeometry,
} from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

/** A point, `[x, y, z]`, in meters. */
export type Point = readonly [number, number, number];

/** Straight up, the axis a cylinder is built along. */
const UP = new Vector3(0, 1, 0);

/**
 * Paints a geometry one color and drops what merging does not need.
 *
 * @param geometry The part, which is consumed.
 * @param color Its color.
 * @returns A non-indexed geometry with positions, flat normals, and colors.
 */
export function painted(geometry: BufferGeometry, color: string): BufferGeometry {
  const flat = geometry.index === null ? geometry : geometry.toNonIndexed();
  if (flat !== geometry) {
    geometry.dispose();
  }
  flat.deleteAttribute('uv');
  flat.computeVertexNormals();
  const tone = new Color(color);
  const count = flat.getAttribute('position').count;
  const colors = new Float32Array(count * 3);
  for (let i = 0; i < count; i += 1) {
    colors.set([tone.r, tone.g, tone.b], i * 3);
  }
  flat.setAttribute('color', new Float32BufferAttribute(colors, 3));
  return flat;
}

/**
 * A rounded mass: a faceted ellipsoid.
 *
 * @param at Its middle.
 * @param radii Its half sizes.
 * @param color Its color.
 * @param detail How finely it is faceted.
 * @returns The part.
 */
export function blob(at: Point, radii: Point, color: string, detail = 1): BufferGeometry {
  return painted(new IcosahedronGeometry(1, detail).scale(radii[0], radii[1], radii[2]).translate(at[0], at[1], at[2]), color);
}

/**
 * A tapered round stick from one point to another: a leg, a neck, a trunk.
 *
 * @param from Where it starts.
 * @param to Where it ends.
 * @param r0 Its radius at the start.
 * @param r1 Its radius at the end.
 * @param color Its color.
 * @param sides How many sides it has.
 * @returns The part.
 */
export function limb(from: Point, to: Point, r0: number, r1: number, color: string, sides = 6): BufferGeometry {
  const start = new Vector3(...from);
  const along = new Vector3(...to).sub(start);
  const length = along.length();
  const geometry = new CylinderGeometry(r1, r0, length, sides).translate(0, length / 2, 0);
  geometry.applyQuaternion(new Quaternion().setFromUnitVectors(UP, along.normalize()));
  return painted(geometry.translate(start.x, start.y, start.z), color);
}

/**
 * A cone from a base point to its tip: an ear, a horn, a layer of a pine.
 *
 * @param from The middle of its base.
 * @param to Its tip.
 * @param radius The base's radius.
 * @param color Its color.
 * @param sides How many sides it has.
 * @returns The part.
 */
export function spike(from: Point, to: Point, radius: number, color: string, sides = 6): BufferGeometry {
  const start = new Vector3(...from);
  const along = new Vector3(...to).sub(start);
  const length = along.length();
  const geometry = new ConeGeometry(radius, length, sides).translate(0, length / 2, 0);
  geometry.applyQuaternion(new Quaternion().setFromUnitVectors(UP, along.normalize()));
  return painted(geometry.translate(start.x, start.y, start.z), color);
}

/**
 * A box.
 *
 * @param at Its middle.
 * @param size Its width, height, and depth.
 * @param color Its color.
 * @param turnZ Radians it leans about z.
 * @returns The part.
 */
export function slab(at: Point, size: Point, color: string, turnZ = 0): BufferGeometry {
  return painted(new BoxGeometry(size[0], size[1], size[2]).rotateZ(turnZ).translate(at[0], at[1], at[2]), color);
}

/**
 * Merges painted parts into one geometry.
 *
 * @param parts The parts, which are consumed.
 * @returns The merged geometry.
 */
export function merged(parts: BufferGeometry[]): BufferGeometry {
  const whole = mergeGeometries(parts);
  for (const part of parts) {
    part.dispose();
  }
  return whole;
}

/**
 * A color made lighter or darker.
 *
 * @param color `#rrggbb`.
 * @param by The share to move toward white (positive) or black (negative).
 * @returns `#rrggbb`.
 */
export function shade(color: string, by: number): string {
  const tone = new Color(color);
  tone.lerp(new Color(by > 0 ? '#ffffff' : '#000000'), Math.abs(by));
  return `#${tone.getHexString()}`;
}
