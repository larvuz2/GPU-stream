/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/** One canvas for the portrait. Reflow the rows instead of shrinking the cast on small screens. */
import { EXPRESSIONS } from '../lib/moodyEyes';
import { face, heart, limb, sprite, type Coat, type Costume } from './crewArt';

const coats: Coat[] = ['snow', 'rose', 'sun', 'sky', 'lilac', 'peach', 'mint'];
const hats: Costume[] = [
  'headphones', 'sprout', 'bare', 'crown', 'flower', 'cap', 'bare', 'bunny', 'antenna',
  'beret', 'party', 'bare', 'bow', 'tuft', 'bare',
];

/** A fixed seed keeps the same characters in their seats across paints and resizes. */
function seed(i: number) {
  const n = Math.sin(i * 131.77 + 71.3) * 43758.5453;
  return n - Math.floor(n);
}

function portrait(width: number, height: number, space: number) {
  // Use more depth on phones. Reserve room for ears and jumps below the button.
  const layers: readonly [number, ...number[]] = width < 560 ? [3, 4, 5, 6, 8] : width < 920 ? [5, 6, 8, 10] : [7, 10, 13, 16];
  const depth = layers.reduce((sum, count, row) => sum + (row ? 0.67 : 0.79) / count, 0);
  const span = Math.min(width, (space - Math.max(62, space * 0.19)) / (depth * 1.08));
  const cast = [];
  let y = height;
  for (const [row, count] of layers.entries()) {
    const step = span / count;
    const size = step * 1.08;
    y -= size * (row === 0 ? 0.79 : 0.67);
    const edge = Math.ceil(width / step / 2);
    for (let column = -edge; column <= edge; column++) {
      const lead = column === 0 && row === 0;
      const id = 100 + row * 31 + column;
      const x = width / 2 + step * (column + (row % 2 ? 0.5 : 0) + (seed(id) - 0.5) * (lead ? 0 : 0.09));
      if (x < -size * 0.6 || x > width + size * 0.6) continue;
      const outside = Math.abs(x / width - 0.5) * 2;
      const top = y + (seed(id + 1) - 0.5) * size * 0.14 - outside ** 2 * row * space * (width < 560 ? 0.027 : 0.047);
      const coat = coats[(column + row * 5 + coats.length * 10) % coats.length] ?? 'snow';
      const hat = hats[(column * 7 + row * 9 + hats.length * 10) % hats.length] ?? 'bare';
      cast.push({
        x, top, row, size, coat, hat, image: sprite(coat, hat, row), phase: seed(id + 11) * 7,
        speed: 0.78 + seed(id + 19) * 0.52, tilt: (seed(id + 8) - 0.5) * 0.17,
        mood: lead ? 'searching' as const : (EXPRESSIONS[(id * 3 + row) % EXPRESSIONS.length] ?? 'thinking'),
      });
    }
  }
  return cast.reverse();
}

type Actor = ReturnType<typeof portrait>[number];

function sparkle(ctx: CanvasRenderingContext2D, x: number, y: number, unit: number) {
  ctx.fillRect(x - unit / 2, y - unit * 2.5, unit, unit * 5);
  ctx.fillRect(x - unit * 2.5, y - unit / 2, unit * 5, unit);
  ctx.fillRect(x - unit * 1.5, y - unit * 1.5, unit * 3, unit * 3);
}

/** Leave the copy clear and scatter small clusters of stars toward the edges. */
function sky(ctx: CanvasRenderingContext2D, w: number, h: number, time: number) {
  ctx.save();
  for (let i = 0; i < w / 7; i++) {
    const x = seed(i) * w;
    const y = seed(300 + i) * h * 0.83;
    if (Math.abs(x - w * 0.5) < Math.min(515, Math.max(165, w * 0.305)) && y < h * 0.41) continue;
    ctx.globalAlpha = (0.62 + 0.34 * Math.sin(i + time * (1.5 + seed(i)))) * Math.min(1, y / 70);
    ctx.fillStyle = i % 4 === 0 ? '#ffda99' : '#eceaff';
    const dot = 1 + seed(i + 20) * 2;
    if (i % 9 === 0) sparkle(ctx, x, y, dot * 1.5);
    else ctx.fillRect(x, y, dot, dot);
  }
  // A shooting star occasionally crosses one shoulder of the portrait.
  const flight = time % 5.4;
  if (flight < 1.35 && w >= 640) {
    if (Math.floor(time / 5.4) % 2) {
      ctx.translate(w, 0);
      ctx.scale(-1, 1);
    }
    const pixel = Math.max(2, Math.round(w / 440));
    const x = Math.round(w * (0.22 - flight * 0.16) / pixel) * pixel;
    const y = Math.round(h * (0.045 + flight * 0.21) / pixel) * pixel;
    const light = Math.sin(Math.PI * flight / 1.35);
    for (let i = 1; i < 16; i++) {
      ctx.globalAlpha = light * (1 - i / 16);
      ctx.fillStyle = '#b8b5ff';
      ctx.fillRect(x + i * pixel * 2, y - i * pixel, pixel * 2, pixel);
    }
    ctx.globalAlpha = light;
    ctx.fillStyle = '#fffce7';
    sparkle(ctx, x, y, pixel);
  }
  ctx.restore();
}

function drawActor(ctx: CanvasRenderingContext2D, actor: Actor, time: number, wave: number, pointer: number | null) {
  const { x, top, size, image, coat, tilt, mood, phase, speed } = actor;
  const beat = time * speed + phase;
  const inWave = wave >= 0 && wave < 0.85;
  const cycle = beat % 8;
  const t = inWave ? wave : actor.hat === 'bunny' && cycle < 1.7 ? cycle % 0.85 : cycle;
  const bouncing = t < 0.85;
  const air = Math.max(0, Math.min(1, (t - 0.12) / 0.57));
  const leap = 4 * air * (1 - air);
  const squash = Math.max(0, 1 - Math.abs(t - 0.09) / 0.09, 1 - Math.abs(t - 0.73) / 0.12);
  const jump = leap * (inWave ? 9 : 5 + phase * 0.5);
  const groove = actor.hat === 'headphones' ? Math.sin(beat * 5.8) : 0;
  const look = pointer === null ? Math.sin(beat * 1.2) * 0.38 : Math.tanh((pointer - x) / size) * 1.1;
  const greeting = Math.max(0, Math.sin(beat * 1.9)) ** 4;
  const raised = phase < 3.5 ? 1 : -1;
  const happy = leap > 0.24 || (phase < 1 && !bouncing);

  ctx.save();
  ctx.translate(x, top + size * 0.85);
  ctx.scale(size / 20, size / 20);
  ctx.translate(0, -jump - 0.75 * Math.abs(groove));
  ctx.rotate(tilt + groove * 0.08 + Math.sin(beat * 2) * 0.032 + leap * tilt * 2.3);
  ctx.scale(1 + 0.08 * squash, 1 - 0.12 * squash + 0.05 * leap + 0.016 * Math.cos(beat * 3));
  ctx.translate(0, -17);
  for (const side of [-1, 1]) {
    if (leap > 0) limb(ctx, coat, side * (4 + leap * 2), 17 + side * leap * raised);
    const reach = Math.max(leap, side === raised ? greeting : 0);
    limb(ctx, coat, side * (9 + reach * 1.5), 13 - 10 * reach);
  }
  ctx.drawImage(image, -13, -10, 26, 28);
  face(ctx, mood, beat, look, happy);
  if (leap > 0.2) {
    ctx.globalAlpha = leap;
    ctx.fillStyle = '#fff0a4';
    sparkle(ctx, -13, 3 - leap * 4, 0.8);
    if (phase < 2.5 && actor.row > 0) {
      heart(ctx, 10, -3 - 5 * leap);
    } else {
      sparkle(ctx, 12, -leap * 3, 1.15);
    }
  }
  ctx.restore();
}

/** Suspend the clock completely when scrolled away, hidden, paused or under reduced motion. */
export function mountCrew(canvas: HTMLCanvasElement) {
  const ctx = canvas.getContext('2d');
  if (!ctx) return null;
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  let visible = false;
  let paused = false;
  let time = 0;
  let last = 0;
  let frame = 0;
  let pointer: number | null = null;
  let origin = 0;
  let cue = -10;
  let cast: Actor[] = [];
  let layout = '';

  function paint(brush: CanvasRenderingContext2D) {
    const { clientWidth: width, clientHeight: height } = canvas;
    brush.clearRect(0, 0, width, height);
    sky(brush, width, height, time);
    for (const actor of cast) {
      const delay = Math.abs(actor.x / width - origin) * 1.25 + actor.row * 0.09;
      drawActor(brush, actor, time, time - cue - delay, pointer);
    }
  }

  function tick(now: number) {
    if (!ctx) return;
    if (!last || now - last >= 1000 / 30 - 1) {
      if (last) time += Math.min(now - last, 80) / 1000;
      last = now;
      paint(ctx);
    }
    frame = requestAnimationFrame(tick);
  }
  function sync() {
    cancelAnimationFrame(frame);
    last = 0;
    if (!visible || document.hidden || !ctx) return;
    if (!paused && !reduced.matches) frame = requestAnimationFrame(tick);
    else paint(ctx);
  }
  function resize() {
    if (!ctx || !visible) return;
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    if (!w || !h) return;
    const ratio = Math.min(2, window.devicePixelRatio);
    const space = h - (canvas.previousElementSibling?.clientHeight ?? 0);
    const key = `${w}:${h}:${ratio}:${space}`;
    if (key === layout) {
      sync();
      return;
    }
    layout = key;
    canvas.width = Math.round(w * ratio);
    canvas.height = Math.round(h * ratio);
    ctx.scale(canvas.width / w, canvas.height / h);
    ctx.imageSmoothingEnabled = false;
    cast = portrait(w, h, space);
    sync();
  }
  function wave(start = 0) {
    paused = false;
    origin = start;
    if (reduced.matches) time += 1;
    else cue = time;
    sync();
  }
  const move = (event: PointerEvent) => { pointer = event.offsetX; };
  const leave = () => { pointer = null; };
  const tap = (event: MouseEvent) => { if (!paused) wave(event.offsetX / canvas.clientWidth); };
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry?.isIntersecting ?? false;
    if (visible) resize();
    else sync();
  });
  const sizes = new ResizeObserver(resize);
  observer.observe(canvas);
  sizes.observe(canvas);
  document.addEventListener('visibilitychange', sync);
  reduced.addEventListener('change', sync);
  canvas.addEventListener('pointermove', move);
  canvas.addEventListener('pointerleave', leave);
  canvas.addEventListener('click', tap);
  return {
    wave,
    pause(value: boolean) {
      paused = value;
      sync();
    },
    destroy() {
      observer.disconnect();
      sizes.disconnect();
      cancelAnimationFrame(frame);
      document.removeEventListener('visibilitychange', sync);
      reduced.removeEventListener('change', sync);
      canvas.removeEventListener('pointermove', move);
      canvas.removeEventListener('pointerleave', leave);
      canvas.removeEventListener('click', tap);
    },
  };
}
