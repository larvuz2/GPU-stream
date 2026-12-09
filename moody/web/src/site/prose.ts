/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The one inline form a content page's prose takes beside plain text: a link written
 * `[label](/slug/)` to another page of the site, or `[label](https://...)` to an outside source.
 *
 * A prose string is read here into runs ({@link Inline}) that every output writes in its own way:
 * the template as text and anchors (`Prose.tsx`), the structured data and the meta tags as plain
 * text ({@link plainText}), and `llms-full.txt` as Markdown with absolute addresses
 * ({@link markdownText}). Nothing else in a string is markup. A bracketed label followed by a
 * parenthesized target that is neither form is read as a link the build refuses
 * (`kind: 'invalid'`, reported by `validate.ts`), so a mistyped address fails the build instead of
 * printing its brackets on the page.
 * @module
 */
import { pagePath } from './links';

/** One run of a prose string. */
export type Inline =
  /** Plain text. */
  | { kind: 'text'; text: string }
  /** A link to a page of the site, by its slug, which the build checks has a page. */
  | { kind: 'page'; text: string; slug: string }
  /** A link to an outside `https` address. */
  | { kind: 'external'; text: string; href: string }
  /** Something written as a link whose target is neither form; the build refuses it. */
  | { kind: 'invalid'; text: string; target: string };

/** A label in brackets, then a target in parentheses with no space in it. */
const LINK = /\[([^[\]\n]+)\]\(([^()\s]+)\)/g;

/** A page of the site: its slug between two slashes. */
const PAGE_TARGET = /^\/([a-z0-9]+(?:-[a-z0-9]+)*)\/$/;

/**
 * Reads what a link points at.
 *
 * @param text The link's label.
 * @param target What its parentheses hold.
 * @returns The run the link is.
 */
function linkRun(text: string, target: string): Inline {
  const slug = PAGE_TARGET.exec(target)?.[1];
  if (slug !== undefined) {
    return { kind: 'page', text, slug };
  }
  if (target.startsWith('https://') && URL.canParse(target)) {
    return { kind: 'external', text, href: target };
  }
  return { kind: 'invalid', text, target };
}

/**
 * Reads a prose string into its runs.
 *
 * @param prose The string, as a content page writes it.
 * @returns Its runs in order; adjacent text is one run.
 */
export function inlines(prose: string): Inline[] {
  const runs: Inline[] = [];
  let from = 0;
  for (const match of prose.matchAll(LINK)) {
    const [whole, label = '', target = ''] = match;
    if (match.index > from) {
      runs.push({ kind: 'text', text: prose.slice(from, match.index) });
    }
    runs.push(linkRun(label, target));
    from = match.index + whole.length;
  }
  if (from < prose.length) {
    runs.push({ kind: 'text', text: prose.slice(from) });
  }
  return runs;
}

/**
 * A prose string as plain text, each link reduced to its label.
 *
 * @param prose The string.
 * @returns The text a reader sees.
 */
export function plainText(prose: string): string {
  return inlines(prose)
    .map((run) => run.text)
    .join('');
}

/**
 * A prose string as Markdown whose links all carry absolute addresses.
 *
 * @param prose The string.
 * @param origin The site's origin, which the links to its pages are written under.
 * @returns The Markdown.
 */
export function markdownText(prose: string, origin: string): string {
  return inlines(prose)
    .map((run) => {
      switch (run.kind) {
        case 'page':
          return `[${run.text}](${origin}${pagePath(run.slug)})`;
        case 'external':
          return `[${run.text}](${run.href})`;
        case 'text':
        case 'invalid':
          return run.text;
      }
    })
    .join('');
}
