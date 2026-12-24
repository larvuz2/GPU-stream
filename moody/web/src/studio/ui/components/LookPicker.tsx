/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `look_picker` input: the style, light, and color of something cinematic, each picked from
 * large pictures (`LookPickerBody.tsx`).
 *
 * The body and what it reads, the style library and the look library's frames, load only once a
 * card holds one. Until then an open card holds the showcase's shape, and a locked one the shape of
 * its short row, so nothing moves when they fill.
 * @module
 */
import { lazy, Suspense } from 'react';
import { useCard } from '../context';
import { ShowcaseBlank } from '../showcase/ShowcaseBlank';
import type { ViewProps } from '../view';
import './look.css';

/** The picker's body, loaded with the libraries the first time a card shows a picker. */
const Body = lazy(() => import('./LookPickerBody').then((loaded) => ({ default: loaded.LookPickerBody })));

/**
 * Renders a look picker, or its empty shape while the libraries load.
 *
 * @param props The component's props.
 * @returns The picker.
 */
export function LookPicker(props: ViewProps) {
  const { locked } = useCard();
  return (
    <Suspense fallback={locked ? <div className="look-picks" data-locked="" aria-hidden="true" /> : <ShowcaseBlank />}>
      <Body {...props} />
    </Suspense>
  );
}
