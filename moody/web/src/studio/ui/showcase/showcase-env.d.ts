/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The custom properties a showcase sets through `style` (`Showcase.tsx`, `ShowcaseCard.tsx`), which
 * its stylesheet (`showcase.css`) reads.
 * @module
 */
import 'react';

declare module 'react' {
  interface CSSProperties {
    /** How many cards share a row. */
    '--sc-across'?: number;
    /** The width over the height of a row's cards. */
    '--sc-ratio'?: string;
    /** The space between two cards. */
    '--sc-gap'?: string;
    /** How much of the row under the fade shows. */
    '--sc-glimpse'?: string;
    /** A card's place among the ones that arrive with it. */
    '--sc-order'?: number;
    /** The two colors a card's frame is painted with before its picture. */
    '--sc-a'?: string;
    '--sc-b'?: string;
  }
}
