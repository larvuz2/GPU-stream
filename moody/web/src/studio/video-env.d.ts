/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Ambient types of the studio's video player (`VideoPlayer.tsx`): the vendor-prefixed full screen
 * of a video element, which the DOM's types leave out, and the custom property the player's
 * scrubber is drawn with.
 * @module
 */
import 'react';

declare global {
  interface HTMLVideoElement {
    /**
     * Puts the video alone in the system's own full screen player: WebKit's, and the only full
     * screen iPhone Safari offers, where an element cannot go full screen itself.
     */
    webkitEnterFullscreen?: () => void;
  }
}

declare module 'react' {
  interface CSSProperties {
    /** How much of a video has played, as a percentage of the scrubber's track (`video-player.css`). */
    '--video-played'?: string;
  }
}
