/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The one line that says what an answer under way is making (`progressOf` in `turnFold.ts`).
 *
 * The line is a button: pressing it unfolds the turn's work under it, its steps, helpers, plan,
 * and library lines, and pressing it again folds them away. It holds the eyes playing the
 * activity, the words, one time, and a thin bar where progress is known. Its words are announced
 * politely as they change; its time, which changes every second, is not announced.
 * @module
 */
import { ChevronRight } from 'lucide-react';
import { MoodyEyes } from '../components/MoodyEyes';
import { showActivity } from './activity';
import { useNow } from './hooks';
import { progressOf, turnStarted } from './turnFold';
import type { StudioEvent } from '../lib/api';
import type { TranscriptItem } from './transcript';

/** Props of {@link ProgressLine}. */
interface ProgressLineProps {
  /** The conversation, whose turn is running. */
  items: readonly TranscriptItem[];
  /** The project's events, which say when the turn began. */
  events: readonly StudioEvent[];
  /** Whether the work is unfolded, or `null` where there is none to unfold. */
  open: boolean | null;
  /** Folds or unfolds it. */
  onToggle: () => void;
  /** The id of the list it unfolds. */
  listId: string;
}

/**
 * Renders the progress line.
 *
 * @param props The component's props.
 * @returns The line.
 */
export function ProgressLine({ items, events, open, onToggle, listId }: ProgressLineProps) {
  const now = useNow(true);
  const progress = progressOf(items, turnStarted(events), now);
  return (
    <div className="progress-line">
      <span className="flex w-7 flex-none justify-center">
        <MoodyEyes expression={showActivity(progress.activity).expression} tone="active" />
      </span>
      <div className="min-w-0 flex-1">
        <button
          type="button"
          className="progress-button"
          aria-expanded={open ?? undefined}
          aria-controls={open === true ? listId : undefined}
          disabled={open === null}
          onClick={onToggle}
        >
          <span className="progress-words" aria-live="polite">
            {progress.words}
          </span>
          {progress.time === '' ? null : <span className="progress-time">{progress.time}</span>}
          {open === null ? null : <ChevronRight className="progress-chevron" aria-hidden="true" />}
        </button>
        {progress.fraction === null ? null : (
          <div
            className="progress-bar"
            role="progressbar"
            aria-label="Progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={Math.round(progress.fraction * 100)}
          >
            <span style={{ width: `${String(progress.fraction * 100)}%` }} />
          </div>
        )}
      </div>
    </div>
  );
}
