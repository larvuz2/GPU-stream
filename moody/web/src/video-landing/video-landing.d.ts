/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The custom properties the AI video maker page sets from its components, which its stylesheet
 * (`video-landing.css`) reads.
 * @module
 */
import 'react';

declare module 'react' {
  interface CSSProperties {
    /** How far a phone frame leans forward or back, in degrees. */
    '--vl-rx'?: string;
    /** How far a phone frame leans left or right, in degrees. */
    '--vl-ry'?: string;
    /** The color an example's frame glows with, drawn from its picture. */
    '--vl-tint'?: string;
    /** The first color a style's frame is painted with before its poster (`styles/catalog.ts`, `styleTint`). */
    '--sx-a'?: string;
    /** The second color of a style's frame. */
    '--sx-b'?: string;
    /** A style's width over its height, which sizes its frame in the detail. */
    '--sx-ratio'?: string;
    /** A tall style's poster as a CSS image, which its frame's blurred backdrop is painted from. */
    '--sx-poster'?: string;
  }
}
