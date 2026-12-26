/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The files beside the pages that tell crawlers and language models what the site holds: the
 * sitemap, `robots.txt`, `llms.txt`, and `llms-full.txt`, each written at build time from the
 * registry and the catalog under the build's origin.
 *
 * The sitemap lists the landing page and every prerendered page by its absolute address, with the
 * date its copy last changed, the pages with a template of their own ({@link StandalonePage})
 * included. `robots.txt` lets every crawler read everything but the operator's
 * admin page, AI crawlers included, and names the sitemap. `llms.txt` follows llmstxt.org: the
 * name, a summary, what Moody is in plain words with its prices, then a list of the pages per
 * cluster; `llms-full.txt` is every page's text in Markdown. Every fact in them is the catalog's or
 * a page's own.
 * @module
 */
import { brand, catalog, isOwnLicense, liveApps } from '../lib/catalog';
import { creditCount, usd } from '../lib/format';
import { UNREAL_APP, unrealFork } from '../lib/unreal';
import { linkLabel } from './data';
import { LANDING_DESCRIPTION } from './head';
import { PART_HEADINGS } from './labels';
import { pagePath } from './links';
import { markdownText, plainText } from './prose';
import { CLUSTERS, type ContentPage } from './types';
import { BEYOND_FREE, FREE_COVER } from './content/free';

/** A page with a template of its own rather than a record in the registry, such as the AI video maker page. */
export interface StandalonePage {
  /** Its path, `/<slug>/`. */
  path: string;
  /** The words a link to it shows. */
  label: string;
  /** Its meta description. */
  description: string;
  /** When its copy last changed, as `YYYY-MM-DD`. */
  updated: string;
}

/** Joins names into prose: "A, B, and C". */
const and = new Intl.ListFormat('en-US', { type: 'conjunction' });

/** Joins choices into prose: "A, B, or C". */
const or = new Intl.ListFormat('en-US', { type: 'disjunction' });

/**
 * Escapes text for an XML element.
 *
 * @param text The text.
 * @returns The text with `&`, `<`, and `>` escaped.
 */
function xmlText(text: string): string {
  return text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}

/**
 * The sitemap.
 *
 * @param pages Every content page.
 * @param origin The site's origin.
 * @param standalone The pages with a template of their own, listed after the landing page.
 * @returns `sitemap.xml`.
 */
export function sitemapXml(pages: readonly ContentPage[], origin: string, standalone: readonly StandalonePage[] = []): string {
  const entries = [
    `  <url>\n    <loc>${xmlText(`${origin}/`)}</loc>\n  </url>`,
    ...standalone.map(
      (page) =>
        `  <url>\n    <loc>${xmlText(`${origin}${page.path}`)}</loc>\n    <lastmod>${xmlText(page.updated)}</lastmod>\n  </url>`,
    ),
    ...pages.map(
      (page) =>
        `  <url>\n    <loc>${xmlText(`${origin}${pagePath(page.slug)}`)}</loc>\n    <lastmod>${xmlText(page.updated)}</lastmod>\n  </url>`,
    ),
  ];
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${entries.join('\n')}\n</urlset>\n`;
}

/** The AI crawlers `robots.txt` names, each of which the wildcard already lets in. */
const AI_CRAWLERS = [
  'GPTBot',
  'OAI-SearchBot',
  'ChatGPT-User',
  'ClaudeBot',
  'Claude-SearchBot',
  'Claude-User',
  'PerplexityBot',
  'Perplexity-User',
  'Google-Extended',
  'Applebot-Extended',
  'CCBot',
] as const;

/**
 * The crawlers' rules.
 *
 * Every crawler follows one group: the one naming it, else the wildcard. So the AI crawlers get a
 * group of their own with the same rules, which says they are welcome rather than only not refused.
 *
 * @param origin The site's origin.
 * @returns `robots.txt`.
 */
export function robotsTxt(origin: string): string {
  const rules = ['Allow: /', '# The operator\'s admin page, which nothing links to.', 'Disallow: /admin/'];
  return [
    `# ${brand}: everything may be read but the operator's admin page. Written at build time.`,
    'User-agent: *',
    ...rules,
    '',
    '# AI crawlers and assistants are welcome to read the site, under the same rules.',
    ...AI_CRAWLERS.map((agent) => `User-agent: ${agent}`),
    ...rules,
    '',
    `Sitemap: ${origin}/sitemap.xml`,
    '',
  ].join('\n');
}

/**
 * What Moody is and costs, in plain words from the catalog, with what Moody's Unreal engine is
 * while Unreal Engine is among the apps live. Only an app that runs on a license the person brings
 * (status `byol`) is named with that license.
 *
 * @returns The paragraphs and the list of prices, in Markdown.
 */
function aboutMoody(): string {
  const disciplines = and.format(catalog.disciplines.map((discipline) => discipline.name.toLowerCase()));
  const live = and.format(
    liveApps.map((app) =>
      app.license === undefined || !isOwnLicense(app)
        ? app.name
        : `${app.name} (with ${app.license.label.charAt(0).toLowerCase()}${app.license.label.slice(1)})`,
    ),
  );
  // An app open to the team's own accounts alone (status `team`) is not offered to the public, so it is not named.
  const soon = catalog.apps.filter((app) => app.status === 'soon' || app.status === 'next').map((app) => app.name);
  const plans = catalog.plans.map((plan) => `${plan.name}, ${usd(plan.usd)} a month for ${creditCount(plan.week_credits)} credits a week`);
  const packs = catalog.credit_packs.map((pack) => `${creditCount(pack.credits)} credits for ${usd(pack.usd)}`);
  return [
    `${brand} pairs one creative agent with an entire production studio. A project starts from a sentence, in one of ${catalog.disciplines.length} disciplines: ${disciplines}. The agent plans the work with you, fills the project's library with references you approve, and opens the apps the work needs, on a cloud machine streamed to your browser tab or in the tab itself. It works in them through the same commands their menus run while you watch, steer, or take the controls, and it asks you at every decision that is yours.`,
    '',
    `Apps live today: ${live}.${soon.length === 0 ? '' : ` Coming: ${and.format(soon)}.`}${liveApps.some((app) => app.id === UNREAL_APP) ? ` ${unrealFork(brand)}` : ''}`,
    '',
    'Pricing:',
    '',
    `- A new account starts with ${creditCount(catalog.signup_credits)} free credits, with no card. ${FREE_COVER} ${BEYOND_FREE}`,
    `- Plans: ${plans.join('; ')}. The weekly allowance resets each week and does not carry over.`,
    `- On a plan, extra credits can be topped up at any time, used after the week's allowance: ${or.format(packs)}.`,
    '- Credits pay for the agent, what it generates, and the cloud machines apps run on, by the hour; with your own Claude key, Anthropic bills you for Claude instead.',
  ].join('\n');
}

/**
 * The index for language models, as llmstxt.org lays it out.
 *
 * @param pages Every content page.
 * @param origin The site's origin.
 * @param standalone The pages with a template of their own, listed under the site.
 * @returns `llms.txt`.
 */
export function llmsTxt(pages: readonly ContentPage[], origin: string, standalone: readonly StandalonePage[] = []): string {
  const clusters = CLUSTERS.flatMap((cluster) => {
    const members = pages.filter((page) => page.cluster === cluster.id);
    return members.length === 0
      ? []
      : [
          `## ${cluster.label}`,
          '',
          ...members.map((page) => `- [${linkLabel(page)}](${origin}${pagePath(page.slug)}): ${plainText(page.description)}`),
          '',
        ];
  });
  return [
    `# ${brand}`,
    '',
    `> ${LANDING_DESCRIPTION}`,
    '',
    aboutMoody(),
    '',
    '## Site',
    '',
    `- [${brand}](${origin}/): The AI creative studio: the disciplines, how a project works, the apps, and pricing.`,
    ...standalone.map((page) => `- [${page.label}](${origin}${page.path}): ${page.description}`),
    '',
    ...clusters,
    '## Optional',
    '',
    `- [Every page in full](${origin}/llms-full.txt): The text of each page above, in Markdown.`,
    '',
  ].join('\n');
}

/**
 * One page's full text in Markdown.
 *
 * @param page The page.
 * @param pages Every content page, for the related pages' labels.
 * @param origin The site's origin.
 * @returns The page, opening on its heading.
 */
function pageMarkdown(page: ContentPage, pages: readonly ContentPage[], origin: string): string {
  const text = (prose: string): string => markdownText(prose, origin);
  const related = page.related.flatMap((slug) => {
    const target = pages.find((candidate) => candidate.slug === slug);
    return target === undefined
      ? []
      : [`- [${linkLabel(target)}](${origin}${pagePath(slug)}): ${plainText(target.description)}`];
  });
  return [
    `# ${page.h1}`,
    '',
    `URL: ${origin}${pagePath(page.slug)}`,
    `Updated: ${page.updated}`,
    '',
    text(page.lede),
    '',
    ...page.sections.flatMap((section) => [
      `## ${section.heading}`,
      '',
      ...section.paragraphs.flatMap((paragraph) => [text(paragraph), '']),
      ...(section.bullets === undefined || section.bullets.length === 0
        ? []
        : [...section.bullets.map((bullet) => `- ${text(bullet)}`), '']),
    ]),
    ...(page.steps.length === 0
      ? []
      : [
          `## ${PART_HEADINGS.steps}`,
          '',
          ...page.steps.map((step, index) => `${index + 1}. **${step.title}**: ${text(step.body)}`),
          '',
        ]),
    ...(page.faq.length === 0
      ? []
      : [
          `## ${PART_HEADINGS.faq}`,
          '',
          ...page.faq.flatMap((entry) => [`### ${plainText(entry.question)}`, '', text(entry.answer), '']),
        ]),
    ...(related.length === 0 ? [] : [`## ${PART_HEADINGS.related}`, '', ...related, '']),
  ].join('\n');
}

/**
 * Every page's full text, for a language model that reads the site in one request.
 *
 * @param pages Every content page.
 * @param origin The site's origin.
 * @returns `llms-full.txt`.
 */
export function llmsFullTxt(pages: readonly ContentPage[], origin: string): string {
  return [
    `# ${brand}: every page in full`,
    '',
    `> ${LANDING_DESCRIPTION}`,
    '',
    aboutMoody(),
    '',
    ...pages.flatMap((page) => ['---', '', pageMarkdown(page, pages, origin)]),
  ].join('\n');
}
