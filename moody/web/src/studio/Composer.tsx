/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The composer at the foot of the conversation.
 *
 * Enter sends and Shift+Enter starts a new line; Enter that confirms an input method's
 * composition (a word chosen in a Japanese or Chinese IME) does neither. The field grows with its
 * text up to a limit, then scrolls. Its text is held by the workspace, so a suggestion from
 * elsewhere (the welcome's openings) can fill it.
 *
 * While a turn runs the field stays open and a stop button stands beside the send button. What is
 * sent then is queued in the running turn, which reads it at the agent's next step (`next`), and
 * Enter does that. "Stop and send", a quiet button that shows once there is something to send, and
 * Ctrl+Enter (Command+Enter on a Mac) send it to be read at once instead (`now`): the agent stops
 * what it is writing and reads the message, which is how the person changes its course without
 * ending the turn. The stop button ends the turn as before.
 *
 * While the agent's open question recommends an answer (`agree`), Enter in the empty field sends
 * that answer: agreeing with the agent is then as short as saying yes, and the field's placeholder
 * says so. Anything typed is sent as it is, as ever.
 * @module
 */
import { useId, useLayoutEffect, useRef, useState, type KeyboardEvent } from 'react';
import { ArrowUp, Square } from 'lucide-react';
import type { MessagePriority } from '../lib/api';
import { ErrorNotice, Notice } from './Notice';
import { turnRunningText } from './useProject';

/** The key held with Enter to stop and send, by the name the person's keyboard gives it. */
const NOW_KEY = typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.userAgent) ? '⌘' : 'Ctrl';

/** Props of {@link Composer}. */
interface ComposerProps {
  /** The text being written. */
  value: string;
  /** Replaces the text. */
  onChange: (value: string) => void;
  /** Whether a turn is running. */
  running: boolean;
  /** Why nothing can be sent now, or `null` when a message can be. */
  blocked: string | null;
  /** The answer the agent recommends to its open question, which Enter in the empty field sends; `null` for none. */
  agree: string | null;
  /** Sends the text; while a turn runs, to be read as `priority` says. */
  onSend: (text: string, priority?: MessagePriority) => Promise<void>;
  /** Stops the running turn. */
  onStop: () => Promise<void>;
}

/**
 * Renders the composer.
 *
 * @param props The component's props.
 * @returns The composer.
 */
export function Composer({ value, onChange, running, blocked, agree, onSend, onStop }: ComposerProps) {
  const fieldId = useId();
  const field = useRef<HTMLTextAreaElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const text = value.trim();
  const idle = blocked === null && !running && !busy;
  const canSend = blocked === null && !busy && text !== '';
  const canAgree = idle && text === '' && agree !== null;

  useLayoutEffect(() => {
    const element = field.current;
    if (element !== null) {
      element.style.height = 'auto';
      element.style.height = `${element.scrollHeight}px`;
    }
  }, [value]);

  /**
   * Sends the text and clears the field, or keeps it with the reason it was refused. With the
   * field empty, it sends the answer the agent recommends, where its open question has one.
   *
   * @param priority How soon the running turn reads it, while one runs.
   */
  async function send(priority?: MessagePriority): Promise<void> {
    const message = canSend ? text : canAgree ? agree : null;
    if (message === null) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onSend(message, running ? priority : undefined);
      onChange('');
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
      field.current?.focus();
    }
  }

  /** Stops the turn. */
  async function stop(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onStop();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  /**
   * Sends on Enter, to be read at once with Ctrl or Command held while a turn runs, and leaves
   * Shift+Enter and an input method's Enter to the field.
   *
   * @param event The key press.
   */
  function onKey(event: KeyboardEvent<HTMLTextAreaElement>): void {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      void send(event.ctrlKey || event.metaKey ? 'now' : 'next');
    }
  }

  const refusal = turnRunningText(error);
  return (
    <div className="mx-auto w-full max-w-[46rem] px-4 pb-4 sm:px-6">
      {blocked === null ? null : (
        <div className="mb-2.5">
          <Notice tone="warn">{blocked}</Notice>
        </div>
      )}
      {error === null ? null : (
        <div className="mb-2.5">
          {refusal === null ? <ErrorNotice error={error} /> : <Notice tone="warn">{refusal}</Notice>}
        </div>
      )}
      <div className="composer">
        <label htmlFor={fieldId} className="sr-only">
          Message the agent
        </label>
        <textarea
          ref={field}
          id={fieldId}
          rows={1}
          placeholder={
            running
              ? 'The agent is working. Write here and it reads it as it goes'
              : canAgree
                ? 'Enter to agree with the recommendation, or answer in your own words'
                : 'Describe what to make next, or answer the agent'
          }
          value={value}
          disabled={blocked !== null}
          onChange={(event) => {
            onChange(event.target.value);
          }}
          onKeyDown={onKey}
        />
        <div className="flex items-center gap-2 px-2.5 pb-2.5">
          {running ? (
            <p className="hidden pl-1.5 text-[0.6875rem] text-faint sm:block">
              <kbd className="font-sans">Enter</kbd> to queue · <kbd className="font-sans">{NOW_KEY}</kbd>+
              <kbd className="font-sans">Enter</kbd> to stop and send
            </p>
          ) : (
            <p className="hidden pl-1.5 text-[0.6875rem] text-faint sm:block">
              <kbd className="font-sans">Enter</kbd> to send · <kbd className="font-sans">Shift</kbd>+
              <kbd className="font-sans">Enter</kbd> for a new line
            </p>
          )}
          <div className="ml-auto flex items-center gap-1.5">
            {running && text !== '' ? (
              <button
                type="button"
                className="send-now"
                title={`Stop what the agent is writing and have it read this now (${NOW_KEY}+Enter)`}
                disabled={!canSend}
                onClick={() => {
                  void send('now');
                }}
              >
                Stop and send
              </button>
            ) : null}
            {running ? (
              <button
                type="button"
                className="send-btn send-btn-stop"
                aria-label="Stop the agent"
                title="Stop the agent"
                disabled={busy}
                onClick={() => {
                  void stop();
                }}
              >
                <Square className="size-3.5 fill-current" aria-hidden="true" />
              </button>
            ) : null}
            {running && text === '' ? null : (
              <button
                type="button"
                className="send-btn"
                aria-label={running ? 'Queue the message' : 'Send'}
                title={running ? 'Queue the message: the agent reads it at its next step' : 'Send'}
                disabled={!canSend}
                onClick={() => {
                  void send('next');
                }}
              >
                {busy ? (
                  <span className="spinner size-3.5" aria-hidden="true" />
                ) : (
                  <ArrowUp className="size-4" aria-hidden="true" />
                )}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
