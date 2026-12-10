/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The server bundle: renders every public page of the site to static HTML, with the files beside
 * them, at build time (`build.ts` has the contract).
 *
 * `vite build --ssr` compiles this module into `dist-ssr/`, which the prerender step loads
 * (`scripts/prerender.ts`); the development server loads it through Vite for each page it serves
 * (`vite.config.ts`). Either way a page is rendered by `react-dom/server` into the template Vite
 * made of its HTML entry, with its head and its data block (`document.ts`), and under the same
 * `StrictMode` its script hydrates it under (`mount.tsx`), so the markup is what the browser's
 * first render produces and hydration only attaches to it.
 *
 * The documents are the landing page (`/`), the AI video maker page (`/ai-video-maker/`, from its
 * own template, `src/video-landing`), one page per content page of the registry (`/<slug>/`), the
 * legal pages (`/terms/` and `/privacy/`, `legal.ts`), and the 404 page, the last three written from
 * the content page shell, the 404 page with no page in its data.
 * Nothing is written while a check of the pages fails (`validate.ts`).
 * @module
 */
import { StrictMode, type ReactNode } from 'react';
import { renderToString } from 'react-dom/server';
import { Landing } from '../landing/Landing';
import { videoLandingHead } from '../video-landing/head';
import { VIDEO_DESCRIPTION, VIDEO_LABEL, VIDEO_PATH, VIDEO_SLUG, VIDEO_UPDATED } from '../video-landing/page';
import { VideoLanding } from '../video-landing/VideoLanding';
import type { BuildInput, BuildResult, DevRequest, DevResponse, SiteFile } from './build';
import { legalDocuments } from './content/legal';
import { legalData, siteData } from './data';
import { fillTemplate } from './document';
import { llmsFullTxt, llmsTxt, robotsTxt, sitemapXml, type StandalonePage } from './files';
import { contentHead, headHtml, landingHead, legalHead, NOT_FOUND_HEAD, type HeadContext } from './head';
import { LEGAL_UPDATED, legalLabel, type LegalDocument } from './legal';
import { pagePath } from './links';
import { siteOrigin } from './origin';
import { pages } from './registry';
import { SiteApp } from './SiteApp';
import type { ContentPage } from './types';
import { validatePages } from './validate';

/**
 * Renders a page's tree as its script will.
 *
 * @param tree The page.
 * @returns Its markup.
 */
function render(tree: ReactNode): string {
  return renderToString(<StrictMode>{tree}</StrictMode>);
}

/** What every document of one build or request is written with. */
interface DocumentContext {
  /** What every head needs. */
  head: HeadContext;
  /** The year the copyright lines name. */
  year: number;
}

/**
 * The landing page's document.
 *
 * @param template The landing page's template.
 * @param context The build's context.
 * @returns The document.
 */
function landingDocument(template: string, context: DocumentContext): string {
  const site = siteData(pages, context.year);
  return fillTemplate(template, {
    head: headHtml(landingHead(context.head), context.head),
    body: render(<Landing site={site} />),
    data: site,
  });
}

/** The pages with a template of their own, as the sitemap and `llms.txt` list them. */
const STANDALONE: readonly StandalonePage[] = [
  { path: VIDEO_PATH, label: VIDEO_LABEL, description: VIDEO_DESCRIPTION, updated: VIDEO_UPDATED },
];

/**
 * The legal pages, as the sitemap lists them; `llms.txt`, which lists the pages about what the
 * product makes, leaves them out.
 */
const LEGAL_STANDALONE: readonly StandalonePage[] = legalDocuments.map((legal) => ({
  path: pagePath(legal.slug),
  label: legalLabel(legal.slug),
  description: legal.description,
  updated: LEGAL_UPDATED,
}));

/**
 * The AI video maker page's document.
 *
 * @param template Its template.
 * @param context The build's context.
 * @returns The document.
 */
function videoDocument(template: string, context: DocumentContext): string {
  const site = siteData(pages, context.year);
  return fillTemplate(template, {
    head: headHtml(videoLandingHead(context.head), context.head),
    body: render(<VideoLanding site={site} />),
    data: site,
  });
}

/**
 * A content page's document.
 *
 * @param template The content page shell's template.
 * @param page The page.
 * @param context The build's context.
 * @returns The document.
 */
function pageDocument(template: string, page: ContentPage, context: DocumentContext): string {
  const site = siteData(pages, context.year, page);
  return fillTemplate(template, {
    head: headHtml(contentHead(page, context.head), context.head),
    body: render(<SiteApp site={site} />),
    data: site,
  });
}

/**
 * A legal page's document.
 *
 * @param template The content page shell's template.
 * @param legal The legal page.
 * @param context The build's context.
 * @returns The document.
 */
function legalDocument(template: string, legal: LegalDocument, context: DocumentContext): string {
  const site = legalData(pages, context.year, legal);
  return fillTemplate(template, {
    head: headHtml(legalHead(legal, context.head), context.head),
    body: render(<SiteApp site={site} />),
    data: site,
  });
}

/**
 * The 404 page's document.
 *
 * @param template The content page shell's template.
 * @param context The build's context.
 * @returns The document.
 */
function notFoundDocument(template: string, context: DocumentContext): string {
  const site = siteData(pages, context.year);
  return fillTemplate(template, {
    head: headHtml(NOT_FOUND_HEAD, context.head),
    body: render(<SiteApp site={site} />),
    data: site,
  });
}

/**
 * The context of a build or a request.
 *
 * @param origin The site's origin.
 * @param socialImage Whether the link previews' picture is delivered.
 * @param year The year.
 * @returns The context.
 */
function documentContext(origin: string, socialImage: boolean, year: number): DocumentContext {
  return { head: { origin, socialImage, slugs: new Set(pages.map((page) => page.slug)) }, year };
}

/**
 * Checks the pages and renders the site.
 *
 * @param input What the prerender step read.
 * @returns The files, or the errors that stopped them.
 */
export function buildSite(input: BuildInput): BuildResult {
  const origin = siteOrigin(input.env);
  const validation = validatePages(pages);
  const warnings = validation.warnings;
  const slugs: ReadonlySet<string> = new Set(pages.map((page) => page.slug));
  const errors = [
    ...validation.errors,
    ...(slugs.has(VIDEO_SLUG) ? [`The content page ${VIDEO_SLUG} would replace the AI video maker page.`] : []),
    ...legalDocuments
      .filter((legal) => slugs.has(legal.slug))
      .map((legal) => `The content page ${legal.slug} would replace the ${legalLabel(legal.slug)}.`),
  ];
  if (errors.length > 0) {
    return { origin, errors, warnings, files: [] };
  }
  const context = documentContext(origin, input.socialImage, input.year);
  const files: SiteFile[] = [
    { path: 'index.html', content: landingDocument(input.landingTemplate, context) },
    { path: `${VIDEO_SLUG}/index.html`, content: videoDocument(input.videoTemplate, context) },
    ...pages.map((page) => ({
      path: `${page.slug}/index.html`,
      content: pageDocument(input.pageTemplate, page, context),
    })),
    ...legalDocuments.map((legal) => ({
      path: `${legal.slug}/index.html`,
      content: legalDocument(input.pageTemplate, legal, context),
    })),
    { path: '404.html', content: notFoundDocument(input.pageTemplate, context) },
    { path: 'sitemap.xml', content: sitemapXml(pages, origin, [...STANDALONE, ...LEGAL_STANDALONE]) },
    { path: 'robots.txt', content: robotsTxt(origin) },
    { path: 'llms.txt', content: llmsTxt(pages, origin, STANDALONE) },
    { path: 'llms-full.txt', content: llmsFullTxt(pages, origin) },
  ];
  return { origin, errors, warnings, files };
}

/** A content page's path on the development server: its slug, then a slash or its `index.html`, or neither. */
const PAGE_PATH = /^\/([a-z0-9]+(?:-[a-z0-9]+)*)(\/|\/index\.html)?$/;

/**
 * Renders the document at a path for the development server, as the build writes it.
 *
 * The checks the build fails on are not run here, so a page being written can be looked at before
 * its links resolve.
 *
 * @param request The request.
 * @returns The document, a redirect from a page's path without its last slash, or `null` for a
 *   path that is no page of the site.
 */
export async function devDocument(request: DevRequest): Promise<DevResponse | null> {
  const context = documentContext(siteOrigin(request.env), request.socialImage, request.year);
  if (request.path === '/' || request.path === '/index.html') {
    return { kind: 'document', html: landingDocument(await request.template('landing'), context) };
  }
  const match = PAGE_PATH.exec(request.path);
  if (match?.[1] === VIDEO_SLUG) {
    return match[2] === undefined
      ? { kind: 'redirect', location: VIDEO_PATH }
      : { kind: 'document', html: videoDocument(await request.template('video'), context) };
  }
  const legal = match === null ? undefined : legalDocuments.find((candidate) => candidate.slug === match[1]);
  if (match !== null && legal !== undefined) {
    return match[2] === undefined
      ? { kind: 'redirect', location: pagePath(legal.slug) }
      : { kind: 'document', html: legalDocument(await request.template('page'), legal, context) };
  }
  const page = match === null ? undefined : pages.find((candidate) => candidate.slug === match[1]);
  if (match === null || page === undefined) {
    return null;
  }
  if (match[2] === undefined) {
    return { kind: 'redirect', location: pagePath(page.slug) };
  }
  return { kind: 'document', html: pageDocument(await request.template('page'), page, context) };
}
