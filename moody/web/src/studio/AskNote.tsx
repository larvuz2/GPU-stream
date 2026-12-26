/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The line over the message box that says why a request of the Ads or Growth panel or dashboard waits in it
 * (`useAsking.ts`).
 * @module
 */
import { Notice } from './Notice';

/** Props of {@link AskNote}. */
interface AskNoteProps {
  /** The line, or `null` for none. */
  note: string | null;
}

/**
 * Renders the line over the message box that says why a request waits there.
 *
 * @param props The component's props.
 * @returns The line, in a region a screen reader follows.
 */
export function AskNote({ note }: AskNoteProps) {
  return (
    <div role="status" className="mx-auto w-full max-w-[46rem] px-4 sm:px-6">
      {note === null ? null : (
        <div className="mb-2.5">
          <Notice tone="info">{note}</Notice>
        </div>
      )}
    </div>
  );
}
