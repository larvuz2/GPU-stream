/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Entry point of the studio (`/app/`): decides who may see it, then mounts {@link Studio}.
 *
 * A signed-in visitor gets the studio over the HTTP control plane, authenticated by their Supabase
 * token on every request. A signed-out one is sent to the landing page's sign-in dialog; so is
 * anyone on a build with no Supabase project, where nobody can be signed in. Supabase picks up a
 * sign-in that a provider or an email link just returned in this page's URL before the session is
 * read, so arriving from either lands here signed in. A link into the studio that starts a project
 * (`deeplink.ts`) is kept across that sign-in.
 *
 * Reading the session can take a while: after an hour away its token has expired and is
 * refreshed over the network first. So the page does not wait on it to draw. Where this browser
 * kept the last known screen of an account (`lastKnown.ts`) and holds a session of that same
 * account, which is read from storage before anything loads, the studio opens on it at once, over
 * a client that reads the token as each request goes out, so its reads wait on the refresh by
 * themselves while the control plane's health, which needs no token, goes out at once and wakes a
 * control plane that scaled to nothing. The session, read behind it, decides what stays: none
 * forgets that screen and goes to sign in, another account's forgets it and opens the studio
 * afresh, and the same account's keeps the studio as it is. With no last known screen, or one of
 * an account whose session the browser does not hold, which is forgotten unread, the studio's
 * frame stands in, as shapes, until the session is read ({@link StudioShell}).
 *
 * A session whose refresh got no answer from the auth server is not a signed-out one: the library
 * keeps it to refresh later. So the page keeps what it shows, and its store, and reads the session
 * again every {@link SESSION_RETRY_MS} until it is signed in or signed out; the studio's requests
 * meanwhile fail as requests that got no answer (`lib/api.ts`), so after such a wait the studio
 * opens anew, which reads again what it reads only once. Signing out, here or in another
 * tab, forgets the last known screen, and so does another account signing in in another tab,
 * which reloads the page onto that account.
 *
 * `?demo` is the one other way in: it mounts the studio over fixtures (`studio/demo.ts`), never
 * over the HTTP client, so it shows nothing of an account and needs none. `?demo=offline` shows a
 * server with no integrations configured, `?demo=empty` an account with no projects,
 * `?demo=legacy` a control plane from before the studio, `?demo=movie` a new film played from
 * its first message: the agent thinking, asking, handing work to subagents, and asking before it
 * starts an engine, `?demo=limit` that film further on, where a long job has stopped at the
 * spend the account allows a turn, `?demo=uninvited` an account outside the invite list of a
 * deployment open by invitation, and `?demo=still-there` and `?demo=time-limit` the film's
 * machine about to stop unused or to restart at its limit, which the Screen says in a quiet line;
 * `?demo=web-live`, `?demo=web-updating`, `?demo=web-publishing`, and `?demo=web-failed` open the
 * Unreal game's Share in each state of its link, `?demo=webhook-only` a server that connects
 * Discord by a pasted webhook alone, `?demo=sign-in-unfinished` a hosted network's sign-in page that
 * nobody finishes, and `?demo=reconnect` an Instagram account its network stopped taking posts from.
 *
 * GitHub's callback returns here with `?github=` and what happened (`connected`, `installed` for
 * the GitHub App installed on more repositories, `requested` for an installation an organization's
 * owners were asked for, or `failed`), the Epic connection's with `?epic=connected` or
 * `?epic=failed`, Discord's with `?social=connected&social_id=` and the social it made, or
 * `?social=failed`, and a hosted sign-in page's (Instagram, TikTok, YouTube, X) with
 * `?social=returned&network=` and the network; each is read once and dropped from the address. The
 * demo takes those returns too, holding the social Discord's names and connecting an account of the
 * network a hosted page's names, so each round trip can be shown without the network.
 * @module
 */
import { StrictMode, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import '../styles.css';
import './studio.css';
import { createControlPlane, isHostedNetwork, type ControlPlane } from '../lib/api';
import { apiUrl } from '../lib/env';
import type { Session as AuthSession } from '@supabase/supabase-js';
import {
  accessToken,
  currentSession,
  loadSupabase,
  SIGN_IN_PATH,
  SignInUnreachable,
  storedSessionUser,
} from '../lib/supabase';
import { clearDraftFromAddress, draftFromAddress, keepDraft, takeKeptDraft } from './deeplink';
import type { EpicReturn, GitHubReturn } from './EnvironmentPanel';
import type { SocialReturn } from './SocialsPanel';
import {
  forgetLastKnown,
  holdLastKnown,
  readLastKnown,
  stopKeepingLastKnown,
  type LastKnown,
  type Owner,
} from './lastKnown';
import { Studio, StudioShell } from './Studio';
import {
  EPIC_RESULT_PARAMETER,
  GITHUB_RESULT_PARAMETER,
  PROJECT_PARAMETER,
  SOCIAL_ID_PARAMETER,
  SOCIAL_NETWORK_PARAMETER,
  SOCIAL_RESULT_PARAMETER,
} from './useAccount';

/** The query parameter that asks for the demo. */
const DEMO_PARAMETER = 'demo';

/** How long to wait before reading the session again, while the auth server does not answer. */
const SESSION_RETRY_MS = 5_000;

/**
 * Reads, and drops from the address, one query parameter a callback reported its outcome in.
 *
 * @param parameters The page's query parameters.
 * @param name The parameter.
 * @returns Its value, or `null` when the page was not opened by that callback.
 */
function takeReturn(parameters: URLSearchParams, name: string): string | null {
  const value = parameters.get(name);
  if (value === null) {
    return null;
  }
  const address = new URL(window.location.href);
  address.searchParams.delete(name);
  window.history.replaceState(null, '', address);
  return value;
}

/**
 * Reads, and drops from the address, the outcome of a return from GitHub.
 *
 * @param parameters The page's query parameters.
 * @returns The outcome, or `null` when the page was not opened by GitHub's callback.
 */
function takeGitHubReturn(parameters: URLSearchParams): GitHubReturn {
  const value = takeReturn(parameters, GITHUB_RESULT_PARAMETER);
  if (value === null) {
    return null;
  }
  return value === 'connected' || value === 'installed' || value === 'requested' ? value : 'failed';
}

/**
 * Reads, and drops from the address, the outcome of a return from connecting Epic.
 *
 * @param parameters The page's query parameters.
 * @returns The outcome, or `null` when the page was not opened by that callback.
 */
function takeEpicReturn(parameters: URLSearchParams): EpicReturn {
  const value = takeReturn(parameters, EPIC_RESULT_PARAMETER);
  if (value === null) {
    return null;
  }
  return value === 'connected' ? 'connected' : 'failed';
}

/**
 * Reads, and drops from the address, the outcome of a return from Discord's page or a hosted
 * sign-in page.
 *
 * @param parameters The page's query parameters.
 * @returns The outcome, or `null` when the page was not opened by either. A return that says it
 *   connected but names no social is taken as a failure, since there is nothing to show; a return
 *   from a hosted sign-in page says only which network it came back from, what was connected
 *   there being the control plane's to read, and one naming a network this page does not connect
 *   that way is not taken.
 */
function takeSocialReturn(parameters: URLSearchParams): SocialReturn {
  const value = takeReturn(parameters, SOCIAL_RESULT_PARAMETER);
  const id = takeReturn(parameters, SOCIAL_ID_PARAMETER);
  const network = takeReturn(parameters, SOCIAL_NETWORK_PARAMETER);
  if (value === null) {
    return null;
  }
  if (value === 'returned') {
    return isHostedNetwork(network) ? { outcome: 'returned', network } : null;
  }
  return value === 'connected' && id !== null && id !== '' ? { outcome: 'connected', id } : { outcome: 'failed' };
}

/**
 * Signs the person out, forgetting the last known screen first so that nothing this page writes
 * afterwards brings it back, and leaves for the landing page.
 *
 * Signing out everywhere needs the auth server. Where it does not answer, this browser's session
 * is dropped all the same, so that leaving never depends on the network.
 */
function signOut(): void {
  stopKeepingLastKnown();
  void loadSupabase()
    ?.then(async (supabase) => {
      const { error } = await supabase.auth.signOut();
      if (error !== null) {
        await supabase.auth.signOut({ scope: 'local' });
      }
    })
    .finally(() => {
      window.location.replace('/');
    });
}

/**
 * Reads the session, reading it again for as long as the auth server does not answer its refresh.
 *
 * @returns The session, or `null` when nobody is signed in or the session could not be read for
 *   any other reason, which leads to the sign-in; and whether the auth server was waited for, when
 *   what a studio already open asked of the control plane meanwhile went unanswered.
 */
async function settledSession(): Promise<{ session: AuthSession | null; waited: boolean }> {
  for (let waited = false; ; waited = true) {
    try {
      return { session: await currentSession(), waited };
    } catch (failure) {
      if (!(failure instanceof SignInUnreachable)) {
        return { session: null, waited };
      }
    }
    await new Promise((resolve) => window.setTimeout(resolve, SESSION_RETRY_MS));
  }
}

/**
 * Works out what this visit shows, and shows it.
 *
 * @param show Puts a page on screen in place of what is there.
 */
async function boot(show: (page: ReactNode) => void): Promise<void> {
  const parameters = new URLSearchParams(window.location.search);
  const linked = draftFromAddress(parameters);

  if (parameters.has(DEMO_PARAMETER)) {
    const [{ createDemoControlPlane, DEMO_EMAIL }, { DemoScreen }] = await Promise.all([
      import('./demo'),
      import('./DemoScreen'),
    ]);
    const socialReturned = takeSocialReturn(parameters);
    show(
      <Studio
        client={createDemoControlPlane(parameters.get(DEMO_PARAMETER), socialReturned, parameters.get(PROJECT_PARAMETER))}
        email={DEMO_EMAIL}
        demo
        draft={linked}
        onDraftDone={clearDraftFromAddress}
        githubReturned={takeGitHubReturn(parameters)}
        epicReturned={takeEpicReturn(parameters)}
        socialReturned={socialReturned}
        standIn={DemoScreen}
        onSignOut={() => {
          window.location.assign('/');
        }}
      />,
    );
    return;
  }

  const kept = takeKeptDraft();
  const githubReturned = takeGitHubReturn(parameters);
  const epicReturned = takeEpicReturn(parameters);
  const socialReturned = takeSocialReturn(parameters);
  /**
   * The studio of an account.
   *
   * @param owner The account.
   * @param restored What the last visit left of it, or `null` to open afresh.
   * @param client The control plane, which the logs of `restored` are held for.
   * @param again Whether to open it anew in place of the one already open, which reads the account again.
   * @returns The studio.
   */
  const studio = (owner: Owner, restored: LastKnown | null, client: ControlPlane | null, again = false): ReactNode => (
    <Studio
      key={again ? `${owner.id}:again` : owner.id}
      client={client}
      email={owner.email}
      demo={false}
      draft={linked ?? kept}
      onDraftDone={clearDraftFromAddress}
      githubReturned={githubReturned}
      epicReturned={epicReturned}
      socialReturned={socialReturned}
      onSignOut={signOut}
      keeping={client === null ? undefined : { owner, restored }}
    />
  );

  let known = apiUrl === null ? null : readLastKnown();
  if (known !== null && storedSessionUser() !== known.owner.id) {
    // No session of that account is kept here: whoever is at this browser now is not shown its screen.
    forgetLastKnown();
    known = null;
  }
  const early = known === null ? null : connect();
  if (known !== null && early !== null) {
    holdLastKnown(early, known);
    show(studio(known.owner, known, early));
  } else {
    show(<StudioShell />);
  }

  const { session, waited } = await settledSession();
  const supabase = await loadSupabase()?.catch(() => null);
  if (session === null || supabase === null || supabase === undefined) {
    stopKeepingLastKnown();
    const draft = linked ?? kept;
    if (draft !== null) {
      keepDraft(draft);
    }
    window.location.replace(SIGN_IN_PATH);
    return;
  }
  const owner: Owner = { id: session.user.id, email: session.user.email ?? '' };
  supabase.auth.onAuthStateChange((event, changed) => {
    if (event === 'SIGNED_OUT') {
      // Signing out, here or in another tab, leaves nothing to show.
      stopKeepingLastKnown();
      window.location.replace('/');
    } else if (changed !== null && changed.user.id !== owner.id) {
      // Another account signed in in another tab: this page opens again as that account.
      stopKeepingLastKnown();
      window.location.reload();
    }
  });
  if (known !== null && early !== null && known.owner.id === owner.id) {
    // The same account: the studio already open stays, with the email address the session has.
    // One whose reads went unanswered while the auth server was waited for opens anew, since what
    // it reads once (the account, its connections, the agent's offer) is not read again otherwise.
    show(studio(owner, known, early, waited));
    return;
  }
  if (known !== null) {
    forgetLastKnown();
  }
  show(studio(owner, null, connect()));
}

/**
 * Builds the HTTP client of the control plane, which reads the session's token as each request
 * goes out.
 *
 * @returns The client, or `null` on a build with no API address.
 */
function connect(): ControlPlane | null {
  return apiUrl === null ? null : createControlPlane(apiUrl, accessToken);
}

const root = document.getElementById('root');
if (root !== null) {
  const view = createRoot(root);
  void boot((page) => {
    view.render(<StrictMode>{page}</StrictMode>);
  });
}
