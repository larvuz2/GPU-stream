/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Draws the program: the live page with no server behind it, an empty library, and the look of
 * `moody.css` over the static build's own stylesheet.
 * @module
 */
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import Live from '@/pages/live/index';

import './moody.css';

const root = document.getElementById('app');
if (root === null) {
  throw new Error('the page has no #app to draw on');
}
createRoot(root).render(
  <StrictMode>
    <Live samples={[]} />
  </StrictMode>,
);
