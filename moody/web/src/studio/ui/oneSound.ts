/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * One sound at a time.
 *
 * A card knows its sounds (`Card.sounds` in `context.ts`), so two takes on it are compared by ear
 * with one press each. A `track` goes further, since a piece of music is what a person leaves
 * playing as they read on: it stops for any other sound that starts in the page, and stops the ones
 * that play as it starts. Media elements tell the document when they start, which is how the page's
 * players are heard without each knowing of the others; a track whose parts play has no element
 * that plays, so tracks are kept here by name.
 *
 * What makes no sound is left alone: a muted clip that loops in a showcase, and an element fed by a
 * live stream, such as an engine's screen, which would freeze if it were paused.
 * @module
 */

/** Something that plays and can be told to stop: a media element, or a track with its parts. */
export interface Playing {
  /** Stops it where it is. */
  pause: () => void;
}

/** The tracks in the page. */
const tracks = new Set<Playing>();

/**
 * Whether an element would be heard as it plays, and is one to stop for another.
 *
 * @param element The element.
 * @returns `false` for one that is muted or shows a live stream.
 */
function isHeard(element: HTMLMediaElement): boolean {
  return !element.muted && element.volume > 0 && element.srcObject === null;
}

/**
 * Has a track stop when any other sound in the page starts.
 *
 * @param track The track.
 * @param own The element the track's own mix plays from.
 * @returns The function that takes the track out again.
 */
export function joinPage(track: Playing, own: HTMLMediaElement | null): () => void {
  const hear = (event: Event): void => {
    const other = event.target;
    if (other instanceof HTMLMediaElement && other !== own && isHeard(other)) {
      track.pause();
    }
  };
  tracks.add(track);
  // The event does not bubble, so it is taken on its way down.
  document.addEventListener('play', hear, true);
  return () => {
    tracks.delete(track);
    document.removeEventListener('play', hear, true);
  };
}

/**
 * Stops every other sound in the page.
 *
 * @param track The track that starts.
 * @param own The element its own mix plays from.
 */
export function silenceOthers(track: Playing, own: HTMLMediaElement | null): void {
  for (const other of tracks) {
    if (other !== track) {
      other.pause();
    }
  }
  for (const element of [...document.querySelectorAll('audio'), ...document.querySelectorAll('video')]) {
    if (element !== own && !element.paused && isHeard(element)) {
      element.pause();
    }
  }
}
