/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The swallow: the chat panel drawn whole into a point of the film.
 *
 * A picture of the panel is laid on a fine mesh, and every vertex moves on its own, in polar
 * coordinates about the hole: first the panel shudders and the middle of its top edge is pulled up
 * into a point; then each vertex falls, the nearer ones first, which is what stretches the panel
 * into a strand; its angle from straight down closes to a sliver and winds round the hole. The
 * triangles are rasterized here, in the page, so the frame is the same on every machine: no
 * transform of the page could bend it, and a browser's GPU path is not the same everywhere.
 *
 * Near the hole the picture reddens and dims, and a rim of hot light runs round its edge, which is
 * what keeps a black panel visible against space. The last of it ends in a small flash.
 * @module
 */
import { FRAME, type Exit } from '../config.ts';
import { clamp, hash, noise, progress } from './math.ts';

/** The panel's picture, its pixels at the frame's device resolution. */
export interface Texture {
  data: Uint8ClampedArray;
  width: number;
  height: number;
}

/** The pixels of a picture of the whole frame. */
export function textureOf(image: HTMLImageElement): Texture {
  const canvas = document.createElement('canvas');
  canvas.width = image.naturalWidth;
  canvas.height = image.naturalHeight;
  const context = canvas.getContext('2d', { willReadFrequently: true });
  if (context === null) {
    throw new Error('No 2D canvas.');
  }
  context.drawImage(image, 0, 0);
  const { data, width, height } = context.getImageData(0, 0, canvas.width, canvas.height);
  return { data, width, height };
}

/** The mesh, across and down. */
const COLUMNS = 64;
const ROWS = 72;
/** The radius of the panel's top corners, in CSS pixels. */
const CORNER = 22;

/** A vertex: where it is, what of the picture it carries, and how far it has fallen. */
interface Vertex {
  x: number;
  y: number;
  u: number;
  v: number;
  /** How far it has fallen, 0 to 1. */
  q: number;
}

/** A smooth step from 0 to 1. */
function smooth(p: number): number {
  const x = clamp(p);
  return x * x * (3 - 2 * x);
}

/** Where the panel's point (`u`, `v`) is, `p` of the way through the swallow. */
function vertex(u: number, v: number, top: number, hole: readonly [number, number], p: number, t: number): Vertex {
  const dx = u - hole[0];
  const dy = v - hole[1];
  const r = Math.hypot(dx, dy);
  // The angle from straight down, so the panel's middle is zero and nothing wraps.
  const angle = Math.atan2(dx, dy);
  const near = clamp((r - (top - hole[1])) / (Math.hypot(FRAME.width / 2, FRAME.height - hole[1]) - (top - hole[1])));
  const delay = 0.27 + 0.27 * near ** 0.8;
  const fall = clamp((p - delay) / 0.46);
  const q = fall * fall * (1.6 - 0.6 * fall);
  // The point: the top's middle is drawn up toward the hole before anything else falls.
  const tip = smooth((p - 0.07) / 0.25) * Math.exp(-((angle / 0.34) ** 2)) * Math.exp(-(v - top) / 75);
  const radius = Math.max(0, (r - tip * (top - hole[1]) * 0.78) * (1 - q));
  const narrowed = angle * (1 - 0.93 * smooth((p - 0.2 - 0.22 * near) / 0.42));
  const spin = 5.2 * q ** 1.6 + 1.5 * smooth((p - 0.2) / 0.6) * clamp(1 - radius / 420) ** 2;
  const shudder = Math.sin(Math.PI * clamp(p / 0.36)) * 3.4;
  const theta = narrowed - spin;
  // Once it winds, the orbit is seen as an ellipse, as a disk is: a round one would leave the frame's sides.
  const squash = 1 - 0.4 * smooth((spin - 0.2) / 1.4);
  return {
    x: hole[0] + Math.sin(theta) * radius * squash + (noise(t * 43 + v * 0.02, 3) - 0.5) * shudder,
    y: hole[1] + Math.cos(theta) * radius + (noise(t * 39 + u * 0.02, 8) - 0.5) * shudder,
    u,
    v,
    q: Math.max(q, tip * 0.45),
  };
}

/** Draws one triangle of the mesh into the frame's pixels. */
function triangle(out: ImageData, texture: Texture, a: Vertex, b: Vertex, c: Vertex, scale: number, top: number, rim: number): void {
  const [ax, ay, bx, by, cx, cy] = [a.x * scale, a.y * scale, b.x * scale, b.y * scale, c.x * scale, c.y * scale];
  const area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay);
  if (Math.abs(area) < 1e-6) {
    return;
  }
  const x0 = Math.max(0, Math.floor(Math.min(ax, bx, cx)));
  const x1 = Math.min(out.width - 1, Math.ceil(Math.max(ax, bx, cx)));
  const y0 = Math.max(0, Math.floor(Math.min(ay, by, cy)));
  const y1 = Math.min(out.height - 1, Math.ceil(Math.max(ay, by, cy)));
  for (let y = y0; y <= y1; y += 1) {
    for (let x = x0; x <= x1; x += 1) {
      const wa = ((bx - x - 0.5) * (cy - y - 0.5) - (cx - x - 0.5) * (by - y - 0.5)) / area;
      const wb = ((cx - x - 0.5) * (ay - y - 0.5) - (ax - x - 0.5) * (cy - y - 0.5)) / area;
      const wc = 1 - wa - wb;
      if (wa < -0.001 || wb < -0.001 || wc < -0.001) {
        continue;
      }
      const u = wa * a.u + wb * b.u + wc * c.u;
      const v = wa * a.v + wb * b.v + wc * c.v;
      const side = Math.min(u, FRAME.width - u);
      const down = v - top;
      // The distance inside the panel's outline, round at its top corners.
      const edge = side < CORNER && down < CORNER ? CORNER - Math.hypot(CORNER - side, CORNER - down) : Math.min(side, down);
      if (edge < 0) {
        continue;
      }
      const q = wa * a.q + wb * b.q + wc * c.q;
      const sx = Math.min(texture.width - 1.001, Math.max(0, u * scale - 0.5));
      const sy = Math.min(texture.height - 1.001, Math.max(0, v * scale - 0.5));
      const ix = Math.floor(sx);
      const iy = Math.floor(sy);
      const fx = sx - ix;
      const fy = sy - iy;
      const at = (iy * texture.width + ix) * 4;
      const next = at + texture.width * 4;
      const to = (y * out.width + x) * 4;
      const hot = rim * clamp(1 - edge / 9) ** 2;
      // Lines ruled on the panel come up as it is taken, so its bending can be read where it is blank.
      const ruled = Math.min(Math.abs((u % 36) - 18), Math.abs((down % 36) - 18));
      const line = rim * 0.3 * clamp(1.4 - ruled);
      const warm = smooth(q * 1.5);
      const dim = 1 - 0.4 * smooth((q - 0.65) / 0.35);
      for (let channel = 0; channel < 3; channel += 1) {
        const color =
          ((texture.data[at + channel] ?? 0) * (1 - fx) + (texture.data[at + 4 + channel] ?? 0) * fx) * (1 - fy) +
          ((texture.data[next + channel] ?? 0) * (1 - fx) + (texture.data[next + 4 + channel] ?? 0) * fx) * fy;
        // Red shift: blue and green go first.
        const ruledColor = color + line * ((channel === 0 ? 198 : channel === 1 ? 192 : 245) - color);
        const shifted = ruledColor * (1 - warm * (channel === 0 ? 0 : channel === 1 ? 0.32 : 0.62)) + warm * (channel === 0 ? 84 : channel === 1 ? 34 : 10);
        const light = channel === 0 ? 255 : channel === 1 ? 196 : 128;
        out.data[to + channel] = shifted * dim * (1 - hot) + light * hot;
      }
      out.data[to + 3] = 255 * clamp(edge * scale + 0.5) * (1 - smooth((q - 0.9) / 0.1));
    }
  }
}

/** Draws the flash the last of the panel ends in. */
function flash(context: CanvasRenderingContext2D, [x, y]: readonly [number, number], age: number): void {
  const strength = age < 0.04 ? clamp(age / 0.04) : clamp(1 - (age - 0.04) / 0.32) ** 1.5;
  if (strength <= 0) {
    return;
  }
  context.save();
  context.globalCompositeOperation = 'lighter';
  const radius = 60 + 190 * clamp(age / 0.3);
  const glow = context.createRadialGradient(x, y, 0, x, y, radius);
  glow.addColorStop(0, `rgb(255 250 236 / ${String(strength)})`);
  glow.addColorStop(0.24, `rgb(255 214 150 / ${String(strength * 0.75)})`);
  glow.addColorStop(1, 'rgb(255 140 60 / 0)');
  context.fillStyle = glow;
  context.fillRect(x - radius, y - radius, radius * 2, radius * 2);
  context.strokeStyle = `rgb(255 236 210 / ${String(strength)})`;
  context.lineWidth = 1.5;
  for (let index = 0; index < 14; index += 1) {
    const angle = ((index + hash(index, 5) * 0.6) / 14) * Math.PI * 2;
    const from = 10 + 150 * age + hash(index, 6) * 20;
    context.beginPath();
    context.moveTo(x + Math.cos(angle) * from, y + Math.sin(angle) * from);
    context.lineTo(x + Math.cos(angle) * (from + 26 * strength), y + Math.sin(angle) * (from + 26 * strength));
    context.stroke();
  }
  context.restore();
}

/**
 * Draws the panel being swallowed.
 *
 * @param context The layer over the panel.
 * @param sparks The layer above it, for the halo and the flash.
 * @param texture The panel's picture; a flat panel stands in without one, as in a browser's preview.
 * @param top The panel's top edge as it was taken.
 * @param exit When, how long, and into what.
 */
export function drawSwallow(
  context: CanvasRenderingContext2D,
  sparks: CanvasRenderingContext2D,
  texture: Texture | null,
  top: number,
  exit: Extract<Exit, { kind: 'swallow' }>,
  t: number,
): void {
  const p = progress(t, exit.at, exit.duration);
  if (p < 1) {
    const { canvas } = context;
    const scale = canvas.width / FRAME.width;
    const picture = texture ?? flat(canvas.width, canvas.height);
    const mesh: Vertex[][] = Array.from({ length: ROWS + 1 }, (_, row) =>
      Array.from({ length: COLUMNS + 1 }, (_, column) =>
        // Rows are closer together at the top, where the point is drawn out.
        vertex((column / COLUMNS) * FRAME.width, top + (row / ROWS) ** 1.25 * (FRAME.height - top), top, exit.into, p, t),
      ),
    );
    const out = context.createImageData(canvas.width, canvas.height);
    const rim = smooth(p / 0.18);
    // Far rows first, so what is nearest the hole lies on top.
    for (let row = ROWS - 1; row >= 0; row -= 1) {
      for (let column = 0; column < COLUMNS; column += 1) {
        const [a, b, c, d] = [mesh[row]?.[column], mesh[row]?.[column + 1], mesh[row + 1]?.[column], mesh[row + 1]?.[column + 1]];
        if (a !== undefined && b !== undefined && c !== undefined && d !== undefined) {
          triangle(out, picture, a, b, c, scale, top, rim);
          triangle(out, picture, b, d, c, scale, top, rim);
        }
      }
    }
    context.putImageData(out, 0, 0);
    sparks.save();
    sparks.filter = `blur(${String(8 * scale)}px)`;
    sparks.globalAlpha = 0.65 * smooth(p / 0.3);
    sparks.globalCompositeOperation = 'lighter';
    sparks.drawImage(canvas, 0, 0, FRAME.width, FRAME.height);
    sparks.restore();
  }
  flash(sparks, exit.into, t - exit.at - exit.duration * 0.93);
}

/** A plain dark panel's picture. */
function flat(width: number, height: number): Texture {
  const data = new Uint8ClampedArray(width * height * 4);
  for (let at = 0; at < data.length; at += 4) {
    data.set([11, 11, 11, 255], at);
  }
  return { data, width, height };
}
