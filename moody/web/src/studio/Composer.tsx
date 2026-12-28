/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The composer at the foot of the conversation. Nothing sits under it, even on a phone, so its
 * bottom spacing is never less than the screen's safe area (`env(safe-area-inset-bottom)`).
 *
 * Enter sends and Shift+Enter starts a new line; Enter that confirms an input method's
 * composition (a word chosen in a Japanese or Chinese IME) does neither. A message sent leaves the
 * field at once, since the conversation shows it from that moment; one that is refused comes back
 * to the field, ahead of anything typed since. The field grows with its text up to a limit, then
 * scrolls. Its text is held by the workspace, so a suggestion from
 * elsewhere (the welcome's openings) can fill it.
 *
 * While a turn runs the field stays open, and one button stands at its corner: the send arrow while
 * there is something to send, the stop square while the field is empty, as a coding agent's
 * composer does. What is sent then joins the running turn, which reads it once the step in flight
 * is done (`next`), before its next move, and Enter does that. Ctrl+Enter (Command+Enter on a Mac)
 * has it read at once instead (`now`): the agent stops what it is writing and reads the message,
 * still in the same turn. The send arrow's tooltip names that shortcut, and nothing else does,
 * since a second way to send beside the arrow read as a second button to stop. The stop square
 * ends the turn.
 *
 * Files are attached with the plus button at the box's left, by pasting them (a picture copied
 * from anywhere), or by dropping them on the conversation (`Workspace.tsx`), and a paste of text
 * too long for the box is attached as a text file of its own (`pastedText.ts`). They show as chips
 * above the text (`Attachments.tsx`), whether the agent is working or not. Each goes into the
 * library as it is attached (`useAttachments.ts`), and the send arrow stays off until every one is
 * there: the message names its files by their entries, so one still on its
 * way, or one that was refused and not removed, would be sent as less than the person sees. A
 * message may be files alone, sent mid-turn as any other.
 *
 * While subagents work, a small blue tag over the box counts them ("3 subagents working") and opens
 * their list in the right column; it sits above the box, never in it, so the field and its send
 * arrow stay as they are, and the person goes on talking to the agent while they work.
 *
 * While the agent's open question recommends an answer (`agree`), Enter in the empty field sends
 * that answer: agreeing with the agent is then as short as saying yes, and the field's placeholder
 * says so. Anything typed is sent as it is, as ever.
 *
 * While a movie is on the Screen (`MovieScreen.tsx`), one small chip in the box's lower row says
 * where the person is on it, the playhead's time and the shot there ("0:43 · Shot 7"), and a
 * message carries that place as its `screen`, so "replace this shot" means the shot in view. The
 * place is read from the player as the message is sent (`pointing.ts`), never from the chip's
 * last reading. The chip's cross leaves the place out of the next message, and a press brings it
 * back; it never takes the focus from the field or stands in the way of typing.
 *
 * Where the project's agent has the `blood` skill, a quiet "Blood" toggle stands beside the attach
 * button, off as the page opens. On, the next message is sent with a line asking for Blood as its
 * last (`bloodAsk.ts`), and the toggle goes off with it, since the conversation goes on in Blood
 * from there.
 * @module
 */
import { useEffect, useId, useLayoutEffect, useRef, useState, type ClipboardEvent, type KeyboardEvent } from 'react';
import { ArrowUp, Crosshair, Droplet, Plus, Square, X } from 'lucide-react';
import type { MessagePriority, ScreenPointer } from '../lib/api';
import { AttachmentChips } from './Attachments';
import { withBlood } from './bloodAsk';
import { ErrorNotice, Notice } from './Notice';
import { PASTED_TEXT_TYPE, pastedTextFile } from './pastedText';
import { stamp } from './playerClock';
import { usePointing, type PointerStore } from './pointing';
import type { Attaching } from './useAttachments';
import { turnRunningText } from './useProject';

/** The key held with Enter to have a message read at once, by the name the person's keyboard gives it. */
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
  /**
   * Takes the words in place of sending them, while another project opens in this one's place, so
   * they go to the project being opened rather than the one being left; `null` the rest of the time.
   */
  onHeld?: ((text: string) => void) | null;
  /** The answer the agent recommends to its open question, which Enter in the empty field sends; `null` for none. */
  agree: string | null;
  /**
   * Sends the text with the entries of the files attached to it; while a turn runs, to be read as
   * `priority` says.
   */
  onSend: (
    text: string,
    attachments: readonly string[],
    priority?: MessagePriority,
    screen?: ScreenPointer,
  ) => Promise<void>;
  /** Stops the running turn. */
  onStop: () => Promise<void>;
  /** The files attached to the message. */
  attachments: Attaching;
  /** How many subagents are working now, which the tag over the box counts while there are any. */
  subagents: number;
  /** Shows the subagents at work in the right column. */
  onSubagents: () => void;
  /** Whether the message box takes the focus as it appears, as it does in a new conversation. */
  autoFocus?: boolean;
  /**
   * Changes when the words were put in the field from outside it, which takes the focus then, with
   * the caret at their end.
   */
  filled?: number;
  /** What the empty message box says, where not what it says in a conversation under way. */
  placeholder?: string;
  /** Where the person is on the movie on the Screen, which a message carries; `null` where the page keeps none. */
  pointer?: PointerStore | null;
  /** Whether the agent has the `blood` skill, so the toggle that asks for it is shown. */
  blood?: boolean;
}

/**
 * Renders the composer.
 *
 * @param props The component's props.
 * @returns The composer.
 */
export function Composer({
  value,
  onChange,
  running,
  blocked,
  onHeld = null,
  agree,
  onSend,
  onStop,
  attachments,
  subagents,
  onSubagents,
  autoFocus = false,
  filled = 0,
  placeholder,
  pointer = null,
  blood = false,
}: ComposerProps) {
  const fieldId = useId();
  const field = useRef<HTMLTextAreaElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  // Whether the place on the movie is left out of the next message.
  const [unpointed, setUnpointed] = useState(false);
  const pointing = usePointing(pointer);
  // Whether the next message asks for Blood.
  const [bloodAsked, setBloodAsked] = useState(false);
  const asking = blood && bloodAsked;
  const text = value.trim();
  // The field as it stands, for words handed back after a send that was refused.
  const current = useRef(value);
  useEffect(() => {
    current.current = value;
  });
  const idle = blocked === null && onHeld === null && !running && !busy;
  const attached = attachments.items.length > 0;
  const filesReady = !attachments.uploading && !attachments.failed;
  // Something to send: words, or files alone
  const content = text !== '' || attached;
  const canSend = blocked === null && !busy && content && filesReady;
  const canAgree = idle && text === '' && !attached && agree !== null;

  useEffect(() => {
    if (autoFocus) {
      field.current?.focus();
    }
  }, [autoFocus]);

  useEffect(() => {
    const element = field.current;
    if (filled !== 0 && element !== null) {
      element.focus();
      element.setSelectionRange(element.value.length, element.value.length);
      element.scrollTop = element.scrollHeight;
    }
  }, [filled]);

  useLayoutEffect(() => {
    const element = field.current;
    if (element !== null) {
      element.style.height = 'auto';
      element.style.height = `${element.scrollHeight}px`;
    }
  }, [value]);

  /**
   * Sends the text and the files attached to it and clears both, or keeps them with the reason
   * they were refused. With the field empty and nothing attached, it sends the answer the agent
   * recommends, where its open question has one.
   *
   * @param priority How soon the running turn reads it, while one runs.
   */
  async function send(priority?: MessagePriority): Promise<void> {
    if (onHeld !== null) {
      if (text !== '') {
        onHeld(asking ? withBlood(value) : value);
        onChange('');
        setBloodAsked(false);
      }
      return;
    }
    const message = canSend ? text : canAgree ? agree : null;
    if (message === null) {
      return;
    }
    const sent = canSend ? attachments.items.map((item) => item.key) : [];
    const written = canSend ? value : '';
    const screen = pointer === null || unpointed ? null : pointer.read();
    setBusy(true);
    setError(null);
    if (written !== '') {
      onChange('');
    }
    try {
      const asked = asking ? withBlood(message) : message;
      await onSend(asked, canSend ? attachments.ids : [], running ? priority : undefined, screen ?? undefined);
      attachments.clear(sent);
      setUnpointed(false);
      setBloodAsked(false);
    } catch (failure) {
      if (written !== '') {
        onChange(current.current.trim() === '' ? written : `${written}\n\n${current.current}`);
      }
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
   * named as pasted, which its tag in the library then says. A paste of text alone that is too long
   * for the box (`pastedText.ts`) is attached as a text file instead, leaving the box's text and
   * selection as they were; any other paste of text, and every paste while attaching is not
   * possible, is the browser's own.
   *
   * @param event The paste.
   */
  function onPaste(event: ClipboardEvent<HTMLTextAreaElement>): void {
    const files = Array.from(event.clipboardData.files);
    if (blocked !== null) {
      return;
    }
    if (files.length === 0) {
      const pasted = event.clipboardData.getData('text/plain');
      const name = pastedTextFile(pasted, attachments.items.map((item) => item.name));
      if (name !== null) {
        event.preventDefault();
        attachments.add([new File([pasted], name, { type: PASTED_TEXT_TYPE })]);
      }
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
    <div className="mx-auto w-full max-w-[46rem] px-4 pb-[max(1rem,env(safe-area-inset-bottom))] sm:px-6">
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
      {subagents === 0 ? null : (
        <div className="mb-2 flex">
          <button type="button" className="subagent-tag" title="See each one in the side panel" onClick={onSubagents}>
            {subagents} {subagents === 1 ? 'subagent' : 'subagents'} working
          </button>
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
              ? 'The agent is working. Write here and it reads it as it goes'
              : canAgree
                ? 'Enter to agree with the recommendation, or answer in your own words'
                : (placeholder ?? 'Describe what to make next, or answer the agent')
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
          {blood ? (
            <button
              type="button"
              className="blood-chip"
              aria-pressed={bloodAsked}
              title="Build this in the Blood language, to run live in the browser"
              disabled={blocked !== null}
              onMouseDown={(event) => {
                // The field keeps the focus, and a phone its keyboard
                event.preventDefault();
              }}
              onClick={() => {
                setBloodAsked(!bloodAsked);
              }}
            >
              <Droplet className="size-3.5 flex-none" aria-hidden="true" />
              Blood
            </button>
          ) : null}
          {pointing === null ? null : unpointed ? (
            <button
              type="button"
              className="screen-chip-off flex items-center gap-1 rounded-full px-1.5 py-1 hover:text-fg"
              title="Send where you are on the movie with your message"
              onClick={() => {
                setUnpointed(false);
              }}
            >
              <Crosshair className="size-3.5" aria-hidden="true" />
              <span className="sr-only">Send where you are on the movie</span>
            </button>
          ) : (
            <span className="screen-chip" title="Sent with your message, so the agent knows where you are">
              <Crosshair className="size-3 flex-none text-faint" aria-hidden="true" />
              <span className="sr-only">On the movie at </span>
              {stamp(pointing.at)}
              {pointing.shot === null ? null : <span className="text-faint">·</span>}
              {pointing.shot === null ? null : `Shot ${String(pointing.shot)}`}
              <button
                type="button"
                aria-label="Leave out where you are on the movie"
                title="Leave it out of this message"
                onClick={() => {
                  setUnpointed(true);
                }}
              >
                <X className="size-3" aria-hidden="true" />
              </button>
            </span>
          )}
          {attachments.uploading || attachments.failed ? (
            <p className="min-w-0 text-[0.6875rem] text-faint" role="status">
              {attachments.uploading ? 'Uploading the files…' : 'Remove the file that was refused to send.'}
            </p>
          ) : running ? (
            <p className="hidden pl-1.5 text-[0.6875rem] text-faint sm:block">
              <kbd className="font-sans">Enter</kbd> to send · read after the current step
            </p>
          ) : (
            <p className="hidden pl-1.5 text-[0.6875rem] text-faint sm:block">
              <kbd className="font-sans">Enter</kbd> to send · <kbd className="font-sans">Shift</kbd>+
              <kbd className="font-sans">Enter</kbd> for a new line
            </p>
          )}
          <div className="ml-auto flex items-center gap-1.5">
            {running && !content ? (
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
            ) : (
              <button
                type="button"
                className="send-btn"
                aria-label="Send"
                title={
                  attachments.uploading
                    ? 'Waiting for the files to upload'
                    : running
                      ? `Send: the agent reads it after its current step (${NOW_KEY}+Enter to have it read now)`
                      : 'Send'
                }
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
