/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The line a `memory` event reads as in the conversation: what the agent did to the account's
 * memory ("Remembered: …", "Updated memory: …", "Forgot: …", "Saved skill: …"), with Undo and the
 * way to the Memory tab of Settings.
 *
 * Undo sends the request that puts the memory back as the event found it (`undoOf` in
 * `lib/memory.ts`), and the line then says it was undone, with no Undo left: a note forgotten and
 * added back a second time would be two. What was undone is kept for the tab's session
 * (`sessionStorage`, under the project and the event), so the line says the same after the
 * conversation is drawn again; a page in another tab, or a later visit, offers Undo again, and the
 * control plane answers a second undo of a saved note with 404, which the line says in its words.
 * A skill saved has no undo here, so its line offers the Memory tab alone, where it is edited or
 * deleted.
 * @module
 */
import { useState } from 'react';
import { BookOpen, Brain, CircleAlert } from 'lucide-react';
import { chipWords, undoOf, type MemoryEventData, type MemoryUndo } from '../lib/memory';
import { describeError } from './messages';

/** The prefix of the `sessionStorage` keys that mark an event undone. */
const UNDONE_KEY = 'memory-undone.';

/**
 * Reads whether an event was undone in this tab.
 *
 * @param remember The event's key in storage.
 * @returns Whether it was.
 */
function wasUndone(remember: string): boolean {
  try {
    return window.sessionStorage.getItem(`${UNDONE_KEY}${remember}`) !== null;
  } catch {
    return false;
  }
}

/**
 * Marks an event undone for this tab, where the browser keeps storage.
 *
 * @param remember The event's key in storage.
 */
function markUndone(remember: string): void {
  try {
    window.sessionStorage.setItem(`${UNDONE_KEY}${remember}`, '1');
  } catch {
    // A browser that keeps no storage still shows the line undone until it is drawn again.
  }
}

/** Props of {@link MemoryLine}. */
interface MemoryLineProps {
  /** What the agent did. */
  memory: MemoryEventData;
  /** The event's key in storage: its project and its place in the log. */
  remember: string;
  /** Sends an undo, or `null` where there is no control plane to send it to. */
  onUndo: ((undo: MemoryUndo) => Promise<void>) | null;
  /** Opens Settings on the Memory tab, or `null` where it cannot be opened. */
  onOpen: (() => void) | null;
}

/**
 * Renders the line.
 *
 * @param props The component's props.
 * @returns The list item.
 */
export function MemoryLine({ memory, remember, onUndo, onOpen }: MemoryLineProps) {
  const [undone, setUndone] = useState(() => wasUndone(remember));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const undo = undoOf(memory);
  const { lead, subject } = chipWords(memory, undone);
  const Icon = memory.action === 'skill_saved' ? BookOpen : Brain;

  /** Sends the undo, and marks the line undone once it is. */
  async function send(): Promise<void> {
    if (undo === null || onUndo === null || busy || undone) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onUndo(undo);
      markUndone(remember);
      setUndone(true);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="pl-10">
      <span className="memory-line" data-undone={undone}>
        <Icon className="size-3.5 flex-none" aria-hidden="true" />
        <span className="flex-none" role="status">
          {lead}:
        </span>
        <span className="memory-line-subject" title={subject}>
          {memory.action === 'skill_saved' ? <span className="mono">{subject}</span> : subject}
        </span>
        {undo === null || onUndo === null || undone ? null : (
          <button
            type="button"
            className="memory-line-action"
            aria-label={`Undo: ${lead}: ${subject}`}
            disabled={busy}
            onClick={() => {
              void send();
            }}
          >
            {busy ? <span className="spinner size-3" aria-hidden="true" /> : null}
            Undo
          </button>
        )}
        {onOpen === null ? null : (
          <button type="button" className="memory-line-action" aria-label="Open your memory in Settings" onClick={onOpen}>
            Memory
          </button>
        )}
      </span>
      {error === null ? null : (
        <p className="mt-0.5 flex items-center gap-1.5 text-xs text-muted" role="alert">
          <CircleAlert className="size-3.5 flex-none" aria-hidden="true" />
          {describeError(error)}
        </p>
      )}
    </li>
  );
}
