/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The CSS custom properties the studio's layout sets through `style`.
 * @module
 */
import 'react';

declare module 'react' {
  interface CSSProperties {
    /** The width of the right column, which the person drags (`studio.css`). */
    '--pane-w'?: string;
    /** The shape of the frame the versions on the Screen play in, as width over height (`studio.css`). */
    '--versions-shape'?: number;
    /** The shape of the movie on the Screen, as width over height (`studio.css`, `MovieScreen.tsx`). */
    '--movie-shape'?: number;
    /** The shape of the work on the Screen's box, as width over height (`studio.css`, `WorkScreen.tsx`). */
    '--work-shape'?: number;
    /** The shape of a preview's frame as `aspect-ratio` takes it, such as `1080 / 1920` (`studio.css`). */
    '--preview-aspect'?: string;
    /** How long a question's count runs in all, which its dial's shade sweeps round once (`Countdown.tsx`). */
    '--decide-span'?: string;
    /** How far into that sweep the dial starts, as a negative delay (`Countdown.tsx`). */
    '--decide-delay'?: string;
    /** A tall style poster as a CSS image, which its frame's blurred backdrop is painted from (`StyleQuestion.tsx`). */
    '--guest-poster'?: string;
  }
}
