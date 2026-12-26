/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The headings the content page template gives the parts every page has beside its own sections,
 * which `llms-full.txt` writes the same, so a page reads alike on the site and in the full text.
 * @module
 */

/** The heading of each shared part of a content page. */
export const PART_HEADINGS = {
  /** The example videos, a name only a screen reader says. */
  films: 'Examples',
  /** The catalog apps the page's job runs in. */
  apps: 'Where the work happens',
  /** The page's steps. */
  steps: 'How it works',
  /** The page's questions and answers. */
  faq: 'Questions',
  /** The pages it relates to. */
  related: 'Related',
  /** The hubs' directory of every page. */
  directory: 'Every guide',
} as const;
