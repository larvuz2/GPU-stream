/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Entry point of the landing page (`/`): hydrates {@link Landing} under `#root` from the markup the
 * build wrote, or renders it where the root is empty, as on the development server
 * (`site/mount.tsx`), and remembers how the visitor arrived where nothing is remembered yet
 * (`lib/arrival.ts`).
 * @module
 */
import '../styles.css';
import { rememberArrival } from '../lib/arrival';
import { mount } from '../site/mount';
import { Landing } from './Landing';

mount((site) => <Landing site={site} />);
rememberArrival();
