/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The checks the prerender holds the content pages to before it writes any of them.
 *
 * A page the site would serve broken fails the build: a slug written twice, a link (inline or
 * `related`) to a slug without a page, a link that is neither `/slug/` nor an `https` address, a
 * prompt box that would open a discipline or a format the catalog does not have, an app the
 * catalog does not list, or a date the sitemap cannot carry. What only falls short of the copy's
 * own rules is a warning: a slug of `slugs.ts` with no page yet, which is how pages arrive, and a
 * title or a description outside the lengths `types.ts` asks for.
 * @module
 */
import { findApp, findDiscipline } from '../lib/catalog';
import { pagePath } from './links';
import { inlines } from './prose';
import { SLUGS } from './slugs';
import type { ContentPage } from './types';

/** What the checks found. */
export interface Findings {
  /** What fails the build, one sentence each. */
  errors: string[];
  /** What the build reports and goes on past. */
  warnings: string[];
}

/** The longest title a search result shows whole, as `types.ts` asks. */
const TITLE_MAX = 60;

/** The description's length `types.ts` asks for. */
const DESCRIPTION_RANGE = { min: 120, max: 160 } as const;

/** A calendar date as the sitemap writes it. */
const DATE = /^\d{4}-\d{2}-\d{2}$/;

/**
 * Every prose string of a page, each with where it is.
 *
 * @param page The page.
 * @returns Pairs of a field's name and its text.
 */
function proseOf(page: ContentPage): [string, string][] {
  return [
    ['lede', page.lede],
    ...page.sections.flatMap((section, index): [string, string][] => [
      ...section.paragraphs.map((text): [string, string] => [`sections[${index}].paragraphs`, text]),
      ...(section.bullets ?? []).map((text): [string, string] => [`sections[${index}].bullets`, text]),
    ]),
    ...page.steps.map((step, index): [string, string] => [`steps[${index}].body`, step.body]),
    ...page.faq.map((entry, index): [string, string] => [`faq[${index}].answer`, entry.answer]),
  ];
}

/**
 * Checks the pages against one another and the catalog.
 *
 * @param pages Every content page, as the registry joins them.
 * @returns The errors and the warnings, each naming the page it is about.
 */
export function validatePages(pages: readonly ContentPage[]): Findings {
  const errors: string[] = [];
  const warnings: string[] = [];
  const written = new Set<string>();
  for (const page of pages) {
    if (written.has(page.slug)) {
      errors.push(`${pagePath(page.slug)} is written twice.`);
    }
    written.add(page.slug);
  }

  for (const page of pages) {
    const where = pagePath(page.slug);
    for (const [field, text] of proseOf(page)) {
      for (const run of inlines(text)) {
        if (run.kind === 'page' && !written.has(run.slug)) {
          errors.push(`${where} ${field} links to ${pagePath(run.slug)}, which has no page.`);
        } else if (run.kind === 'invalid') {
          errors.push(`${where} ${field} links "${run.text}" to "${run.target}", which is neither /slug/ nor an https address.`);
        }
      }
    }
    for (const slug of page.related) {
      if (!written.has(slug)) {
        errors.push(`${where} relates to ${pagePath(slug)}, which has no page.`);
      }
    }
    const discipline = findDiscipline(page.start.discipline);
    if (discipline === undefined) {
      errors.push(`${where} starts in the discipline "${page.start.discipline}", which the catalog does not have.`);
    } else if (page.start.format !== undefined && !discipline.formats.includes(page.start.format)) {
      errors.push(`${where} starts in the format "${page.start.format}", which ${discipline.name} does not have.`);
    }
    for (const app of page.apps) {
      if (findApp(app) === undefined) {
        errors.push(`${where} names the app "${app}", which the catalog does not list.`);
      }
    }
    if (!DATE.test(page.updated) || Number.isNaN(Date.parse(page.updated))) {
      errors.push(`${where} was updated on "${page.updated}", which is not a YYYY-MM-DD date.`);
    }
    if (page.title.length > TITLE_MAX) {
      warnings.push(`${where} has a title of ${page.title.length} characters, over ${TITLE_MAX}.`);
    }
    const length = page.description.length;
    if (length < DESCRIPTION_RANGE.min || length > DESCRIPTION_RANGE.max) {
      warnings.push(
        `${where} has a description of ${length} characters, outside ${DESCRIPTION_RANGE.min} to ${DESCRIPTION_RANGE.max}.`,
      );
    }
  }

  const unwritten = SLUGS.filter((slug) => !written.has(slug));
  if (unwritten.length > 0) {
    warnings.push(`${unwritten.length} of ${SLUGS.length} slugs have no page yet: ${unwritten.join(', ')}.`);
  }
  return { errors, warnings };
}
