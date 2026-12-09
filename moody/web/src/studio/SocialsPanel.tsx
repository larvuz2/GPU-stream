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
 * mark and the social's name, which opens it in the connect dialog, where it is renamed. At the
 * row's end, where the pointer or the keyboard is, are its send a test, which posts a line to the
 * channel and then shows a check for a moment, its open in Discord where the control plane knows
 * the channel's page, and its disconnect, which asks first on a line under the row, as a
 * repository's unlink does; Escape there keeps it. Once a social is gone the focus moves to the row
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
 * the panel first draws: the social connected, or the failure. The studio holds that return until
 * the panel has taken it, so another project opened after does not show it again; taking it shows
 * the right column and unfolds the panel, so the new row is in view once the dialog closes.
 * @module
 */
import { useEffect, useId, useRef, useState } from 'react';
import { ArrowUpRight, Check, Plus, Send, X } from 'lucide-react';
import { MAX_SOCIALS, type Health, type Social } from '../lib/api';
import { brand, findSocialNetwork } from '../lib/catalog';
import { ConnectSocialDialog, type ConnectStart } from './ConnectSocial';
import { ErrorNotice } from './Notice';
import { Panel } from './Panel';
import { SocialMark } from './SocialMarks';
import type { Socials } from './useSocials';

/** The outcome of returning from Discord's page, as its callback reports it. */
export type SocialReturn = { outcome: 'connected'; id: string } | { outcome: 'failed' } | null;

/** How long a row shows that its test went out, in milliseconds. */
const SENT_SHOWN_MS = 2000;

/** Props of {@link SocialsPanel}. */
interface SocialsPanelProps {
  /** The project's socials. */
  socials: Socials;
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
  if (returned === null) {
    return null;
  }
  return returned.outcome === 'connected' ? { step: 'connected', id: returned.id } : { step: 'discord', failed: true };
}

/**
 * Renders the panel, and the dialog that connects a social.
 *
 * @param props The component's props.
 * @returns The panel.
 */
export function SocialsPanel({ socials, health, open, onToggle, returned, onReturnTaken, onReveal }: SocialsPanelProps) {
  const [opened, setOpened] = useState<ConnectStart | null>(() => startFrom(returned));
  // The control that opened the dialog, which takes the focus back as it closes unless it is gone
  const opener = useRef<HTMLElement | null>(null);
  const body = useRef<HTMLDivElement>(null);
  const plus = useRef<HTMLButtonElement>(null);
  const taken = useRef(false);
  // The social whose row takes the focus once the list is drawn again: '' for the panel's way to connect one
  const focusNext = useRef<string | null>(null);
  const { list, availability } = socials;
  const off = health !== null && Object.values(health.socials).every((ways) => ways.length === 0);
  const canConnect = availability === 'ready' && !off && list.length < MAX_SOCIALS;

  useEffect(() => {
    if (returned !== null && !taken.current) {
      taken.current = true;
      onReturnTaken();
      onReveal();
    }
  }, [returned, onReturnTaken, onReveal]);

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
        (body.current?.querySelector<HTMLElement>('.env-main') ?? plus.current)?.focus();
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
                onOpen={(from) => {
                  openDialog({ step: 'connected', id: social.id }, from);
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
      </>
    );
  }

  return (
    <>
      <Panel
        title="Socials"
        open={open}
        onToggle={onToggle}
        badge={list.length === 0 ? undefined : String(list.length)}
        actions={
          canConnect && list.length > 0 ? (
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
        <div ref={body}>{content}</div>
      </Panel>
      <ConnectSocialDialog start={opened} onClose={closeDialog} socials={socials} health={health} />
    </>
  );
}

/** Props of {@link SocialRow}. */
interface SocialRowProps {
  /** The social. */
  social: Social;
  /** Opens it in the connect dialog, from the row's name. */
  onOpen: (from: HTMLElement) => void;
  /** Posts a line to it saying it is connected. */
  onTest: (id: string) => Promise<unknown>;
  /** Disconnects it. */
  onDisconnect: (social: Social) => Promise<void>;
}

/**
 * Renders one social as a row: its network's mark and its name, which open it in the connect
 * dialog, and at its right, where the pointer or the keyboard is, its test, its open in Discord, and
 * its disconnect, which asks first on a line under the row.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function SocialRow({ social, onOpen, onTest, onDisconnect }: SocialRowProps) {
  const nameId = useId();
  const questionId = useId();
  const [confirming, setConfirming] = useState(false);
  const [testing, setTesting] = useState(false);
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const disconnectButton = useRef<HTMLButtonElement>(null);
  const network = findSocialNetwork(social.network)?.name ?? social.network;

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
      <div className="env-line">
        <button
          type="button"
          className="env-main"
          title={
            social.server ? `Posts to the channel you picked in ${social.server} on ${network}` : `${social.name} · ${network}`
          }
          onClick={(event) => {
            onOpen(event.currentTarget);
          }}
        >
          <SocialMark network={social.network} name={network} className="size-4" />
          <span id={nameId} className="min-w-0 flex-1 truncate">
            {social.name}
          </span>
        </button>
        <span className="env-end">
          <span className="env-actions" data-shown={confirming || testing || sent ? 'true' : undefined}>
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
