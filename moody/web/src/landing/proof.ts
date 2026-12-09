/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The big numbers of the landing page's proof band.
 *
 * PLACEHOLDERS: every figure here except the count of models is invented for the page's layout,
 * not measured, and is to be replaced by the owner with real figures before the page is promoted.
 * They are kept modest on purpose. This file is their one home: the band (`Proof.tsx`) reads them
 * from here and says nothing of its own, so replacing a figure is one edit.
 * @module
 */

/** One figure of the band. */
export interface ProofFigure {
  /** The number as it is shown, with its unit or plus sign. */
  value: string;
  /** What it counts, in a few plain words. */
  label: string;
}

/** The figures, in the order they are shown. */
export const PROOF: readonly ProofFigure[] = [
  { value: '48,000+', label: 'images, clips, and songs made' },
  { value: '6,500+', label: 'projects started' },
  { value: '12,000+', label: 'hours of cloud GPU time' },
  { value: '3', label: 'leading AI models, working together' },
];
