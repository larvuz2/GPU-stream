/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Entry point of the operator's admin page (`/admin/`): mounts {@link Admin} over the control
 * plane's admin routes, at the address the studio reads its control plane from (`lib/env.ts`).
 *
 * Nothing on the site links here, and the page and Netlify both tell search engines to keep it out
 * of their indexes. `?demo` mounts it over the demo's figures (`demo.ts`) instead, which reach no
 * control plane, so the page can be looked at with no deployment and no password but the demo's.
 * The two keep their passwords under different keys of the tab's storage, so neither is tried on
 * the other.
 * @module
 */
import { StrictMode, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import '../styles.css';
import './admin.css';
import { apiUrl } from '../lib/env';
import { createAdminClient } from './api';
import { Admin } from './Admin';

/** The query parameter that asks for the demo. */
const DEMO_PARAMETER = 'demo';

/**
 * Works out what this visit shows: the demo, or the page over this build's control plane.
 *
 * @returns The page to mount.
 */
async function resolve(): Promise<ReactNode> {
  if (new URLSearchParams(window.location.search).has(DEMO_PARAMETER)) {
    const { createDemoClient, DEMO_PASSWORD } = await import('./demo');
    return (
      <Admin
        connect={createDemoClient}
        storageKey="moody-admin-demo"
        demo
        hint={`The demo's password is “${DEMO_PASSWORD}”. Its figures are made up.`}
      />
    );
  }
  const base = apiUrl;
  return (
    <Admin
      connect={base === null ? null : (password: string) => createAdminClient(base, password)}
      storageKey="moody-admin"
      demo={false}
    />
  );
}

const root = document.getElementById('root');
if (root !== null) {
  void resolve().then((page) => {
    createRoot(root).render(<StrictMode>{page}</StrictMode>);
  });
}
