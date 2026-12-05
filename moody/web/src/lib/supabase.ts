/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Supabase client, loaded on demand.
 *
 * The library is a dynamic import, so it is a chunk of its own that the landing page fetches after
 * its first paint rather than a part of what a visitor waits for. One client serves a page: it
 * keeps the session in `localStorage`, refreshes the access token, and picks a session up from the
 * URL a provider or an email link returns to. The implicit flow is kept over PKCE because a
 * confirmation or magic link is often opened on another device than the one that asked for it,
 * where a PKCE verifier would not exist.
 *
 * The session is kept under the key the library would choose itself ({@link SESSION_STORAGE_KEY}),
 * named here so that it does not move and so that the studio can see whose session the browser
 * holds before the library has loaded ({@link storedSessionUser}). Reading the session tells a
 * visitor who is signed out from one whose session could not be refreshed because the auth server
 * did not answer ({@link SignInUnreachable}): the library keeps such a session to refresh later,
 * so the person is still signed in, and a network that drops for a moment must not send them to
 * the sign-in.
 * @module
 */
import type * as SupabaseLibrary from '@supabase/supabase-js';
import type { Session as AuthSession, SupabaseClient } from '@supabase/supabase-js';
import { supabaseConfig, type SupabaseConfig } from './env';
import { isNumber, isRecord, isString } from './narrow';

/** Where a signed-in user lands, and where the providers and email links return to. */
export const DASHBOARD_PATH = '/app/';

/** The landing page address that opens the sign-in dialog, where a signed-out visitor is sent. */
export const SIGN_IN_PATH = '/#signin';

/**
 * The `localStorage` key the session is kept under, or `null` where no project is configured or
 * its address cannot be read, when the library is left to refuse it.
 *
 * It is the key the library would derive itself, `sb-` and the first label of the project's host
 * and `-auth-token`, so sessions kept before it was named here are found under it.
 */
export const SESSION_STORAGE_KEY: string | null = sessionStorageKey(supabaseConfig);

/**
 * Derives the key the session is kept under.
 *
 * @param config The Supabase project, or `null` for none.
 * @returns The key, or `null` where there is no project or its address cannot be read.
 */
function sessionStorageKey(config: SupabaseConfig | null): string | null {
  if (config === null) {
    return null;
  }
  try {
    return `sb-${new URL(config.url.trim()).hostname.split('.')[0]}-auth-token`;
  } catch {
    return null;
  }
}

/** The library, once something has asked for it. */
let library: Promise<typeof SupabaseLibrary> | null = null;

/** The page's one client, once something has asked for it. */
let client: Promise<SupabaseClient> | null = null;

/**
 * Returns the page's Supabase client, creating it on first use.
 *
 * @returns A promise of the client, or `null` when no Supabase project is configured.
 */
export function loadSupabase(): Promise<SupabaseClient> | null {
  if (supabaseConfig === null) {
    return null;
  }
  const { url, publishableKey } = supabaseConfig;
  library ??= import('@supabase/supabase-js');
  client ??= library.then(({ createClient }) =>
    createClient(url, publishableKey, SESSION_STORAGE_KEY === null ? {} : { auth: { storageKey: SESSION_STORAGE_KEY } }),
  );
  return client;
}

/** The session could not be read because the auth server did not answer a refresh of it. */
export class SignInUnreachable extends Error {
  /** Names the failure. */
  constructor() {
    super('Could not reach the sign-in service.');
    this.name = 'SignInUnreachable';
  }
}

/**
 * Reads the current session, completing a sign-in the URL carries first.
 *
 * @returns The session, or `null` when nobody is signed in or no project is configured.
 * @throws SignInUnreachable Where the session's token has expired and the auth server could not be
 *   reached to refresh it; the session stays kept, so a later read can still refresh it.
 */
export async function currentSession(): Promise<AuthSession | null> {
  const supabase = await loadSupabase();
  if (supabase === null || library === null) {
    return null;
  }
  const [{ data, error }, { isAuthRetryableFetchError }] = await Promise.all([supabase.auth.getSession(), library]);
  if (data.session === null && isAuthRetryableFetchError(error)) {
    throw new SignInUnreachable();
  }
  return data.session;
}

/**
 * Reads the identifier of the user whose session this browser keeps, without loading the library.
 *
 * It reads what the library stored and says nothing of whether the session is still good. Anything
 * not of the shape the library stores, and storage that is refused, reads as no session.
 *
 * @returns The user's identifier, or `null` where no session is kept or it cannot be read.
 */
export function storedSessionUser(): string | null {
  if (SESSION_STORAGE_KEY === null) {
    return null;
  }
  try {
    const raw = window.localStorage.getItem(SESSION_STORAGE_KEY);
    const stored: unknown = raw === null ? null : JSON.parse(raw);
    if (
      !isRecord(stored) ||
      !isString(stored.access_token) ||
      !isString(stored.refresh_token) ||
      !isNumber(stored.expires_at) ||
      !isRecord(stored.user) ||
      !isString(stored.user.id)
    ) {
      return null;
    }
    return stored.user.id;
  } catch {
    return null;
  }
}

/**
 * Reads the access token the control plane authenticates a request with.
 *
 * @returns The token, or `null` when nobody is signed in.
 * @throws SignInUnreachable Where the auth server could not be reached to refresh the session.
 */
export async function accessToken(): Promise<string | null> {
  return (await currentSession())?.access_token ?? null;
}

/**
 * The absolute address of the dashboard, for a provider or an email link to return to.
 *
 * @returns The dashboard's URL on this origin.
 */
export function dashboardUrl(): string {
  return new URL(DASHBOARD_PATH, window.location.origin).href;
}

/** The ways to sign in the dialog can offer, each on where the Supabase project has it turned on. */
export interface SignInWays {
  /** Google's sign-in. */
  google: boolean;
  /** GitHub's sign-in. */
  github: boolean;
  /** An email with a password, or a magic link sent to it. */
  email: boolean;
}

/** Every way on, which is what the dialog offers where the project's own answer could not be read. */
const EVERY_WAY: SignInWays = { google: true, github: true, email: true };

/** The page's one read of the ways that are on, once something has asked for it. */
let ways: Promise<SignInWays> | null = null;

/**
 * Asks the project's auth server which ways to sign in are on.
 *
 * @param config The Supabase project.
 * @returns The ways that are on, or every way where the server did not say.
 */
async function readSignInWays(config: SupabaseConfig): Promise<SignInWays> {
  try {
    const response = await fetch(`${config.url.replace(/\/+$/, '')}/auth/v1/settings`, {
      headers: { apikey: config.publishableKey },
    });
    const body: unknown = response.ok ? await response.json() : null;
    const external = isRecord(body) ? body.external : null;
    if (!isRecord(external)) {
      return EVERY_WAY;
    }
    return { google: external.google === true, github: external.github === true, email: external.email === true };
  } catch {
    return EVERY_WAY;
  }
}

/**
 * Reads which ways to sign in the Supabase project has turned on.
 *
 * The auth server publishes its settings to the publishable key, the providers that are on among
 * them, so what its operator switches on in the project's dashboard is what the dialog offers:
 * a project with Google alone shows one button, and none is listed here to be kept in step. A
 * button for a provider that is off would otherwise send the visitor to the auth server's raw
 * refusal. One read serves the page. Where the settings cannot be read, every way is offered and
 * the auth server refuses the ones it has off.
 *
 * @returns The ways that are on.
 */
export function signInWays(): Promise<SignInWays> {
  if (supabaseConfig === null) {
    return Promise.resolve(EVERY_WAY);
  }
  ways ??= readSignInWays(supabaseConfig);
  return ways;
}
