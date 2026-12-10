/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Cloudflare Turnstile, the check a signed-out visitor passes before the control plane writes them
 * a first reply (`lib/guest.ts`).
 *
 * The script is Cloudflare's and is loaded only on that path, the first time a token is asked for,
 * so no other page of the site fetches it; the site's content policy lets it in from
 * `challenges.cloudflare.com` alone (`netlify.toml`). The widget is rendered into an element of its
 * own, out of the page's flow, as the site's Turnstile is configured to be invisible: a visitor who
 * has to act on it, which Cloudflare decides, sees it appear there and nowhere else. Each token is
 * used once, so the widget is removed once it has given one.
 *
 * The site key is the build's (`VITE_TURNSTILE_SITE_KEY`, {@link turnstileSiteKey}) where it names
 * one, else the one the control plane's health publishes beside its secret ({@link siteKeyFor}).
 * With neither, or a script that does not load or a check that does not pass in
 * {@link TOKEN_TIMEOUT_MS}, no token comes, and the visitor signs in before any reply is written.
 * @module
 */
import { turnstileSiteKey } from './env';

/**
 * The site key a check runs with.
 *
 * @param published The key the control plane's health publishes, or the empty string for none.
 * @returns The build's key where it has one, else the published one, or `null` for neither.
 */
export function siteKeyFor(published: string): string | null {
  return turnstileSiteKey ?? (published.trim() === '' ? null : published.trim());
}

/** Turnstile's script, loaded with its explicit rendering so that nothing renders by itself. */
const SCRIPT_URL = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';

/** How long a check may take before the visitor is asked to sign in first instead. */
const TOKEN_TIMEOUT_MS = 12_000;

/** The script, once something has asked for it. */
let script: Promise<TurnstileApi> | null = null;

/**
 * Loads Turnstile's script, once.
 *
 * @returns Its interface.
 * @throws Error Where the script could not be loaded.
 */
function loadScript(): Promise<TurnstileApi> {
  script ??= new Promise<TurnstileApi>((resolve, reject) => {
    const element = document.createElement('script');
    element.src = SCRIPT_URL;
    element.async = true;
    element.addEventListener('load', () => {
      if (window.turnstile === undefined) {
        reject(new Error('Turnstile did not start.'));
      } else {
        resolve(window.turnstile);
      }
    });
    element.addEventListener('error', () => {
      reject(new Error('Turnstile could not be loaded.'));
    });
    document.head.append(element);
  }).catch((failure: unknown) => {
    // A later ask tries the script again rather than failing at once.
    script = null;
    throw failure;
  });
  return script;
}

/**
 * Runs the check and returns its token.
 *
 * @param sitekey The site key ({@link siteKeyFor}).
 * @returns The token, or `null` where the script did not load or the check did not pass in time.
 */
export async function turnstileToken(sitekey: string): Promise<string | null> {
  let api: TurnstileApi;
  try {
    api = await loadScript();
  } catch {
    return null;
  }
  const holder = document.createElement('div');
  holder.className = 'turnstile-holder';
  document.body.append(holder);
  return new Promise<string | null>((resolve) => {
    let widget: string | undefined;
    const finish = (token: string | null): void => {
      window.clearTimeout(timer);
      if (widget !== undefined) {
        api.remove(widget);
      }
      holder.remove();
      resolve(token);
    };
    const timer = window.setTimeout(() => {
      finish(null);
    }, TOKEN_TIMEOUT_MS);
    try {
      widget = api.render(holder, {
        sitekey,
        appearance: 'interaction-only',
        callback: (token) => {
          finish(token);
        },
        'error-callback': () => {
          finish(null);
        },
        'timeout-callback': () => {
          finish(null);
        },
      });
    } catch {
      finish(null);
    }
  });
}
