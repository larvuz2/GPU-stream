/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A task's own page inside the dialog: whether it is active, when it runs next in full with its
 * zone, what it is told, what it may do without asking, run now, edit, and delete (which asks once,
 * in place), and every run of it with what it came to and the way to that turn of the conversation.
 *
 * The library tags in the instructions of a task of the open project are links to their entries.
 * The history is read 30 runs at a time, and again when the task's newest run changes.
 * A run's credits are those of its calls and its model alone, so the history says that a cloud
 * machine's time comes on top.
 * @module
 */
import { useCallback, useEffect, useRef, useState, type ReactNode } from 'react';
import { MessageSquare, Pencil, Play, Trash2 } from 'lucide-react';
import type { ControlPlane, PauseReason, Run, Task } from '../../lib/api';
import { brand } from '../../lib/catalog';
import { chargeText } from '../../lib/format';
import { normalizeTag } from '../present';
import { useNow } from '../hooks';
import { describeError } from '../messages';
import { connected } from '../useAccount';
import { RunLinks, type OpenFile, RunConfirm } from './parts';
import { STATUS_WORDS, mayWords, postQuestion } from './words';
import type { ScheduleView } from './SchedulePanel';
import type { Scheduled } from './useSchedule';
import { fullWords, datedWords, ownZone, whenWords } from './when';

/** Why a task is paused, as its page says it. */
const PAUSE_WORDS: Readonly<Record<PauseReason, string>> = {
  person: 'You paused it.',
  agent: `${brand} paused it.`,
  failing: 'Paused after three runs in a row did not finish.',
  unseen: 'Paused because you have not been here for 30 days.',
};

/** Props of {@link NextTime}. */
interface NextTimeProps {
  /** The moment, in milliseconds. */
  at: number;
  /** The moment it is now. */
  now: number;
  /** The task's time zone. */
  zone: string;
  /** The viewer's. */
  viewer: string;
}

/**
 * Renders when a task runs next, said once: how long it is away with the full time beside it, or,
 * where the short words would be a date, the full time alone.
 *
 * @param props The component's props.
 * @returns The words.
 */
function NextTime({ at, now, zone, viewer }: NextTimeProps) {
  const near = whenWords(at, now, viewer);
  const full = fullWords(at, now, zone, viewer);
  return near.startsWith('in ') || near.startsWith('due') ? (
    <>
      {near.charAt(0).toUpperCase() + near.slice(1)}
      <span className="sched-meta">{full}</span>
    </>
  ) : (
    <>{full}</>
  );
}

/** Props of {@link TaskPage}. */
interface TaskPageProps {
  /** The task. */
  task: Task;
  /** The actions over it. */
  scheduled: Scheduled;
  /** The control plane. */
  client: ControlPlane | null;
  /** The open project. */
  project: { id: string };
  /** The library's tags. */
  tags: ReadonlySet<string>;
  /** Opens a tag's entry. */
  onTag: (tag: string) => void;
  /** Opens a file a run made. */
  onFile: OpenFile;
  /** Shows a run's turn. */
  onOpenInChat: (run: Run) => void;
  /** Opens another project. */
  onOpenProject: (projectId: string) => void;
  /** Shows something else in the dialog. */
  onView: (view: ScheduleView | null) => void;
}

/**
 * Instructions with their library tags as links.
 *
 * @param text The instructions.
 * @param tags The library's tags, normalized, or `null` where the tags are another project's.
 * @param onTag Opens one.
 * @returns The text.
 */
function tagged(text: string, tags: ReadonlySet<string> | null, onTag: (tag: string) => void): ReactNode {
  return text.split(/(@[\w-]+)/).map((part, index) => {
    if (tags === null || !part.startsWith('@') || !tags.has(normalizeTag(part.slice(1)))) {
      return part;
    }
    return (
      <button
        key={`${String(index)}:${part}`}
        type="button"
        className="sched-tag"
        onClick={() => {
          onTag(part.slice(1));
        }}
      >
        {part}
      </button>
    );
  });
}

/** What of a task's runs has been read. */
interface History {
  /** The runs, newest first, or `null` before the first reading. */
  runs: Run[] | null;
  /** Whether older ones follow. */
  more: boolean;
  /** Why the last reading failed, or `null`. */
  error: unknown;
}

/**
 * Renders the page.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function TaskPage(props: TaskPageProps) {
  const { task, scheduled, client, project, tags, onTag, onFile, onOpenInChat, onOpenProject, onView } = props;
  const now = useNow(true, 30_000);
  const viewer = ownZone();
  const [history, setHistory] = useState<History>({ runs: null, more: false, error: null });
  const [asking, setAsking] = useState(false);
  const [running, setRunning] = useState<'idle' | 'asking' | 'declined'>('idle');
  const question = postQuestion(task);
  const heading = useRef<HTMLHeadingElement>(null);
  const newest = `${task.last_run?.id ?? ''}:${task.last_run?.status ?? ''}`;

  useEffect(() => {
    heading.current?.focus();
  }, []);

  const read = useCallback(
    async (before?: string): Promise<void> => {
      try {
        const page = await connected(client).scheduleRuns(task.id, before);
        setHistory((held) => ({
          runs: before === undefined ? page.runs : [...(held.runs ?? []), ...page.runs],
          more: page.more,
          error: null,
        }));
      } catch (error) {
        setHistory((held) => ({ ...held, error }));
      }
    },
    [client, task.id],
  );
  useEffect(() => {
    void read();
  }, [read, newest]);

  const paused = task.status === 'paused';
  const mine = task.project_id === project.id;
  const failure = scheduled.failures.get(task.id);
  const next = task.next_run_at === null ? null : Date.parse(task.next_run_at);
  return (
    <article className="sched-task">
      <h3 ref={heading} tabIndex={-1} className="sched-task-title">
        {task.title}
      </h3>
      {task.status === 'done' ? (
        <p className="sched-meta">Done</p>
      ) : (
        <div className="sched-state">
          <button
            type="button"
            role="switch"
            aria-checked={!paused}
            aria-label="Active"
            className="switch"
            onClick={() => {
              void scheduled.setPaused(task, !paused);
            }}
          >
            <span className="switch-knob" />
          </button>
          <span>{paused ? 'Paused' : 'Active'}</span>
          {paused && task.paused_reason !== null ? <span className="sched-meta">{PAUSE_WORDS[task.paused_reason]}</span> : null}
        </div>
      )}
      <p className="sched-next">
        {task.running ? (
          <>
            <span className="dot dot-busy dot-live" aria-hidden="true" /> Running now
          </>
        ) : next === null || task.status === 'done' ? (
          'No next run.'
        ) : paused ? (
          'Runs again once it is resumed.'
        ) : (
          <NextTime at={next} now={now} zone={task.timezone} viewer={viewer} />
        )}
      </p>
      <p className="sched-meta">
        {task.repeats_text ?? 'Once'}
        {mine ? null : (
          <>
            {' · '}
            <button
              type="button"
              className="sched-project"
              onClick={() => {
                onOpenProject(task.project_id);
              }}
            >
              {task.project_name}
            </button>
          </>
        )}
      </p>

      <h4 className="sched-section">Instructions</h4>
      <p className="sched-instructions">{tagged(task.instructions, mine ? tags : null, onTag)}</p>

      <h4 className="sched-section">What it may do</h4>
      <ul className="sched-may">
        {mayWords(task).map((sentence) => (
          <li key={sentence}>{sentence}</li>
        ))}
      </ul>

      <div className="sched-actions">
        {running === 'asking' && question !== null && !task.running ? (
          <RunConfirm
            question={question}
            buttonClass="btn btn-ghost btn-sm"
            onYes={() => {
              setRunning('idle');
              void scheduled.runNow(task);
            }}
            onNo={() => {
              setRunning('declined');
            }}
          />
        ) : (
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            disabled={task.running}
            autoFocus={running === 'declined'}
            onClick={() => {
              if (question === null) {
                void scheduled.runNow(task);
              } else {
                setRunning('asking');
              }
            }}
          >
            <Play className="size-3.5" aria-hidden="true" />
            Run now
          </button>
        )}
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => {
            onView({ view: 'edit', id: task.id });
          }}
        >
          <Pencil className="size-3.5" aria-hidden="true" />
          Edit
        </button>
        {asking ? (
          <span className="sched-confirm" role="group" aria-label="Delete this task">
            <span>Delete it and its history?</span>
            <button
              type="button"
              className="btn btn-ghost btn-sm text-bad"
              autoFocus
              onClick={() => {
                void scheduled.remove(task).then((removed) => {
                  if (removed) {
                    onView({ view: 'list' });
                  }
                });
              }}
            >
              Delete
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => {
                setAsking(false);
              }}
            >
              Keep
            </button>
          </span>
        ) : (
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => {
              setAsking(true);
            }}
          >
            <Trash2 className="size-3.5" aria-hidden="true" />
            Delete
          </button>
        )}
      </div>
      {task.repeats === null && task.status !== 'done' && !task.running ? (
        <p className="sched-meta">Run now takes the place of its set time.</p>
      ) : null}
      {failure === undefined ? null : (
        <p className="text-sm text-bad" role="alert">
          {failure}
        </p>
      )}

      <h4 className="sched-section">History</h4>
      {history.runs?.some((run) => run.credits !== null) ? (
        <p className="sched-meta">Time on a cloud machine is charged on top of the credits shown.</p>
      ) : null}
      {history.error === null ? null : (
        <p className="text-sm text-bad" role="alert">
          {describeError(history.error)}
        </p>
      )}
      {history.runs === null ? (
        history.error === null ? (
          <p className="sched-meta">Reading…</p>
        ) : null
      ) : history.runs.length === 0 ? (
        <p className="sched-meta">It has not run yet.</p>
      ) : (
        <ul className="sched-list">
          {history.runs.map((run) => (
            <li key={run.id} className="sched-item">
              <div className="sched-item-main">
                <p className="sched-run-head">
                  <span data-status={run.status}>{STATUS_WORDS[run.status]}</span>
                </p>
                {run.said === null ? null : <p className="sched-said">{run.said}</p>}
                {run.reason === null ? null : <p className="sched-reason">{run.reason}</p>}
                <p className="sched-item-extra">
                  {run.credits === null ? null : <span className="sched-meta">{chargeText(run.credits)}</span>}
                  <RunLinks run={run} onFile={onFile} />
                  {run.turn_id === null ? null : (
                    <button
                      type="button"
                      className="sched-link"
                      onClick={() => {
                        onOpenInChat(run);
                      }}
                    >
                      <MessageSquare aria-hidden="true" />
                      Open in chat
                    </button>
                  )}
                </p>
              </div>
              <span className="sched-item-when">{datedWords(Date.parse(run.due_at), now, viewer)}</span>
            </li>
          ))}
        </ul>
      )}
      {history.more ? (
        <button
          type="button"
          className="sched-more"
          onClick={() => {
            // The control plane pages a task's runs by when they started.
            const last = history.runs?.at(-1);
            void read(last?.started_at ?? last?.due_at);
          }}
        >
          Load more
        </button>
      ) : null}
    </article>
  );
}
