/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Entry point of every content page and of the 404 page (`site/index.html`): hydrates the page the
 * build wrote from the data written beside it (`mount.tsx`), and remembers how the visitor arrived
 * where nothing is remembered yet (`lib/arrival.ts`).
 *
 * It imports no page's copy: the page's record reaches it in the data block, so the script is the
 * same few kilobytes on every page however many pages the registry holds.
 * @module
 */
import '../styles.css';
import { rememberArrival } from '../lib/arrival';
import { mount } from './mount';
import { SiteApp } from './SiteApp';

mount((site) => <SiteApp site={site} />);
rememberArrival();
