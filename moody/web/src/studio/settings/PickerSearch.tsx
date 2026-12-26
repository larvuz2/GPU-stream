/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The search box over a list of models in Settings (`pickerList.ts`).
 * @module
 */
import type { KeyboardEvent, RefObject } from 'react';
import { Search } from 'lucide-react';

/** Props of {@link PickerSearch}. */
interface PickerSearchProps {
  /** The box's element, which the list gives the focus back to. */
  ref: RefObject<HTMLInputElement | null>;
  /** What it searches, as its name and placeholder: "Search models". */
  label: string;
  /** What is typed. */
  query: string;
  /** Takes what is typed. */
  onQuery: (query: string) => void;
  /** Takes a key pressed in it. */
  onKeyDown: (event: KeyboardEvent<HTMLInputElement>) => void;
}

/**
 * Renders the search box.
 *
 * @param props The component's props.
 * @returns The box, with its magnifier.
 */
export function PickerSearch({ ref, label, query, onQuery, onKeyDown }: PickerSearchProps) {
  return (
    <div className="relative mt-3">
      <Search
        className="pointer-events-none absolute top-1/2 left-3 size-3.5 -translate-y-1/2 text-faint"
        aria-hidden="true"
      />
      <input
        ref={ref}
        type="search"
        className="field field-sm pl-8"
        placeholder={label}
        aria-label={label}
        autoComplete="off"
        value={query}
        onChange={(event) => {
          onQuery(event.target.value);
        }}
        onKeyDown={onKeyDown}
      />
    </div>
  );
}
