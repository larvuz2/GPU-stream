/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Fills a page's HTML template: the page's head where the template marks it, its markup inside the
 * root, and its data block after the root.
 *
 * A template is a page as Vite writes it, with the hashed script and style tags of the page's
 * entry: the landing page (`index.html`) and the content page shell (`site/index.html`), which
 * every content page and the 404 page are written from. Each carries one comment opening with
 * `site-head` where the head goes, after the elements every page shares, and an empty
 * `<div id="root"></div>`. The prerender fills both with the rendered markup; the development
 * server fills the head and the data and leaves the root empty, which the page's script then renders
 * into instead of hydrating (`mount.tsx`). A template without either is refused, so a change to one
 * that loses a mark fails the build instead of writing pages without heads.
 * @module
 */
import { SITE_DATA_ID, type SiteData } from './data';
import { scriptJson } from './html';

/** The comment a template marks the head's place with. */
const HEAD_SLOT = /<!--\s*site-head\b[\s\S]*?-->/;

/** The empty root a template's markup goes in. */
const ROOT = '<div id="root"></div>';

/** What a document is filled with. */
export interface DocumentParts {
  /** The head's elements (`head.ts`). */
  head: string;
  /** The rendered markup, or an empty string for a page its script renders. */
  body: string;
  /** The data block's value. */
  data: SiteData;
}

/**
 * Fills a template.
 *
 * @param template The page's HTML, as Vite wrote or serves it.
 * @param parts What to fill it with.
 * @returns The document.
 * @throws {Error} When the template lacks its head comment or has no single empty root.
 */
export function fillTemplate(template: string, parts: DocumentParts): string {
  if (!HEAD_SLOT.test(template)) {
    throw new Error('The template has no site-head comment to put the head in.');
  }
  if (template.split(ROOT).length !== 2) {
    throw new Error(`The template needs exactly one empty ${ROOT}.`);
  }
  const data = `<script type="application/json" id="${SITE_DATA_ID}">${scriptJson(parts.data)}</script>`;
  // Replaced by functions, since a page's text may hold `$&` or `$'`, which a replacement string expands.
  return template
    .replace(HEAD_SLOT, () => parts.head)
    .replace(ROOT, () => `<div id="root">${parts.body}</div>\n    ${data}`);
}
