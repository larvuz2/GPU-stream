/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A proposal in the conversation: a note or a skill the agent offers to keep in the account's
 * memory, which the person accepts or dismisses whenever they like (`MemoryProposal` in
 * `lib/memory.ts`). The turn did not wait on it, so the card stays answerable after the turn ends.
 *
 * A note reads "Remember this about you?" with its kind and text, the note it would change struck
 * through above it; a skill reads "Save this skill?" with its name and description, a line saying
 * it replaces the account's skill of that name where it does, and its instructions behind a fold
 * and nowhere else, since they are the longest and least read part. One sentence says why Moody
 * asks. Accepting sends the ordinary request (`acceptProposal`), and the card then becomes the line
 * of the change made (`MemoryLine.tsx`), with Undo for a note; "Not now" folds it to a quiet line
 * that can be opened again. A failure is said on the card in plain words
 * (`describeProposalFailure` in `messages.ts`).
 *
 * How a proposal was settled is kept in the browser beside what was undone (`memoryMarks.ts`): the
 * change made, as JSON the `memory` event's guard reads back, or that it was dismissed (`toSettled`
 * and `settledMark` in `lib/memory.ts`). Nothing reads the account's memory for this, so a proposal
 * accepted in another browser, or a note the person added by hand, still reads as a proposal here,
 * and accepting it again is answered as the control plane answers a note twice or a skill saved
 * again.
 * @module
 */
import { useState } from 'react';
import { BookOpen, Brain, CircleAlert } from 'lucide-react';
import {
  KIND_NAMES,
  acceptProposal,
  applyUndo,
  settledMark,
  toSettled,
  type MemoryProposal,
  type MemoryWrites,
  type Settled,
} from '../lib/memory';
import { MemoryLine } from './MemoryLine';
import { readMark, writeMark } from './memoryMarks';
import { describeProposalFailure } from './messages';

/** The prefix of the `localStorage` keys that say how a proposal was settled. */
const SETTLED_KEY = 'memory-proposal.';

/** Why Moody asks before keeping a note, and before saving a skill. */
const REASONS: Readonly<Record<MemoryProposal['action'], string>> = {
  proposed: 'Moody read something from outside in this project, so it asks before keeping this for your other projects.',
  skill_proposed: 'Moody offers it in every project where memory is on.',
};

/** Props of {@link MemoryProposalCard}. */
interface MemoryProposalCardProps {
  /** What the agent proposes. */
  proposal: MemoryProposal;
  /** The project whose agent proposed it. */
  projectId: string;
  /** The event's key in storage: its project and its place in the log. */
  remember: string;
  /** What sends the requests, or `null` where there is no control plane to send them to. */
  writes: MemoryWrites | null;
  /** Opens Settings on the Memory tab, or `null` where it cannot be opened. */
  onOpen: (() => void) | null;
}

/**
 * Renders the proposal as a card, as the line of the change once accepted, or as a quiet line once
 * dismissed.
 *
 * @param props The component's props.
 * @returns The list item.
 */
export function MemoryProposalCard({ proposal, projectId, remember, writes, onOpen }: MemoryProposalCardProps) {
  const key = `${SETTLED_KEY}${remember}`;
  const [settled, setSettled] = useState<Settled>(() => toSettled(readMark(key)));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const note = proposal.action === 'proposed';

  /** Sends the request that accepts the proposal, and keeps the change it made. */
  async function accept(): Promise<void> {
    if (writes === null || busy) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const accepted: Settled = { state: 'accepted', change: await acceptProposal(writes, proposal, projectId) };
      writeMark(key, settledMark(accepted));
      setSettled(accepted);
    } catch (failure) {
      setError(describeProposalFailure(failure, proposal));
    } finally {
      setBusy(false);
    }
  }

  /**
   * Dismisses the proposal, or opens it again.
   *
   * @param dismissed Whether it is dismissed.
   */
  function dismiss(dismissed: boolean): void {
    const next: Settled = dismissed ? { state: 'dismissed' } : { state: 'open' };
    writeMark(key, settledMark(next));
    setSettled(next);
    setError(null);
  }

  if (settled.state === 'accepted') {
    return (
      <MemoryLine
        memory={settled.change}
        remember={remember}
        onUndo={writes === null ? null : (undo) => applyUndo(writes, undo)}
        onOpen={onOpen}
      />
    );
  }

  const subject = note ? proposal.text : proposal.name;
  if (settled.state === 'dismissed') {
    const Icon = note ? Brain : BookOpen;
    const lead = note ? 'Not remembered' : 'Skill not saved';
    return (
      <li className="pl-10">
        <span className="memory-line">
          <Icon className="size-3.5 flex-none" aria-hidden="true" />
          <span className="flex-none" role="status">
            {lead}:
          </span>
          <span className="memory-line-subject" title={subject}>
            {note ? subject : <span className="mono">{subject}</span>}
          </span>
          <button
            type="button"
            className="memory-line-action"
            aria-label={`Show again: ${subject}`}
            onClick={() => {
              dismiss(false);
            }}
          >
            Show again
          </button>
        </span>
      </li>
    );
  }

  const question = note ? 'Remember this about you?' : 'Save this skill?';
  return (
    <li className="pl-10">
      <section className="ai-card approval-card rounded-2xl p-4" aria-label={`Proposal: ${question}`}>
        <div className="flex items-center justify-between gap-3">
          <p className="ai-label">Moody asks first</p>
          <span className="text-[0.6875rem] text-faint">{note ? 'Memory' : 'Skill'}</span>
        </div>
        <p className="mt-2 font-medium text-fg">{question}</p>
        {proposal.action === 'proposed' ? (
          <blockquote className="proposal-quote">
            <span className="block text-[0.6875rem] font-medium tracking-wide text-faint uppercase">
              {proposal.previous === undefined || proposal.previous.kind === proposal.kind
                ? KIND_NAMES[proposal.kind]
                : `${KIND_NAMES[proposal.previous.kind]}, now ${KIND_NAMES[proposal.kind]}`}
            </span>
            {proposal.previous === undefined ? null : (
              <del>
                <span className="sr-only">In place of: </span>
                {proposal.previous.text}
              </del>
            )}
            {proposal.text}
          </blockquote>
        ) : (
          <div className="proposal-quote">
            <p className="mono text-sm">{proposal.name}</p>
            <p className="mt-1 text-sm text-muted">{proposal.description}</p>
            {proposal.replaces ? (
              <p className="mt-1 text-xs text-faint">It replaces your skill of the same name.</p>
            ) : null}
            <details className="mt-1.5">
              <summary className="cursor-pointer text-xs text-faint">Show the instructions</summary>
              <pre>{proposal.body}</pre>
            </details>
          </div>
        )}
        <p className="mt-2 text-sm leading-relaxed text-muted">{REASONS[proposal.action]}</p>
        <div className="mt-3.5 flex flex-wrap items-center gap-2">
          <button
            type="button"
            className="btn btn-sm btn-primary"
            disabled={writes === null || busy}
            onClick={() => {
              void accept();
            }}
          >
            {busy ? <span className="spinner size-3.5" aria-hidden="true" /> : null}
            {note ? 'Remember' : 'Save skill'}
          </button>
          <button
            type="button"
            className="btn btn-sm btn-quiet"
            disabled={busy}
            onClick={() => {
              dismiss(true);
            }}
          >
            Not now
          </button>
        </div>
        {error === null ? null : (
          <p className="mt-2.5 flex items-start gap-1.5 text-sm text-muted" role="alert">
            <CircleAlert className="mt-0.5 size-4 flex-none" aria-hidden="true" />
            <span>{error}</span>
          </p>
        )}
      </section>
    </li>
  );
}
