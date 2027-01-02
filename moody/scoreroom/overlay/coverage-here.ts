/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Stands in for the program's list of what a person can do (`@/agent/coverage`), which Find and
 * `find_tools` search: the program's list without the rows for what the Score Room does not have.
 * @module
 */
import { COVERAGE as PROGRAM, type CoverageGroup } from '../app/frontend/agent/coverage';
import { offered, speaksOfElsewhere } from './words';

export * from '../app/frontend/agent/coverage';

/** A place or an action of something that is not here. */
const GONE = /\bagents?\b|\bAgent\b|Screen\b|second screen/;

export const COVERAGE: readonly CoverageGroup[] = PROGRAM.map((group) => ({
  title: group.title,
  rows: group.rows.filter(
    (row) =>
      !speaksOfElsewhere(`${row.action}. ${row.where}`) &&
      !GONE.test(`${row.action}. ${row.where}`) &&
      (row.tools.length === 0 || row.tools.some(offered)),
  ),
})).filter((group) => group.rows.length > 0);
