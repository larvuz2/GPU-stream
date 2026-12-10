/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a document of the content page shell is: the legal page or the content page its data
 * carries, or the 404 page where it carries neither. The prerender renders it and the browser
 * hydrates it from the same data, so the two cannot pick differently.
 * @module
 */
import type { SiteData } from './data';
import { LegalPage } from './LegalPage';
import { NotFound } from './NotFound';
import { SitePage } from './SitePage';

/** Props of {@link SiteApp}. */
interface SiteAppProps {
  /** The document's data. */
  site: SiteData;
}

/**
 * Renders the document's page.
 *
 * @param props The component's props.
 * @returns The legal page, the content page, or the 404 page.
 */
export function SiteApp({ site }: SiteAppProps) {
  if (site.legal !== undefined) {
    return <LegalPage site={site} document={site.legal} />;
  }
  return site.page === undefined ? <NotFound site={site} /> : <SitePage site={site} view={site.page} />;
}
