/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The picture tier: the character's picture, cut out of its background and standing in the world.
 *
 * The picture the character is built from has one character on a plain background, so the
 * background is found by a flood fill from the picture's borders: a pixel joins it when its color
 * is within a tolerance of the borders' typical color (their median, so a stray dark corner does
 * not lead), and one more pass takes the fringe that blends the two, so no halo of background is
 * left around the figure. A picture already transparent around its character (most of its border
 * clear) is cut by that transparency instead, since the colors under clear pixels say nothing. The rest, cropped to its bounds, stands on a quad whose foot is the
 * figure's foot. Where the fill finds no plain background (it would take almost everything, or
 * almost nothing), the whole picture stands as it is: still the character, never a blank.
 *
 * The quad always turns to face the camera, since a picture has only a front. It still moves like
 * a character: it hops as it walks, tilts toward where it heads on screen, and squashes and
 * stretches on jumps and landings.
 * @module
 */
import {
  CanvasTexture,
  DoubleSide,
  Group,
  LinearMipmapLinearFilter,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  SRGBColorSpace,
  type Object3D,
} from 'three';
import type { CharacterTier } from '../bridge';
import { disposeTree, Squash, type Figure, type Motion } from './figure';

/** The longest side the picture is worked on and drawn at, in pixels. */
const MAX_SIDE = 1024;
/** How far, as the squared distance between two colors, a pixel may stray from the background's color and still be background. */
const TOLERANCE = 34 * 34;

/**
 * Decodes a picture and cuts its character out.
 *
 * @param bytes The picture file.
 * @returns A canvas holding the character on a clear background, cropped to it.
 * @throws An `Error` where the bytes are not a picture the browser can read.
 */
export async function cutOut(bytes: ArrayBuffer): Promise<HTMLCanvasElement> {
  const bitmap = await createImageBitmap(new Blob([bytes]));
  const fit = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
  const width = Math.max(1, Math.round(bitmap.width * fit));
  const height = Math.max(1, Math.round(bitmap.height * fit));
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext('2d', { willReadFrequently: true });
  if (context === null) {
    bitmap.close();
    throw new Error('The picture could not be drawn.');
  }
  context.drawImage(bitmap, 0, 0, width, height);
  bitmap.close();
  const image = context.getImageData(0, 0, width, height);
  const kept = removeBackground(image.data, width, height);
  if (kept === null) {
    return canvas;
  }
  context.putImageData(image, 0, 0);
  const [left, top, right, bottom] = kept;
  const cropped = document.createElement('canvas');
  cropped.width = right - left + 1;
  cropped.height = bottom - top + 1;
  cropped.getContext('2d')?.drawImage(canvas, left, top, cropped.width, cropped.height, 0, 0, cropped.width, cropped.height);
  return cropped;
}

/**
 * The median of one channel of the border pixels.
 *
 * @param data The picture's pixels, RGBA.
 * @param border The border pixels' indices.
 * @param channel Which channel.
 * @returns Its median value.
 */
function borderMedian(data: Uint8ClampedArray, border: readonly number[], channel: number): number {
  const values = border.map((pixel) => data[pixel * 4 + channel] ?? 0).sort((a, b) => a - b);
  return values[values.length >> 1] ?? 0;
}

/**
 * Marks the background a flood fill from the borders finds: the pixels near the borders' median
 * color, then the fringe that blends it into the figure.
 *
 * @param data The picture's pixels, RGBA.
 * @param width The picture's width.
 * @param height The picture's height.
 * @param border The border pixels' indices.
 * @param background Set to non-zero where background.
 * @returns `false` where the fill found no plain background: it took almost everything, or almost nothing.
 */
function fillBackground(
  data: Uint8ClampedArray,
  width: number,
  height: number,
  border: readonly number[],
  background: Uint8Array,
): boolean {
  const r = borderMedian(data, border, 0);
  const g = borderMedian(data, border, 1);
  const b = borderMedian(data, border, 2);
  const distance = (pixel: number): number => {
    const dr = (data[pixel * 4] ?? 0) - r;
    const dg = (data[pixel * 4 + 1] ?? 0) - g;
    const db = (data[pixel * 4 + 2] ?? 0) - b;
    return dr * dr + dg * dg + db * db;
  };

  const queue = new Int32Array(width * height);
  let head = 0;
  let tail = 0;
  for (const pixel of border) {
    if (background[pixel] === 0 && distance(pixel) <= TOLERANCE) {
      background[pixel] = 1;
      queue[tail] = pixel;
      tail += 1;
    }
  }
  const visit = (next: number): void => {
    if (background[next] === 0 && distance(next) <= TOLERANCE) {
      background[next] = 1;
      queue[tail] = next;
      tail += 1;
    }
  };
  while (head < tail) {
    const pixel = queue[head] ?? 0;
    head += 1;
    const x = pixel % width;
    if (x > 0) {
      visit(pixel - 1);
    }
    if (x < width - 1) {
      visit(pixel + 1);
    }
    if (pixel >= width) {
      visit(pixel - width);
    }
    if (pixel < width * (height - 1)) {
      visit(pixel + width);
    }
  }
  const share = tail / (width * height);
  if (share < 0.05 || share > 0.97) {
    return false;
  }

  // The fringe: a pixel beside the background that is still nearer its color than twice the
  // tolerance is the blend of the two, and goes with the background.
  for (let pixel = 0; pixel < width * height; pixel += 1) {
    if (background[pixel] !== 0) {
      continue;
    }
    const x = pixel % width;
    const touches =
      (x > 0 && background[pixel - 1] === 1) ||
      (x < width - 1 && background[pixel + 1] === 1) ||
      background[pixel - width] === 1 ||
      background[pixel + width] === 1;
    if (touches && distance(pixel) <= TOLERANCE * 4) {
      background[pixel] = 2;
    }
  }
  return true;
}

/**
 * Clears the background in place: a picture whose borders are mostly transparent has it already, as
 * its transparent pixels; else it is what {@link fillBackground} finds.
 *
 * @param data The picture's pixels, RGBA, made transparent where background.
 * @param width The picture's width.
 * @param height The picture's height.
 * @returns The bounds of what is left, `[left, top, right, bottom]`, or `null` where no background was found.
 */
function removeBackground(data: Uint8ClampedArray, width: number, height: number): [number, number, number, number] | null {
  const border: number[] = [];
  for (let x = 0; x < width; x += 1) {
    border.push(x, (height - 1) * width + x);
  }
  for (let y = 1; y < height - 1; y += 1) {
    border.push(y * width, y * width + width - 1);
  }
  const background = new Uint8Array(width * height);
  if (borderMedian(data, border, 3) < 128) {
    // The colors under transparent pixels are arbitrary (often black), so a fill by color would take dark edges too.
    for (let pixel = 0; pixel < width * height; pixel += 1) {
      background[pixel] = (data[pixel * 4 + 3] ?? 0) < 128 ? 1 : 0;
    }
  } else if (!fillBackground(data, width, height, border, background)) {
    return null;
  }

  let left = width;
  let top = height;
  let right = -1;
  let bottom = -1;
  for (let pixel = 0; pixel < width * height; pixel += 1) {
    if (background[pixel] !== 0) {
      data[pixel * 4 + 3] = 0;
      continue;
    }
    const x = pixel % width;
    const y = (pixel - x) / width;
    left = Math.min(left, x);
    right = Math.max(right, x);
    top = Math.min(top, y);
    bottom = Math.max(bottom, y);
  }
  return right < left ? null : [left, top, right, bottom];
}

/** The character's picture standing in the world. */
export class Picture implements Figure {
  readonly tier: CharacterTier = 'picture';
  readonly clips: readonly string[] = [];
  readonly object: Object3D;
  /** The part that turns to the camera, tilts, and hops. */
  private readonly card: Group;
  /** The quad, which squashes from its foot. */
  private readonly quad: Mesh<PlaneGeometry, MeshBasicMaterial>;
  /** The hop's cycle, advanced by distance. */
  private phase = 0;
  /** How much of the hop shows, eased with speed. */
  private hop = 0;
  /** The tilt toward where it heads on screen, eased. */
  private tilt = 0;
  private readonly squash = new Squash();

  /**
   * Stands a cut-out picture up.
   *
   * @param cutout The picture, as {@link cutOut} returns it.
   * @param anisotropy The texture's anisotropic filtering.
   */
  constructor(cutout: HTMLCanvasElement, anisotropy: number) {
    const texture = new CanvasTexture(cutout);
    texture.colorSpace = SRGBColorSpace;
    texture.minFilter = LinearMipmapLinearFilter;
    texture.anisotropy = anisotropy;
    const aspect = cutout.width / cutout.height;
    const geometry = new PlaneGeometry(aspect, 1);
    geometry.translate(0, 0.5, 0);
    this.quad = new Mesh(geometry, new MeshBasicMaterial({ map: texture, alphaTest: 0.5, side: DoubleSide }));
    this.card = new Group();
    this.card.add(this.quad);
    this.object = new Group();
    this.object.add(this.card);
  }

  /** A picture always faces the camera. */
  face(): void {
    // Nothing to turn.
  }

  /**
   * Turns the picture to the camera and animates it.
   *
   * @param motion What the character is doing.
   */
  update(motion: Motion): void {
    const { dt } = motion;
    // The object turns with the character's facing; undo that and face the camera instead.
    this.card.rotation.y = motion.cameraYaw + Math.PI - motion.yaw;
    if (motion.jumped) {
      this.squash.kick(3);
    }
    if (motion.landed) {
      this.squash.kick(-Math.min(6, 0.5 + motion.landingSpeed * 0.3));
    }
    this.squash.update(dt);
    this.squash.apply(this.quad);

    const ease = 1 - Math.exp(-dt * 10);
    this.hop += ((motion.grounded ? Math.min(1, motion.speed / 1.2) : 0) - this.hop) * ease;
    this.phase += (motion.speed * dt * Math.PI) / (0.55 * motion.height);
    const lean = Math.max(-1, Math.min(1, motion.sideways / Math.max(1, motion.runSpeed)));
    this.tilt += (-lean * 0.16 + Math.sin(this.phase) * 0.06 * this.hop - this.tilt) * ease;
    this.quad.rotation.z = this.tilt;
    this.quad.position.y = Math.abs(Math.sin(this.phase)) * 0.07 * this.hop;
  }

  /** Frees the picture's texture and quad. */
  dispose(): void {
    disposeTree(this.object);
  }
}
