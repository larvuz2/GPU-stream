/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The structured data (schema.org, as JSON-LD) every page carries in its head.
 *
 * The landing page describes the publisher (`Organization`), the site (`WebSite`), and the product
 * (`SoftwareApplication`); a content page describes itself (`WebPage`), where it sits
 * (`BreadcrumbList`), and its questions (`FAQPage`), and the pricing page adds the product with its
 * offers. Nodes name one another by `@id`, so a page's graph points at the publisher and the product
 * the landing page describes in full.
 *
 * Every value is the site's own: the brand and the plans' prices are the catalog's, and a page's
 * words are its record's, with the inline link markup of its prose reduced to plain text. Nothing
 * the product does not state is claimed: no rating, no review, no count of users.
 * @module
 */
import { brand, catalog } from '../lib/catalog';
import { creditCount } from '../lib/format';
import { crumbCluster, linkLabel } from './data';
import { clusterAnchor, pagePath } from './links';
import { LEGAL_UPDATED, type LegalDocument } from './legal';
import { plainText } from './prose';
import type { ContentPage } from './types';

/** One node of a page's graph. */
export type JsonLd = Readonly<Record<string, unknown>>;

/**
 * The `@id` of a node the landing page describes.
 *
 * @param origin The site's origin.
 * @param name The node's name.
 * @returns The identifier, an address on the landing page.
 */
function siteNode(origin: string, name: 'organization' | 'website' | 'software'): string {
  return `${origin}/#${name}`;
}

/**
 * The publisher.
 *
 * @param origin The site's origin.
 * @returns The `Organization` node.
 */
export function organization(origin: string): JsonLd {
  return {
    '@type': 'Organization',
    '@id': siteNode(origin, 'organization'),
    name: brand,
    url: `${origin}/`,
    logo: `${origin}/favicon.svg`,
  };
}

/**
 * The site.
 *
 * @param origin The site's origin.
 * @returns The `WebSite` node.
 */
export function website(origin: string): JsonLd {
  return {
    '@type': 'WebSite',
    '@id': siteNode(origin, 'website'),
    name: brand,
    alternateName: `${brand} AI`,
    url: `${origin}/`,
    inLanguage: 'en',
    publisher: { '@id': siteNode(origin, 'organization') },
  };
}

/**
 * The product, with a monthly offer for each of the catalog's plans.
 *
 * @param origin The site's origin.
 * @param description What the product is, in a sentence or two.
 * @param pricing The absolute address of the page that states the prices.
 * @returns The `SoftwareApplication` node.
 */
export function softwareApplication(origin: string, description: string, pricing: string): JsonLd {
  return {
    '@type': 'SoftwareApplication',
    '@id': siteNode(origin, 'software'),
    name: brand,
    url: `${origin}/`,
    description,
    applicationCategory: 'MultimediaApplication',
    operatingSystem: 'Web browser',
    publisher: { '@id': siteNode(origin, 'organization') },
    offers: catalog.plans.map((plan) => ({
      '@type': 'Offer',
      name: plan.name,
      description: `${creditCount(plan.week_credits)} credits a week. ${plan.blurb}`,
      price: plan.usd,
      priceCurrency: 'USD',
      priceSpecification: {
        '@type': 'UnitPriceSpecification',
        price: plan.usd,
        priceCurrency: 'USD',
        billingDuration: 'P1M',
      },
      url: pricing,
    })),
  };
}

/**
 * A content page.
 *
 * @param page The page.
 * @param origin The site's origin.
 * @returns The `WebPage` node.
 */
export function webPage(page: ContentPage, origin: string): JsonLd {
  const url = `${origin}${pagePath(page.slug)}`;
  return {
    '@type': 'WebPage',
    '@id': `${url}#webpage`,
    url,
    name: page.title,
    description: page.description,
    inLanguage: 'en',
    dateModified: page.updated,
    isPartOf: { '@id': siteNode(origin, 'website') },
    about: { '@id': siteNode(origin, 'software') },
    publisher: { '@id': siteNode(origin, 'organization') },
    breadcrumb: { '@id': `${url}#breadcrumb` },
  };
}

/**
 * A legal page.
 *
 * @param legal The page.
 * @param origin The site's origin.
 * @returns The `WebPage` node.
 */
export function legalWebPage(legal: LegalDocument, origin: string): JsonLd {
  const url = `${origin}${pagePath(legal.slug)}`;
  return {
    '@type': 'WebPage',
    '@id': `${url}#webpage`,
    url,
    name: legal.title,
    description: legal.description,
    inLanguage: 'en',
    dateModified: LEGAL_UPDATED,
    isPartOf: { '@id': siteNode(origin, 'website') },
    publisher: { '@id': siteNode(origin, 'organization') },
  };
}

/**
 * Where a content page sits: the landing page, its cluster's group in the landing page's
 * directory, and the page.
 *
 * @param page The page.
 * @param origin The site's origin.
 * @returns The `BreadcrumbList` node.
 */
export function breadcrumbList(page: ContentPage, origin: string): JsonLd {
  const url = `${origin}${pagePath(page.slug)}`;
  const label = linkLabel(page);
  const cluster = crumbCluster(page.cluster, label);
  const trail = [
    { name: 'Home', item: `${origin}/` },
    ...(cluster === null ? [] : [{ name: cluster.label, item: `${origin}/#${clusterAnchor(cluster.id)}` }]),
    { name: label, item: url },
  ];
  return {
    '@type': 'BreadcrumbList',
    '@id': `${url}#breadcrumb`,
    itemListElement: trail.map((crumb, index) => ({ '@type': 'ListItem', position: index + 1, ...crumb })),
  };
}

/**
 * A content page's questions and answers, as plain text.
 *
 * @param page The page.
 * @param origin The site's origin.
 * @returns The `FAQPage` node, or `null` for a page without questions.
 */
export function faqPage(page: ContentPage, origin: string): JsonLd | null {
  if (page.faq.length === 0) {
    return null;
  }
  const url = `${origin}${pagePath(page.slug)}`;
  return {
    '@type': 'FAQPage',
    '@id': `${url}#faq`,
    url,
    isPartOf: { '@id': siteNode(origin, 'website') },
    mainEntity: page.faq.map((entry) => ({
      '@type': 'Question',
      name: plainText(entry.question),
      acceptedAnswer: { '@type': 'Answer', text: plainText(entry.answer) },
    })),
  };
}
