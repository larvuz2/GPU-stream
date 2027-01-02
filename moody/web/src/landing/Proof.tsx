/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The proof band: a row of big numbers, each with what it counts, read from `proof.ts`.
 * @module
 */
import { brand } from '../lib/catalog';
import { PROOF } from './proof';

/**
 * Renders the band.
 *
 * @returns The section, or nothing while there is no figure to show.
 */
export function Proof() {
  if (PROOF.length === 0) {
    return null;
  }
  return (
    <section className="proof-band" aria-label={`${brand} in numbers`}>
      <div className="shell">
        <dl className="grid grid-cols-2 gap-x-6 gap-y-10 lg:grid-cols-4">
          {PROOF.map((figure) => (
            <div key={figure.label} className="proof-figure">
              <dt className="order-2 mt-2 text-sm text-muted sm:text-[0.9375rem]">{figure.label}</dt>
              <dd className="proof-value order-1">{figure.value}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  );
}
