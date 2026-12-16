/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Agent tab's optional block for the person's own ChatGPT plan, beside their own Claude key,
 * shown only to an account the control plane offers it to (`Me.chatgpt.offered`).
 *
 * Without a plan it says in two sentences what one does (the agent's model requests use the
 * plan's included usage instead of credits, which still pay for machines and what the agent
 * makes, and only the person's own sessions use it) over **Continue with ChatGPT**. That asks the
 * control plane for OpenAI's sign-in page and opens it in a new tab. OpenAI then sends that tab to
 * an address on the person's own computer (`127.0.0.1`), which nothing answers there, so the second
 * step stays on screen from the moment the button is pressed: it says the unreachable page is
 * expected, and asks for that page's full address in a field with **Finish**. A tab opened with
 * `noopener` hands nothing back, so this page cannot tell a blocked pop-up from an opened one; the
 * second step therefore also links the sign-in page itself, for a browser that kept the tab from
 * opening. **Start over** asks for a fresh sign-in page, as for one that got too old.
 *
 * The pasted address carries OpenAI's one-time answer, so it is handled as the Claude key is: the
 * field is not bound to the page's state, is cleared as the request is sent, and the value is never
 * logged, kept in the browser, or put in this page's address; the field asks the browser and
 * password managers not to remember it.
 *
 * With a plan it says it is connected, as which ChatGPT account where known, links ChatGPT's own
 * usage settings (**Manage usage**), and offers **Disconnect**. The first connection made in this
 * page's life is confirmed once in a notice the person dismisses (**Got it**), as OpenAI asks
 * apps to; a later one in the same visit is not. A refusal is shown in the control plane's own
 * words.
 * @module
 */
import { useId, useState, type SubmitEvent } from 'react';
import type { ChatGPTPlan, Me } from '../../lib/api';
import { MANAGE_USAGE_URL } from '../chatgptPlan';
import { ErrorNotice, Notice } from '../Notice';

/** Whether a connection was confirmed in this page's life already, which shows the confirmation once. */
let confirmedThisVisit = false;

/** Props of {@link ChatGPTPlanBlock}. */
interface ChatGPTPlanBlockProps {
  /** The account, or `null` until it has loaded. */
  me: Me | null;
  /** Starts connecting and returns OpenAI's sign-in page; rejects with an `ApiError` the control plane words. */
  onStart: () => Promise<string>;
  /** Finishes connecting from the address pasted; rejects with an `ApiError` the control plane words. */
  onFinish: (address: string) => Promise<ChatGPTPlan>;
  /** Disconnects the plan. */
  onDisconnect: () => Promise<void>;
}

/** What the block is waiting on, if anything. */
type Busy = 'opening' | 'finishing' | 'disconnecting' | null;

/**
 * Renders the block.
 *
 * @param props The component's props.
 * @returns The block's content.
 */
export function ChatGPTPlanBlock({ me, onStart, onFinish, onDisconnect }: ChatGPTPlanBlockProps) {
  const fieldId = useId();
  const stepId = useId();
  const [busy, setBusy] = useState<Busy>(null);
  const [error, setError] = useState<unknown>(null);
  const [filled, setFilled] = useState(false);
  // OpenAI's sign-in page once asked for, which puts the second step on screen.
  const [signIn, setSignIn] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);
  const plan = me?.chatgpt ?? null;

  /**
   * Runs one of the block's requests, showing its refusal where it is refused.
   *
   * @param kind What the block waits on meanwhile.
   * @param work The request.
   */
  async function run(kind: Exclude<Busy, null>, work: () => Promise<void>): Promise<void> {
    setBusy(kind);
    setError(null);
    try {
      await work();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(null);
    }
  }

  /** Asks for OpenAI's sign-in page and opens it in a new tab. */
  function start(): void {
    void run('opening', async () => {
      const address = await onStart();
      setSignIn(address);
      window.open(address, '_blank', 'noopener,noreferrer');
    });
  }

  /**
   * Sends the address in the field, and clears the field as it goes.
   *
   * @param event The form's submission.
   */
  function finish(event: SubmitEvent<HTMLFormElement>): void {
    event.preventDefault();
    const field = event.currentTarget.elements.namedItem('address');
    if (!(field instanceof HTMLInputElement) || field.value.trim() === '') {
      return;
    }
    const address = field.value.trim();
    field.value = '';
    setFilled(false);
    void run('finishing', async () => {
      await onFinish(address);
      setSignIn(null);
      if (!confirmedThisVisit) {
        confirmedThisVisit = true;
        setConfirming(true);
      }
    });
  }

  /** Disconnects the plan. */
  function disconnect(): void {
    setConfirming(false);
    void run('disconnecting', onDisconnect);
  }

  return (
    <div className="max-w-lg">
      {me === null || plan === null ? (
        <p className="text-sm text-muted">—</p>
      ) : plan.connected ? (
        <>
          {confirming ? (
            <div className="mb-3">
              <Notice
                tone="ok"
                title="You’re using your ChatGPT plan."
                action={
                  <button
                    type="button"
                    className="btn btn-ghost btn-sm -my-1 flex-none"
                    onClick={() => {
                      setConfirming(false);
                    }}
                  >
                    Got it
                  </button>
                }
              >
                Model requests in Moody now use your ChatGPT plan whenever you pick one of its models. You can review and
                manage that usage in ChatGPT settings.
              </Notice>
            </div>
          ) : null}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="flex min-w-0 items-center gap-2 text-sm">
              <span className="size-2 flex-none bg-led" aria-hidden="true" />
              {plan.email === null ? (
                'Connected'
              ) : (
                <span className="min-w-0 truncate">
                  Connected as <span className="font-medium">{plan.email}</span>
                </span>
              )}
            </p>
            <div className="flex items-center gap-2">
              <a className="btn btn-quiet btn-sm" href={MANAGE_USAGE_URL} target="_blank" rel="noopener noreferrer">
                Manage usage
              </a>
              <button type="button" className="btn btn-quiet btn-sm" disabled={busy !== null} onClick={disconnect}>
                {busy === 'disconnecting' ? 'Disconnecting…' : 'Disconnect'}
              </button>
            </div>
          </div>
        </>
      ) : (
        <>
          <p className="text-sm leading-relaxed text-muted">
            Your agent’s model requests then use the usage included in your ChatGPT plan instead of Moody credits, which
            still pay for machines and what the agent makes. Only your own sessions use your plan.
          </p>
          {signIn === null ? (
            <button type="button" className="btn btn-ghost btn-sm mt-3 h-10" disabled={busy !== null} onClick={start}>
              {busy === 'opening' ? 'Opening…' : 'Continue with ChatGPT'}
            </button>
          ) : (
            <form className="mt-4" onSubmit={finish}>
              <p id={stepId} className="text-sm leading-relaxed">
                Sign in to ChatGPT in the new tab. When you are done, that tab shows a page that can’t be reached, at an
                address starting with <span className="font-mono">http://127.0.0.1</span>. That is expected. Copy the
                full address from that tab’s address bar and paste it here.
              </p>
              <p className="mt-2 text-xs leading-relaxed text-faint">
                No new tab?{' '}
                <a className="link" href={signIn} target="_blank" rel="noopener noreferrer">
                  Open the ChatGPT sign-in page
                </a>
              </p>
              <label htmlFor={fieldId} className="sr-only">
                The address from the address bar
              </label>
              <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                <input
                  id={fieldId}
                  name="address"
                  type="text"
                  inputMode="url"
                  className="field min-w-0 font-mono text-sm sm:flex-1"
                  placeholder="http://127.0.0.1:…"
                  autoComplete="off"
                  data-1p-ignore
                  data-lpignore="true"
                  spellCheck={false}
                  autoCapitalize="off"
                  aria-describedby={stepId}
                  disabled={busy !== null}
                  onChange={(event) => {
                    setFilled(event.currentTarget.value.trim() !== '');
                  }}
                />
                <button type="submit" className="btn btn-ghost btn-sm h-10" disabled={busy !== null || !filled}>
                  {busy === 'finishing' ? 'Connecting…' : 'Finish'}
                </button>
              </div>
              <button
                type="button"
                className="btn btn-quiet btn-sm mt-2"
                disabled={busy !== null}
                onClick={() => {
                  setSignIn(null);
                  start();
                }}
              >
                Start over
              </button>
            </form>
          )}
        </>
      )}
      {error === null ? null : (
        <div className="mt-3">
          <ErrorNotice error={error} />
        </div>
      )}
    </div>
  );
}
