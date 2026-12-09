/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Writes every public page of the site into `dist/` as complete HTML, after `vite build` has
 * written the scripts and `vite build --ssr` the server bundle (`dist-ssr/`).
 *
 * The step reads the three templates Vite wrote, the landing page (`dist/index.html`), the
 * content page shell (`dist/site/index.html`), and the AI video maker page's
 * (`dist/site/video.html`), hands them to the bundle with the build's environment, and writes the
 * files it returns (`src/site/build.ts` has the contract, and `src/site/entry-server.tsx` renders
 * them): the landing page over its template, the AI video maker page at
 * `dist/ai-video-maker/index.html`, a page per content page at `dist/<slug>/index.html`,
 * `dist/404.html`, the sitemap, `robots.txt`, and the `llms` files. The shell's folder is then
 * removed with both templates in it, since no address serves them, and the bundle stays out of
 * `dist/`, which is all the host publishes.
 *
 * A check of the pages that fails stops the build with nothing written, and so does a page whose
 * path Vite already wrote a file at (a slug named like `app`), which would replace another page of
 * the site. The checks' warnings are printed and the build goes on.
 *
 * Run by `npm run build`. Node runs the file as it is, with its types stripped, which the script
 * asks for by a flag so that a Node older than the one that does it unasked still runs it.
 * @module
 */
import { existsSync } from 'node:fs';
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { isSiteBundle, type SiteFile } from '../src/site/build.ts';

/** The site's package. */
const SITE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

/** What the host publishes. */
const DIST = path.join(SITE, 'dist');

/** The server bundle `vite build --ssr` writes. */
const BUNDLE = path.join(SITE, 'dist-ssr', 'entry-server.js');

/** The folder in `dist/` of the content page shell and the AI video maker page's template, which no address serves. */
const SHELL = path.join(DIST, 'site');

/** The picture a link preview shows, as `src/site/head.ts` names it. */
const SOCIAL_IMAGE = path.join(DIST, 'media', 'hero.webp');

/** The one file of Vite's the step writes over: the landing page, which it fills. */
const FILLED = 'index.html';

/**
 * The files that would replace one Vite wrote.
 *
 * @param files The files the bundle returned.
 * @returns Their paths, relative to `dist/`.
 */
function collisions(files: readonly SiteFile[]): string[] {
  return files
    .map((file) => file.path)
    .filter((relative) => relative !== FILLED && existsSync(path.join(DIST, relative)));
}

/**
 * Writes a file under `dist/`, refusing a path that leaves it.
 *
 * @param file The file.
 * @throws {Error} When the path is not under `dist/`.
 */
async function write(file: SiteFile): Promise<void> {
  const target = path.resolve(DIST, file.path);
  if (!target.startsWith(`${DIST}${path.sep}`)) {
    throw new Error(`${file.path} is not under dist/.`);
  }
  await mkdir(path.dirname(target), { recursive: true });
  await writeFile(target, file.content);
}

/**
 * Renders the site and writes it.
 *
 * @returns Whether the site was written; `false` after the reasons it was not are printed.
 */
async function prerender(): Promise<boolean> {
  // The shell is removed once the pages are written, so a second run, or one before `vite build`, stops here.
  const missing = [BUNDLE, path.join(SHELL, 'index.html'), path.join(SHELL, 'video.html')].filter((file) => !existsSync(file));
  if (missing.length > 0) {
    const names = missing.map((file) => path.relative(SITE, file)).join(' and ');
    console.error(`${names} not found: the step runs after vite build and vite build --ssr, as npm run build runs it.`);
    return false;
  }
  const bundle: unknown = await import(pathToFileURL(BUNDLE).href);
  if (!isSiteBundle(bundle)) {
    console.error(`${path.relative(SITE, BUNDLE)} does not export buildSite and devDocument.`);
    return false;
  }
  const result = bundle.buildSite({
    env: process.env,
    landingTemplate: await readFile(path.join(DIST, 'index.html'), 'utf8'),
    pageTemplate: await readFile(path.join(SHELL, 'index.html'), 'utf8'),
    videoTemplate: await readFile(path.join(SHELL, 'video.html'), 'utf8'),
    socialImage: existsSync(SOCIAL_IMAGE),
    year: new Date().getFullYear(),
  });
  for (const warning of result.warnings) {
    console.warn(`warning: ${warning}`);
  }
  const errors = [
    ...result.errors,
    ...collisions(result.files).map((relative) => `${relative} would replace a file the build already wrote.`),
  ];
  if (errors.length > 0) {
    for (const error of errors) {
      console.error(`error: ${error}`);
    }
    console.error(`The site was not prerendered: ${errors.length} error${errors.length === 1 ? '' : 's'}.`);
    return false;
  }
  await Promise.all(result.files.map(write));
  await rm(SHELL, { recursive: true, force: true });
  const pages = result.files.filter((file) => file.path.endsWith('.html')).length;
  console.log(`Prerendered ${pages} pages and ${result.files.length - pages} files under ${result.origin}.`);
  return true;
}

if (!(await prerender())) {
  process.exitCode = 1;
}
