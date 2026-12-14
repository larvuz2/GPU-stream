/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The custom properties a style's frame sets from its style (`StyleFrame.tsx`), which the style
 * library's stylesheet (`library.css`) reads wherever the library is shown.
 * @module
 */
import 'react';

declare module 'react' {
  interface CSSProperties {
    /** The first color a style's frame is painted with before its poster (`catalog.ts`, `styleTint`). */
    '--sx-a'?: string;
    /** The second color of a style's frame. */
    '--sx-b'?: string;
    /** A style's width over its height, which sizes its frame in a detail. */
    '--sx-ratio'?: string;
    /** A tall style's poster as a CSS image, which its frame's blurred backdrop is painted from. */
    '--sx-poster'?: string;
  }
}
