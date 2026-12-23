/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A showcase's shape while what it shows is on its way: its first line, its tabs, and its first
 * rows, empty and without words, so nothing moves when the cards fill them.
 * @module
 */
import { GAP, RATIOS, type Shape } from './rows';
import './showcase.css';

/** The rows that hold the place of the first ones. */
const ROWS: readonly { shape: Shape; across: number }[] = [
  { shape: 'horizontal', across: 2 },
  { shape: 'ultrawide', across: 1 },
];

/**
 * Renders the empty showcase.
 *
 * @returns The blank frames, hidden from assistive technology.
 */
export function ShowcaseBlank() {
  return (
    <div className="sc" aria-hidden="true">
      <div className="sc-head" />
      <div className="sc-tabs" />
      <div className="sc-cards">
        <div className="sc-rows" style={{ '--sc-gap': `${GAP}px` }}>
          {ROWS.map(({ shape, across }) => (
            <div
              key={shape}
              className="sc-row"
              style={{ '--sc-across': across, '--sc-ratio': String(RATIOS[shape]) }}
            >
              {Array.from({ length: across }, (_, index) => (
                <span key={index} className="sc-frame" />
              ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
