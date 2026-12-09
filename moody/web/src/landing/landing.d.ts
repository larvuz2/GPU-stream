/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The custom properties the landing page's components set, which its stylesheet (`landing.css`)
 * reads to place, color, and time what it draws.
 * @module
 */
import 'react';

declare module 'react' {
  interface CSSProperties {
    /** Where a chip starts on its orbit, in degrees. */
    '--angle'?: string;
    /** A chip's or a card's pastel. */
    '--tint'?: string;
    /** The file a model's mark is drawn by, as a CSS `url()`. */
    '--mark'?: string;
    /** An agent's pastel. */
    '--agent'?: string;
    /** Which track of the timeline an agent works on, from the top. */
    '--lane'?: string;
    /** The length of an agent's loop, in seconds. */
    '--dur'?: string;
    /** How far into its loop an agent starts, as a negative delay. */
    '--delay'?: string;
    /** An agent's start, in hundredths of the track. */
    '--x0'?: string;
    /** An agent's first stop. */
    '--x1'?: string;
    /** An agent's second stop. */
    '--x2'?: string;
    /** An agent's third stop. */
    '--x3'?: string;
    /** Where something starts along its track or row, in hundredths. */
    '--x'?: string;
    /** How long a clip or change is, in hundredths of its track. */
    '--w'?: string;
    /** The share of its agent's loop at which a change appears. */
    '--at'?: string;
    /** How far a picture drifts as the page scrolls, in pixels. */
    '--drift'?: string;
    /** How far a card is turned, in degrees. */
    '--tilt'?: string;
  }
}
