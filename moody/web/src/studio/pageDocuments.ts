/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A published page's HTML written as the document its frame runs, under the policy of such a page,
 * the same for the studio's viewer (`publishedPage.ts`) and for the page a public link opens
 * (`page/main.ts`), so a page is for anyone what it is for its owner.
 *
 * It stands apart from `publishedPage.ts`, which is React's, and reads of the card catalog
 * (`moody/ui.json`) only the hosts such a page may load from, so the public page carries neither.
 * @module
 */
import { artifact } from '../../../ui.json';
import type { ArtifactHosts } from './ui/catalog';
import { mediaAddresses, pageDocument, policy, posterAddresses, type SmallPage } from './ui/sandbox';
import type { UiMedia } from './ui/tree';

/** Where a published page may load scripts, style sheets, and fonts from. */
const HOSTS: ArtifactHosts = artifact;

/**
 * Writes a published page's document and the policy it runs under.
 *
 * @param html The page as it was published.
 * @param files The library files the page shows, with links that can be loaded now.
 * @param small How the page is drawn small, or `null` for a page at its own size.
 * @returns The document and its policy.
 */
export function publishedDocument(
  html: string,
  files: readonly UiMedia[],
  small: SmallPage | null = null,
): { page: string; csp: string } {
  const csp = policy(files, HOSTS);
  return { page: pageDocument(html, mediaAddresses(files), csp, posterAddresses(files), small), csp };
}
