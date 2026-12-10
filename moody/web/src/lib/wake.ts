/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Wakes a control plane that scaled to nothing, from the site's prompt boxes.
 *
 * A prompt box taking the focus calls this once a page, so that the reply to what is typed there
 * (`studio/GuestStudio.tsx`) does not wait on the control plane starting. It reads the health
 * check, which needs no sign-in and writes nothing, and ignores the answer. It is a module of its
 * own so that the landing pages carry none of the studio's client for it.
 * @module
 */
import { apiUrl } from './env';

/** Whether this page has woken the control plane already. */
let woken = false;

/** Reads the control plane's health once a page, to start it. */
export function wakeControlPlane(): void {
  if (woken || apiUrl === null) {
    return;
  }
  woken = true;
  void fetch(`${apiUrl}/v1/health`, { headers: { Accept: 'application/json' } }).catch(() => undefined);
}
