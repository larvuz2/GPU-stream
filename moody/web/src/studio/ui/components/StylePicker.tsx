/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `style_picker` input: video styles of Moody's style library to pick from in the conversation
 * (`StylePickerBody.tsx`).
 *
 * The library (`styles/catalog.ts`) is every style with its filters, too much to carry in the
 * studio's own code for a card most conversations never show, so the picker's body and the library
 * load only once a card holds one, as a style chosen on the landing page loads them
 * (`useChosenStyle.ts`). Until then the card holds the tiles' shapes, empty and without words, so
 * nothing moves when they fill.
 * @module
 */
import { lazy, Suspense } from 'react';
import type { ViewProps } from '../view';

/** The picker's body, loaded with the style library the first time a card shows a picker. */
const Body = lazy(() => import('./StylePickerBody').then((loaded) => ({ default: loaded.StylePickerBody })));

/** How many empty tiles hold the picker's place while its body loads. */
const PLACEHOLDERS = 4;

/**
 * Renders a style picker, or its empty tiles while the style library loads.
 *
 * @param props The component's props.
 * @returns The picker.
 */
export function StylePicker(props: ViewProps) {
  return (
    <Suspense
      fallback={
        <ul className="sx-grid ui-styles-grid" aria-hidden="true">
          {Array.from({ length: PLACEHOLDERS }, (_, index) => (
            <li key={index} className="sx-tile">
              <span className="ui-styles-blank" />
            </li>
          ))}
        </ul>
      }
    >
      <Body {...props} />
    </Suspense>
  );
}
