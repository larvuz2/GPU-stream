/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Vite configuration of the site: a two-page app whose landing page (`index.html`) and studio
 * (`app/index.html`) are separate entries, so a visitor to the landing page downloads none of the
 * studio, beside the play page a shared game's link opens (`play/index.html`, which carries none of
 * the studio either), the pages nothing links to (the card gallery, the operator's admin page), and
 * the pages the apps that run in the browser are framed in.
 *
 * The play page answers every path under `/play/`, the last part of which names the game: the
 * host rewrites them to it (`netlify.toml`), and {@link playPaths} does the same for `vite` and
 * `vite preview`. A build gives it a content policy of its own, narrower than the site's
 * ({@link playPolicy}).
 *
 * The catalog beside this package (`../catalog.json`) names the product, so the static HTML of both
 * pages carries `%BRAND%` and `%LIVE_APPS%` tokens that {@link catalogHtml} fills from it at build
 * time: a rename stays one edit, and the title and description are in the document before any
 * script runs.
 * @module
 */
import { existsSync } from 'node:fs';
import path from 'node:path';
import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig, type HtmlTagDescriptor, type Plugin } from 'vite';
import catalog from '../catalog.json' with { type: 'json' };

const root = import.meta.dirname;

/** The art a link preview shows, relative to `public/`. */
const SOCIAL_IMAGE = 'media/hero.webp';

/**
 * The names of the apps a visitor can launch today, as prose ("Blender", "Blender and Godot").
 *
 * @returns The list, or a generic phrase when the catalog has no available app.
 */
function liveAppNames(): string {
  const names = catalog.apps.filter((app) => app.status === 'available').map((app) => app.name);
  return names.length === 0 ? 'creative apps' : new Intl.ListFormat('en-US', { type: 'conjunction' }).format(names);
}

/**
 * The Open Graph tags that need the site's public address.
 *
 * A link preview only takes an absolute image URL, and the address is known only where the host
 * provides it (Netlify exports the site's as `URL`), so a build elsewhere leaves these tags out
 * rather than pointing at a guess.
 *
 * @returns The tags, or none when no address is known or the image was not delivered.
 */
function socialTags(): HtmlTagDescriptor[] {
  const site = process.env.URL;
  if (site === undefined || !site.startsWith('https://') || !existsSync(path.join(root, 'public', SOCIAL_IMAGE))) {
    return [];
  }
  const origin = site.replace(/\/+$/, '');
  return [
    { tag: 'meta', attrs: { property: 'og:url', content: `${origin}/` }, injectTo: 'head' },
    { tag: 'meta', attrs: { property: 'og:image', content: `${origin}/${SOCIAL_IMAGE}` }, injectTo: 'head' },
    { tag: 'meta', attrs: { name: 'twitter:card', content: 'summary_large_image' }, injectTo: 'head' },
  ];
}

/**
 * Fills the catalog tokens of a page's HTML and adds the landing page's social tags.
 *
 * @returns The Vite plugin.
 */
function catalogHtml(): Plugin {
  return {
    name: 'catalog-html',
    transformIndexHtml: {
      order: 'pre',
      handler: (html, context) => ({
        html: html.replaceAll('%BRAND%', catalog.brand).replaceAll('%LIVE_APPS%', liveAppNames()),
        tags: context.path === '/index.html' ? socialTags() : [],
      }),
    },
  };
}

/** Where the play page is served, the share link's identifier following. */
const PLAY_PREFIX = '/play/';

/**
 * Serves the play page for every path under `/play/` in development and preview, as the host does.
 *
 * @returns The Vite plugin.
 */
function playPaths(): Plugin {
  /**
   * Points a request for a game's address at the play page.
   *
   * @param request The request, whose `url` is rewritten in place.
   * @param request.url Its path and query.
   */
  const rewrite = (request: { url?: string | undefined }): void => {
    const url = request.url ?? '';
    const path = url.split('?')[0] ?? '';
    if (path.startsWith(PLAY_PREFIX) && path !== PLAY_PREFIX && !path.includes('.')) {
      request.url = `${PLAY_PREFIX}index.html`;
    }
  };
  return {
    name: 'play-paths',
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
 * The play page's own content policy, which a built page carries in a `meta` element ahead of
 * everything else in its head.
 *
 * The site's policy (`netlify.toml`) lets every page frame and reach any HTTPS origin, which the
 * studio needs for the machines' screens and which the build's settings cannot narrow there. The
 * play page needs far less: it frames the control plane's game document, reads one route of the
 * control plane, and downloads the game's files at the storage they are signed at (the Supabase
 * project's), besides its own scripts, style, and the game's program from the site. A page
 * enforces every policy it is given, so this one narrows the site's for this page alone, and a
 * game whose script navigates its frame anywhere else is refused. The origins come from the same
 * build settings the page's code reads (`src/lib/env.ts`), so the address is written down once.
 * A build without a control plane frames nothing and reaches nothing but the site.
 *
 * Only a build gets it: the development server's own client reaches its socket, which a policy
 * written for the deployed page would refuse.
 *
 * @returns The Vite plugin.
 */
function playPolicy(): Plugin {
  let api: string | null = null;
  let storage: string | null = null;
  return {
    name: 'play-policy',
    apply: 'build',
    configResolved: (config) => {
      const env: Record<string, unknown> = config.env;
      api = originOf(env.VITE_MOODY_API_URL);
      storage = originOf(env.VITE_SUPABASE_URL);
    },
    transformIndexHtml: (_html, context) => {
      if (context.path !== `${PLAY_PREFIX}index.html`) {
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

export default defineConfig({
  // A path that is neither page is a 404, not the landing page.
  appType: 'mpa',
  plugins: [catalogHtml(), playPaths(), playPolicy(), react(), tailwindcss()],
  // The Three.js game's program is one self-contained classic script the game frame runs inline
  // (`src/games/program.ts`), and a worker entry built as an IIFE is exactly that.
  worker: { format: 'iife' },
  server: {
    // The catalog lives one directory above this package.
    fs: { allow: ['..'] },
  },
  build: {
    target: 'es2022',
    rolldownOptions: {
      input: {
        landing: path.resolve(root, 'index.html'),
        studio: path.resolve(root, 'app/index.html'),
        // The page a shared game's link opens, for anyone (`src/play/main.ts`).
        play: path.resolve(root, 'play/index.html'),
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
});
