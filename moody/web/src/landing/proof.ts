/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The big numbers of the proof band, on the home page (`Proof.tsx`) and the video page
 * (`VideoLanding.tsx`).
 *
 * Only figures measured from the live service belong here. While there are none the list is empty
 * and neither page shows a band; adding figures brings it back on both. The bands are laid out for
 * four.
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
export const PROOF: readonly ProofFigure[] = [];
