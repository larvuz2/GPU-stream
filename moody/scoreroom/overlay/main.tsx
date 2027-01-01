/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The program's page of the Score Room, in place of the static build's own entry.
 *
 * The isolation of this opening (`isolate.ts`) has to be in place before any of the program's
 * modules run, since some read the browser's storage as they load; so the program is imported
 * after it, dynamically, which keeps the order whatever the bundler splits into shared chunks.
 * The page's files (`files.ts`) go in between, for the same reason.
 * @module
 */
import './isolate';

void import('./files').then(() => import('./start'));
