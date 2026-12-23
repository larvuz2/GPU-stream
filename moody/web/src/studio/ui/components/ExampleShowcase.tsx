/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A `showcase` of one of Moody's example libraries: every kind of light, or every camera move, by
 * the film of the style library that shows it best, and more of each behind its own tab.
 * @module
 */
import { useMemo } from 'react';
import type { ExampleLibrary } from '../../../styles/catalog';
import { exampleTabs } from '../showcase/libraryTabs';
import { Showcase } from '../showcase/Showcase';
import { useCard } from '../context';
import { idOf } from '../tree';
import { isPickedItem } from '../values';
import { useInput, type ViewProps } from '../view';

/** What a showcase of each library is of, for assistive technology. */
const LABELS: Readonly<Record<ExampleLibrary, string>> = { light: 'Kinds of light', camera: 'Camera moves' };

/**
 * Renders the library.
 *
 * @param props The component's props.
 * @returns The showcase.
 */
export function ExampleShowcase({ node }: ViewProps) {
  const card = useCard();
  const input = useInput(node);
  const library = node.props.library === 'camera' ? 'camera' : 'light';
  const tabs = useMemo(() => exampleTabs(library), [library]);
  const answers = idOf(node) !== null;
  const picked = answers && isPickedItem(input.value) ? String(input.value.id) : null;
  const all = tabs[0]?.pieces ?? [];
  const kept = tabs.flatMap((tab) => tab.pieces).find((piece) => piece.key === picked) ?? null;
  return (
    <Showcase
      label={LABELS[library]}
      tabs={tabs}
      borrow
      frames
      kept={answers && card.locked ? kept : undefined}
      choice={
        answers
          ? {
              picked,
              disabled: input.frozen,
              onPick: (piece) => {
                const kind = all.find((one) => piece.key.startsWith(`${one.key}/`));
                input.set({ id: piece.key, name: kind === undefined ? piece.name : `${kind.name}, as in ${piece.name}` });
              },
            }
          : null
      }
    />
  );
}
