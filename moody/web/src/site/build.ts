/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the prerender step and the server bundle hand each other.
 *
 * The bundle (`entry-server.tsx`, built by `vite build --ssr` into `dist-ssr/`) holds everything
 * that knows the site: the registry, the checks, the template, the heads, and the generated files.
 * The step (`scripts/prerender.ts`) is the part that touches the disk: it reads the templates Vite
 * wrote, passes them in with the environment, and writes what comes back into `dist/`. So the step
 * stays a few lines of Node that need no bundler, and every rule of the site is compiled with the
 * site. Neither imports the other: the step loads the bundle at run time and checks it has
 * {@link SiteBundle}'s shape. The development server (`vite.config.ts`) loads the same module
 * through Vite and asks it for one document per request ({@link DevRequest}), so `vite` serves each
 * page as the build writes it.
 *
 * This file is imported by Node as it is, with its types stripped, so it imports nothing at run
 * time: Node cannot resolve an import without its extension.
 * @module
 */
import type { BuildEnv } from './origin';

/** What the step gives the bundle. */
export interface BuildInput {
  /** The build's environment variables, which name the site's origin (`origin.ts`). */
  env: BuildEnv;
  /** The landing page as Vite wrote it (`dist/index.html`). */
  landingTemplate: string;
  /** The content page shell as Vite wrote it (`dist/site/index.html`). */
  pageTemplate: string;
  /** The AI video maker page's template as Vite wrote it (`dist/site/video.html`). */
  videoTemplate: string;
  /** Whether the link previews' picture was delivered with the site (`head.ts`, `SOCIAL_IMAGE`). */
  socialImage: boolean;
  /** The year the build runs in, which every page's copyright line names. */
  year: number;
}

/** A file the step writes. */
export interface SiteFile {
  /** Where, relative to `dist/`, with `/` between its parts. */
  path: string;
  /** Its text. */
  content: string;
}

/** What the bundle gives back. */
export interface BuildResult {
  /** The origin every absolute address was written under. */
  origin: string;
  /** What fails the build; no file is written while there is one. */
  errors: readonly string[];
  /** What the step reports and goes on past. */
  warnings: readonly string[];
  /** The files to write: the pages, the 404 page, the sitemap, `robots.txt`, and the `llms` files. */
  files: readonly SiteFile[];
}


/**
 * Which template a document is written from: the landing page's, the content page shell's, or the
 * AI video maker page's.
 */
export type TemplateKind = 'landing' | 'page' | 'video';

/** What the development server gives the bundle for one request. */
export interface DevRequest {
  /** The server's environment variables, as for a build. */
  env: BuildEnv;
  /** The request's path, without its query. */
  path: string;
  /** Whether the link previews' picture is among the site's static files. */
  socialImage: boolean;
  /** The year the server runs in. */
  year: number;
  /**
   * Reads a template as the development server serves it, its scripts pointed at the sources.
   *
   * @param kind The template.
   * @returns Its HTML.
   */
  template: (kind: TemplateKind) => Promise<string>;
}

/** What the bundle answers a request of the development server with. */
export type DevResponse =
  /** The document at the path. */
  | { kind: 'document'; html: string }
  /** The address the page at the path is served at, which a path without its last slash is sent to. */
  | { kind: 'redirect'; location: string };

/** The server bundle's exports, as the step and the development server use them. */
export interface SiteBundle {
  /**
   * Checks the pages and renders the site.
   *
   * @param input What the step read.
   * @returns The files, or the errors that stopped them.
   */
  buildSite: (input: BuildInput) => BuildResult;
  /**
   * Renders the document at a path for the development server.
   *
   * @param request The request.
   * @returns The document or a redirect, or `null` where the path is no page of the site.
   */
  devDocument: (request: DevRequest) => Promise<DevResponse | null>;
}

/**
 * Whether a loaded module is the server bundle.
 *
 * Only that each export is a function can be checked at run time; that it takes and returns what
 * {@link SiteBundle} says holds because the bundle is compiled from `entry-server.tsx`, whose
 * functions are typed by this file.
 *
 * @param value The module's namespace.
 * @returns `true` where the module has both exports.
 */
export function isSiteBundle(value: unknown): value is SiteBundle {
  return (
    typeof value === 'object' &&
    value !== null &&
    'buildSite' in value &&
    typeof value.buildSite === 'function' &&
    'devDocument' in value &&
    typeof value.devDocument === 'function'
  );
}
