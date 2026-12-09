/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the script of a prerendered page starts: it reads the page's data block (`data.ts`), then
 * hydrates the markup the build wrote into `#root`, or renders into the root where it is empty, as
 * it is on the development server, which writes the data and leaves the markup to the script.
 *
 * The tree is the server's exactly, `StrictMode` included (`entry-server.tsx`), so React can match
 * the markup node for node and only attach to it.
 * @module
 */
import { StrictMode, type ReactNode } from 'react';
import { createRoot, hydrateRoot } from 'react-dom/client';
import { parseSiteData, SITE_DATA_ID, type SiteData } from './data';

/**
 * Starts a page's script.
 *
 * @param render Renders the page from its data.
 */
export function mount(render: (site: SiteData) => ReactNode): void {
  const root = document.getElementById('root');
  if (root === null) {
    return;
  }
  // A document is always written with its data; an empty directory keeps a page usable without it.
  const site = parseSiteData(document.getElementById(SITE_DATA_ID)?.textContent ?? null) ?? {
    year: new Date().getFullYear(),
    directory: [],
  };
  const tree = <StrictMode>{render(site)}</StrictMode>;
  if (root.hasChildNodes()) {
    hydrateRoot(root, tree);
  } else {
    createRoot(root).render(tree);
  }
}
