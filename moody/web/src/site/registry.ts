/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Every content page of the site, joined from the cluster files under `content/`: what the
 * prerender writes, the sitemap and `llms.txt` list, and the footer and hubs link to.
 * @module
 */
import { comparePages } from './content/compare';
import { designPages } from './content/design';
import { enginePages } from './content/engines';
import { filmPages } from './content/film';
import { gamePages } from './content/games';
import { generatePages } from './content/generate';
import { hubPages } from './content/hubs';
import type { Slug } from './slugs';
import type { Cluster, ContentPage } from './types';

/** The pages, hubs first, then each cluster in navigation order. */
export const pages: readonly ContentPage[] = [
  ...hubPages,
  ...generatePages,
  ...filmPages,
  ...enginePages,
  ...gamePages,
  ...designPages,
  ...comparePages,
];

/**
 * The page at a slug.
 *
 * @param slug The slug.
 * @returns The page, or `undefined` while none is written for it.
 */
export function findPage(slug: Slug): ContentPage | undefined {
  return pages.find((page) => page.slug === slug);
}

/**
 * The pages of a cluster, in their file's order.
 *
 * @param cluster The cluster.
 * @returns Its pages.
 */
export function pagesIn(cluster: Cluster): ContentPage[] {
  return pages.filter((page) => page.cluster === cluster);
}
