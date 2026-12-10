/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The head every page of the site is given: its title, its description, its canonical address,
 * the tags a link preview reads (Open Graph and the card a post shows), and its structured data.
 *
 * Each page's head is described once ({@link Head}) and written by {@link headHtml}, which the
 * prerender and the development server share (`document.ts`), so a page reads the same to a crawler
 * as in a preview. Every address is absolute, under the origin the build names (`origin.ts`). The
 * preview's picture is the hero art (`public/media/hero.webp`), named where the build delivered it.
 *
 * The landing page leads with the category: Moody as the AI creative studio with a creative
 * agent, said in a title of at most 60 characters and a description of at most 160.
 * @module
 */
import { brand } from '../lib/catalog';
import type { LegalDocument } from './legal';
import { pagePath } from './links';
import { escapeAttribute, escapeText, scriptJson } from './html';
import {
  breadcrumbList,
  faqPage,
  legalWebPage,
  organization,
  softwareApplication,
  webPage,
  website,
  type JsonLd,
} from './structured';
import type { ContentPage } from './types';

/** The picture a link preview shows, relative to `public/`. */
export const SOCIAL_IMAGE = 'media/hero.webp';

/** The landing page's title. */
export const LANDING_TITLE = `${brand} AI: The AI Creative Studio and Creative Agent`;

/** The landing page's description, which the product's structured data repeats. */
export const LANDING_DESCRIPTION = `${brand} is an AI creative studio. Describe a film, game, song, or design, and its creative agent makes it with you in real creative software, in your browser.`;

/** What a page's head says. */
export interface Head {
  /** The document title. */
  title: string;
  /** The meta description. */
  description: string;
  /** The page's path (`/`, `/<slug>/`), or `null` for a page with no address of its own (the 404 page). */
  path: string | null;
  /** Whether search engines are asked to leave the page out of their index. */
  noindex: boolean;
  /** The structured data's nodes, none for a page without any. */
  graph: readonly JsonLd[];
}

/** What the build knows that every head needs. */
export interface HeadContext {
  /** The site's origin (`origin.ts`). */
  origin: string;
  /** Whether the preview's picture ({@link SOCIAL_IMAGE}) was delivered with the site. */
  socialImage: boolean;
  /** The slugs that have a page, for the links that go to one only once it exists. */
  slugs: ReadonlySet<string>;
}

/**
 * The absolute address of the site's prices: the pricing page once it exists, else the landing
 * page's pricing section.
 *
 * @param context What the build knows.
 * @returns The address.
 */
function pricingUrl(context: HeadContext): string {
  return context.slugs.has('pricing') ? `${context.origin}${pagePath('pricing')}` : `${context.origin}/#pricing`;
}

/**
 * The landing page's head.
 *
 * @param context What the build knows.
 * @returns The head.
 */
export function landingHead(context: HeadContext): Head {
  const { origin } = context;
  return {
    title: LANDING_TITLE,
    description: LANDING_DESCRIPTION,
    path: '/',
    noindex: false,
    graph: [organization(origin), website(origin), softwareApplication(origin, LANDING_DESCRIPTION, pricingUrl(context))],
  };
}

/**
 * A content page's head; the pricing page's also describes the product with its offers.
 *
 * @param page The page.
 * @param context What the build knows.
 * @returns The head.
 */
export function contentHead(page: ContentPage, context: HeadContext): Head {
  const { origin } = context;
  const faq = faqPage(page, origin);
  return {
    title: page.title,
    description: page.description,
    path: pagePath(page.slug),
    noindex: false,
    graph: [
      webPage(page, origin),
      breadcrumbList(page, origin),
      ...(faq === null ? [] : [faq]),
      ...(page.slug === 'pricing' ? [softwareApplication(origin, LANDING_DESCRIPTION, pricingUrl(context))] : []),
    ],
  };
}

/**
 * A legal page's head.
 *
 * @param legal The page.
 * @param context What the build knows.
 * @returns The head.
 */
export function legalHead(legal: LegalDocument, context: HeadContext): Head {
  return {
    title: legal.title,
    description: legal.description,
    path: pagePath(legal.slug),
    noindex: false,
    graph: [legalWebPage(legal, context.origin)],
  };
}

/** The 404 page's head: nothing to index and no address of its own. */
export const NOT_FOUND_HEAD: Head = {
  title: `Page not found | ${brand}`,
  description: `This address has no page on ${brand}'s site.`,
  path: null,
  noindex: true,
  graph: [],
};

/**
 * Writes a meta element.
 *
 * @param key The attribute that names it: `name`, or `property` for Open Graph.
 * @param name Its name.
 * @param content Its content.
 * @returns The element.
 */
function meta(key: 'name' | 'property', name: string, content: string): string {
  return `<meta ${key}="${name}" content="${escapeAttribute(content)}" />`;
}

/**
 * Writes a head's elements.
 *
 * @param head The head.
 * @param context What the build knows.
 * @returns The elements, one per line, indented as the templates' heads are.
 */
export function headHtml(head: Head, context: HeadContext): string {
  const url = head.path === null ? null : `${context.origin}${head.path}`;
  const image = context.socialImage ? `${context.origin}/${SOCIAL_IMAGE}` : null;
  const tags = [
    `<title>${escapeText(head.title)}</title>`,
    meta('name', 'description', head.description),
    head.noindex ? meta('name', 'robots', 'noindex') : null,
    url === null ? null : `<link rel="canonical" href="${escapeAttribute(url)}" />`,
    meta('property', 'og:type', 'website'),
    meta('property', 'og:site_name', brand),
    meta('property', 'og:title', head.title),
    meta('property', 'og:description', head.description),
    url === null ? null : meta('property', 'og:url', url),
    image === null ? null : meta('property', 'og:image', image),
    meta('name', 'twitter:card', image === null ? 'summary' : 'summary_large_image'),
    head.graph.length === 0
      ? null
      : `<script type="application/ld+json">${scriptJson({ '@context': 'https://schema.org', '@graph': head.graph })}</script>`,
  ];
  return tags.filter((tag) => tag !== null).join('\n    ');
}
