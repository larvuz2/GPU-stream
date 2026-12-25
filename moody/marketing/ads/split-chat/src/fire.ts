/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The fire: the panel burning away, and embers.
 *
 * The burn is a field over the panel, each cell's height in the panel plus noise, and a threshold
 * that sweeps down it. A cell the threshold has passed shows the film again, copied from the
 * film's own canvas over the panel, so nothing of the page has to be masked. Cells just ahead of
 * the threshold are the flame: white hot, then orange, then charred black. The noise is what
 * makes the edge ragged and lets holes open ahead of it. The field is computed at a third of the
 * frame's device resolution and scaled up smoothly, which is what gives the flame its soft glow
 * cheaply.
 *
 * Embers are particles whose whole life is a function of the time: each is born at a time and
 * place its number decides, and rises from there.
 * @module
 */
import { FRAME } from '../config.ts';
import { clamp, fbm, hash, noise, progress } from './math.ts';

/** How far above the panel the burn reaches, which takes its shadow along. */
const SHADOW = 34;
/** The field's cells per CSS pixel. */
const GRID = 0.75;

/** The threshold at a share of the burn: it starts above every cell and ends below every one. */
function threshold(p: number): number {
  return -0.22 + 1.9 * (0.35 * p + 0.65 * p * p);
}

/** The field at a point, `x` across the frame and `depth` down the panel, in CSS pixels. */
function field(x: number, depth: number, height: number): number {
  const down = depth / height;
  const bow = Math.abs(x / FRAME.width - 0.5) * 0.16;
  return down * 0.85 + bow + (fbm(x * 0.021, depth * 0.021) - 0.5) * 1.05 + (noise(x * 0.11, depth * 0.11) - 0.5) * 0.09;
}

/** A canvas of its own size. */
function surface(width: number, height: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext('2d');
  if (context === null) {
    throw new Error('No 2D canvas.');
  }
  return [canvas, context];
}

/**
 * Draws the panel burning.
 *
 * @param context The burn layer, over the panel, in CSS pixels.
 * @param film The film's canvas, at the frame's device resolution.
 * @param top The panel's top edge.
 * @param p How far the burn is, 0 to 1.
 * @param t The time, which makes the flame flicker.
 */
export function drawBurn(context: CanvasRenderingContext2D, film: HTMLCanvasElement, top: number, p: number, t: number): void {
  const from = Math.floor(top - SHADOW);
  const height = FRAME.height - from;
  const columns = Math.ceil(FRAME.width * GRID);
  const rows = Math.ceil(height * GRID);
  const [hole, holeContext] = surface(columns, rows);
  const [flame, flameContext] = surface(columns, rows);
  const holes = holeContext.createImageData(columns, rows);
  const flames = flameContext.createImageData(columns, rows);
  const passed = threshold(p);
  for (let row = 0; row < rows; row += 1) {
    for (let column = 0; column < columns; column += 1) {
      const x = column / GRID;
      const depth = row / GRID - SHADOW;
      const flicker = (noise(x * 0.07, depth * 0.07 + t * 9) - 0.5) * 0.07;
      const d = field(x, Math.max(0, depth), FRAME.height - top) - passed + flicker;
      const at = (row * columns + column) * 4;
      // Above the panel there is only its shadow, which goes once the fire has started.
      const burned = depth < 0 ? clamp(p * 4) : clamp(0.5 - d * 90);
      holes.data[at + 3] = burned * 255;
      let [r, g, b, a] = [0, 0, 0, 0];
      if (depth >= -4) {
        if (d < 0) {
          const after = clamp(1 + d / 0.075);
          [r, g, b, a] = [255, 96 + 60 * after, 12, after * after * 0.85];
        } else if (d < 0.028) {
          const heat = 1 - d / 0.028;
          [r, g, b, a] = [255, 150 + 100 * heat, 40 + 170 * heat * heat, 1];
        } else if (d < 0.075) {
          const cool = (d - 0.028) / 0.047;
          [r, g, b, a] = [255 - 140 * cool, 130 - 112 * cool, 20 - 14 * cool, 1];
        } else if (d < 0.3) {
          const char = 1 - (d - 0.075) / 0.225;
          const glow = noise(x * 0.16, depth * 0.16 + t * 3) > 0.74 ? char * char : 0;
          [r, g, b, a] = [14 + 180 * glow, 7 + 50 * glow, 4, clamp(char * 1.35)];
        }
      }
      flames.data[at] = r;
      flames.data[at + 1] = g;
      flames.data[at + 2] = b;
      flames.data[at + 3] = a * 255 * clamp(p * 12);
    }
  }
  holeContext.putImageData(holes, 0, 0);
  flameContext.putImageData(flames, 0, 0);

  const scale = film.width / FRAME.width;
  const [copy, copyContext] = surface(film.width, Math.ceil(height * scale));
  copyContext.drawImage(film, 0, from * scale, film.width, copy.height, 0, 0, film.width, copy.height);
  copyContext.globalCompositeOperation = 'destination-in';
  copyContext.drawImage(hole, 0, 0, (columns / GRID) * scale, (rows / GRID) * scale);
  context.drawImage(copy, 0, from, FRAME.width, copy.height / scale);
  context.drawImage(flame, 0, from, columns / GRID, rows / GRID);
  context.save();
  context.globalCompositeOperation = 'lighter';
  context.filter = 'blur(9px)';
  context.globalAlpha = 0.7;
  context.drawImage(flame, 0, from, columns / GRID, rows / GRID);
  context.restore();
}

/** Draws one ember: a glowing dot, drawn out along its way. */
function ember(context: CanvasRenderingContext2D, x: number, y: number, dx: number, dy: number, size: number, alpha: number): void {
  context.globalAlpha = alpha * 0.16;
  context.fillStyle = '#ff6a14';
  context.beginPath();
  context.arc(x, y, size * 2.3, 0, Math.PI * 2);
  context.fill();
  context.globalAlpha = alpha;
  context.strokeStyle = size > 1.7 ? '#ffd48a' : '#ff9a3c';
  context.lineWidth = size;
  context.lineCap = 'round';
  context.beginPath();
  context.moveTo(x, y);
  context.lineTo(x - dx, y - dy);
  context.stroke();
}

/** Draws the sparks the burning edge throws off. */
export function drawBurnEmbers(context: CanvasRenderingContext2D, top: number, at: number, duration: number, t: number): void {
  const height = FRAME.height - top;
  context.save();
  context.globalCompositeOperation = 'lighter';
  for (let index = 0; index < 260; index += 1) {
    const born = at + hash(index, 11) * duration;
    const life = 0.45 + hash(index, 13) * 0.85;
    const age = t - born;
    if (age < 0 || age > life) {
      continue;
    }
    const passed = threshold(progress(born, at, duration));
    const x0 = hash(index, 17) * FRAME.width;
    const y0 = top + clamp(passed + (hash(index, 19) - 0.5) * 0.3) * height;
    const vx = (hash(index, 23) - 0.5) * 90;
    const vy = -60 - hash(index, 29) * 230;
    const sway = Math.sin(age * 9 + index) * 7;
    ember(
      context,
      x0 + vx * age + sway,
      y0 + vy * age - 40 * age * age,
      vx * 0.035,
      vy * 0.035,
      0.8 + hash(index, 31) * 2.2,
      clamp((1 - age / life) * 1.6),
    );
  }
  context.restore();
}

/**
 * Draws a layer of drifting embers.
 *
 * @param context The layer.
 * @param amount How many are in the air.
 * @param since Seconds since the layer began, which it fades in over.
 * @param left Seconds until it ends, which it fades out over.
 */
export function drawDrift(context: CanvasRenderingContext2D, amount: number, since: number, left: number, t: number): void {
  const strength = clamp(since / 0.4) * clamp(left / 0.5);
  context.save();
  context.globalCompositeOperation = 'lighter';
  for (let index = 0; index < amount; index += 1) {
    const life = 1.8 + hash(index, 41) * 2.4;
    const turn = t / life + hash(index, 43);
    const age = turn - Math.floor(turn);
    const seed = index * 131 + Math.floor(turn);
    const speed = 60 + hash(seed, 47) * 180;
    const x = hash(seed, 53) * FRAME.width + Math.sin(t * 1.7 + index) * 14 + (hash(seed, 59) - 0.5) * 60 * age;
    const y = FRAME.height * (0.45 + hash(seed, 61) * 0.65) - speed * age * life;
    ember(context, x, y, 0, -speed * 0.03, 0.6 + hash(seed, 67) * 1.7, Math.sin(Math.PI * age) * strength);
  }
  context.restore();
}

/**
 * Draws dust spiraling into a point, each grain faster and brighter the nearer it is.
 *
 * @param center Where it falls to.
 * @param since Seconds since the layer began, which it fades in over.
 * @param left Seconds until it ends, which it fades out over.
 */
export function drawInfall(context: CanvasRenderingContext2D, amount: number, center: readonly [number, number], since: number, left: number, t: number): void {
  const strength = clamp(since / 0.6) * clamp(left / 0.4);
  context.save();
  context.globalCompositeOperation = 'lighter';
  for (let index = 0; index < amount; index += 1) {
    const life = 1.2 + hash(index, 71) * 1.6;
    const turn = t / life + hash(index, 73);
    const age = turn - Math.floor(turn);
    const seed = index * 131 + Math.floor(turn);
    const reachOut = 120 + hash(seed, 79) * 260;
    const at = (a: number): [number, number] => {
      const r = reachOut * (1 - a ** 2) + 12;
      const angle = hash(seed, 83) * Math.PI * 2 + 3.4 * a ** 3;
      return [center[0] + Math.cos(angle) * r, center[1] + Math.sin(angle) * r * 0.55];
    };
    const [x, y] = at(age);
    const [px, py] = at(Math.max(0, age - 0.018));
    ember(context, x, y, x - px, y - py, 0.8 + hash(seed, 89) * 1.4, Math.sin(Math.PI * age) * strength);
  }
  context.restore();
}

/** Rubs the embers of a layer out around the text that stands over it, softly. */
export function clearAround(context: CanvasRenderingContext2D, boxes: readonly DOMRect[]): void {
  context.save();
  context.globalCompositeOperation = 'destination-out';
  context.filter = 'blur(7px)';
  context.fillStyle = '#000';
  for (const box of boxes) {
    context.fillRect(box.x - 7, box.y - 5, box.width + 14, box.height + 10);
  }
  context.restore();
}
