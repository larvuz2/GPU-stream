/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The composer at the foot of the conversation.
 *
 * Enter sends and Shift+Enter starts a new line; Enter that confirms an input method's
 * composition (a word chosen in a Japanese or Chinese IME) does neither. While a turn runs the send
 * button becomes a stop button, since the control plane takes one turn at a time. The field grows
 * with its text up to a limit, then scrolls. Its text is held by the workspace, so a suggestion
 * from elsewhere (the welcome's openings) can fill it.
 *
 * While the agent's open question recommends an answer (`agree`), Enter in the empty field sends
 * that answer: agreeing with the agent is then as short as saying yes, and the field's placeholder
 * says so. Anything typed is sent as it is, as ever.
 *
 * Files are attached with the plus button at the box's left, by pasting them (a picture copied
 * from anywhere), or by dropping them on the conversation (`Workspace.tsx`), and show as chips
 * above the text (`Attachments.tsx`). Each goes into the library as it is attached
 * (`useAttachments.ts`), and Send stays off until every one is there: the message names its files
 * by their entries, so one still on its way, or one that was refused and not removed, would be sent
 * as less than the person sees. A message may be files alone.
 * @module
 */
import { useId, useLayoutEffect, useRef, useState, type ClipboardEvent, type KeyboardEvent } from 'react';
import { ArrowUp, Plus, Square } from 'lucide-react';
import { AttachmentChips } from './Attachments';
import { ErrorNotice, Notice } from './Notice';
import type { Attaching } from './useAttachments';
import { turnRunningText } from './useProject';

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
  /** Sends the text, with the entries of the files attached to it. */
  onSend: (text: string, attachments: readonly string[]) => Promise<void>;
  /** The files attached to the message. */
  attachments: Attaching;
  /** Stops the running turn. */
  onStop: () => Promise<void>;
}

/**
 * Renders the composer.
 *
 * @param props The component's props.
 * @returns The composer.
 */
export function Composer({ value, onChange, running, blocked, agree, onSend, onStop, attachments }: ComposerProps) {
  const fieldId = useId();
  const field = useRef<HTMLTextAreaElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const text = value.trim();
  const idle = blocked === null && !running && !busy;
  const attached = attachments.items.length > 0;
  const filesReady = !attachments.uploading && !attachments.failed;
  const canSend = idle && (text !== '' || attached) && filesReady;
  const canAgree = idle && text === '' && !attached && agree !== null;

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
   */
  async function send(): Promise<void> {
    const message = canSend ? text : canAgree ? agree : null;
    if (message === null) {
      return;
    }
    const sent = canSend ? attachments.items.map((item) => item.key) : [];
    setBusy(true);
    setError(null);
    try {
      await onSend(message, canSend ? attachments.ids : []);
      onChange('');
      attachments.clear(sent);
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
   * Attaches the files pasted into the field, a picture copied from anywhere among them, and leaves
   * any text that comes with them to the field. A pasted picture the browser names `image.png` is
   * named as pasted, which its tag in the library then says.
   *
   * @param event The paste.
   */
  function onPaste(event: ClipboardEvent<HTMLTextAreaElement>): void {
    const files = Array.from(event.clipboardData.files);
    if (files.length === 0 || blocked !== null) {
      return;
    }
    if (!event.clipboardData.types.includes('text/plain')) {
      event.preventDefault();
    }
    attachments.add(
      files.map((file) =>
        /^image\.\w+$/.test(file.name) ? new File([file], `pasted-${file.name}`, { type: file.type }) : file,
      ),
    );
  }

  /**
   * Sends on Enter, and leaves Shift+Enter and an input method's Enter to the field.
   *
   * @param event The key press.
   */
  function onKey(event: KeyboardEvent<HTMLTextAreaElement>): void {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      void send();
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
        <AttachmentChips items={attachments.items} onRemove={attachments.remove} />
        <label htmlFor={fieldId} className="sr-only">
          Message the agent
        </label>
        <textarea
          ref={field}
          id={fieldId}
          rows={1}
          placeholder={
            running
              ? 'The agent is working…'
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
          onPaste={onPaste}
        />
        <div className="flex items-center gap-2 px-2.5 pb-2.5">
          <input
            ref={picker}
            type="file"
            multiple
            hidden
            tabIndex={-1}
            onChange={(event) => {
              attachments.add(Array.from(event.target.files ?? []));
              event.target.value = '';
            }}
          />
          <button
            type="button"
            className="icon-btn"
            aria-label="Attach files"
            title="Attach files"
            disabled={blocked !== null}
            onClick={() => {
              picker.current?.click();
            }}
          >
            <Plus aria-hidden="true" />
          </button>
          {attachments.uploading || attachments.failed ? (
            <p className="min-w-0 text-[0.6875rem] text-faint" role="status">
              {attachments.uploading
                ? 'Uploading the files…'
                : 'Remove the file that was refused to send.'}
            </p>
          ) : (
            <p className="hidden pl-1.5 text-[0.6875rem] text-faint sm:block">
              <kbd className="font-sans">Enter</kbd> to send · <kbd className="font-sans">Shift</kbd>+
              <kbd className="font-sans">Enter</kbd> for a new line
            </p>
          )}
          {running ? (
            <button
              type="button"
              className="send-btn send-btn-stop ml-auto"
              aria-label="Stop the agent"
              title="Stop the agent"
              disabled={busy}
              onClick={() => {
                void stop();
              }}
            >
              <Square className="size-3.5 fill-current" aria-hidden="true" />
            </button>
          ) : (
            <button
              type="button"
              className="send-btn ml-auto"
              aria-label="Send"
              title={attachments.uploading ? 'Waiting for the files to upload' : 'Send'}
              disabled={!canSend}
              onClick={() => {
                void send();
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
  );
}
