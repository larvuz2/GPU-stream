/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Pixel confetti: one short burst of square pixels that rises, falls, and fades in about two
 * seconds, played once over the page when something has been paid for.
 *
 * It is a canvas over the whole window that takes no pointer and no focus, so nothing under it is
 * blocked while it plays, and it removes itself when the last pixel has faded. Each piece is a
 * square of a few CSS pixels drawn at whole-pixel positions with no rotation and no blur, the way
 * the wordmark and the loaders are drawn, so the burst reads as pixel art rather than as paper. The
 * pieces leave from one point (the card that names what happened) in an upward fan at speeds drawn
 * at random, slow down in the air, and fall under gravity; a piece flutters sideways as it falls,
 * and fades over the last part of its life. A few of the brighter ones twinkle in steps, as a
 * pixel sprite blinks. A handful of small plus-shaped sparkles light around the point and blink
 * out, which is what makes the first moment of the burst feel lit rather than thrown.
 *
 * The colors are the page's own tokens, read from the stylesheet when the burst starts: Chalk,
 * white, and the loader's grays for most pieces, and lime and lavender for a few, so the burst
 * belongs to the theme. The time step is the frames' real spacing, capped, so a slow frame moves
 * the pieces on rather than freezing them, and a burst in a tab that is hidden simply finishes
 * later. With motion turned down it draws nothing and ends at once; the caller shows the outcome
 * without it.
 * @module
 */
import { useEffect, useRef } from 'react';

/** Where the burst leaves from, in CSS pixels of the window. */
export interface ConfettiOrigin {
  /** From the left edge. */
  x: number;
  /** From the top edge. */
  y: number;
}

/** Props of {@link PixelConfetti}. */
interface PixelConfettiProps {
  /** Where the burst leaves from; the middle of the window when left out. */
  origin?: ConfettiOrigin;
  /** Called once the last piece has faded, or at once under reduced motion. */
  onDone?: () => void;
}

/** One piece of the burst. */
interface Piece {
  /** Its position, in CSS pixels. */
  x: number;
  y: number;
  /** Its speed, in CSS pixels a second. */
  vx: number;
  vy: number;
  /** Its side, in CSS pixels. */
  size: number;
  /** Its color, as CSS. */
  color: string;
  /** How long it lives, in seconds. */
  life: number;
  /** How long it has lived, in seconds. */
  age: number;
  /** Where its sideways flutter starts, in radians. */
  phase: number;
  /** Whether it twinkles. */
  twinkle: boolean;
  /** Whether it is a sparkle: a plus that stays near the point and blinks out. */
  sparkle: boolean;
}

/** The pull downward, in CSS pixels a second squared. */
const GRAVITY = 1500;

/** How fast the air slows a piece, as a rate a second. */
const DRAG = 1.6;

/** The longest a frame's step may be, in seconds. */
const MAX_STEP = 1 / 30;

/** The share of a piece's life after which it fades. */
const FADE_FROM = 0.55;

/** The tokens the pieces are colored with, each with its weight in the draw and its fallback. */
const PALETTE: readonly { token: string; weight: number; fallback: string }[] = [
  { token: '--color-fg', weight: 5, fallback: '#f2f0e8' },
  { token: '--color-white', weight: 3, fallback: '#ffffff' },
  { token: '--color-pixel', weight: 2, fallback: '#aaaaaa' },
  { token: '--color-soft', weight: 1, fallback: '#bbbbbb' },
  { token: '--color-lime', weight: 1.4, fallback: '#d6fa72' },
  { token: '--color-lavender', weight: 1.1, fallback: '#c6c0f5' },
];

/**
 * Picks a number between two at random.
 *
 * @param low The lowest.
 * @param high The highest.
 * @returns The number.
 */
function between(low: number, high: number): number {
  return low + Math.random() * (high - low);
}

/**
 * Reads the palette's colors from the stylesheet, and builds a picker that draws them by weight.
 *
 * @returns A function that returns a color, more often the heavier ones.
 */
function colorPicker(): () => string {
  const style = getComputedStyle(document.documentElement);
  const colors = PALETTE.map(({ token, weight, fallback }) => ({
    color: style.getPropertyValue(token).trim() || fallback,
    weight,
  }));
  const total = colors.reduce((sum, entry) => sum + entry.weight, 0);
  return () => {
    let left = Math.random() * total;
    for (const entry of colors) {
      left -= entry.weight;
      if (left <= 0) {
        return entry.color;
      }
    }
    return colors[0]?.color ?? '#ffffff';
  };
}

/**
 * Makes the pieces of one burst.
 *
 * Fewer leave on a small screen, where the same number would crowd it.
 *
 * @param origin Where they leave from.
 * @param width The window's width, in CSS pixels.
 * @returns The pieces.
 */
function burst(origin: ConfettiOrigin, width: number): Piece[] {
  const pick = colorPicker();
  const count = width < 640 ? 70 : 130;
  const reach = Math.min(1, width / 1200);
  const pieces: Piece[] = [];
  for (let index = 0; index < count; index += 1) {
    const angle = -Math.PI / 2 + between(-1.25, 1.25);
    const speed = between(420, 1050) * (0.65 + 0.35 * reach);
    const color = pick();
    pieces.push({
      x: origin.x + between(-18, 18),
      y: origin.y + between(-6, 6),
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      size: Math.random() < 0.18 ? 6 : Math.random() < 0.5 ? 4 : 3,
      color,
      life: between(1.35, 2.05),
      age: 0,
      phase: between(0, Math.PI * 2),
      twinkle: Math.random() < 0.22,
      sparkle: false,
    });
  }
  for (let index = 0; index < 9; index += 1) {
    const angle = between(0, Math.PI * 2);
    const distance = between(40, 150);
    pieces.push({
      x: origin.x + Math.cos(angle) * distance * 1.6,
      y: origin.y + Math.sin(angle) * distance * 0.7,
      vx: 0,
      vy: 0,
      size: 2,
      color: pick(),
      life: between(0.5, 1.1),
      age: -between(0, 0.35),
      phase: 0,
      twinkle: true,
      sparkle: true,
    });
  }
  return pieces;
}

/**
 * Moves a piece on by one step.
 *
 * @param piece The piece, changed in place.
 * @param step The step, in seconds.
 */
function advance(piece: Piece, step: number): void {
  piece.age += step;
  if (piece.sparkle || piece.age <= 0) {
    return;
  }
  const slowing = Math.exp(-DRAG * step);
  piece.vx *= slowing;
  piece.vy = piece.vy * slowing + GRAVITY * step;
  // A piece falling flutters sideways, as a scrap does; one still rising flies straight.
  const flutter = piece.vy > 0 ? Math.sin(piece.age * 9 + piece.phase) * 70 : 0;
  piece.x += (piece.vx + flutter) * step;
  piece.y += piece.vy * step;
}

/**
 * Draws a piece.
 *
 * @param context The canvas's context, scaled to CSS pixels.
 * @param piece The piece.
 */
function draw(context: CanvasRenderingContext2D, piece: Piece): void {
  if (piece.age <= 0) {
    return;
  }
  const progress = piece.age / piece.life;
  const fade = progress < FADE_FROM ? 1 : Math.max(0, 1 - (progress - FADE_FROM) / (1 - FADE_FROM));
  // Twinkling holds each level for a tenth of a second, a step rather than a glow.
  const blink = piece.twinkle && Math.floor(piece.age * 10 + piece.phase) % 2 === 1 ? 0.35 : 1;
  context.globalAlpha = fade * blink;
  context.fillStyle = piece.color;
  const x = Math.round(piece.x);
  const y = Math.round(piece.y);
  const size = piece.size;
  if (piece.sparkle) {
    context.fillRect(x - size, y - 3 * size, 2 * size, 6 * size);
    context.fillRect(x - 3 * size, y - size, 6 * size, 2 * size);
    return;
  }
  context.fillRect(x, y, size, size);
}

/**
 * Plays one burst of pixel confetti over the page.
 *
 * @param props The component's props.
 * @returns The canvas while the burst plays.
 */
export function PixelConfetti({ origin, onDone }: PixelConfettiProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const done = useRef(onDone);
  useEffect(() => {
    done.current = onDone;
  }, [onDone]);
  const x = origin?.x;
  const y = origin?.y;

  useEffect(() => {
    const element = canvas.current;
    const context = element?.getContext('2d') ?? null;
    if (element === null || context === null || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      done.current?.();
      return undefined;
    }
    const ratio = window.devicePixelRatio || 1;
    const width = window.innerWidth;
    const height = window.innerHeight;
    element.width = Math.round(width * ratio);
    element.height = Math.round(height * ratio);
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    let pieces = burst({ x: x ?? width / 2, y: y ?? height / 2 }, width);
    let last = performance.now();
    let frame = window.requestAnimationFrame(function tick(now: number): void {
      const step = Math.min(MAX_STEP, (now - last) / 1000);
      last = now;
      context.clearRect(0, 0, width, height);
      pieces = pieces.filter((piece) => piece.age < piece.life && piece.y < height + 20);
      for (const piece of pieces) {
        advance(piece, step);
        draw(context, piece);
      }
      context.globalAlpha = 1;
      if (pieces.length === 0) {
        done.current?.();
        return;
      }
      frame = window.requestAnimationFrame(tick);
    });
    return () => {
      window.cancelAnimationFrame(frame);
    };
  }, [x, y]);

  return <canvas ref={canvas} className="pixel-confetti" aria-hidden="true" />;
}
