/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The hand: where the cursor is at a time, and what it is over and presses.
 *
 * A key names an element of the conversation rather than a point, and the element is found in the
 * page as it is drawn at that time, so the cursor follows a card that is still springing into
 * place and a thumb that is being dragged. The way between two keys bows to one side and follows
 * the speed profile of a reaching hand.
 * @module
 */
import type { AdConfig, CursorKey, Target } from '../config.ts';
import { clamp, progress, reach } from './math.ts';

/** A point of the frame. */
type Point = readonly [number, number];

/** Where the cursor waits when what it is sent to is not on screen. */
const REST: Point = [330, 700];
/** The half width of a slider's thumb. */
const THUMB = 11;

/** The element a target names, or `null` for a point or an element not drawn. */
function elementOf(target: Target): HTMLElement | null {
  if ('x' in target) {
    return null;
  }
  if ('send' in target) {
    return document.querySelector<HTMLElement>('[data-ad-send]');
  }
  const card = document.querySelector(`[data-ad-card="${CSS.escape(target.card)}"]`);
  if (card === null) {
    return null;
  }
  if ('thumb' in target) {
    return card.querySelector<HTMLElement>('.ui-range');
  }
  if ('button' in target) {
    return card.querySelector<HTMLElement>('.ui-lockbar .btn, .approval-card .btn-primary, .approval-card .btn');
  }
  const tiles = [...card.querySelectorAll<HTMLElement>('.ui-pick')];
  return tiles.find((tile) => tile.querySelector('.ui-pick-label')?.textContent === target.tile) ?? null;
}

/** Where a target is in the frame. */
function placeOf(target: Target): Point {
  if ('x' in target) {
    return [target.x, target.y];
  }
  const element = elementOf(target);
  if (element === null) {
    return REST;
  }
  const box = element.getBoundingClientRect();
  if (element instanceof HTMLInputElement) {
    const span = Number(element.max) - Number(element.min) || 1;
    const share = (Number(element.value) - Number(element.min)) / span;
    return [box.left + THUMB + share * (box.width - 2 * THUMB), box.top + box.height / 2 + 2];
  }
  // A picture is pointed at below its middle, so the arrow leaves its subject in view.
  return [box.left + box.width * 0.55, box.top + box.height * 0.6];
}

/** The cursor at a time. */
export interface Hand {
  x: number;
  y: number;
  /** Seconds since the button went down, or `null` while it is up. */
  pressed: number | null;
  /** Seconds since the last press began, for its ripple, and where that was. */
  ripple: { age: number; x: number; y: number } | null;
}

/** Finds the hand at `t`, or `null` before its first key. */
export function handAt(ad: AdConfig, t: number): Hand | null {
  const keys = ad.cursor;
  const starts = keys.map((key, index) => {
    const before = keys[index - 1];
    const free = before === undefined ? key.at : before.at + (before.press ?? 0);
    return key.at - (key.move ?? Math.max(0.05, Math.min(0.5, key.at - free)));
  });
  if (keys.length === 0 || t < (starts[0] ?? 0)) {
    return null;
  }
  let index = 0;
  while ((starts[index + 1] ?? Infinity) <= t) {
    index += 1;
  }
  const key: CursorKey | undefined = keys[index];
  if (key === undefined) {
    return null;
  }
  const start = starts[index] ?? key.at;
  const from = placeOf(keys[index - 1]?.to ?? key.to);
  const to = placeOf(key.to);
  const p = reach(progress(t, start, key.at - start));
  const bow = Math.sin(Math.PI * p) * clamp(Math.hypot(to[0] - from[0], to[1] - from[1]) * 0.12, 0, 26) * (index % 2 === 0 ? 1 : -1);
  const length = Math.hypot(to[0] - from[0], to[1] - from[1]) || 1;
  const x = from[0] + (to[0] - from[0]) * p - ((to[1] - from[1]) / length) * bow;
  const y = from[1] + (to[1] - from[1]) * p + ((to[0] - from[0]) / length) * bow;
  const pressed = key.press !== undefined && t >= key.at && t < key.at + key.press ? t - key.at : null;
  const clicked = keys.slice(0, index + 1).findLast((one) => one.press !== undefined && t >= one.at);
  const ripple = clicked === undefined ? null : { age: t - clicked.at, x: placeOf(clicked.to)[0], y: placeOf(clicked.to)[1] };
  return { x, y, pressed, ripple: ripple !== null && ripple.age < 0.45 ? ripple : null };
}

/** Marks what the hand is over and presses, which the stylesheet draws as hover and press. */
export function markUnder(hand: Hand | null): void {
  for (const marked of document.querySelectorAll('[data-ad-hover], [data-ad-pressed]')) {
    marked.removeAttribute('data-ad-hover');
    marked.removeAttribute('data-ad-pressed');
  }
  if (hand === null) {
    return;
  }
  for (const element of document.querySelectorAll('.ad-panel .ui-pick, .ad-panel .ui-lockbar .btn:not(:disabled), .ad-panel .approval-card .btn, .ad-panel .ui-range, [data-ad-send]:not(:disabled)')) {
    const box = element.getBoundingClientRect();
    if (hand.x >= box.left && hand.x <= box.right && hand.y >= box.top && hand.y <= box.bottom) {
      element.setAttribute('data-ad-hover', '');
      if (hand.pressed !== null) {
        element.setAttribute('data-ad-pressed', '');
      }
    }
  }
}
