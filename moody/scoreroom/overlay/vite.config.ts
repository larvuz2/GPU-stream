/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The build of the Score Room's program, run from the folder `build.ts` puts this overlay in, one
 * folder inside the pinned checkout.
 *
 * It is the upstream static build (`vite.standalone.config.ts`) with one page, aliases that put the
 * Score Room's own modules where the program's doors, files, and MP3 writer were, the program's
 * name changed wherever its source says it, and nothing inlined: the site's content policy refuses
 * `data:` fonts, WebAssembly, and workers, so every asset is a file of its own.
 * @module
 */
import { writeFileSync } from 'node:fs';
import { relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig, type Plugin } from 'vite';

import { liveMixRef } from '../vite.live-mix-ref';
import { SAID } from './said';

/** A path in the checkout, from this folder. */
const path = (relative: string): string => fileURLToPath(new URL(relative, import.meta.url));

/** The program's own source as the Score Room says it: its name, and the help that speaks of what is not here. */
function rename(): Plugin {
  return {
    name: 'score-room-words',
    enforce: 'pre',
    transform(code, id) {
      const file = id.split('/app/frontend/')[1];
      if (file === undefined) {
        return null;
      }
      let said = code;
      for (const [from, to] of SAID[file] ?? []) {
        if (!said.includes(from)) {
          this.error(`${file} no longer says "${from}": see moody/scoreroom/overlay/said.ts`);
        }
        said = said.replace(from, () => to);
      }
      said = said
        .replace(/\b([Aa])n Ambient Town\b/g, '$1 Score Room')
        .replace(/Ambient Town/g, 'Score Room')
        .replace(/ambient-town-\$\{/g, 'score-room-${');
      return said === code ? null : { code: said, map: null };
    },
  };
}

/** The folders of the packages any module was loaded from, the workers' included, written for the notices. */
function record(folders: Set<string>): Plugin {
  return {
    name: 'score-room-bundled',
    load(id) {
      const found = /^(.*\/node_modules\/(?:@[^/]+\/)?[^/]+)\//.exec(id.replace(/^\0/, ''));
      if (found?.[1] !== undefined) {
        folders.add(relative(fileURLToPath(new URL('..', import.meta.url)), found[1]));
      }
      return null;
    },
    closeBundle() {
      const out = process.env.SCORE_ROOM_BUNDLED;
      if (out !== undefined) {
        writeFileSync(out, JSON.stringify([...folders].sort()));
      }
    },
  };
}

const bundled = new Set<string>();

export default defineConfig({
  root: path('.'),
  base: './',
  // What kept renders are stamped with (render-stamp.ts).
  define: {
    __LIVE_MIX_REF__: JSON.stringify(liveMixRef()),
    __SCORE_ROOM_VERSION__: JSON.stringify(process.env.SCORE_ROOM_VERSION),
  },
  plugins: [rename(), record(bundled), tailwindcss(), react()],
  resolve: {
    alias: [
      { find: '@inertiajs/react', replacement: path('../standalone/inertia-stub.tsx') },
      { find: '@/agent/webmcp', replacement: path('./bridge.ts') },
      { find: /^\.\/use-local-folders$/, replacement: path('./local-folders-tap.ts') },
      { find: /^\.\/export-job$/, replacement: path('./export-job-tap.ts') },
      { find: '@/audio/mp3', replacement: path('./no-mp3.ts') },
      { find: /^(@\/agent|\.\.)\/coverage$/, replacement: path('./coverage-here.ts') },
      { find: /^\.\/use-palette-commands$/, replacement: path('./palette-commands-tap.ts') },
      { find: '@', replacement: path('../app/frontend') },
      { find: '~', replacement: path('../app/frontend') },
    ],
  },
  optimizeDeps: { exclude: ['@kieranklaassen/live-mix'] },
  build: {
    outDir: path('./dist'),
    emptyOutDir: true,
    target: 'es2022',
    assetsInlineLimit: 0,
    sourcemap: false,
    reportCompressedSize: false,
  },
  worker: { format: 'es', plugins: () => [rename(), record(bundled)] },
  // The dependencies are installed beside the checkout, or linked into it.
  server: { fs: { allow: ['..'] } },
});
