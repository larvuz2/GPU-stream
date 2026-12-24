/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the address of a page in a tab of its own (`artifactTab.ts`), which run under Node with
 * no page.
 *
 * They hold what a plausible change could break unseen: the address names the project and the page
 * and keeps every other parameter; the page is read for its own project alone; and it leaves the
 * address once the viewer closes or shows another page, and only then. The package has no test
 * runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/artifactTab.test.ts --file /tmp/artifact-tab-test.mjs --platform node
 * node /tmp/artifact-tab-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { pageAddress, pageInAddress, withoutPage } from './artifactTab';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

const opened = pageAddress('https://example.test/app/?demo=artifact&project=other#top', 'p1', 'drum pads');
const read = new URL(opened);
check(read.searchParams.get('project') === 'p1', 'the address names the project');
check(read.searchParams.get('demo') === 'artifact' && read.hash === '#top', 'the rest of the address is kept');
check(pageInAddress(opened, 'p1') === 'drum pads', 'the page is read back');
check(pageInAddress(opened, 'p2') === null, "another project is not opened on this one's page");
check(withoutPage(opened, 'drum pads') === opened, 'the page on screen stays in the address');
const closed = withoutPage(opened, null);
check(pageInAddress(closed, 'p1') === null, 'closing drops the page');
check(new URL(closed).searchParams.get('demo') === 'artifact', 'closing keeps the rest');
check(pageInAddress(withoutPage(opened, 'shot-tally'), 'p1') === null, 'another page on screen drops it');
