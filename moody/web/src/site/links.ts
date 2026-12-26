/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Where the site's links point, from the landing page and from every other page.
 *
 * The landing page reaches its own sections by fragment alone (`#pricing`), and every other page
 * reaches them on `/` (`/#pricing`). Pricing and About are pages of their own once they are written
 * (`/pricing/`, `/about/`), which a page other than the landing links to instead; the landing page
 * and the pricing page keep the pricing section's fragment, since that section is on the page
 * itself. "Start creating" goes to the page's own prompt box (`#create`) where it has one, as the
 * landing page and every content page do, and to the landing page's otherwise. A cluster's place is
 * its group in the landing page's directory (`/#explore-film`), which the breadcrumb of each of its
 * pages links up to.
 * @module
 */
import type { Cluster } from './types';

/** The `id` of the landing page's directory section, where every content page is listed by cluster. */
export const DIRECTORY_ID = 'explore';

/**
 * The address of a page of the site, as every link to it is written.
 *
 * @param slug The page's slug.
 * @returns The path, with the trailing slash the host serves it under.
 */
export function pagePath(slug: string): string {
  return `/${slug}/`;
}

/**
 * The `id` of a cluster's group in the landing page's directory.
 *
 * @param cluster The cluster.
 * @returns The fragment's name, without its `#`.
 */
export function clusterAnchor(cluster: Cluster): string {
  return `${DIRECTORY_ID}-${cluster}`;
}

/** Where the links shared by every page point from one page. */
export interface SiteLinks {
  /** Whether the page is the landing page, which reaches its sections by fragment alone. */
  landing: boolean;
  /** The wordmark's link: the top of the landing page, or the landing page itself. */
  home: string;
  /** The pricing: the page's own plan cards where it has them, else the pricing page where there is one, else the landing page's section. */
  pricing: string;
  /** The about page, or `null` while there is none. */
  about: string | null;
  /** The prompt box "Start creating" takes the visitor to: the page's own, or the landing page's. */
  create: string;
}

/** What a page is, for where its links point. */
export interface LinkSource {
  /** Whether it is the landing page. */
  landing: boolean;
  /** Whether it has a prompt box of its own (`#create`). */
  promptBox: boolean;
  /** Whether a page other than the landing page has the plan cards too (`#pricing`), as the pricing page does. */
  plans?: boolean;
  /** The slugs that have a page. */
  slugs: ReadonlySet<string>;
}

/** The fragment of the prompt box that starts a project, which takes the focus when it is followed. */
export const CREATE_HASH = '#create';

/**
 * Where the shared links point from one page.
 *
 * @param source What the page is.
 * @returns The links.
 */
export function siteLinks({ landing, promptBox, plans = false, slugs }: LinkSource): SiteLinks {
  const pricing = slugs.has('pricing') ? pagePath('pricing') : '/#pricing';
  return {
    landing,
    home: landing ? '#top' : '/',
    pricing: landing || plans ? '#pricing' : pricing,
    about: slugs.has('about') ? pagePath('about') : null,
    create: promptBox ? CREATE_HASH : `/${CREATE_HASH}`,
  };
}

/**
 * The address of a section of the landing page from one page.
 *
 * @param links Where the page's links point.
 * @param hash The section's fragment, with its `#`.
 * @returns The fragment on the landing page, or the landing page's address with it elsewhere.
 */
export function sectionHref(links: SiteLinks, hash: string): string {
  return links.landing ? hash : `/${hash}`;
}
