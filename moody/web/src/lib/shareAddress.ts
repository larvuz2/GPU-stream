/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A share link's address: a path of the site's own followed by the link's identifier, as a shared
 * game's (`games/hostLink.ts`) and a public page's (`page/pageLink.ts`) are written and read. The
 * site serves one page for every path under such a prefix (`netlify.toml`), which reads the
 * identifier from its own address.
 * @module
 */
import { isShareId } from './api';

/**
 * Writes a link's address, on the origin of the page that asks.
 *
 * @param prefix The path the link's page is served under, with both its slashes.
 * @param share The link's identifier.
 * @returns The address.
 */
export function shareAddress(prefix: string, share: string): string {
  return new URL(`${prefix}${encodeURIComponent(share)}`, window.location.origin).href;
}

/**
 * Reads a link's identifier from the path of its address.
 *
 * @param prefix The path the link's page is served under, with both its slashes.
 * @param pathname The address's path.
 * @returns The identifier, or `null` for a path that names none.
 */
export function shareIn(prefix: string, pathname: string): string | null {
  if (!pathname.startsWith(prefix)) {
    return null;
  }
  // An identifier is never escaped, so the path's own text is checked as it stands.
  const share = pathname.slice(prefix.length).replace(/\/+$/, '');
  return isShareId(share) ? share : null;
}
