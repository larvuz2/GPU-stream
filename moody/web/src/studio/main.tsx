/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Entry point of the studio (`/app/`): decides who may see it, then mounts {@link Studio}.
 *
 * A signed-in visitor gets the studio over the HTTP control plane, authenticated by their Supabase
 * token on every request. A signed-out one who arrives with a prompt they typed on the site gets
 * the studio's frame at once, their prompt sent and the agent's first reply written to it before
 * the sign-in dialog comes up over it (`GuestStudio.tsx`); a sign-in completed there, as a
 * password one is, opens the studio in place with what they wrote. A signed-out visitor with
 * nothing typed is sent to the landing page's sign-in dialog. Supabase picks up a sign-in that a
 * provider or an email link just returned in this page's URL before the session is read, so
 * arriving from either lands here signed in. A link into the studio that starts a project
 * (`deeplink.ts`) is kept across that sign-in, with the first reply's key where one was written.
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
 * Before anything else, the page remembers how the visitor arrived where nothing is remembered yet,
 * as every page of the site does (`lib/arrival.ts`), so one who lands here first is counted too.
 *
 * `?demo` is the one other way in: it mounts the studio over fixtures (`studio/demo.ts`), never
 * over the HTTP client, so it shows nothing of an account and needs none. `?demo=offline` shows a
 * server with no integrations configured, `?demo=empty` an account with no projects,
 * `?demo=legacy` a control plane from before the studio, `?demo=movie` a new film played from
 * its first message: the agent thinking, asking, handing work to subagents, and asking before it
 * starts an engine, `?demo=limit` that film further on, where a long job has stopped at the
 * spend the account allows a turn, `?demo=guest` a visitor's first prompt from the site, its reply
 * written before the sign-in and the sign-in completing into the conversation (`?demo=guest-refused`
 * where no reply is written, `&prompt=` for a prompt of one's own, and `&style=` with no prompt for
 * a style from the style library, which opens on the question of what the video is about), `?demo=no-plan` the film
 * with a step that waited on a plan, and `?demo=still-there` and `?demo=time-limit` the film's
 * machine about to stop unused or to restart at its limit, which the Screen says in a quiet line;
 * `?demo=web-live`, `?demo=web-updating`, `?demo=web-publishing`, and `?demo=web-failed` open the
 * Unreal game's Share in each state of its link, `?demo=webhook-only` a server that connects
 * Discord by a pasted webhook alone, `?demo=schedule`, `?demo=schedule-new`,
 * `?demo=schedule-ask`, `?demo=schedule-series`, and `?demo=schedule-empty` the film's scheduled tasks (in full,
 * the form of a new one, the card that asks to activate one, the card that asks to activate eight posts at once,
 * and none), `?demo=sign-in-unfinished` a hosted network's sign-in page that
 * nobody finishes, `?demo=reconnect` an Instagram account its network stopped taking posts from,
 * `?demo=unreal-license` an account that has yet to agree to Epic's license before publishing an Unreal game,
 * `?demo=unreal-templates` a new Unreal game whose agent offers its templates to start from,
 * `?demo=streaming` the film with answers written in snapshots a few times a second, as the agent writes them,
 * `?demo=x-post` the film with an answer that links to a post on X, which shows as the post,
 * `?demo=shapes` the film with a teaser cut as a vertical, a wide, a square, and an ultra-wide video,
 * `?demo=usage` the film on an account with a weekly allowance, used as far as `&usage=` says,
 * `?demo=catalog` a new Three.js game with the ready-made shelf to add pieces from.
 * `?demo=sketch` opens the project a visitor's first reply became as its sketch is revealed, and
 * `?demo=sketch-gone` one whose sketch ends without a picture (`demoSketch.ts`).
 *
 * GitHub's callback returns here with `?github=` and what happened (`connected`, `installed` for
 * the GitHub App installed on more repositories, `requested` for an installation an organization's
 * owners were asked for, or `failed`), the Epic connection's with `?epic=connected` or
 * `?epic=failed`, Discord's with `?social=connected&social_id=` and the social it made, or
 * `?social=failed`, and a hosted sign-in page's (Instagram, TikTok, YouTube, X) with
 * `?social=returned&network=` and the network, and the ads service's hosted page (Meta Ads, Google
 * Ads) with `?ads=returned&platform=` and the platform; each is read once and dropped from the
 * address. The demo takes those returns too, holding the social Discord's names and connecting an
 * account of the network or the platform a hosted page's names, so each round trip can be shown
 * without the network. `?demo=ads` is the film with a Meta Ads and a Google Ads account connected,
 * the Google one needing a new sign-in, `?demo=ads-connect` the film with the connect dialog
 * open on Meta Ads' step as the page opens (`ads-unfinished` where the sign-in is never finished,
 * `ads-refused` where the first check of it fails), `?demo=ads-plan` the film with an ads plan, its
 * figures, and its dashboard (`ads/demoAds.ts` names the scenes for its other states), and `?demo=socials-elsewhere` the film with none of its
 * own and the dialog open on the socials the commercial and the game have.
 * @module
 */
import type { ScheduleView } from './schedule/SchedulePanel';
import { StrictMode, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import '../styles.css';
import './studio.css';
import { createControlPlane, isAdPlatform, isHostedNetwork, type ControlPlane } from '../lib/api';
import { rememberArrival } from '../lib/arrival';
import { apiUrl } from '../lib/env';
import { createGuestService } from '../lib/guest';
import type { Session as AuthSession, SupabaseClient } from '@supabase/supabase-js';
import {
  accessToken,
  currentSession,
  loadSupabase,
  SIGN_IN_PATH,
  SignInUnreachable,
  storedSessionUser,
} from '../lib/supabase';
import {
  clearDraftFromAddress,
  draftFromAddress,
  keepDraft,
  SEND_FIRST,
  takeKeptDraft,
  type ProjectDraft,
} from './deeplink';
import { GuestStudio } from './GuestStudio';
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
  AD_PLATFORM_PARAMETER,
  ADS_RESULT_PARAMETER,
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
 * sign-in page, a social network's or the ads service's.
 *
 * @param parameters The page's query parameters.
 * @returns The outcome, or `null` when the page was not opened by any. A return that says it
 *   connected but names no social is taken as a failure, since there is nothing to show; a return
 *   from a hosted sign-in page says only which network or ad platform it came back from, what was
 *   connected there being the control plane's to read, and one naming a network or a platform this
 *   page does not connect that way is not taken.
 */
function takeSocialReturn(parameters: URLSearchParams): SocialReturn {
  const ads = takeReturn(parameters, ADS_RESULT_PARAMETER);
  const platform = takeReturn(parameters, AD_PLATFORM_PARAMETER);
  if (ads === 'returned' && isAdPlatform(platform)) {
    return { outcome: 'ads', platform };
  }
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
 * Whether a draft was written by a visitor before signing in: a prompt to send, the key of a
 * reply already written to one, or a style chosen in the style library and not yet sent, whose
 * first question (what the video is about) the guest studio asks.
 *
 * @param draft The draft.
 * @returns `true` where the guest studio has something to show.
 */
function wroteFirst(draft: ProjectDraft): boolean {
  return (
    (draft.prompt ?? '').trim() !== '' ||
    (draft.guest !== undefined && draft.guest !== SEND_FIRST) ||
    (draft.style !== undefined && draft.guest === undefined)
  );
}

/** The demo's scenes that open on the connect dialog's step for Meta Ads. */
const AD_STEP_SCENES: ReadonlySet<string> = new Set(['ads-connect', 'ads-unfinished', 'ads-refused']);

/** The demo's scenes that open on a visitor's first prompt, before the sign-in. */
const GUEST_SCENES: ReadonlySet<string> = new Set(['guest', 'guest-refused']);

/**
 * Works out what this visit shows, and shows it.
 *
 * @param show Puts a page on screen in place of what is there.
 */
async function boot(show: (page: ReactNode) => void): Promise<void> {
  const parameters = new URLSearchParams(window.location.search);
  const linked = draftFromAddress(parameters);

  if (parameters.has(DEMO_PARAMETER)) {
    const scene = parameters.get(DEMO_PARAMETER);
    const [{ createDemoControlPlane, DEMO_EMAIL }, { DemoScreen }, { createDemoGuestService, DEMO_GUEST_PROMPT }] =
      await Promise.all([import('./demo'), import('./DemoScreen'), import('./demoGuest')]);
    // Where no return came back, the scene's connect dialog opens as a return opens the dialog: on Meta Ads' step, or
    // on the networks with the socials of the other projects above them.
    const socialReturned: SocialReturn =
      takeSocialReturn(parameters) ??
      (scene !== null && AD_STEP_SCENES.has(scene)
        ? { outcome: 'open', start: { step: 'ad', platform: 'meta', reconnect: false } }
        : scene === 'socials-elsewhere'
          ? { outcome: 'open', start: { step: 'networks' } }
          : null);
    const scheduleStart: ScheduleView | null =
      scene === 'schedule' ? { view: 'list' } : scene === 'schedule-new' ? { view: 'new' } : null;
    const guest = createDemoGuestService(scene);
    const githubReturned = takeGitHubReturn(parameters);
    const epicReturned = takeEpicReturn(parameters);
    const demoStudio = (draft: ProjectDraft | null): ReactNode => (
      <Studio
        client={createDemoControlPlane(scene, socialReturned, parameters.get(PROJECT_PARAMETER))}
        email={DEMO_EMAIL}
        demo
        draft={draft}
        onDraftDone={clearDraftFromAddress}
        guest={guest}
        githubReturned={githubReturned}
        epicReturned={epicReturned}
        socialReturned={socialReturned}
        scheduleStart={scheduleStart}
        standIn={DemoScreen}
        onSignOut={() => {
          window.location.assign('/');
        }}
      />
    );
    if (scene !== null && GUEST_SCENES.has(scene)) {
      // A visitor's first prompt from the site, and a sign-in that completes at once into the studio.
      // A style with no prompt opens on the question of what the video is about, as a live link does.
      const draft: ProjectDraft = {
        discipline: linked?.discipline,
        format: linked?.format,
        prompt: linked?.prompt ?? (linked?.style === undefined ? DEMO_GUEST_PROMPT : undefined),
        ...(linked?.style === undefined ? {} : { style: linked.style }),
      };
      show(
        <GuestStudio
          draft={draft}
          service={guest}
          demo
          onSignedIn={(carried) => {
            show(demoStudio(carried));
          }}
        />,
      );
      return;
    }
    show(demoStudio(linked));
    return;
  }

  const kept = takeKeptDraft();
  const guest = apiUrl === null ? null : createGuestService(apiUrl);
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
   * @param draft What a link, or a visitor before signing in, starts a project with.
   * @returns The studio.
   */
  const studio = (
    owner: Owner,
    restored: LastKnown | null,
    client: ControlPlane | null,
    again = false,
    draft: ProjectDraft | null = linked ?? kept,
  ): ReactNode => (
    <Studio
      key={again ? `${owner.id}:again` : owner.id}
      client={client}
      email={owner.email}
      demo={false}
      draft={draft}
      onDraftDone={clearDraftFromAddress}
      guest={guest}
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
    if (draft !== null && wroteFirst(draft)) {
      // The guest studio keeps the draft in this browser itself, with the reply's key once it has one.
      clearDraftFromAddress();
      show(
        <GuestStudio
          draft={draft}
          service={guest}
          demo={false}
          onSignedIn={(carried) => {
            void settledSession().then(async ({ session: now }) => {
              const client = await loadSupabase()?.catch(() => null);
              if (now === null || client === null || client === undefined) {
                keepDraft(carried);
                window.location.replace(SIGN_IN_PATH);
                return;
              }
              follow(client, ownerOf(now));
              show(studio(ownerOf(now), null, connect(), false, carried));
            });
          }}
        />,
      );
      return;
    }
    if (draft !== null) {
      keepDraft(draft);
    }
    window.location.replace(SIGN_IN_PATH);
    return;
  }
  const owner = ownerOf(session);
  follow(supabase, owner);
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
 * The account a session is of.
 *
 * @param session The session.
 * @returns Its user's identifier and email address.
 */
function ownerOf(session: AuthSession): Owner {
  return { id: session.user.id, email: session.user.email ?? '' };
}

/**
 * Follows the sign-in from here on: signing out, here or in another tab, leaves for the landing
 * page, and another account signing in in another tab opens this page again as that account.
 *
 * @param supabase The page's Supabase client.
 * @param owner The account the studio is open as.
 */
function follow(supabase: SupabaseClient, owner: Owner): void {
  supabase.auth.onAuthStateChange((event, changed) => {
    if (event === 'SIGNED_OUT') {
      stopKeepingLastKnown();
      window.location.replace('/');
    } else if (changed !== null && changed.user.id !== owner.id) {
      stopKeepingLastKnown();
      window.location.reload();
    }
  });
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

rememberArrival();
const root = document.getElementById('root');
if (root !== null) {
  const view = createRoot(root);
  void boot((page) => {
    view.render(<StrictMode>{page}</StrictMode>);
  });
}
