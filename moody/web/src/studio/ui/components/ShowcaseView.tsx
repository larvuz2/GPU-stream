/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `showcase` component: Moody's own examples of a kind of light or a camera move, or the
 * agent's pictures and clips, as the large cards of a showcase (`showcase/Showcase.tsx`).
 *
 * The two bodies load only once a card holds one, each with what it reads: the examples come with
 * the style library, which the agent's own files have no use for. With an `id` the person picks one
 * card, and the answer is `{id, name}`, what the card answers with and its title (`values.ts`);
 * without one the showcase only shows.
 * @module
 */
import { lazy, Suspense } from 'react';
import { ShowcaseBlank } from '../showcase/ShowcaseBlank';
import type { ViewProps } from '../view';

/** The examples of a library, loaded with the style library. */
const Examples = lazy(() => import('./ExampleShowcase').then((loaded) => ({ default: loaded.ExampleShowcase })));

/** The card's own files. */
const Files = lazy(() => import('./FileShowcase').then((loaded) => ({ default: loaded.FileShowcase })));

/**
 * Renders a showcase, or its empty shape while its body loads.
 *
 * @param props The component's props.
 * @returns The showcase.
 */
export function ShowcaseView(props: ViewProps) {
  return (
    <Suspense fallback={<ShowcaseBlank />}>
      {props.node.props.library === undefined ? <Files {...props} /> : <Examples {...props} />}
    </Suspense>
  );
}
