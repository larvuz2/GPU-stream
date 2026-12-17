/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The rules of the question of how a person found the product (`SourceQuestion.tsx`), kept apart
 * from the dialog so they can be checked without a page: whom it is asked, and what an answer
 * reports.
 * @module
 */
import type { Me, SourceReport } from '../lib/api';
import { OTHER_SOURCE } from '../lib/catalog';

/** The longest a written answer may be, in characters, as the control plane keeps it. */
export const DETAIL_LIMIT = 200;

/**
 * Whether an account is to be asked how the person found the product.
 *
 * @param me The account, or `null` while it loads.
 * @returns `true` only where the control plane says the account was not asked yet: one not read,
 *   and one from a control plane that keeps no answer, are not asked.
 */
export function shouldAsk(me: Me | null): boolean {
  return me?.source?.asked === false;
}

/**
 * Builds the report of an answer.
 *
 * @param answer The answer picked, by the catalog's identifier.
 * @param detail What was written beside it, kept only for the answer that asks where.
 * @returns The report.
 */
export function answerReport(answer: string, detail = ''): SourceReport {
  const written = answer === OTHER_SOURCE ? detail.trim().slice(0, DETAIL_LIMIT) : '';
  return written === '' ? { answer } : { answer, detail: written };
}
