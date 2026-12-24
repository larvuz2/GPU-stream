/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a track uses that the compiler does not know: the custom properties it sets through `style`
 * (`track.css` reads them), and Safari's audio session, which other browsers lack.
 * @module
 */
import 'react';

declare module 'react' {
  interface CSSProperties {
    /** How much of the track has played, as a percentage of its waveforms. */
    '--track-played'?: string;
    /** How many rows the markers' labels take, and which of them a label is on. */
    '--track-rows'?: number;
    '--track-row'?: number;
  }
}

declare global {
  interface Navigator {
    /** How the page's sound shares the device: `auto`, `playback`, and others (the W3C's Audio Session API). */
    readonly audioSession?: { type: string };
  }
}
