/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The film behind the chat: the shot of the time, drawn full frame onto a canvas at device
 * resolution, through the camera (its zoom, focus, creeping push, and shake), with the way it takes
 * over from the shot before it. A reveal keeps the older shot playing outside it, and edges it in lime, the color of
 * what the person does, since each look change is the person's.
 * @module
 */
import { FRAME, shotsOf, type AdConfig, type Shot, type Transition } from '../config.ts';
import { clamp, easeOut, progress, reach } from './math.ts';
import type { Media } from './media.ts';
import { shakeAt } from './state.ts';

/** Where the hero stands on screen, which a reveal opens from. */
const HERO: readonly [number, number] = [FRAME.width / 2, FRAME.height * 0.3];

/** How long the camera takes to move from one shot's framing to the next one's. */
const SETTLE = 0.35;

/** A framing: the size the source is drawn at, and the point of it that is centered. */
interface Framing {
  zoom: number;
  x: number;
  y: number;
}

/** The framing of a shot, \`p\` of the way through its time. */
function framingOf(shot: Shot, p: number): Framing {
  return { zoom: (shot.zoom ?? 1) + (shot.push ?? 0) * p, x: shot.focus?.x ?? 0.5, y: shot.focus?.y ?? 0.5 };
}

/**
 * The camera at \`t\`, one for every shot on screen, so shots that share a pose never jump: it eases
 * from where the shot before left it, then creeps through its own push.
 */
function cameraAt(ad: AdConfig, index: number, t: number): Framing {
  const shot = shotsOf(ad)[index];
  if (shot === undefined) {
    return { zoom: 1, x: 0.5, y: 0.5 };
  }
  const length = (shotsOf(ad)[index + 1]?.at ?? ad.duration) - shot.at;
  const own = framingOf(shot, clamp((t - shot.at) / length));
  const before = shotsOf(ad)[index - 1];
  if (before === undefined) {
    return own;
  }
  const from = framingOf(before, 1);
  const p = reach(progress(t, shot.at, shot.settle ?? SETTLE));
  return { zoom: from.zoom + (own.zoom - from.zoom) * p, x: from.x + (own.x - from.x) * p, y: from.y + (own.y - from.y) * p };
}

/** Draws one shot at a time through the camera, shaken. */
async function drawShot(
  context: CanvasRenderingContext2D,
  ad: AdConfig,
  media: Media,
  index: number,
  camera: Framing,
  t: number,
): Promise<() => void> {
  const shot = shotsOf(ad)[index];
  if (shot === undefined) {
    return () => undefined;
  }
  const fps = shot.fps ?? FRAME.fps;
  const elapsed = Math.floor((t - shot.at) * fps + 0.001) / fps;
  const picture = await media.frame(shot.clip, (shot.in ?? 0) + elapsed * (shot.speed ?? 1));
  const shake = shakeAt(ad, t);
  // The picture is enlarged past the frame by as much as it shakes, so no edge shows.
  const zoom = camera.zoom + shake.amount / 90;
  const width = FRAME.width * zoom;
  const height = FRAME.height * zoom;
  const left = clamp(FRAME.width / 2 - camera.x * width, FRAME.width - width + shake.amount, -shake.amount) + shake.x;
  const top = clamp(FRAME.height / 2 - camera.y * height, FRAME.height - height + shake.amount, -shake.amount) + shake.y;
  return () => {
    context.drawImage(picture, left, top, width, height);
  };
}

/** Strokes the current path as the glowing lime edge of a reveal. */
function limeEdge(context: CanvasRenderingContext2D, strength: number): void {
  context.save();
  context.globalAlpha = strength;
  context.shadowColor = '#d6fa72';
  context.shadowBlur = 45;
  context.strokeStyle = '#d6fa72';
  context.lineWidth = 7;
  context.stroke();
  context.shadowBlur = 14;
  context.strokeStyle = '#f6ffd9';
  context.lineWidth = 2.5;
  context.stroke();
  context.restore();
}

/** Draws the new shot through its transition, over the older one already drawn. */
function reveal(context: CanvasRenderingContext2D, transition: Transition, p: number, draw: () => void): void {
  const { width, height } = FRAME;
  const eased = easeOut(p);
  context.save();
  if (transition.kind === 'fade') {
    context.globalAlpha = p;
    draw();
  } else if (transition.kind === 'flash' || transition.kind === 'blast') {
    draw();
    const white = transition.kind === 'blast' && p * transition.duration < 2 / FRAME.fps - 0.001;
    context.globalAlpha = white ? 0.85 : 0.45 * (1 - p) ** 2;
    context.fillStyle = white ? '#fff3d6' : '#ff9d45';
    context.fillRect(0, 0, width, height);
  } else {
    context.beginPath();
    if (transition.kind === 'radial') {
      const [x, y] = transition.from ?? HERO;
      context.arc(x, y, 8 + eased * Math.hypot(width, height) * 0.78, 0, Math.PI * 2);
    } else {
      const lean = 150;
      const edge = -20 + eased * (width + lean + 40);
      context.moveTo(-60, -20);
      context.lineTo(edge, -20);
      context.lineTo(edge - lean, height + 20);
      context.lineTo(-60, height + 20);
      context.closePath();
    }
    context.save();
    context.clip();
    draw();
    context.restore();
    limeEdge(context, 1 - p ** 4);
  }
  context.restore();
}

/** Draws the film at `t`. */
export async function drawFilm(context: CanvasRenderingContext2D, ad: AdConfig, media: Media, t: number): Promise<void> {
  let index = 0;
  while ((shotsOf(ad)[index + 1]?.at ?? Infinity) <= t) {
    index += 1;
  }
  const shot = shotsOf(ad)[index];
  const transition = shot?.transition;
  const p = shot === undefined || transition === undefined ? 1 : progress(t, shot.at, transition.duration);
  const camera = cameraAt(ad, index, t);
  const under = p < 1 && index > 0 ? await drawShot(context, ad, media, index - 1, camera, t) : null;
  const over = await drawShot(context, ad, media, index, camera, t);
  under?.();
  if (under !== null && transition !== undefined) {
    reveal(context, transition, p, over);
  } else {
    over();
  }
}
