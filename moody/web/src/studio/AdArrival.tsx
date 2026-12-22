/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What connecting an ad platform has come to (`useAdConnect.ts`), as the person reads it: that the
 * sign-in is waiting in another tab, that what they connected is being read, the account it
 * connected, that nothing new was found, or why it could not be read, each with what to press next.
 *
 * It is drawn in two places and says the same in both: large, as a step of the connect dialog
 * (`ConnectSocial.tsx`), and as a small card under the Socials panel's Ads group once that dialog is
 * closed (`SocialsPanel.tsx`). Where the browser kept the sign-in's tab from opening, the page is a
 * link to press instead, which no blocker stops.
 * @module
 */
import { useState, type RefCallback } from 'react';
import { ArrowUpRight, X } from 'lucide-react';
import type { AdPlatform } from '../lib/api';
import { cx } from '../lib/cx';
import { ADS_SERVICE, adName, type AdArrival } from './adConnect';
import { describeError } from './messages';
import { ErrorNotice, Notice } from './Notice';
import type { AdConnect } from './useAdConnect';

/** Props of {@link AdArrivalWords}. */
interface AdArrivalWordsProps {
  /** Where it has come to. */
  arrival: AdArrival;
  /** The platform's name. */
  name: string;
}

/**
 * Renders the sentence that says where it has come to, but for a failure, whose words are the
 * server's.
 *
 * @param props The component's props.
 * @returns The words, or nothing for a failure.
 */
function AdArrivalWords({ arrival, name }: AdArrivalWordsProps) {
  switch (arrival.phase) {
    case 'waiting':
      return arrival.signIn.blocked === null ? (
        <>Finish signing in to {name} in the other tab, then come back here.</>
      ) : (
        <>Your browser kept the {ADS_SERVICE} tab from opening. Open it from here, sign in, then come back.</>
      );
    case 'checking':
      return <>Checking your {name} connection&hellip;</>;
    case 'connected': {
      const more = arrival.fresh.length - 1;
      return (
        <>
          {name} connected: {adName(arrival.first)}
          {more > 0 ? ` and ${String(more)} more` : ''}. This project&rsquo;s agent can read its campaigns now; it asks
          before it changes one or spends money.
        </>
      );
    }
    case 'nothing':
      return (
        <>
          No new {name} account was found. If the sign-in isn&rsquo;t finished, or its tab was closed, open it again; if
          it is, check once more.
        </>
      );
    case 'failed':
      return null;
  }
}

/** Props of {@link AdArrivalActions}. */
interface AdArrivalActionsProps {
  /** The connecting. */
  connect: AdConnect;
  /** Where it has come to, any but connected. */
  arrival: Exclude<AdArrival, { phase: 'connected' }>;
  /** Whether the controls are the dialog's, full width, rather than the panel's small ones. */
  large: boolean;
  /** Takes the control to press next, which the dialog gives the focus. */
  primary?: RefCallback<HTMLElement>;
}

/**
 * Renders what to press next: that the sign-in is finished, or to check again, and the sign-in page
 * once more, on a link of its own.
 *
 * @param props The component's props.
 * @returns The controls, with the refusal under them where the page could not be opened again.
 */
function AdArrivalActions({ connect, arrival, large, primary }: AdArrivalActionsProps) {
  const [opening, setOpening] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const main = large ? 'btn btn-primary w-full' : 'btn btn-ghost btn-sm h-7 px-2.5 text-xs';
  const other = large ? 'btn btn-quiet w-full' : 'btn btn-quiet btn-sm h-7 px-2 text-xs';
  const checking = arrival.phase === 'checking';
  const blocked = arrival.phase === 'waiting' ? arrival.signIn.blocked : null;

  /**
   * Opens the sign-in page again, on a link made for it; stays here with the refusal where it cannot.
   *
   * @param platform The platform.
   */
  async function again(platform: AdPlatform): Promise<void> {
    setOpening(true);
    setError(null);
    try {
      await connect.open(platform);
    } catch (failure) {
      setError(failure);
    } finally {
      setOpening(false);
    }
  }

  return (
    <>
      <div className={cx('flex', large ? 'mt-5 flex-col gap-2' : 'mt-2 flex-wrap gap-1')}>
        {blocked === null ? (
          <>
            <button
              ref={primary}
              type="button"
              className={main}
              disabled={checking || opening}
              onClick={connect.check}
            >
              {checking ? <span className={cx('spinner', !large && 'size-3')} aria-hidden="true" /> : null}
              {checking ? 'Checking' : arrival.phase === 'waiting' ? 'I’ve finished' : 'Check again'}
            </button>
            <button
              type="button"
              className={other}
              disabled={checking || opening}
              onClick={() => {
                void again(arrival.platform);
              }}
            >
              {opening ? <span className={cx('spinner', !large && 'size-3')} aria-hidden="true" /> : null}
              Open the sign-in again
            </button>
          </>
        ) : (
          <a
            ref={primary}
            className={main}
            href={blocked}
            target="_blank"
            rel="noopener noreferrer"
            onClick={connect.followed}
          >
            Open the sign-in page
            <ArrowUpRight className={large ? 'size-4' : 'size-3.5'} aria-hidden="true" />
          </a>
        )}
      </div>
      {error === null ? null : (
        <div className="mt-3">
          <ErrorNotice error={error} />
        </div>
      )}
    </>
  );
}

/** Props of {@link AdArrivalStep}. */
interface AdArrivalStepProps {
  /** The connecting. */
  connect: AdConnect;
  /** Where it has come to. */
  arrival: AdArrival;
  /** The platform's name. */
  name: string;
  /** Takes the control to press next, which the dialog gives the focus. */
  primary: RefCallback<HTMLElement>;
  /** Closes the dialog. */
  onDone: () => void;
}

/**
 * Renders it as the body of the connect dialog's step.
 *
 * @param props The component's props.
 * @returns The words and the controls.
 */
export function AdArrivalStep({ connect, arrival, name, primary, onDone }: AdArrivalStepProps) {
  const words = <AdArrivalWords arrival={arrival} name={name} />;
  return (
    <>
      <div role="status" className="mt-3">
        {arrival.phase === 'connected' ? (
          <Notice tone="ok">{words}</Notice>
        ) : arrival.phase === 'nothing' ? (
          <Notice tone="info">{words}</Notice>
        ) : arrival.phase === 'failed' ? (
          <ErrorNotice error={arrival.error} />
        ) : (
          <p className="lede text-sm">{words}</p>
        )}
      </div>
      {arrival.phase === 'connected' ? (
        <button
          ref={primary}
          type="button"
          className="btn btn-primary mt-5 w-full"
          onClick={onDone}
        >
          Done
        </button>
      ) : (
        <AdArrivalActions connect={connect} arrival={arrival} large primary={primary} />
      )}
    </>
  );
}

/** Props of {@link AdArrivalNote}. */
interface AdArrivalNoteProps {
  /** The connecting. */
  connect: AdConnect;
  /** Where it has come to. */
  arrival: AdArrival;
  /** The platform's name. */
  name: string;
}

/**
 * Renders it as a small card under the Ads group, with a way to put it away.
 *
 * @param props The component's props.
 * @returns The card.
 */
export function AdArrivalNote({ connect, arrival, name }: AdArrivalNoteProps) {
  if (arrival.phase === 'checking') {
    return (
      <p role="status" className="env-note mt-2 flex items-center gap-2">
        <span className="spinner size-3" aria-hidden="true" />
        <span>
          <AdArrivalWords arrival={arrival} name={name} />
        </span>
      </p>
    );
  }
  const dismiss = (
    <button
      type="button"
      className="icon-btn icon-btn-sm -my-1 -mr-1"
      aria-label="Dismiss"
      title="Dismiss"
      onClick={connect.dismiss}
    >
      <X aria-hidden="true" />
    </button>
  );
  return (
    <div role="status" className="mt-2">
      <Notice tone={arrival.phase === 'connected' ? 'ok' : arrival.phase === 'failed' ? 'bad' : 'info'} action={dismiss}>
        <span className="text-sm">
          {arrival.phase === 'failed' ? (
            <>
              {name} could not be checked. {describeError(arrival.error)}
            </>
          ) : (
            <AdArrivalWords arrival={arrival} name={name} />
          )}
        </span>
        {arrival.phase === 'connected' ? null : <AdArrivalActions connect={connect} arrival={arrival} large={false} />}
      </Notice>
    </div>
  );
}
