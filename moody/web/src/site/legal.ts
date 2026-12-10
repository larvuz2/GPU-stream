/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The shape of the site's legal pages, the Terms of Service (`/terms/`) and the Privacy Policy
 * (`/privacy/`), and the facts every link to them and every copy of them shares.
 *
 * A legal page is a page type of its own rather than a content page (`types.ts`): it answers no
 * search term, has no prompt box, steps, questions, or related pages, and its prose is plain text,
 * so it carries none of the content page's fields and none of its checks. Like a content page it is
 * data: the two records live in `content/legal.ts`, the prerender writes each at `/<slug>/` from the
 * content page shell with its record in the document's data block (`data.ts`), the sitemap lists
 * both, and `llms.txt`, which lists the pages about the product's jobs, leaves them out.
 *
 * This module holds no copy, so the footer and the sign-in dialog link the pages without carrying
 * their text.
 * @module
 */

/** A legal page's slug: the page is served at `/<slug>/`. */
export type LegalSlug = 'terms' | 'privacy';

/** One headed part of a legal page. */
export interface LegalSection {
  /** The heading (an `h2`). */
  heading: string;
  /** Its paragraphs, in order, as plain text. */
  paragraphs: readonly string[];
  /** A list after the paragraphs, each item a sentence or a short phrase. */
  bullets?: readonly string[];
}

/** A legal page: everything its template, head, and sitemap entry need. */
export interface LegalDocument {
  /** Its address without slashes; its heading is its link's label ({@link legalLabel}). */
  slug: LegalSlug;
  /** The document title. */
  title: string;
  /** The meta description. */
  description: string;
  /** One or two sentences under the heading on what the page covers. */
  lede: string;
  /** The body, in reading order. */
  sections: readonly LegalSection[];
}

/** When the legal pages last changed in substance, as `YYYY-MM-DD`: both pages show it and the sitemap's `lastmod` names it. */
export const LEGAL_UPDATED = '2026-12-10';

/**
 * The address the legal pages give for questions, requests, and notices.
 *
 * The site published no address of its own when the pages were written, so this one was chosen for
 * them: the owner must confirm the mailbox exists and is read before the pages go live, and change
 * it here alone if it is another.
 */
export const CONTACT_EMAIL = 'hello@moody.tools';

/** A link to a legal page, in the order the footer and the sign-in dialog name them. */
export interface LegalLink {
  /** The page's slug. */
  slug: LegalSlug;
  /** The words a link to it shows, which are its heading. */
  label: string;
}

/** The legal pages' links: the terms first, as "By continuing you agree to the Terms and Privacy Policy" reads. */
export const LEGAL_LINKS: readonly LegalLink[] = [
  { slug: 'terms', label: 'Terms of Service' },
  { slug: 'privacy', label: 'Privacy Policy' },
];

/**
 * Whether a value is a legal page's slug.
 *
 * @param value The value to check.
 * @returns `true` for a slug {@link LEGAL_LINKS} names.
 */
export function isLegalSlug(value: unknown): value is LegalSlug {
  return LEGAL_LINKS.some((link) => link.slug === value);
}

/**
 * The words a link to a legal page shows.
 *
 * @param slug The page's slug.
 * @returns Its label.
 */
export function legalLabel(slug: LegalSlug): string {
  return LEGAL_LINKS.find((link) => link.slug === slug)?.label ?? slug;
}
