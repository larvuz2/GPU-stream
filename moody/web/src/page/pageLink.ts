/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The address a public page opens at, `/page/<id>` on the site itself, which the studio's viewer
 * shows once a page is public and the public page reads (`page/main.ts`).
 * @module
 */
import { shareAddress, shareIn } from '../lib/shareAddress';

/** Where the public page is served, on the site's own origin. */
const PAGE_PATH = '/page/';

/**
 * The address that opens a public page, on the origin of the page that asks.
 *
 * @param share The link's identifier.
 * @returns The address.
 */
export function publicPageAddress(share: string): string {
  return shareAddress(PAGE_PATH, share);
}

/**
 * Reads a share link's identifier from the public page's address.
 *
 * @param pathname The address's path.
 * @returns The identifier, or `null` for a path that names none.
 */
export function publicPageShare(pathname: string): string | null {
  return shareIn(PAGE_PATH, pathname);
}
