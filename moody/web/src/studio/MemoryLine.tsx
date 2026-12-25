/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a change to the account's memory reads as in the conversation: a small gradient icon and
 * two words ("Memory updated"), which stay where it happened as the log of it. The icon shimmers
 * for a moment as the change arrives and is still on every later visit, and under reduced motion.
 * The person is never asked anything: what changed, and every way to act on it, is in the detail.
 *
 * The detail opens while a mouse is over the line, and on a press, for a tap and the keyboard, when
 * it stays open until Escape, a press outside, or the focus leaving it. It shows the note with its
 * kind, the one it replaced or removed struck through, and:
 *
 * - a pencil on a note that is kept, which takes a comment in the person's own words ("only for the
 *   trailers"). The control plane rewrites or forgets the note by it, beside the conversation and
 *   with no message in it, and the detail then shows what that changed. A comment half written
 *   survives the detail closing;
 * - Undo, which sends the request that puts the memory back as the change found it (`undoOf` in
 *   `lib/memory.ts`), once: a note forgotten and added back a second time would be two;
 * - the way to the Memory tab of Settings, the only one a skill saved has.
 *
 * What was learned from the person's sessions is one line for the whole event, whose detail lists
 * the notes, each headed by its topic with its own pencil and Undo, which forgets it, and nothing
 * else.
 *
 * What the agent suggests rather than saves (a skill, or a note in an older log) is the same line,
 * "Skill suggested", whose detail has Keep and, for a skill, its instructions behind a fold. Left
 * alone, it stays a line.
 *
 * What became of the event is kept in this browser (`memoryMarks.ts`), since the log records
 * neither: the change that a comment or a Keep made, which the line stands for from then on, and
 * that it was undone, note by note for notes learned. Another browser shows the event as it was, and the control plane answers
 * there as it does for a note twice or a note gone.
 * @module
 */
import { useEffect, useId, useRef, useState, type KeyboardEvent, type ReactNode, type RefObject } from 'react';
import { ArrowUp, BookOpen, Brain, CircleAlert, Pencil } from 'lucide-react';
import { cx } from '../lib/cx';
import {
  KIND_NAMES,
  acceptProposal,
  applyUndo,
  isProposal,
  learnedChange,
  lineWords,
  noteChange,
  toKept,
  undoOf,
  type LearnedNote,
  type MemoryChange,
  type MemoryProposal,
  type MemoryWrites,
  type MemoryEventData,
} from '../lib/memory';
import { readMark, writeMark } from './memoryMarks';
import { describeMemoryFailure } from './messages';

/** The prefix of the `localStorage` keys that mark a change undone. */
const UNDONE_KEY = 'memory-undone.';

/** The prefix of the `localStorage` keys that hold the change a line stands for since its event. */
const KEPT_KEY = 'memory-proposal.';

/** How long after a change its line still arrives with the icon's shimmer, in milliseconds. */
const FRESH_MS = 20 * 1000;

/** How long the detail outlasts a mouse that leaves it, in milliseconds. */
const LINGER_MS = 160;

/** The room above the line the detail opens into, in pixels; with less, it opens below. */
const ROOM_PX = 300;

/** The most characters a comment takes, which is a note's own bound. */
const COMMENT_CHARACTERS = 500;

/** Props of {@link MemoryLine}. */
interface MemoryLineProps {
  /** What the agent did or suggests. */
  event: MemoryEventData;
  /** When, as an ISO 8601 timestamp. */
  at: string;
  /** The project whose agent did. */
  projectId: string;
  /** The event's key in storage: its project and its place in the log. */
  remember: string;
  /** What sends the requests, or `null` where there is no control plane to send them to. */
  writes: MemoryWrites | null;
  /** Opens Settings on the Memory tab, or `null` where it cannot be opened. */
  onOpen: (() => void) | null;
}

/** A change or a suggestion about one thing, which a detail shows and acts on. */
type Subject = MemoryChange | MemoryProposal;

/** How one change stands, and what can be done with it. */
interface ChangeState {
  /** The change the detail stands for: the event's, or the one made since. */
  memory: Subject;
  /** Whether the person undid it. */
  undone: boolean;
  /** The comment being written, or `null` while none is. */
  draft: string | null;
  /** Writes the comment, or closes it with `null`. */
  setDraft: (draft: string | null) => void;
  /** Whether a request runs. */
  busy: boolean;
  /** Why the last request failed, or `null`. */
  error: string | null;
  /** Drops the reason shown. */
  clearError: () => void;
  /** Sends the comment, where one is written; `null` where the change takes none. */
  comment: (() => void) | null;
  /** Undoes the change; `null` where it cannot be. */
  undo: (() => void) | null;
  /** Keeps what is suggested; `null` for a change already made. */
  accept: (() => void) | null;
}

/**
 * Holds what became of one change, and sends what the person asks of it.
 *
 * @param event The change or suggestion as the event has it.
 * @param remember Its key in storage.
 * @param writes What sends the requests, or `null`.
 * @param projectId The project whose log holds the event.
 * @param panel What takes the focus once a request is answered.
 * @returns How it stands.
 */
function useChange(
  event: Subject,
  remember: string,
  writes: MemoryWrites | null,
  projectId: string,
  panel: RefObject<HTMLElement | null>,
): ChangeState {
  const [kept, setKept] = useState(() => toKept(readMark(`${KEPT_KEY}${remember}`)));
  const [undone, setUndone] = useState(() => readMark(`${UNDONE_KEY}${remember}`) !== null);
  const [draft, setDraft] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const memory = kept ?? event;
  const undo = isProposal(memory) || undone || writes === null ? null : undoOf(memory);
  const notable = memory.action === 'saved' || memory.action === 'updated' || memory.action === 'already';

  /**
   * Sends a change, showing the detail busy while it runs and why where it fails.
   *
   * @param send What sends it and keeps what it did.
   */
  async function change(send: (to: MemoryWrites) => Promise<void>): Promise<void> {
    if (writes === null || busy) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await send(writes);
      setDraft(null);
    } catch (failure) {
      setError(describeMemoryFailure(failure, memory));
    } finally {
      setBusy(false);
      // The control that was pressed may be gone, so the focus stays in the detail rather than being lost.
      panel.current?.focus();
    }
  }

  /**
   * Makes the line stand for a change made since the event.
   *
   * @param made The change.
   */
  function keep(made: NonNullable<typeof kept>): void {
    writeMark(`${KEPT_KEY}${remember}`, JSON.stringify(made));
    setKept(made);
  }

  return {
    memory,
    undone,
    draft,
    setDraft,
    busy,
    error,
    clearError: () => {
      setError(null);
    },
    comment:
      notable && !undone && writes !== null
        ? () => {
            const said = draft?.trim() ?? '';
            if (said !== '') {
              void change(async (to) => {
                keep(await to.commentMemory(memory.id, said));
              });
            }
          }
        : null,
    undo:
      undo === null
        ? null
        : () => {
            void change(async (to) => {
              await applyUndo(to, undo);
              writeMark(`${UNDONE_KEY}${remember}`, '1');
              setUndone(true);
            });
          },
    accept:
      isProposal(memory) && writes !== null
        ? () => {
            void change(async (to) => {
              keep(await acceptProposal(to, memory, projectId));
            });
          }
        : null,
  };
}

/** Props of {@link ChangeDetail}. */
interface ChangeDetailProps {
  /** How the change stands. */
  state: ChangeState;
  /** What heads the note instead of its kind: a learned note's topic. */
  heading?: string;
  /** Whether the controls name their note, for a detail that lists several. */
  named?: boolean;
  /** What stands at the end of the actions: the way to every memory. */
  children?: ReactNode;
}

/**
 * Renders one change: what it did, the pencil with its comment, why a request failed, and the
 * actions.
 *
 * @param props The component's props.
 * @returns The change.
 */
function ChangeDetail({ state, heading, named = false, children }: ChangeDetailProps) {
  const { memory, undone, draft, busy, error, undo, accept, comment } = state;
  const about = named && 'text' in memory ? `: ${memory.text}` : '';
  return (
    <>
      <Changed memory={memory} undone={undone} heading={heading}>
        {comment === null ? null : (
          <button
            type="button"
            className="memory-pencil"
            aria-label={`Correct this memory${about}`}
            aria-expanded={draft !== null}
            title="Correct this memory"
            disabled={busy}
            onClick={() => {
              state.clearError();
              state.setDraft(draft === null ? '' : null);
            }}
          >
            <Pencil className="size-3.5" aria-hidden="true" />
          </button>
        )}
      </Changed>
      {comment !== null && draft !== null ? (
        <form
          className="memory-comment"
          onSubmit={(submit) => {
            submit.preventDefault();
            comment();
          }}
        >
          <input
            autoFocus
            type="text"
            aria-label="What is not right about it?"
            placeholder="That’s not what I meant…"
            maxLength={COMMENT_CHARACTERS}
            value={draft}
            readOnly={busy}
            onChange={(typed) => {
              state.setDraft(typed.target.value);
            }}
          />
          <button type="submit" aria-label="Send" disabled={busy || draft.trim() === ''}>
            {busy ? <span className="spinner size-3" aria-hidden="true" /> : <ArrowUp className="size-3.5" aria-hidden="true" />}
          </button>
        </form>
      ) : null}
      {error === null ? null : (
        <p className="mt-2 flex items-start gap-1.5 text-xs text-muted" role="alert">
          <CircleAlert className="mt-px size-3.5 flex-none" aria-hidden="true" />
          {error}
        </p>
      )}
      <div className="memory-actions">
        {undo === null ? null : (
          <button type="button" disabled={busy} aria-label={about === '' ? undefined : `Undo${about}`} onClick={undo}>
            Undo
          </button>
        )}
        {accept === null ? null : (
          <button type="button" disabled={busy} onClick={accept}>
            Keep
          </button>
        )}
        {children}
      </div>
    </>
  );
}

/** Props of {@link LearnedRow}. */
interface LearnedRowProps {
  /** The note as the event has it. */
  note: LearnedNote;
  /** Its key in storage. */
  remember: string;
  /** What sends the requests, or `null`. */
  writes: MemoryWrites | null;
  /** The project whose log holds the event. */
  projectId: string;
}

/**
 * Renders one learned note in the line's detail.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function LearnedRow({ note, remember, writes, projectId }: LearnedRowProps) {
  const row = useRef<HTMLLIElement>(null);
  const state = useChange(learnedChange(note), remember, writes, projectId, row);
  return (
    <li ref={row} tabIndex={-1} aria-busy={state.busy}>
      <ChangeDetail state={state} heading={note.topic} named />
    </li>
  );
}

/**
 * Renders the line and its detail.
 *
 * @param props The component's props.
 * @returns The list item.
 */
export function MemoryLine({ event, at, projectId, remember, writes, onOpen }: MemoryLineProps) {
  const [fresh] = useState(() => Date.now() - Date.parse(at) < FRESH_MS);
  const [open, setOpen] = useState<'closed' | 'hovered' | 'held'>('closed');
  // Whether the detail was opened before: the learned notes stay mounted from then on, so that a
  // comment half written in one of them, or a request running, survives the detail closing.
  const [opened, setOpened] = useState(false);
  const [below, setBelow] = useState(false);
  const wrapper = useRef<HTMLSpanElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const leaving = useRef<number | undefined>(undefined);
  const gradient = useId();
  const panelId = useId();
  const held = open === 'held';

  // Notes learned are several, each with a state of its own (`LearnedRow`): nothing here stands for them.
  const single = useChange(
    event.action === 'learned' ? { action: 'skill_saved', name: '', description: '' } : event,
    remember,
    writes,
    projectId,
    panel,
  );
  const memory = event.action === 'learned' ? event : single.memory;
  const words = lineWords(memory, single.undone);
  const Icon = memory.action === 'skill_saved' || memory.action === 'skill_proposed' ? BookOpen : Brain;

  useEffect(() => {
    if (!held) {
      return;
    }
    const onPointerDown = (press: PointerEvent): void => {
      if (press.target instanceof Node && wrapper.current?.contains(press.target) !== true) {
        setOpen('closed');
      }
    };
    document.addEventListener('pointerdown', onPointerDown);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
    };
  }, [held]);

  useEffect(
    () => () => {
      window.clearTimeout(leaving.current);
    },
    [],
  );

  /**
   * Opens the detail on the side of the line with room for it.
   *
   * @param how Whether a mouse over the line opens it, or a press, which holds it open.
   */
  function show(how: 'hovered' | 'held'): void {
    window.clearTimeout(leaving.current);
    const line = button.current;
    if (open === 'closed' && line !== null) {
      const top = line.closest('.conversation')?.getBoundingClientRect().top ?? 0;
      setBelow(line.getBoundingClientRect().top - top < ROOM_PX);
    }
    setOpen(how);
    setOpened(true);
  }

  /**
   * Closes the detail on Escape, and keeps the key from what is around it.
   *
   * @param press The key press inside the line or its detail.
   */
  function onKey(press: KeyboardEvent<HTMLSpanElement>): void {
    if (press.key !== 'Escape' || open === 'closed') {
      return;
    }
    press.preventDefault();
    press.stopPropagation();
    setOpen('closed');
    button.current?.focus();
  }

  return (
    <li className="memory-item pl-10">
      <span
        ref={wrapper}
        className="relative inline-block"
        onKeyDown={onKey}
        onPointerEnter={(move) => {
          if (move.pointerType === 'mouse') {
            show(held ? 'held' : 'hovered');
          }
        }}
        onPointerLeave={() => {
          leaving.current = window.setTimeout(() => {
            setOpen((now) => (now === 'hovered' ? 'closed' : now));
          }, LINGER_MS);
        }}
        onBlur={(leave) => {
          const next = leave.relatedTarget;
          if (next instanceof Node && wrapper.current?.contains(next) !== true) {
            setOpen('closed');
          }
        }}
      >
        <button
          ref={button}
          type="button"
          className="memory-line"
          aria-haspopup="dialog"
          aria-expanded={open !== 'closed'}
          aria-controls={open === 'closed' ? undefined : panelId}
          onClick={() => {
            if (held) {
              setOpen('closed');
            } else {
              show('held');
            }
          }}
        >
          <Icon className="memory-icon" data-fresh={fresh} stroke={`url(#${gradient})`} aria-hidden="true">
            <linearGradient id={gradient} gradientUnits="userSpaceOnUse" x1="2" y1="2" x2="22" y2="22">
              <stop className="memory-stop-a" offset="0" />
              <stop className="memory-stop-b" offset="1" />
            </linearGradient>
          </Icon>
          <span role="status">{words}</span>
        </button>
        {open === 'closed' && !(opened && event.action === 'learned') ? null : (
          <div className={cx('memory-pop-place', below ? 'top-full pt-1' : 'bottom-full pb-1')} hidden={open === 'closed'}>
            <div
              ref={panel}
              id={panelId}
              role="dialog"
              aria-label={words}
              aria-busy={single.busy}
              tabIndex={-1}
              className="menu memory-pop"
              onFocus={() => {
                setOpen('held');
              }}
            >
              {event.action === 'learned' ? (
                <ul className="memory-pop-notes thin-scroll">
                  {event.notes.map((note) => (
                    <LearnedRow
                      key={note.id}
                      note={note}
                      remember={`${remember}.${note.id}`}
                      writes={writes}
                      projectId={projectId}
                    />
                  ))}
                </ul>
              ) : (
                <ChangeDetail state={single}>
                  {onOpen === null ? null : (
                    <button
                      type="button"
                      className="ml-auto"
                      onClick={() => {
                        setOpen('closed');
                        onOpen();
                      }}
                    >
                      All memories
                    </button>
                  )}
                </ChangeDetail>
              )}
            </div>
          </div>
        )}
      </span>
    </li>
  );
}

/** Props of {@link Changed}. */
interface ChangedProps {
  /** The change, or what is suggested. */
  memory: Subject;
  /** Whether the person undid it. */
  undone: boolean;
  /** What heads the note instead of its kind, or empty for nothing to say. */
  heading: string | undefined;
  /** What stands at the end of the heading: the pencil. */
  children: ReactNode;
}

/**
 * Renders what a change did: the note's kind (or the heading given), the note it replaced or removed struck through, and
 * the note as it stands; or a skill's name, description, and instructions.
 *
 * @param props The component's props.
 * @returns The top of the detail.
 */
function Changed({ memory, undone, heading, children }: ChangedProps) {
  if (memory.action === 'skill_saved' || memory.action === 'skill_proposed') {
    return (
      <>
        <p className="mono text-[0.8125rem] text-fg">{memory.name}</p>
        <p className="mt-1 text-muted">{memory.description}</p>
        {memory.action === 'skill_proposed' ? (
          <>
            {memory.replaces ? <p className="mt-1 text-xs text-faint">It replaces your skill of the same name.</p> : null}
            <details className="mt-1.5">
              <summary className="cursor-pointer text-xs text-faint">Show the instructions</summary>
              <pre>{memory.body}</pre>
            </details>
          </>
        ) : null}
      </>
    );
  }
  const { now, before } = noteChange(memory, undone);
  // A learned note's kind is a stand-in until a comment answers with the note's own, so its topic heads it.
  const named = heading ?? KIND_NAMES[(now ?? before)?.kind ?? memory.kind];
  const title = named === '' ? 'Note' : named;
  return (
    <>
      <div className="flex min-h-6 items-center justify-between gap-3 text-xs text-faint">
        <span className={heading === undefined ? undefined : 'memory-topic'}>
          {now === null ? `${title}, forgotten` : title}
        </span>
        {children}
      </div>
      {before === null ? null : (
        <del>
          <span className="sr-only">No longer kept: </span>
          {before.text}
        </del>
      )}
      {now === null ? null : <p className="text-fg">{now.text}</p>}
    </>
  );
}
