/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * One video playing at a time on the AI video maker page, and when the hero's may play by itself.
 *
 * Every video of the page carries {@link REEL_ATTRIBUTE}, and starting one through
 * {@link playOnly} pauses the rest, so two voices never talk over each other. The videos find one
 * another through the document rather than through React state, because a card and the hero never
 * need to re-render for it: each already follows its own element's `play` and `pause` events.
 * @module
 */

/** The attribute every video of the page carries, so {@link playOnly} can find them. */
export const REEL_ATTRIBUTE = 'data-reel';

/**
 * Plays one video and pauses every other video of the page.
 *
 * A browser that refuses to start it (one that allows no sound before a tap, for example) leaves
 * it paused, and its button keeps offering to play.
 *
 * @param video The video to play.
 */
export function playOnly(video: HTMLVideoElement): void {
  for (const other of document.querySelectorAll<HTMLVideoElement>(`video[${REEL_ATTRIBUTE}]`)) {
    if (other !== video && !other.paused) {
      other.pause();
    }
  }
  video.play().catch(() => {
    // Refused: the video stays paused and its button says so.
  });
}

/**
 * Whether a video may start by itself: not where the visitor asked for less motion or to save data.
 *
 * @returns `true` where autoplay is welcome.
 */
export function mayAutoplay(): boolean {
  const saveData = 'connection' in navigator && isSaveData(navigator.connection);
  return !saveData && !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * Reads the Network Information API's data-saver flag, which not every browser has.
 *
 * @param connection The value of `navigator.connection`.
 * @returns `true` where the visitor turned on a data saver.
 */
function isSaveData(connection: unknown): boolean {
  return typeof connection === 'object' && connection !== null && 'saveData' in connection && connection.saveData === true;
}
