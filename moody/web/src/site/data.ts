/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a prerendered page hands its script: the data block written beside its markup.
 *
 * The registry holds every page's copy, and a page's script must render exactly what the build
 * rendered to hydrate it, footer and directory included, without carrying all of that copy. So the
 * build writes each document the part of the registry it shows, as JSON in a
 * `<script type="application/json" id="site-data">` element ({@link SITE_DATA_ID}): the site's
 * directory (every page's slug, cluster, and link label, which the footer and the hubs list), the
 * year the copyright line names, and on a content page that page's record and its related pages'
 * cards, or on a legal page that page's record. The landing page and the content pages' script
 * read it (`mount.tsx`) and check it into {@link SiteData} here, so nothing renders from a shape it
 * did not check, and no page's script imports the registry or the legal copy.
 *
 * The block is data, not a script: the browser does not run it, which is why the site's content
 * policy, which allows no inline script, lets it be inline.
 * @module
 */
import { arrayOf, isNumber, isRecord, isString } from '../lib/narrow';
import { isLegalSlug, type LegalDocument, type LegalSection } from './legal';
import { SLUGS, type Slug } from './slugs';
import {
  CLUSTERS,
  type Cluster,
  type ClusterInfo,
  type ContentPage,
  type FaqEntry,
  type PageFilm,
  type PageSection,
  type PageStart,
  type PageStep,
} from './types';

/** The `id` of a document's data block. */
export const SITE_DATA_ID = 'site-data';

/** A link to a content page, as the footer, the directories, and the breadcrumb write it. */
export interface PageLink {
  /** The page's slug. */
  slug: Slug;
  /** Its cluster. */
  cluster: Cluster;
  /** The words a link to it shows ({@link linkLabel}). */
  label: string;
}

/** A related page, as a card: its link and its meta description. */
export interface PageCard extends PageLink {
  /** The page's description. */
  description: string;
}

/** A content page's own part of the data: its record, and the cards of the pages it relates to. */
export interface PageView {
  /** The page's record. */
  content: ContentPage;
  /** Its related pages in its order, each as a card. */
  related: readonly PageCard[];
}

/** The data block of a document. */
export interface SiteData {
  /** The year the build ran, which the copyright line names. */
  year: number;
  /** Every content page, in the registry's order. */
  directory: readonly PageLink[];
  /** On a content page, that page; absent on every other page. */
  page?: PageView;
  /** On a legal page (`legal.ts`), that page's record; absent on every other page. */
  legal?: LegalDocument;
}

/**
 * The words a link to a page shows: its search term, written as its own title writes it.
 *
 * A page's term is lower case ("blender on ipad"), and its title leads with the term in its proper
 * case ("Blender on iPad: ..."), so the label is the title's own spelling of the term where the
 * title carries it, then the heading's, and otherwise the term with its first letter raised. So
 * every link to a page is the phrase it answers, spelled as the page spells it.
 *
 * @param page The page.
 * @returns The label.
 */
export function linkLabel(page: ContentPage): string {
  const term = page.keyword.trim();
  for (const text of [page.title, page.h1]) {
    const at = text.toLowerCase().indexOf(term.toLowerCase());
    if (term !== '' && at >= 0) {
      return text.slice(at, at + term.length);
    }
  }
  return term.charAt(0).toUpperCase() + term.slice(1);
}

/**
 * A page's link.
 *
 * @param page The page.
 * @returns Its slug, cluster, and label.
 */
export function pageLink(page: ContentPage): PageLink {
  return { slug: page.slug, cluster: page.cluster, label: linkLabel(page) };
}

/**
 * The data block of a document.
 *
 * @param pages Every content page.
 * @param year The build's year.
 * @param page The content page the document is, or `undefined` for the landing and 404 pages.
 * @returns The data.
 */
export function siteData(pages: readonly ContentPage[], year: number, page?: ContentPage): SiteData {
  const directory = pages.map(pageLink);
  if (page === undefined) {
    return { year, directory };
  }
  const related = page.related.flatMap((slug): PageCard[] => {
    const target = pages.find((candidate) => candidate.slug === slug);
    return target === undefined ? [] : [{ ...pageLink(target), description: target.description }];
  });
  return { year, directory, page: { content: page, related } };
}

/**
 * The data block of a legal page's document.
 *
 * @param pages Every content page, which the footer links.
 * @param year The build's year.
 * @param legal The legal page.
 * @returns The data.
 */
export function legalData(pages: readonly ContentPage[], year: number, legal: LegalDocument): SiteData {
  return { ...siteData(pages, year), legal };
}

/**
 * The cluster a breadcrumb names between the landing page and a page: the page's own, unless the
 * page is named as its cluster is (a hub such as "Creative AI"), where the crumb would only repeat
 * the page's.
 *
 * @param cluster The page's cluster.
 * @param label The page's link label ({@link linkLabel}).
 * @returns The cluster, or `null` where the breadcrumb leaves it out.
 */
export function crumbCluster(cluster: Cluster, label: string): ClusterInfo | null {
  const info = CLUSTERS.find((entry) => entry.id === cluster);
  return info === undefined || info.label === label ? null : info;
}

/** A cluster with the links to its pages. */
export interface ClusterGroup {
  /** The cluster. */
  cluster: ClusterInfo;
  /** Its pages' links, in the directory's order. */
  links: PageLink[];
}

/**
 * The directory grouped by cluster, in the order navigation lists the clusters.
 *
 * @param directory The links to every page.
 * @returns Each cluster that has a page, with its links.
 */
export function clusterGroups(directory: readonly PageLink[]): ClusterGroup[] {
  return CLUSTERS.flatMap((cluster) => {
    const links = directory.filter((link) => link.cluster === cluster.id);
    return links.length === 0 ? [] : [{ cluster, links }];
  });
}

/**
 * Whether a value is one of the slugs.
 *
 * @param value The value to check.
 * @returns `true` for a slug of `slugs.ts`.
 */
export function isSlug(value: unknown): value is Slug {
  const slugs: readonly unknown[] = SLUGS;
  return slugs.includes(value);
}

/**
 * Whether a value is one of the clusters.
 *
 * @param value The value to check.
 * @returns `true` for a cluster `CLUSTERS` lists.
 */
function isCluster(value: unknown): value is Cluster {
  return CLUSTERS.some((cluster) => cluster.id === value);
}

/** Whether a value is an array of strings. */
const isStrings = arrayOf(isString);

/**
 * Whether a value is a link to a page.
 *
 * @param value The value to check.
 * @returns `true` for a {@link PageLink}.
 */
function isPageLink(value: unknown): value is PageLink {
  return isRecord(value) && isSlug(value.slug) && isCluster(value.cluster) && isString(value.label);
}

/**
 * Whether a value is a related page's card.
 *
 * @param value The value to check.
 * @returns `true` for a {@link PageCard}.
 */
function isPageCard(value: unknown): value is PageCard {
  return isPageLink(value) && isRecord(value) && isString(value.description);
}

/**
 * Whether a value is how a page's prompt box starts.
 *
 * @param value The value to check.
 * @returns `true` for a {@link PageStart}.
 */
function isPageStart(value: unknown): value is PageStart {
  return (
    isRecord(value) &&
    isString(value.discipline) &&
    (value.format === undefined || isString(value.format)) &&
    isString(value.placeholder) &&
    isStrings(value.examples)
  );
}

/**
 * Whether a value is an example video of a section.
 *
 * @param value The value to check.
 * @returns `true` for a {@link PageFilm}.
 */
function isPageFilm(value: unknown): value is PageFilm {
  return isRecord(value) && isString(value.src) && isString(value.poster) && isString(value.caption);
}

/** Whether a value is a section's example videos. */
const isPageFilms = arrayOf(isPageFilm);

/**
 * Whether a value is a section of a page's body.
 *
 * @param value The value to check.
 * @returns `true` for a {@link PageSection}.
 */
function isPageSection(value: unknown): value is PageSection {
  return (
    isRecord(value) &&
    isString(value.heading) &&
    isStrings(value.paragraphs) &&
    (value.bullets === undefined || isStrings(value.bullets)) &&
    (value.films === undefined || isPageFilms(value.films))
  );
}

/**
 * Whether a value is a step of a page.
 *
 * @param value The value to check.
 * @returns `true` for a {@link PageStep}.
 */
function isPageStep(value: unknown): value is PageStep {
  return isRecord(value) && isString(value.title) && isString(value.body);
}

/**
 * Whether a value is a question and its answer.
 *
 * @param value The value to check.
 * @returns `true` for a {@link FaqEntry}.
 */
function isFaqEntry(value: unknown): value is FaqEntry {
  return isRecord(value) && isString(value.question) && isString(value.answer);
}

/**
 * Whether a value is a content page's record.
 *
 * @param value The value to check.
 * @returns `true` for a {@link ContentPage}.
 */
function isContentPage(value: unknown): value is ContentPage {
  return (
    isRecord(value) &&
    isSlug(value.slug) &&
    isCluster(value.cluster) &&
    [value.keyword, value.title, value.description, value.eyebrow, value.h1, value.lede, value.updated].every(isString) &&
    isPageStart(value.start) &&
    isStrings(value.apps) &&
    arrayOf(isPageSection)(value.sections) &&
    arrayOf(isPageStep)(value.steps) &&
    arrayOf(isFaqEntry)(value.faq) &&
    arrayOf(isSlug)(value.related)
  );
}

/**
 * Whether a value is a content page's part of the data.
 *
 * @param value The value to check.
 * @returns `true` for a {@link PageView}.
 */
function isPageView(value: unknown): value is PageView {
  return isRecord(value) && isContentPage(value.content) && arrayOf(isPageCard)(value.related);
}

/**
 * Whether a value is a section of a legal page.
 *
 * @param value The value to check.
 * @returns `true` for a {@link LegalSection}.
 */
function isLegalSection(value: unknown): value is LegalSection {
  return (
    isRecord(value) &&
    isString(value.heading) &&
    isStrings(value.paragraphs) &&
    (value.bullets === undefined || isStrings(value.bullets))
  );
}

/**
 * Whether a value is a legal page's record.
 *
 * @param value The value to check.
 * @returns `true` for a {@link LegalDocument}.
 */
function isLegalDocument(value: unknown): value is LegalDocument {
  return (
    isRecord(value) &&
    isLegalSlug(value.slug) &&
    [value.title, value.description, value.lede].every(isString) &&
    arrayOf(isLegalSection)(value.sections)
  );
}

/**
 * Reads a data block's text into the data it holds.
 *
 * @param text The block's text, or `null` where the document has none.
 * @returns The data, or `null` for a missing block or one that is not a {@link SiteData}.
 */
export function parseSiteData(text: string | null): SiteData | null {
  if (text === null) {
    return null;
  }
  let value: unknown;
  try {
    value = JSON.parse(text);
  } catch {
    return null;
  }
  if (!isRecord(value) || !isNumber(value.year) || !arrayOf(isPageLink)(value.directory)) {
    return null;
  }
  if (value.legal !== undefined) {
    return isLegalDocument(value.legal) ? { year: value.year, directory: value.directory, legal: value.legal } : null;
  }
  if (value.page === undefined) {
    return { year: value.year, directory: value.directory };
  }
  return isPageView(value.page) ? { year: value.year, directory: value.directory, page: value.page } : null;
}
