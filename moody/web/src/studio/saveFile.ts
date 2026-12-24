/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Saving a file from an address, as a click on a link with a `download` attribute does.
 * @module
 */
import { downloadAddress, type Media } from '../lib/api';

/**
 * Saves a file to the person's downloads.
 *
 * @param media The file, for its name.
 * @param url An address to it, signed now, or one the page holds itself.
 */
export function saveFile(media: Media, url: string): void {
  const link = document.createElement('a');
  link.href = downloadAddress({ ...media, url });
  link.download = media.name ?? '';
  document.body.append(link);
  link.click();
  link.remove();
}
