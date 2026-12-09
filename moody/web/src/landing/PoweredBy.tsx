/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The row under the hero that names the models the agent thinks with: Claude, Gemini, and ChatGPT.
 *
 * Each mark is drawn by its shape alone in the row's one neutral color: the file is a CSS mask
 * over the text color (`.model-mark` in `landing.css`), so the three read as one quiet row whatever
 * colors their files carry. The name is written beside each mark, so the row says the same with a
 * file that has not arrived.
 * @module
 */
import { MODEL_MARKS } from './media';

/**
 * Renders the row.
 *
 * @returns The block.
 */
export function PoweredBy() {
  return (
    <div className="shell relative">
      <div className="powered">
        <p className="eyebrow">Powered by</p>
        <ul className="flex flex-wrap items-center justify-center gap-x-9 gap-y-4">
          {MODEL_MARKS.map((mark) => (
            <li key={mark.name} className="flex items-center gap-2.5 text-[1.0625rem] font-semibold tracking-tight text-soft">
              <span className="model-mark" style={{ '--mark': `url("${mark.src}")` }} aria-hidden="true" />
              {mark.name}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
