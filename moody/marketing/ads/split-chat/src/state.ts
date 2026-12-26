/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the ad shows at a time, derived from its config alone: the panel's height, the camera's
 * shake, a card's value, the composer's text, and whether the panel is gone or going dark.
 * @module
 */
import { FRAME, type AdConfig, type ChatItem } from '../config.ts';
import { clamp, easeOut, noise, progress, reach, spring } from './math.ts';

/** A conversation entry of one kind. */
export type ItemOf<K extends ChatItem['kind']> = Extract<ChatItem, { kind: K }>;

/** The panel at a time. */
export interface Panel {
  /** Its height in CSS pixels. */
  height: number;
  /** Its top edge, from the top of the frame. */
  top: number;
  /** How much of the composer shows, 0 to 1. */
  composer: number;
  /** Whether the page's panel is off the frame: burned away, or handed to the canvas that swallows it. */
  gone: boolean;
  /** How much of its light it still has, 0 to 1; less than 1 only while it goes dark. */
  light: number;
}

/** Where the panel is at `t`: each move springs from where the ones before left it. */
export function panelAt(ad: AdConfig, t: number): Panel {
  let height = ad.panel[0]?.height ?? 0.3;
  let composer = ad.panel[0]?.composer === false ? 0 : 1;
  for (const state of ad.panel.slice(1)) {
    const p = spring(t - state.at);
    height += (state.height - height) * p;
    // The composer is out of the way before the card it makes room for has grown.
    composer += ((state.composer ? 1 : 0) - composer) * easeOut(progress(t, state.at, 0.16));
  }
  const px = height * FRAME.height;
  const gone = ad.exit !== null && t >= ad.exit.at + (ad.exit.kind === 'swallow' ? 0 : ad.exit.duration);
  const light = ad.exit?.kind === 'dark' ? 1 - progress(t, ad.exit.at, ad.exit.duration) : 1;
  return { height: px, top: FRAME.height - px, composer: clamp(composer), gone, light };
}

/** The camera's offset at `t`, in CSS pixels, each shake dying away over its length. */
export function shakeAt(ad: AdConfig, t: number): { x: number; y: number; amount: number } {
  let amount = 0;
  for (const shake of ad.shakes) {
    const p = (t - shake.at) / shake.duration;
    if (p >= 0 && p < 1) {
      amount += shake.amount * (1 - p) ** 1.5;
    }
  }
  return { x: (noise(t * 34, 1.5) - 0.5) * 2 * amount, y: (noise(t * 31, 9.5) - 0.5) * 2 * amount, amount };
}

/** A card's value at `t`, or `null` for a pick nothing is chosen in yet. */
export function cardValue(item: ItemOf<'card'>, t: number): string | number | null {
  let value: string | number | null = item.card.kind === 'slider' ? item.card.start : null;
  for (const change of item.changes) {
    const over = change.over ?? 0;
    if (typeof change.value === 'number' && typeof value === 'number' && over > 0) {
      value = Math.round(value + (change.value - value) * reach(progress(t, change.at - over, over)));
    } else if (t >= change.at) {
      value = change.value;
    }
  }
  return value;
}

/** What the composer holds at `t`: the message being typed, and whether it is being typed. */
export function composerAt(ad: AdConfig, t: number): { text: string; typing: boolean } {
  for (const item of ad.chat) {
    if (item.kind === 'user' && item.typing !== undefined && t >= item.typing[0] && t < item.at) {
      const [from, to] = item.typing;
      const share = progress(t, from, to - from);
      // A hand types unevenly: the wobble moves a character or two ahead and back within the line's time.
      const uneven = clamp(share + (noise(t * 6, 3) - 0.5) * 0.035 * Math.sin(Math.PI * share));
      return { text: item.text.slice(0, Math.round(uneven * item.text.length)), typing: true };
    }
  }
  return { text: '', typing: false };
}
