/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Socials panel: the places this project's agent and routines post their work to, right under
 * the Environment panel. It is not one of the agent's connectors, which Environment lists: a social
 * is somewhere work goes out to, connected in this project and listed in no other, so another
 * project shows its own, or "Connect socials" until one is connected there.
 *
 * Every social is a quiet row, as Environment's are (`.env-line` in `studio.css`): the network's
 * mark and the social's name, which opens it in the connect dialog, where it is renamed, and which
 * says on hover where it posts (the channel's server on Discord, "Posts to @handle on Instagram" for
 * an account). At the row's end, where the pointer or the keyboard is, are its send a test (a
 * Discord channel's alone: it posts a line to the channel and then shows a check for a moment),
 * its open on the network where the control plane knows the page, and its disconnect, which asks
 * first on a line under the row, as a repository's unlink does; Escape there keeps it. An account
 * the network stopped taking posts from (`needs_reconnect`) shows "Reconnect" at all times, which
 * opens the network's step of the dialog again. Once a social is gone the focus moves to the row
 * that took its place, else the one before, else the panel's way to connect one.
 *
 * With none connected the panel is one row, "Connect socials", as Environment's "Add engine" is;
 * once one is, the same plus sits beside the panel's title. Either opens the dialog
 * (`ConnectSocial.tsx`). A server with socials
 * off (its health names no way to connect any network) says so in a line and offers no plus, and a
 * control plane from before socials, which answers their route with 404, says they arrive with the
 * studio's backend, as the GitHub section does.
 *
 * A return from Discord's page (`?social=` in the address) opens the dialog on what it came to as
 * the panel first draws: the social connected, or the failure. A return from a hosted sign-in page
 * (`?social=returned&network=`) opens no dialog: the panel says it is checking, finishes the return
 * (`finishReturn` in `useSocials.ts`) once the list is read, and then lights the account connected
 * with a line under the list ("Instagram connected: @handle. …"), or says the network was not
 * connected with a way to try again, which a failed sync says too: the person is never left
 * with a refusal they cannot act on. The studio holds either return until the panel has taken
 * it, so another project opened after does not show it again; taking it shows the right column
 * and unfolds the panel, so the new row is in view.
 *
 * Under the socials is the Ads group (`useAds.ts`): the Meta Ads and Google Ads accounts this
 * project's agent reads and manages campaigns on, kept apart from the socials it posts to. Each is a
 * row like a social's: the platform's mark and the account's name, its id on the platform and its
 * currency at the row's end, giving way to its disconnect, which asks first the same way and says
 * that the campaigns keep running. An account the ads service can no longer reach
 * (`needs_reconnect`) shows "Reconnect", which opens the platform's step of the dialog again. With
 * no ad accounts the group is one quiet row, "Connect ad accounts", where the server connects a
 * platform (`Health.ads`), and nothing where it does not or where the control plane is from before
 * ads, so a server without the ads service shows no trace of them here; the dialog's Ads tiles say
 * "Soon" there. A return from the ads service's page (`?ads=returned&platform=`) is finished as a
 * hosted network's is: the panel says it is checking, syncs (`finishReturn` in `useAds.ts`), and
 * lights the account connected with a line under the group, or says the platform was not connected
 * with a way to try again.
 * @module
 */
import { useEffect, useId, useRef, useState } from 'react';
import { ArrowUpRight, Check, Plus, Send, X } from 'lucide-react';
import {
  MAX_SOCIALS,
  isHostedNetwork,
  type AdAccount,
  type AdPlatform,
  type HostedNetwork,
  type Health,
  type Social,
} from '../lib/api';
import { brand, findAdPlatform, findSocialNetwork } from '../lib/catalog';
import { ConnectSocialDialog, type ConnectStart } from './ConnectSocial';
import { ErrorNotice, Notice } from './Notice';
import { Panel } from './Panel';
import { SocialMark } from './SocialMarks';
import type { Ads } from './useAds';
import { postsAs, type Socials } from './useSocials';

/**
 * The outcome of returning from a network's page: from Discord's, as its callback reports it, from
 * a hosted sign-in page, which names only the network it came back from, or from the ads service's
 * page, which names only the ad platform. The demo also opens the connect dialog on a step this way
 * (`open`), as a return from Discord does, so a scene can show that step as the page opens.
 */
export type SocialReturn =
  | { outcome: 'connected'; id: string }
  | { outcome: 'failed' }
  | { outcome: 'returned'; network: HostedNetwork }
  | { outcome: 'ads'; platform: AdPlatform }
  | { outcome: 'open'; start: ConnectStart }
  | null;

/** Where a return from a hosted sign-in page has come to. */
type Arrival =
  /** The project's socials are being synced. */
  | { network: HostedNetwork; phase: 'checking' }
  /** The sync found these accounts connected or reconnected there, `first` among them. */
  | { network: HostedNetwork; phase: 'connected'; first: Social; fresh: Social[] }
  /** It found none, or could not sync. */
  | { network: HostedNetwork; phase: 'missed' };

/** Where a return from the ads service's page has come to. */
type AdArrival =
  /** The project's ad accounts are being synced. */
  | { platform: AdPlatform; phase: 'checking' }
  /** The sync found these accounts connected or reconnected there, `first` among them. */
  | { platform: AdPlatform; phase: 'connected'; first: AdAccount; fresh: AdAccount[] }
  /** It found none, or could not sync. */
  | { platform: AdPlatform; phase: 'missed' };

/**
 * The ad platform's name, as the catalog has it.
 *
 * @param platform The platform's identifier.
 * @returns Its name, else the identifier.
 */
function platformName(platform: string): string {
  return findAdPlatform(platform)?.name ?? platform;
}

/**
 * What an ad account is called: its name on the platform, else its id there.
 *
 * @param account The ad account.
 * @returns The name.
 */
function adName(account: AdAccount): string {
  return account.name.trim() === '' ? account.external_id : account.name;
}

/**
 * The network's name, as the catalog has it.
 *
 * @param network The network's identifier.
 * @returns Its name, else the identifier.
 */
function networkName(network: string): string {
  return findSocialNetwork(network)?.name ?? network;
}

/** How long a row shows that its test went out, in milliseconds. */
const SENT_SHOWN_MS = 2000;

/** Props of {@link SocialsPanel}. */
interface SocialsPanelProps {
  /** The project's socials. */
  socials: Socials;
  /** The project's ad accounts. */
  ads: Ads;
  /** What the control plane can do, which says how each network can be connected; `null` until it answers. */
  health: Health | null;
  /** Whether the panel is unfolded. */
  open: boolean;
  /** Folds or unfolds it. */
  onToggle: () => void;
  /** The outcome of a return from Discord's page, until the panel takes it. */
  returned: SocialReturn;
  /** Called once the panel has taken that return. */
  onReturnTaken: () => void;
  /** Unfolds the panel and shows the right column, as a return from Discord does. */
  onReveal: () => void;
}

/**
 * Where the connect dialog opens for a return from Discord's page.
 *
 * @param returned The return.
 * @returns The dialog's first step, or `null` where the page did not come back from Discord.
 */
function startFrom(returned: SocialReturn): ConnectStart | null {
  if (returned === null || returned.outcome === 'returned' || returned.outcome === 'ads') {
    return null;
  }
  if (returned.outcome === 'open') {
    return returned.start;
  }
  return returned.outcome === 'connected' ? { step: 'connected', id: returned.id } : { step: 'discord', failed: true };
}

/**
 * Renders the panel, and the dialog that connects a social.
 *
 * @param props The component's props.
 * @returns The panel.
 */
export function SocialsPanel({
  socials,
  ads,
  health,
  open,
  onToggle,
  returned,
  onReturnTaken,
  onReveal,
}: SocialsPanelProps) {
  const [opened, setOpened] = useState<ConnectStart | null>(() => startFrom(returned));
  const [arrival, setArrival] = useState<Arrival | null>(() =>
    returned?.outcome === 'returned' ? { network: returned.network, phase: 'checking' } : null,
  );
  const [adArrival, setAdArrival] = useState<AdArrival | null>(() =>
    returned?.outcome === 'ads' ? { platform: returned.platform, phase: 'checking' } : null,
  );
  // The control that opened the dialog, which takes the focus back as it closes unless it is gone
  const opener = useRef<HTMLElement | null>(null);
  const body = useRef<HTMLDivElement>(null);
  const plus = useRef<HTMLButtonElement>(null);
  const taken = useRef(false);
  // The social whose row takes the focus once the list is drawn again: '' for the panel's way to connect one
  const focusNext = useRef<string | null>(null);
  const adsTitleId = useId();
  // The ad account whose disconnect takes the focus once the group is drawn again: '' for the panel's first row
  const focusNextAd = useRef<string | null>(null);
  const { list, availability } = socials;
  const off = health !== null && Object.values(health.socials).every((ways) => ways.length === 0);
  const adsOn = health !== null && Object.values(health.ads).some((ways) => ways.length > 0);
  const adsReady = ads.availability === 'ready';
  const canConnect = (availability === 'ready' && !off && list.length < MAX_SOCIALS) || (adsOn && adsReady);
  const connectedCount = list.length + (adsReady ? ads.list.length : 0);

  useEffect(() => {
    if (returned !== null && !taken.current) {
      taken.current = true;
      onReturnTaken();
      onReveal();
    }
  }, [returned, onReturnTaken, onReveal]);

  const { finishReturn } = socials;
  const checking = arrival?.phase === 'checking' ? arrival.network : null;
  useEffect(() => {
    if (checking === null || availability !== 'ready') {
      return;
    }
    let current = true;
    finishReturn(checking)
      .then((fresh) => {
        if (current) {
          const [first] = fresh;
          setArrival(
            first === undefined
              ? { network: checking, phase: 'missed' }
              : { network: checking, phase: 'connected', first, fresh },
          );
        }
      })
      .catch(() => {
        if (current) {
          setArrival({ network: checking, phase: 'missed' });
        }
      });
    return () => {
      current = false;
    };
  }, [checking, availability, finishReturn]);

  const finishAdReturn = ads.finishReturn;
  const adChecking = adArrival?.phase === 'checking' ? adArrival.platform : null;
  useEffect(() => {
    if (adChecking === null || ads.availability !== 'ready') {
      return;
    }
    let current = true;
    finishAdReturn(adChecking)
      .then((fresh) => {
        if (current) {
          const [first] = fresh;
          setAdArrival(
            first === undefined
              ? { platform: adChecking, phase: 'missed' }
              : { platform: adChecking, phase: 'connected', first, fresh },
          );
        }
      })
      .catch(() => {
        if (current) {
          setAdArrival({ platform: adChecking, phase: 'missed' });
        }
      });
    return () => {
      current = false;
    };
  }, [adChecking, ads.availability, finishAdReturn]);

  useEffect(() => {
    const target = focusNextAd.current;
    if (target === null) {
      return;
    }
    focusNextAd.current = null;
    const row =
      target === ''
        ? null
        : body.current?.querySelector<HTMLElement>(`[data-ad="${CSS.escape(target)}"] button[data-disconnect]`);
    (row ?? plus.current ?? body.current?.querySelector<HTMLElement>('button.env-main, button[data-disconnect]'))?.focus();
  }, [ads.list]);

  useEffect(() => {
    const target = focusNext.current;
    if (target === null) {
      return;
    }
    focusNext.current = null;
    const row =
      target === '' ? null : body.current?.querySelector<HTMLElement>(`[data-social="${CSS.escape(target)}"] .env-main`);
    (row ?? plus.current ?? body.current?.querySelector<HTMLElement>('.env-main'))?.focus();
  }, [list]);

  /**
   * Opens the dialog.
   *
   * @param start Where it opens.
   * @param from The control that opens it.
   */
  function openDialog(start: ConnectStart, from: HTMLElement): void {
    opener.current = from;
    setOpened(start);
  }

  /**
   * Closes the dialog. The browser gives the focus back to what opened it; where that is gone, as
   * the "Connect socials" row is once a social takes its place, or where nothing in the page opened
   * it, as on a return from Discord, the panel's first row takes it.
   */
  function closeDialog(): void {
    // Closing by its button or a press outside closes the element too, which reports it once more.
    if (opened === null) {
      return;
    }
    setOpened(null);
    const from = opener.current;
    opener.current = null;
    window.requestAnimationFrame(() => {
      if (!from?.isConnected) {
        (body.current?.querySelector<HTMLElement>('button.env-main, button[data-disconnect]') ?? plus.current)?.focus();
      }
    });
  }

  /**
   * Disconnects a social, moving the focus to the row that takes its place.
   *
   * @param social The social.
   * @throws ApiError Where the control plane refused, with the list as it was.
   */
  async function disconnect(social: Social): Promise<void> {
    const at = list.findIndex((other) => other.id === social.id);
    focusNext.current = list[at + 1]?.id ?? list[at - 1]?.id ?? '';
    try {
      await socials.disconnect(social.id);
    } catch (failure) {
      focusNext.current = null;
      throw failure;
    }
  }

  /**
   * Forgets an ad account, moving the focus to the row that takes its place.
   *
   * @param account The ad account.
   * @throws ApiError Where the control plane refused, with the list as it was.
   */
  async function disconnectAd(account: AdAccount): Promise<void> {
    const at = ads.list.findIndex((other) => other.id === account.id);
    focusNextAd.current = ads.list[at + 1]?.id ?? ads.list[at - 1]?.id ?? '';
    try {
      await ads.disconnect(account.id);
    } catch (failure) {
      focusNextAd.current = null;
      throw failure;
    }
  }

  const adsGroup =
    adsReady && (ads.list.length > 0 || adsOn || adArrival !== null) ? (
      <div role="group" aria-labelledby={adsTitleId} className="mt-3">
        <h3 id={adsTitleId} className="fold-title px-2 pb-1">
          Ads
        </h3>
        {ads.list.length === 0 ? null : (
          <ul aria-label="Ad accounts">
            {ads.list.map((account) => (
              <AdRow
                key={account.id}
                account={account}
                fresh={adArrival?.phase === 'connected' && adArrival.fresh.some((one) => one.id === account.id)}
                onReconnect={(platform, from) => {
                  openDialog({ step: 'ad', platform, reconnect: true }, from);
                }}
                onDisconnect={disconnectAd}
              />
            ))}
          </ul>
        )}
        {ads.list.length === 0 && adsOn ? (
          <button
            type="button"
            className="env-main w-full text-muted"
            onClick={(event) => {
              openDialog({ step: 'networks' }, event.currentTarget);
            }}
          >
            <Plus aria-hidden="true" />
            <span className="min-w-0 flex-1 truncate">Connect ad accounts</span>
          </button>
        ) : null}
        {adArrival === null ? null : (
          <AdArrivalNote
            arrival={adArrival}
            ads={ads}
            onDismiss={() => {
              setAdArrival(null);
            }}
          />
        )}
      </div>
    ) : null;

  let content;
  if (availability === 'loading') {
    content = null;
  } else if (availability === 'missing' || availability === 'offline') {
    content = <p className="env-note">Socials arrive with the studio&rsquo;s backend.</p>;
  } else if (availability === 'failed') {
    content = <p className="env-note text-bad">Could not read this project&rsquo;s socials.</p>;
  } else {
    content = (
      <>
        {list.length === 0 ? null : (
          <ul aria-label="Socials">
            {list.map((social) => (
              <SocialRow
                key={social.id}
                social={social}
                fresh={arrival?.phase === 'connected' && arrival.fresh.some((one) => one.id === social.id)}
                onOpen={(from) => {
                  openDialog({ step: 'connected', id: social.id }, from);
                }}
                onReconnect={(network, from) => {
                  openDialog({ step: 'hosted', network, reconnect: true }, from);
                }}
                onTest={socials.test}
                onDisconnect={disconnect}
              />
            ))}
          </ul>
        )}
        {list.length === 0 && !off ? (
          <button
            type="button"
            className="env-main w-full text-muted"
            onClick={(event) => {
              openDialog({ step: 'networks' }, event.currentTarget);
            }}
          >
            <Plus aria-hidden="true" />
            <span className="min-w-0 flex-1 truncate">Connect socials</span>
          </button>
        ) : null}
        {off ? <p className="env-note">Socials are not switched on for this server.</p> : null}
        {arrival === null ? null : (
          <ArrivalNote
            arrival={arrival}
            socials={socials}
            onDismiss={() => {
              setArrival(null);
            }}
          />
        )}
      </>
    );
  }

  return (
    <>
      <Panel
        title="Socials"
        open={open}
        onToggle={onToggle}
        badge={connectedCount === 0 ? undefined : String(connectedCount)}
        actions={
          canConnect && connectedCount > 0 ? (
            <button
              ref={plus}
              type="button"
              className="icon-btn icon-btn-sm"
              aria-label="Connect a social"
              title="Connect a social"
              onClick={(event) => {
                openDialog({ step: 'networks' }, event.currentTarget);
              }}
            >
              <Plus aria-hidden="true" />
            </button>
          ) : undefined
        }
      >
        <div ref={body}>
          {content}
          {adsGroup}
        </div>
      </Panel>
      <ConnectSocialDialog start={opened} onClose={closeDialog} socials={socials} ads={ads} health={health} />
    </>
  );
}

/** Props of {@link ArrivalNote}. */
interface ArrivalNoteProps {
  /** Where the return has come to. */
  arrival: Arrival;
  /** The project's socials, which try the network again. */
  socials: Socials;
  /** Puts the line away. */
  onDismiss: () => void;
}

/**
 * Renders what a return from a hosted sign-in page came to, under the list: that it is being
 * checked, the account it connected, or that it connected none, with a way to try again.
 *
 * @param props The component's props.
 * @returns The line.
 */
function ArrivalNote({ arrival, socials, onDismiss }: ArrivalNoteProps) {
  const [going, setGoing] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const name = networkName(arrival.network);

  /** Leaves for the network's sign-in page again; stays here with the refusal where it cannot. */
  async function again(): Promise<void> {
    setGoing(true);
    setError(null);
    try {
      await socials.connectHosted(arrival.network);
    } catch (failure) {
      setError(failure);
      setGoing(false);
    }
  }

  const dismiss = (
    <button type="button" className="icon-btn icon-btn-sm -my-1 -mr-1" aria-label="Dismiss" title="Dismiss" onClick={onDismiss}>
      <X aria-hidden="true" />
    </button>
  );
  let note;
  if (arrival.phase === 'checking') {
    note = (
      <p className="env-note flex items-center gap-2">
        <span className="spinner size-3" aria-hidden="true" />
        Checking your {name} connection&hellip;
      </p>
    );
  } else if (arrival.phase === 'connected') {
    note = (
      <Notice tone="ok" action={dismiss}>
        <span className="text-sm">
          {name} connected: {postsAs(arrival.first)}. This project&rsquo;s agent can post there now; it asks before
          each post.
        </span>
      </Notice>
    );
  } else {
    note = (
      <Notice tone="info" action={dismiss}>
        <span className="text-sm">{name} wasn’t connected. Try again?</span>
        <div className="mt-2">
          <button
            type="button"
            className="btn btn-ghost btn-sm h-7 px-2.5 text-xs"
            disabled={going}
            onClick={() => {
              void again();
            }}
          >
            {going ? (
              <span className="spinner size-3" aria-hidden="true" />
            ) : (
              <SocialMark network={arrival.network} name={name} className="size-3.5" />
            )}
            Try again
          </button>
        </div>
      </Notice>
    );
  }
  return (
    <div role="status" className="mt-2">
      {note}
      {error === null ? null : (
        <div className="mt-2">
          <ErrorNotice error={error} />
        </div>
      )}
    </div>
  );
}

/** Props of {@link SocialRow}. */
interface SocialRowProps {
  /** The social. */
  social: Social;
  /** Whether it is the account a return from its network's sign-in page just connected, which the row lights. */
  fresh: boolean;
  /** Opens it in the connect dialog, from the row's name. */
  onOpen: (from: HTMLElement) => void;
  /** Opens its network's step of the connect dialog again, for an account that needs signing in again. */
  onReconnect: (network: HostedNetwork, from: HTMLElement) => void;
  /** Posts a line to it saying it is connected. */
  onTest: (id: string) => Promise<unknown>;
  /** Disconnects it. */
  onDisconnect: (social: Social) => Promise<void>;
}

/**
 * Says on a row's hover where it posts.
 *
 * @param social The social.
 * @param network Its network's name.
 * @returns The line.
 */
function postsTo(social: Social, network: string): string {
  if (social.network !== 'discord') {
    return social.needs_reconnect === true
      ? `Sign in to ${network} again to keep posting to ${postsAs(social)}`
      : `Posts to ${postsAs(social)} on ${network}`;
  }
  return social.server ? `Posts to the channel you picked in ${social.server} on ${network}` : `${social.name} · ${network}`;
}

/**
 * Renders one social as a row: its network's mark and its name, which open it in the connect
 * dialog, its reconnect where its network asks for one, and at its right, where the pointer or the
 * keyboard is, its test (a Discord channel's alone), its open on the network, and its disconnect,
 * which asks first on a line under the row.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function SocialRow({ social, fresh, onOpen, onReconnect, onTest, onDisconnect }: SocialRowProps) {
  const nameId = useId();
  const questionId = useId();
  const [confirming, setConfirming] = useState(false);
  const [testing, setTesting] = useState(false);
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const disconnectButton = useRef<HTMLButtonElement>(null);
  const network = networkName(social.network);
  const testable = social.network === 'discord';
  const reconnect = social.needs_reconnect === true && isHostedNetwork(social.network) ? social.network : null;

  useEffect(() => {
    if (!sent) {
      return;
    }
    const timer = window.setTimeout(() => {
      setSent(false);
    }, SENT_SHOWN_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [sent]);

  /** Posts the test line, then shows for a moment that it went out. */
  async function test(): Promise<void> {
    setTesting(true);
    setError(null);
    try {
      await onTest(social.id);
      setSent(true);
    } catch (failure) {
      setError(failure);
    } finally {
      setTesting(false);
    }
  }

  /** Disconnects the social, after which its row goes. */
  async function disconnect(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onDisconnect(social);
    } catch (failure) {
      setError(failure);
      setBusy(false);
    }
  }

  /** Keeps the social, and gives the focus back to its disconnect. */
  function keep(): void {
    setConfirming(false);
    disconnectButton.current?.focus();
  }

  return (
    <li
      data-social={social.id}
      onKeyDown={(event) => {
        if (confirming && event.key === 'Escape') {
          event.stopPropagation();
          keep();
        }
      }}
    >
      <div className="env-line" data-fresh={fresh ? 'true' : undefined}>
        <button
          type="button"
          className="env-main"
          title={postsTo(social, network)}
          onClick={(event) => {
            onOpen(event.currentTarget);
          }}
        >
          <SocialMark network={social.network} name={network} className="size-4" />
          <span id={nameId} className="min-w-0 flex-1 truncate">
            {social.name}
          </span>
        </button>
        {reconnect === null ? null : (
          <button
            type="button"
            className="btn btn-quiet btn-sm h-7 flex-none px-2 text-xs text-warn"
            aria-describedby={nameId}
            title={`Sign in to ${network} again`}
            onClick={(event) => {
              onReconnect(reconnect, event.currentTarget);
            }}
          >
            Reconnect
          </button>
        )}
        <span className="env-end">
          <span className="env-actions" data-shown={confirming || testing || sent ? 'true' : undefined}>
            {testable ? (
              <button
                type="button"
                className="icon-btn icon-btn-sm"
                aria-label={sent ? 'Test sent' : 'Send a test'}
                aria-describedby={nameId}
                title={sent ? 'Test sent' : 'Send a test'}
                disabled={testing || busy}
                onClick={() => {
                  void test();
                }}
              >
                {testing ? (
                  <span className="spinner size-3" aria-hidden="true" />
                ) : sent ? (
                  <Check className="text-ok" aria-hidden="true" />
                ) : (
                  <Send aria-hidden="true" />
                )}
              </button>
            ) : null}
            {social.url === null ? null : (
              <a
                className="icon-btn icon-btn-sm"
                href={social.url}
                target="_blank"
                rel="noopener noreferrer"
                aria-label={`Open in ${network}`}
                aria-describedby={nameId}
                title={`Open in ${network}`}
              >
                <ArrowUpRight aria-hidden="true" />
              </a>
            )}
            <button
              ref={disconnectButton}
              type="button"
              className="icon-btn icon-btn-sm"
              aria-label="Disconnect"
              aria-describedby={nameId}
              title="Disconnect"
              aria-expanded={confirming}
              aria-controls={confirming ? questionId : undefined}
              disabled={busy}
              onClick={() => {
                setConfirming(!confirming);
              }}
            >
              <X aria-hidden="true" />
            </button>
          </span>
        </span>
      </div>
      <span role="status" className="sr-only">
        {sent ? `A test went to ${social.name}.` : ''}
      </span>
      {confirming ? (
        <div
          id={questionId}
          role="group"
          aria-label={`Disconnect ${social.name}?`}
          className="flex items-center gap-1 py-1 pr-1 pl-7"
        >
          <span className="min-w-0 flex-1 text-xs text-muted">
            {brand} stops posting to {social.name}.
          </span>
          <button
            type="button"
            className="btn btn-danger btn-sm h-7 px-2.5 text-xs"
            disabled={busy}
            onClick={() => {
              void disconnect();
            }}
          >
            {busy ? <span className="spinner size-3" aria-hidden="true" /> : null}
            Disconnect
          </button>
          <button type="button" className="btn btn-quiet btn-sm h-7 px-2 text-xs" onClick={keep}>
            Keep
          </button>
        </div>
      ) : null}
      {error === null ? null : (
        <div className="mt-1 mb-2">
          <ErrorNotice error={error} />
        </div>
      )}
    </li>
  );
}

/** Props of {@link AdArrivalNote}. */
interface AdArrivalNoteProps {
  /** Where the return has come to. */
  arrival: AdArrival;
  /** The project's ad accounts, which try the platform again. */
  ads: Ads;
  /** Puts the line away. */
  onDismiss: () => void;
}

/**
 * Renders what a return from the ads service's page came to, under the Ads group: that it is being
 * checked, the account it connected, or that it connected none, with a way to try again.
 *
 * @param props The component's props.
 * @returns The line.
 */
function AdArrivalNote({ arrival, ads, onDismiss }: AdArrivalNoteProps) {
  const [going, setGoing] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const name = platformName(arrival.platform);

  /** Leaves for the ads service's page again; stays here with the refusal where it cannot. */
  async function again(): Promise<void> {
    setGoing(true);
    setError(null);
    try {
      await ads.connect(arrival.platform);
    } catch (failure) {
      setError(failure);
      setGoing(false);
    }
  }

  const dismiss = (
    <button type="button" className="icon-btn icon-btn-sm -my-1 -mr-1" aria-label="Dismiss" title="Dismiss" onClick={onDismiss}>
      <X aria-hidden="true" />
    </button>
  );
  let note;
  if (arrival.phase === 'checking') {
    note = (
      <p className="env-note flex items-center gap-2">
        <span className="spinner size-3" aria-hidden="true" />
        Checking your {name} connection&hellip;
      </p>
    );
  } else if (arrival.phase === 'connected') {
    const more = arrival.fresh.length - 1;
    note = (
      <Notice tone="ok" action={dismiss}>
        <span className="text-sm">
          {name} connected: {adName(arrival.first)}
          {more > 0 ? ` and ${String(more)} more` : ''}. This project&rsquo;s agent can read its campaigns now; it asks
          before it changes one or spends money.
        </span>
      </Notice>
    );
  } else {
    note = (
      <Notice tone="info" action={dismiss}>
        <span className="text-sm">{name} wasn’t connected. Try again?</span>
        <div className="mt-2">
          <button
            type="button"
            className="btn btn-ghost btn-sm h-7 px-2.5 text-xs"
            disabled={going}
            onClick={() => {
              void again();
            }}
          >
            {going ? (
              <span className="spinner size-3" aria-hidden="true" />
            ) : (
              <SocialMark network={arrival.platform} name={name} className="size-3.5" />
            )}
            Try again
          </button>
        </div>
      </Notice>
    );
  }
  return (
    <div role="status" className="mt-2">
      {note}
      {error === null ? null : (
        <div className="mt-2">
          <ErrorNotice error={error} />
        </div>
      )}
    </div>
  );
}

/** Props of {@link AdRow}. */
interface AdRowProps {
  /** The ad account. */
  account: AdAccount;
  /** Whether it is the account a return from the ads service's page just connected, which the row lights. */
  fresh: boolean;
  /** Opens its platform's step of the connect dialog again, for an account that needs signing in again. */
  onReconnect: (platform: AdPlatform, from: HTMLElement) => void;
  /** Forgets it. */
  onDisconnect: (account: AdAccount) => Promise<void>;
}

/**
 * Renders one ad account as a row: its platform's mark and its name, its reconnect where the ads
 * service can no longer reach it, its id on the platform and its currency at its right, which give
 * way to its disconnect where the pointer or the keyboard is; the disconnect asks first on a line
 * under the row.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function AdRow({ account, fresh, onReconnect, onDisconnect }: AdRowProps) {
  const nameId = useId();
  const questionId = useId();
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const disconnectButton = useRef<HTMLButtonElement>(null);
  const platform = platformName(account.platform);
  const name = adName(account);
  const detail = [account.external_id, account.currency].filter((part) => part !== '').join(' · ');

  /** Forgets the ad account, after which its row goes. */
  async function disconnect(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onDisconnect(account);
    } catch (failure) {
      setError(failure);
      setBusy(false);
    }
  }

  /** Keeps the ad account, and gives the focus back to its disconnect. */
  function keep(): void {
    setConfirming(false);
    disconnectButton.current?.focus();
  }

  return (
    <li
      data-ad={account.id}
      onKeyDown={(event) => {
        if (confirming && event.key === 'Escape') {
          event.stopPropagation();
          keep();
        }
      }}
    >
      <div className="env-line" data-fresh={fresh ? 'true' : undefined}>
        <span
          className="env-main"
          title={
            account.needs_reconnect
              ? `Sign in to ${platform} again so this project’s agent can reach ${name}`
              : `${platform} account ${account.external_id}${account.currency === '' ? '' : `, in ${account.currency}`}`
          }
        >
          <SocialMark network={account.platform} name={platform} className="size-4" />
          <span id={nameId} className="min-w-0 flex-1 truncate">
            {name}
          </span>
        </span>
        {account.needs_reconnect ? (
          <button
            type="button"
            className="btn btn-quiet btn-sm h-7 flex-none px-2 text-xs text-warn"
            aria-describedby={nameId}
            title={`Sign in to ${platform} again`}
            onClick={(event) => {
              onReconnect(account.platform, event.currentTarget);
            }}
          >
            Reconnect
          </button>
        ) : null}
        <span className="env-end">
          {account.needs_reconnect || detail === '' ? null : <span className="env-value">{detail}</span>}
          <span className="env-actions" data-shown={confirming ? 'true' : undefined}>
            <button
              ref={disconnectButton}
              type="button"
              className="icon-btn icon-btn-sm"
              data-disconnect
              aria-label="Disconnect"
              aria-describedby={nameId}
              title="Disconnect"
              aria-expanded={confirming}
              aria-controls={confirming ? questionId : undefined}
              disabled={busy}
              onClick={() => {
                setConfirming(!confirming);
              }}
            >
              <X aria-hidden="true" />
            </button>
          </span>
        </span>
      </div>
      {confirming ? (
        <div id={questionId} role="group" aria-label={`Disconnect ${name}?`} className="flex items-center gap-1 py-1 pr-1 pl-7">
          <span className="min-w-0 flex-1 text-xs text-muted">
            {brand} stops managing {name}. Its campaigns keep running on {platform}.
          </span>
          <button
            type="button"
            className="btn btn-danger btn-sm h-7 px-2.5 text-xs"
            disabled={busy}
            onClick={() => {
              void disconnect();
            }}
          >
            {busy ? <span className="spinner size-3" aria-hidden="true" /> : null}
            Disconnect
          </button>
          <button type="button" className="btn btn-quiet btn-sm h-7 px-2 text-xs" onClick={keep}>
            Keep
          </button>
        </div>
      ) : null}
      {error === null ? null : (
        <div className="mt-1 mb-2">
          <ErrorNotice error={error} />
        </div>
      )}
    </li>
  );
}
