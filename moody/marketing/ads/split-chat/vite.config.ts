/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Builds the ad page. It has no `node_modules` of its own: a bare import from its sources resolves
 * as if the studio (`moody/web`) had written it, so the ad runs the studio's React and components.
 * @module
 */
import path from 'node:path';
import tailwindcss from '../../../web/node_modules/@tailwindcss/vite/dist/index.mjs';
import react from '../../../web/node_modules/@vitejs/plugin-react/dist/index.js';
import type { Plugin } from '../../../web/node_modules/vite/dist/node/index.js';

const root = import.meta.dirname;
const web = path.resolve(root, '../../../web');

/** Resolves the bare imports of this folder's sources from the studio's package. */
function fromStudio(): Plugin {
  return {
    name: 'from-studio',
    enforce: 'pre',
    async resolveId(source, importer, options) {
      if (importer === undefined || !importer.startsWith(root) || source.startsWith('.') || path.isAbsolute(source)) {
        return null;
      }
      return this.resolve(source, path.join(web, 'index.html'), { ...options, skipSelf: true });
    },
  };
}

export default {
  root,
  plugins: [fromStudio(), react(), tailwindcss()],
  resolve: { dedupe: ['react', 'react-dom'] },
  build: { target: 'esnext', chunkSizeWarningLimit: 4096 },
  logLevel: 'warn',
};
