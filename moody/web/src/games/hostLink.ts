/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The address a shared game plays at, `/play/<id>` on the site itself, which the studio's Share
 * shows and the play page reads (`play/main.ts`). The site serves the play page for every path
 * under it (`netlify.toml`), so the identifier is the address's last part.
 * @module
 */
import { shareAddress, shareIn } from '../lib/shareAddress';

/** Where the play page is served, on the site's own origin. */
const PLAY_PATH = '/play/';

/**
 * The address that plays a shared game, on the origin of the page that asks.
 *
 * @param share The link's identifier.
 * @returns The address.
 */
export function playAddress(share: string): string {
  return shareAddress(PLAY_PATH, share);
}

/**
 * Reads a share link's identifier from the play page's address.
 *
 * @param pathname The address's path.
 * @returns The identifier, or `null` for a path that names none.
 */
export function shareOf(pathname: string): string | null {
  return shareIn(PLAY_PATH, pathname);
}
