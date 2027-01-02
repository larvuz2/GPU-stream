/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Vite configuration of the site: a multi-page app whose public pages are written as complete HTML
 * at build time, beside the studio and the pages only it or a link opens.
 *
 * The public pages are the landing page (`index.html`), the AI video maker page (`site/video.html`,
 * at `/ai-video-maker/`), and the content pages, one per page of the registry
 * (`src/site/registry.ts`) at `/<slug>/`, with the 404 page, all of these written from one shell
 * (`site/index.html`) whose script hydrates whichever page the document carries. A build is
 * three steps (`npm run build`): `vite build` writes the scripts and the two templates into
 * `dist/`; `vite build --ssr` compiles the server bundle (`src/site/entry-server.tsx`) into
 * `dist-ssr/`, which is not published ({@link serverBuild}); and `scripts/prerender.ts` renders each
 * page into its template with its head and data, and writes it, the sitemap, `robots.txt`, and the
 * `llms` files into `dist/`. {@link sitePages} serves the same documents from `vite`, and the
 * written ones from `vite preview` as the host does.
 *
 * Each public page's script is an entry of its own, as is the studio (`app/index.html`), so a
 * visitor to the site downloads none of the studio, and no public page's script carries the
 * registry's copy: a page's own record reaches it in its document (`src/site/data.ts`). Beside them
 * are the pages a share link opens, a shared game's (`play/index.html`) and a public page's
 * (`page/index.html`), which carry none of the studio either, the pages nothing links to (the card gallery, the operator's admin page), and the pages
 * the apps that run in the browser are framed in.
 *
 * Each page a link opens answers every path under its prefix (`/play/`, `/page/`), the last part of
 * which names the link: the host rewrites them to it (`netlify.toml`), and {@link linkPaths} does
 * the same for `vite` and `vite preview`. A build gives each a content policy of its own, narrower
 * than the site's ({@link linkPolicy}).
 *
 * The catalog beside this package (`../catalog.json`) names the product, so the static HTML of the
 * pages that are not prerendered carries a `%BRAND%` token that {@link catalogHtml} fills from it
 * at build time: a rename stays one edit, and the title is in the document before any script runs.
 * @module
 */
import { existsSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import type { IncomingMessage, ServerResponse } from 'node:http';
import path from 'node:path';
import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig, type Plugin, type UserConfig, type ViteDevServer } from 'vite';
import catalog from '../catalog.json' with { type: 'json' };
import { isSiteBundle, type TemplateKind } from './src/site/build.ts';

const root = import.meta.dirname;

/**
 * Fills the brand token of a page's HTML.
 *
 * @returns The Vite plugin.
 */
function catalogHtml(): Plugin {
  return {
    name: 'catalog-html',
    transformIndexHtml: {
      order: 'pre',
      handler: (html) => html.replaceAll('%BRAND%', catalog.brand),
    },
  };
}

/** The server bundle's entry, which `vite build --ssr` compiles and the development server loads. */
const SERVER_ENTRY = 'src/site/entry-server.tsx';

/** Where `vite build --ssr` writes the server bundle, outside what the host publishes. */
const SERVER_OUT_DIR = 'dist-ssr';

/** Each template a public page is written from, relative to this package. */
const TEMPLATES: Readonly<Record<TemplateKind, string>> = {
  landing: 'index.html',
  page: 'site/index.html',
  video: 'site/video.html',
};

/** The picture a link preview shows, relative to `public/`, as `src/site/head.ts` names it. */
const SOCIAL_IMAGE = 'media/hero.webp';

/**
 * Answers a request of the development server with the public page at its path, rendered by the
 * server bundle into its template as Vite serves it.
 *
 * @param server The development server.
 * @param request The request.
 * @param response Its response.
 * @returns Whether the path was a public page and the response was sent.
 * @throws {Error} When the bundle lacks its exports.
 */
async function servePage(server: ViteDevServer, request: IncomingMessage, response: ServerResponse): Promise<boolean> {
  const url = new URL(request.url ?? '/', 'http://localhost');
  const bundle: unknown = await server.ssrLoadModule(`/${SERVER_ENTRY}`);
  if (!isSiteBundle(bundle)) {
    throw new Error(`${SERVER_ENTRY} does not export buildSite and devDocument.`);
  }
  const answer = await bundle.devDocument({
    env: process.env,
    path: url.pathname,
    socialImage: existsSync(path.join(root, 'public', SOCIAL_IMAGE)),
    year: new Date().getFullYear(),
    template: async (kind) => {
      const file = TEMPLATES[kind];
      return server.transformIndexHtml(`/${file}`, await readFile(path.join(root, file), 'utf8'), request.url);
    },
  });
  if (answer === null) {
    return false;
  }
  if (answer.kind === 'redirect') {
    response.writeHead(301, { Location: `${answer.location}${url.search}` });
  } else {
    response.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    response.write(answer.html);
  }
  response.end();
  return true;
}

/**
 * Answers a request of `vite preview` that no file of the build answers, as the host does: a page's
 * path without its last slash is sent to the page, and anything else gets the 404 page.
 *
 * Vite has already served every file and pointed a page's path at its `index.html` by then, so a
 * request for an `.html` file that exists is left to it.
 *
 * @param dist The build's folder.
 * @param request The request.
 * @param response Its response.
 * @returns Whether the response was sent.
 */
async function answerMissing(dist: string, request: IncomingMessage, response: ServerResponse): Promise<boolean> {
  const url = new URL(request.url ?? '/', 'http://localhost');
  const file = path.resolve(dist, `.${url.pathname}`);
  const notFound = path.join(dist, '404.html');
  if ((file !== dist && !file.startsWith(`${dist}${path.sep}`)) || (url.pathname.endsWith('.html') && existsSync(file)) || !existsSync(notFound)) {
    return false;
  }
  if (!url.pathname.endsWith('/') && existsSync(path.join(file, 'index.html'))) {
    response.writeHead(301, { Location: `${url.pathname}/${url.search}` });
  } else {
    response.writeHead(404, { 'Content-Type': 'text/html; charset=utf-8' });
    response.write(await readFile(notFound));
  }
  response.end();
  return true;
}

/**
 * Serves the public pages from `vite` and `vite preview` as the host serves the build.
 *
 * The development server renders each page on request through the server bundle, as the build does
 * (`src/site/entry-server.tsx`), so an edit to a page or a component shows on reload; the checks
 * the build fails on are left to the build. `vite preview` serves the files the build wrote, with
 * the host's handling of the paths none of them answers ({@link answerMissing}).
 *
 * @returns The Vite plugin.
 */
function sitePages(): Plugin {
  return {
    name: 'site-pages',
    configureServer: (server) => {
      server.middlewares.use((request, response, next) => {
        if (request.method !== 'GET' && request.method !== 'HEAD') {
          next();
          return;
        }
        servePage(server, request, response).then(
          (served) => {
            if (!served) {
              next();
            }
          },
          (error: unknown) => {
            next(error);
          },
        );
      });
    },
    configurePreviewServer: (server) => {
      const dist = path.resolve(server.config.root, server.config.build.outDir);
      // Returned, so it runs after Vite's own file and page handling rather than ahead of it.
      return () => {
        server.middlewares.use((request, response, next) => {
          if (request.method !== 'GET' && request.method !== 'HEAD') {
            next();
            return;
          }
          answerMissing(dist, request, response).then(
            (answered) => {
              if (!answered) {
                next();
              }
            },
            (error: unknown) => {
              next(error);
            },
          );
        });
      };
    },
  };
}

/** Where the pages share links open are served, the link's identifier following: the play page and the public page. */
const LINK_PREFIXES: readonly string[] = ['/play/', '/page/'];

/**
 * Serves each page a link opens for every path under its prefix in development and preview, as the
 * host does.
 *
 * @returns The Vite plugin.
 */
function linkPaths(): Plugin {
  /**
   * Points a request for a link's address at its page.
   *
   * @param request The request, whose `url` is rewritten in place.
   * @param request.url Its path and query.
   */
  const rewrite = (request: { url?: string | undefined }): void => {
    const url = request.url ?? '';
    const path = url.split('?')[0] ?? '';
    const prefix = LINK_PREFIXES.find((one) => path.startsWith(one) && path !== one && !path.includes('.'));
    if (prefix !== undefined) {
      request.url = `${prefix}index.html`;
    }
  };
  return {
    name: 'link-paths',
    configureServer: (server) => {
      server.middlewares.use((request, _response, next) => {
        rewrite(request);
        next();
      });
    },
    configurePreviewServer: (server) => {
      server.middlewares.use((request, _response, next) => {
        rewrite(request);
        next();
      });
    },
  };
}

/**
 * The origin of an address a build setting names, for a content policy.
 *
 * @param value The setting's value, as the build's environment gives it.
 * @returns Its origin, or `null` where it is unset, blank, or not an `http(s)` address.
 */
function originOf(value: unknown): string | null {
  const trimmed = typeof value === 'string' ? value.trim() : '';
  if (!URL.canParse(trimmed)) {
    return null;
  }
  const url = new URL(trimmed);
  return url.protocol === 'https:' || url.protocol === 'http:' ? url.origin : null;
}

/**
 * The content policy of a page a link opens, which the built page carries in a `meta` element ahead
 * of everything else in its head.
 *
 * The site's policy (`netlify.toml`) lets every page frame and reach any HTTPS origin, which the
 * studio needs for the machines' screens and which the build's settings cannot narrow there. The
 * play page and the public page need far less: each frames a document of the control plane's (the
 * game's, or a published page's shell), reads one route of the control plane, and downloads what it
 * shows at the storage it is signed at (the Supabase project's), besides its own scripts, style,
 * and, for a game, the game's program from the site. A page enforces every policy it is given, so
 * this one narrows the site's for these pages alone, and a game or a page whose script navigates its
 * frame anywhere else is refused. The origins come from the same build settings the pages' code
 * reads (`src/lib/env.ts`), so the address is written down once. A build without a control plane
 * frames nothing and reaches nothing but the site.
 *
 * Only a build gets it: the development server's own client reaches its socket, which a policy
 * written for the deployed page would refuse.
 *
 * @returns The Vite plugin.
 */
function linkPolicy(): Plugin {
  let api: string | null = null;
  let storage: string | null = null;
  return {
    name: 'link-policy',
    apply: 'build',
    configResolved: (config) => {
      const env: Record<string, unknown> = config.env;
      api = originOf(env.VITE_MOODY_API_URL);
      storage = originOf(env.VITE_SUPABASE_URL);
    },
    transformIndexHtml: (_html, context) => {
      if (!LINK_PREFIXES.some((prefix) => context.path === `${prefix}index.html`)) {
        return [];
      }
      const reached = ["'self'", api, storage].filter((origin) => origin !== null).join(' ');
      const policy = [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline'",
        "img-src 'self'",
        `connect-src ${reached}`,
        `frame-src ${api ?? "'none'"}`,
        "form-action 'none'",
        "base-uri 'none'",
        "object-src 'none'",
      ].join('; ');
      return [{ tag: 'meta', attrs: { 'http-equiv': 'Content-Security-Policy', content: policy }, injectTo: 'head-prepend' }];
    },
  };
}

/** What every build and server shares. */
const shared: UserConfig = {
  // A path that is no page is a 404, not the landing page.
  appType: 'mpa',
  plugins: [catalogHtml(), sitePages(), linkPaths(), linkPolicy(), react(), tailwindcss()],
  // The Three.js game's program is one self-contained classic script the game frame runs inline
  // (`src/games/program.ts`), and a worker entry built as an IIFE is exactly that.
  worker: { format: 'iife' },
  server: {
    // The catalog lives one directory above this package.
    fs: { allow: ['..'] },
  },
  ssr: {
    // Bundled rather than loaded from node_modules, whose entry for Node is the CommonJS build of
    // every icon: the bundle then holds the few the pages draw, as the browser's scripts do.
    noExternal: ['lucide-react'],
  },
};

/**
 * The configuration of `vite build --ssr`, which compiles the server bundle for the prerender step
 * (`scripts/prerender.ts`) to load in Node. It writes nothing the host publishes: its folder is
 * beside `dist/`, and the site's static files, which only the client build copies, stay out of it.
 *
 * @returns The configuration.
 */
function serverBuild(): UserConfig {
  return {
    ...shared,
    build: {
      target: 'node22',
      outDir: SERVER_OUT_DIR,
      emptyOutDir: true,
      copyPublicDir: false,
      rolldownOptions: { input: path.resolve(root, SERVER_ENTRY) },
    },
  };
}

/**
 * The configuration of `vite`, `vite build`, and `vite preview`.
 *
 * @returns The configuration.
 */
function clientBuild(): UserConfig {
  return {
    ...shared,
    build: {
      target: 'es2022',
      rolldownOptions: {
        input: {
          landing: path.resolve(root, TEMPLATES.landing),
          // The shell every content page and the 404 page are written from (`src/site/main.tsx`),
          // which the prerender removes from the build once it has written them.
          site: path.resolve(root, TEMPLATES.page),
          // The AI video maker page's own template (`src/video-landing/main.tsx`), removed with the shell.
          video: path.resolve(root, TEMPLATES.video),
          studio: path.resolve(root, 'app/index.html'),
          // The page a shared game's link opens, for anyone (`src/play/main.ts`).
          play: path.resolve(root, 'play/index.html'),
          // The page a public page's link opens, for anyone (`src/page/main.ts`).
          page: path.resolve(root, 'page/index.html'),
          // The development gallery of the agent's interactive cards, which nothing links to.
          cards: path.resolve(root, 'app/cards/index.html'),
          // The operator's admin page, which nothing links to either (`src/admin/main.tsx`).
          admin: path.resolve(root, 'admin/index.html'),
          // The pages the apps run in when they run in the browser, which the studio frames. Each
          // program is fetched beside its page into public/engines (scripts/engines.ts).
          filmcraft: path.resolve(root, 'engines/filmcraft/index.html'),
          cadcraft: path.resolve(root, 'engines/cadcraft/index.html'),
          vectorcraft: path.resolve(root, 'engines/vectorcraft/index.html'),
          lightcraft: path.resolve(root, 'engines/lightcraft/index.html'),
          // The Score Room's page, which frames its program itself (src/engines/scoreroom/page.ts).
          scoreroom: path.resolve(root, 'engines/scoreroom/index.html'),
        },
        output: {
          // The libraries change far less often than the pages, so each gets a chunk whose hashed
          // name, and so a visitor's cached copy, outlives a release of the site.
          codeSplitting: {
            groups: [
              { name: 'react', test: /node_modules[\\/](react|react-dom|scheduler)[\\/]/ },
              { name: 'supabase', test: /node_modules[\\/]@supabase[\\/]/ },
              // Fetched only when a card shows a 3D model (`src/studio/ui/components/Model.tsx`).
              { name: 'three', test: /node_modules[\\/]three[\\/]/ },
            ],
          },
        },
      },
    },
  };
}

export default defineConfig(({ isSsrBuild }) => (isSsrBuild === true ? serverBuild() : clientBuild()));
