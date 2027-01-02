/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The arithmetic of the media viewer's zoom and pan, as pure functions of sizes and points.
 *
 * A picture is drawn at its own size, centered in the stage, and moved by one transform: a scale
 * and an offset of its center from the stage's center ({@link View}). Every point here is in CSS
 * pixels from the stage's center, so a zoom about the pointer is one line ({@link zoomAt}): the
 * point of the picture under the pointer stays under it. An offset is held so that the picture
 * never leaves a gap at an edge it overflows, and stays centered on an axis it does not
 * ({@link clampView}).
 *
 * A zoomed picture follows the mouse without a press ({@link followPointer}), as the person asked:
 * the pointer's place in the stage is the place in the picture shown, so the pointer at the
 * stage's left edge shows the picture's left edge. Taken alone that would make the picture jump
 * the moment the pointer moved after a zoom about it, a drag, or a key, each of which leaves the
 * picture where the pointer's place does not say. So the difference is kept as a bias
 * ({@link biasFor}) that the next moves wear away in proportion to how far the pointer travels: the
 * picture starts moving from where it is, and after a sweep across half the stage the pointer's
 * place alone decides again. A drag moves the picture by the pointer's own travel ({@link dragBy}),
 * and two fingers pinch about their midpoint and carry it with them ({@link pinchTo}).
 *
 * The scale is the picture's size on screen over its own size in pixels, so 1 is 100%. Its range
 * runs from the fit (or 100% for a picture smaller than the stage) to four times 100% or four
 * times the fit, whichever is more ({@link scaleRange}).
 * @module
 */

/** A width and a height, in CSS pixels or a picture's own pixels. */
export interface Size {
  /** The width. */
  width: number;
  /** The height. */
  height: number;
}

/** A point, in CSS pixels from the stage's center. */
export interface Point {
  /** To the right of the center. */
  x: number;
  /** Below the center. */
  y: number;
}

/** How the picture is drawn: its scale, and its center's offset from the stage's center. */
export interface View {
  /** Its size on screen over its own size. */
  scale: number;
  /** The horizontal offset of its center, in CSS pixels. */
  x: number;
  /** The vertical offset of its center, in CSS pixels. */
  y: number;
}

/** The least and the most a picture's scale may be. */
export interface ScaleRange {
  /** The least. */
  min: number;
  /** The most. */
  max: number;
}

/** How much one press of a zoom button or key scales the picture. */
export const ZOOM_STEP = 1.25;

/** How far a sweep of the pointer, as a share of the stage's smaller half-side, wears a bias away entirely. */
const BIAS_SWEEP = 1;

/**
 * The scale at which the whole picture fills as much of the stage as its shape allows.
 *
 * @param content The picture's own size.
 * @param box The stage's size.
 * @returns The scale, or `1` where either size is empty.
 */
export function fitScale(content: Size, box: Size): number {
  if (content.width <= 0 || content.height <= 0 || box.width <= 0 || box.height <= 0) {
    return 1;
  }
  return Math.min(box.width / content.width, box.height / content.height);
}

/**
 * The range a picture's scale is held in.
 *
 * @param fit The picture's fit ({@link fitScale}).
 * @returns The range: from the fit, or 100% where the fit is larger, to four times the larger of 100% and the fit.
 */
export function scaleRange(fit: number): ScaleRange {
  return { min: Math.min(fit, 1), max: Math.max(fit, 1) * 4 };
}

/**
 * Holds a number between two others.
 *
 * @param value The number.
 * @param low The least it may be.
 * @param high The most it may be.
 * @returns The number held.
 */
function clamp(value: number, low: number, high: number): number {
  return Math.min(high, Math.max(low, value));
}

/**
 * How far the picture's center may move from the stage's center on each axis at a scale.
 *
 * @param scale The scale.
 * @param content The picture's own size.
 * @param box The stage's size.
 * @returns Half of what the picture overflows the stage by on each axis, `0` where it does not.
 */
export function overflow(scale: number, content: Size, box: Size): Point {
  return {
    x: Math.max(0, (content.width * scale - box.width) / 2),
    y: Math.max(0, (content.height * scale - box.height) / 2),
  };
}

/**
 * Holds a view inside what the picture and the stage allow.
 *
 * @param view The view.
 * @param content The picture's own size.
 * @param box The stage's size.
 * @param range The range its scale is held in.
 * @returns The view, its scale in range and the picture leaving no gap at an edge it overflows.
 */
export function clampView(view: View, content: Size, box: Size, range: ScaleRange): View {
  const scale = clamp(view.scale, range.min, range.max);
  const room = overflow(scale, content, box);
  return { scale, x: clamp(view.x, -room.x, room.x), y: clamp(view.y, -room.y, room.y) };
}

/**
 * Scales the picture about a point, which keeps the part of the picture under it there.
 *
 * @param view The view now.
 * @param scale The scale wanted, held in `range`.
 * @param point The point, from the stage's center.
 * @param content The picture's own size.
 * @param box The stage's size.
 * @param range The range the scale is held in.
 * @returns The new view.
 */
export function zoomAt(view: View, scale: number, point: Point, content: Size, box: Size, range: ScaleRange): View {
  const next = clamp(scale, range.min, range.max);
  const ratio = next / view.scale;
  return clampView(
    { scale: next, x: point.x - (point.x - view.x) * ratio, y: point.y - (point.y - view.y) * ratio },
    content,
    box,
    range,
  );
}

/**
 * The offset the pointer's place in the stage alone asks for: the pointer at an edge shows that
 * edge of the picture, and at the center the picture's center.
 *
 * @param scale The scale.
 * @param pointer The pointer, from the stage's center.
 * @param content The picture's own size.
 * @param box The stage's size.
 * @returns The offset.
 */
export function pointerOffset(scale: number, pointer: Point, content: Size, box: Size): Point {
  const room = overflow(scale, content, box);
  const across = (at: number, half: number): number => (half <= 0 ? 0 : clamp(at / half, -1, 1));
  return { x: -across(pointer.x, box.width / 2) * room.x, y: -across(pointer.y, box.height / 2) * room.y };
}

/**
 * The bias that keeps the picture where it is under the pointer's next move.
 *
 * @param view The view now.
 * @param pointer The pointer, from the stage's center.
 * @param content The picture's own size.
 * @param box The stage's size.
 * @returns What the view's offset is past the one the pointer's place asks for.
 */
export function biasFor(view: View, pointer: Point, content: Size, box: Size): Point {
  const asked = pointerOffset(view.scale, pointer, content, box);
  return { x: view.x - asked.x, y: view.y - asked.y };
}

/**
 * Moves a number toward zero by a step, never past it.
 *
 * @param value The number.
 * @param step How far it moves, never below 0.
 * @returns The number moved.
 */
function toward(value: number, step: number): number {
  return value > 0 ? Math.max(0, value - step) : Math.min(0, value + step);
}

/**
 * Moves the picture after the mouse, with no button held.
 *
 * @param view The view now.
 * @param bias The bias the last change left ({@link biasFor}).
 * @param pointer Where the pointer is now, from the stage's center.
 * @param previous Where it was at the last move.
 * @param content The picture's own size.
 * @param box The stage's size.
 * @param range The range the scale is held in.
 * @returns The new view, and the bias worn by the move.
 */
export function followPointer(
  view: View,
  bias: Point,
  pointer: Point,
  previous: Point,
  content: Size,
  box: Size,
  range: ScaleRange,
): { view: View; bias: Point } {
  const half = Math.min(box.width, box.height) / 2;
  const travel = Math.hypot(pointer.x - previous.x, pointer.y - previous.y);
  const swept = half <= 0 ? Infinity : travel / (half * BIAS_SWEEP);
  const room = overflow(view.scale, content, box);
  // A bias is at most the picture's whole overflow, which a full sweep wears away.
  const worn = { x: toward(bias.x, swept * 2 * room.x), y: toward(bias.y, swept * 2 * room.y) };
  const asked = pointerOffset(view.scale, pointer, content, box);
  return {
    view: clampView({ scale: view.scale, x: asked.x + worn.x, y: asked.y + worn.y }, content, box, range),
    bias: worn,
  };
}

/**
 * Moves the picture by a drag's travel.
 *
 * @param view The view now.
 * @param delta How far the pointer moved, in CSS pixels.
 * @param content The picture's own size.
 * @param box The stage's size.
 * @param range The range the scale is held in.
 * @returns The new view.
 */
export function dragBy(view: View, delta: Point, content: Size, box: Size, range: ScaleRange): View {
  return clampView({ scale: view.scale, x: view.x + delta.x, y: view.y + delta.y }, content, box, range);
}

/**
 * Scales and moves the picture under two fingers, from the view they started on.
 *
 * @param start The view as the second finger came down.
 * @param startDistance How far apart the fingers were then.
 * @param distance How far apart they are now.
 * @param startMid Their midpoint then, from the stage's center.
 * @param mid Their midpoint now.
 * @param content The picture's own size.
 * @param box The stage's size.
 * @param range The range the scale is held in.
 * @returns The new view.
 */
export function pinchTo(
  start: View,
  startDistance: number,
  distance: number,
  startMid: Point,
  mid: Point,
  content: Size,
  box: Size,
  range: ScaleRange,
): View {
  const scaled = zoomAt(start, start.scale * (startDistance <= 0 ? 1 : distance / startDistance), startMid, content, box, range);
  return dragBy(scaled, { x: mid.x - startMid.x, y: mid.y - startMid.y }, content, box, range);
}

/**
 * A wheel event's delta as pixels, a delta in lines or pages taken as the pixels it stands for.
 *
 * @param delta The delta, on either axis.
 * @param deltaMode The unit of the delta: `0` pixels, `1` lines, `2` pages.
 * @returns The pixels.
 */
export function wheelPixels(delta: number, deltaMode: number): number {
  return delta * (deltaMode === 1 ? 16 : deltaMode === 2 ? 400 : 1);
}

/**
 * How much one wheel event scales the picture.
 *
 * A trackpad's pinch reaches the page as a wheel event with the Control key set and small deltas,
 * so it scales faster per pixel than a mouse wheel's notches do. One event never scales by more
 * than a notch's worth of two hundred pixels ({@link wheelPixels}), so a flung wheel does not leap
 * from fit to the most.
 *
 * @param deltaY The event's vertical delta.
 * @param deltaMode The unit of the delta: `0` pixels, `1` lines, `2` pages.
 * @param pinch Whether it is a pinch (the event's `ctrlKey`).
 * @returns The factor: above 1 to zoom in, below 1 to zoom out.
 */
export function wheelFactor(deltaY: number, deltaMode: number, pinch: boolean): number {
  return Math.exp(-clamp(wheelPixels(deltaY, deltaMode), -200, 200) * (pinch ? 0.01 : 0.002));
}

/**
 * The scale a double click goes to: back to the fit from anything larger, else to 100%, or to
 * twice the fit for a picture that 100% would not enlarge.
 *
 * @param scale The scale now.
 * @param fit The fit.
 * @param range The range the scale is held in.
 * @returns The scale to go to.
 */
export function toggledScale(scale: number, fit: number, range: ScaleRange): number {
  if (scale > fit * 1.01) {
    return fit;
  }
  return clamp(fit < 1 ? 1 : fit * 2, range.min, range.max);
}

/** The least and the most a document's zoom may be, as a share of its fit to the stage's width. */
export const DOCUMENT_ZOOM: ScaleRange = { min: 0.25, max: 5 };

/**
 * A document's next zoom, a step in or out, held in {@link DOCUMENT_ZOOM}.
 *
 * @param zoom The zoom now, as a share of the fit to the width.
 * @param factor What to scale it by.
 * @returns The new zoom.
 */
export function documentZoom(zoom: number, factor: number): number {
  return clamp(zoom * factor, DOCUMENT_ZOOM.min, DOCUMENT_ZOOM.max);
}

/**
 * Where a document's scroll goes so that the point under the pointer stays there through a zoom.
 *
 * @param scroll The scroll offset on the axis now.
 * @param pointer The pointer's offset from the scrolling box's edge on that axis.
 * @param ratio The new zoom over the old.
 * @returns The new scroll offset, never below 0.
 */
export function scrollAfterZoom(scroll: number, pointer: number, ratio: number): number {
  return Math.max(0, (scroll + pointer) * ratio - pointer);
}
