/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the conversation says about its link to the control plane: a quiet card above the composer
 * while the connection is lost, and one line at the conversation's end while it catches up.
 *
 * The card is no dialog: it takes no focus and covers nothing, standing in the column between the
 * conversation and the composer, at the composer's width. Its title and words reach assistive
 * technology through a polite status that is always there, so they are announced as the card
 * appears. Its controls read in order View details, Try again, then close, though close is drawn
 * at the card's corner; one that holds the focus as the card goes hands it to the composer rather
 * than to the page. "Try again" shows its try by its words alone ("Trying…"), never a spinner.
 *
 * "Catching up…" holds no room of its own: it sits in the conversation's bottom padding, so
 * nothing above it moves when it comes or goes, and its letters carry a highlight that sweeps from
 * left to right, still where the person asks for less motion.
 * @module
 */
import { useEffect, useId, useRef, useState } from 'react';
import { ChevronRight, CloudOff, X } from 'lucide-react';
import type { ConnectionLost } from './useProject';

/** Props of {@link ConnectionNotice}. */
interface ConnectionNoticeProps {
  /** The lost connection, or `null` while there is none to show. */
  connection: ConnectionLost | null;
  /** Whether "Try again" is under way. */
  trying: boolean;
  /** Tries again: sends a held message and reads the log. */
  onRetry: () => void;
  /** Hides the card until the next loss. */
  onDismiss: () => void;
}

/**
 * Renders the card that says the connection is lost, and the status that announces it.
 *
 * @param props The component's props.
 * @returns The card while the connection is lost, and the status.
 */
export function ConnectionNotice({ connection, trying, onRetry, onDismiss }: ConnectionNoticeProps) {
  // Whether the focus is in the card, which a removed element no longer says by a blur.
  const focused = useRef(false);
  const shown = connection !== null;

  useEffect(() => {
    if (!shown && focused.current) {
      focused.current = false;
      document.querySelector<HTMLTextAreaElement>('.composer textarea')?.focus();
    }
  }, [shown]);

  return (
    <div
      className="mx-auto w-full max-w-[46rem] px-4 sm:px-6"
      onFocus={() => {
        focused.current = true;
      }}
      onBlur={(event) => {
        focused.current = event.currentTarget.contains(event.relatedTarget);
      }}
    >
      <p className="sr-only" role="status">
        {shown ? 'Connection lost. Moody may still be working.' : ''}
      </p>
      {connection === null ? null : (
        <ConnectionCard connection={connection} trying={trying} onRetry={onRetry} onDismiss={onDismiss} />
      )}
    </div>
  );
}

/** Props of {@link ConnectionCard}. */
interface ConnectionCardProps extends ConnectionNoticeProps {
  /** The lost connection. */
  connection: ConnectionLost;
}

/**
 * Renders the card itself, its details folded each time it appears.
 *
 * @param props The component's props.
 * @returns The card.
 */
function ConnectionCard({ connection, trying, onRetry, onDismiss }: ConnectionCardProps) {
  const titleId = useId();
  const detailsId = useId();
  const [open, setOpen] = useState(false);
  return (
    <section className="connection-card" aria-labelledby={titleId}>
      <h2 id={titleId} className="connection-title">
        <CloudOff className="size-4 flex-none text-muted" aria-hidden="true" />
        Connection lost
      </h2>
      <p className="mt-1.5 text-muted">
        Moody may still be working. Check your internet connection, VPN, or proxy, then try again.
      </p>
      <div className="mt-3 flex items-center justify-between gap-3">
        <button
          type="button"
          className="connection-toggle"
          aria-expanded={open}
          aria-controls={open ? detailsId : undefined}
          onClick={() => {
            setOpen(!open);
          }}
        >
          View details
          <ChevronRight className="size-4 text-muted" data-open={open} aria-hidden="true" />
        </button>
        <button
          type="button"
          className="btn btn-sm connection-retry"
          aria-disabled={trying}
          onClick={() => {
            if (!trying) {
              onRetry();
            }
          }}
        >
          {trying ? 'Trying…' : 'Try again'}
        </button>
      </div>
      {open ? (
        <div id={detailsId} className="connection-details">
          <p>{connection.detail}</p>
          <p>
            Since{' '}
            {new Date(connection.since).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit', second: '2-digit' })}
          </p>
        </div>
      ) : null}
      <button type="button" className="icon-btn connection-close" aria-label="Close" title="Close" onClick={onDismiss}>
        <X className="size-4" aria-hidden="true" />
      </button>
    </section>
  );
}

/** Props of {@link CatchingUp}. */
interface CatchingUpProps {
  /** Whether the conversation is catching up. */
  active: boolean;
}

/**
 * Renders the line at the conversation's end that says it is reading what is new after a return.
 *
 * @param props The component's props.
 * @returns The line, empty while there is nothing to catch up on.
 */
export function CatchingUp({ active }: CatchingUpProps) {
  return (
    <p className="catching-up" role="status">
      {active ? <span className="catching-up-text">Catching up…</span> : null}
    </p>
  );
}
