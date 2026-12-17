/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Entry point of the AI video maker page (`site/video.html`): hydrates {@link VideoLanding} under
 * `#root` from the markup the build wrote (`site/mount.tsx`), and remembers how the visitor arrived
 * where nothing is remembered yet (`lib/arrival.ts`).
 * @module
 */
import '../styles.css';
import './video-landing.css';
import { rememberArrival } from '../lib/arrival';
import { mount } from '../site/mount';
import { VideoLanding } from './VideoLanding';

mount((site) => <VideoLanding site={site} />);
rememberArrival();
