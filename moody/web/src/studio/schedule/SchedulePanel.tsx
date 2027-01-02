/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Scheduled tasks panel of the right column, and the dialog it opens. It stands right under the
 * Screen in a project that has tasks, since they are work going on, and under Socials in one that has
 * none (`hasTasks` in `useSchedule.ts`).
 *
 * Its header says with a green light how many tasks are live, and, folded, when the next one runs.
 * A row is a task: the network's mark where it posts, else a clock, its title, and at the end a green
 * light with when it runs next in plain words, "paused", or "working now" with the light beating. Under the pointer or the
 * keyboard the time gives way to run now and pause (or resume). A press opens the task's page. Under
 * the tasks, faint, are the last two results with their links. With no task the panel is one quiet
 * row, "Schedule a task". It is not shown where the control plane runs no scheduled tasks.
 * @module
 */
import { useState } from 'react';
import { Maximize2, Pause, Play, Plus } from 'lucide-react';
import type { Run, Task } from '../../lib/api';
import { useNow } from '../hooks';
import { ErrorNotice } from '../Notice';
import { Panel } from '../Panel';
import { LiveMark, RunLinks, TaskMark, type OpenFile, RunConfirm } from './parts';
import { STATUS_WORDS, postQuestion } from './words';
import { type Scheduled } from './useSchedule';
import { ownZone, soonWords, whenWords } from './when';
import './schedule.css';

/** How many tasks and how many results the panel shows. */
const TASKS_SHOWN = 4;
const RESULTS_SHOWN = 2;

/** What the dialog shows. */
export type ScheduleView = { view: 'list' } | { view: 'task'; id: string } | { view: 'new' } | { view: 'edit'; id: string };

/** Props of {@link SchedulePanel}. */
interface SchedulePanelProps {
  /** The project's tasks. */
  scheduled: Scheduled;
  /** Whether the panel is unfolded. */
  open: boolean;
  /** Folds or unfolds it. */
  onToggle: () => void;
  /** Opens the dialog. */
  onOpen: (view: ScheduleView) => void;
  /** Opens a file a run made. */
  onFile: OpenFile;
}

/**
 * Renders the panel.
 *
 * @param props The component's props.
 * @returns The panel.
 */
export function SchedulePanel({ scheduled, open, onToggle, onOpen, onFile }: SchedulePanelProps) {
  const now = useNow(true, 30_000);
  const zone = ownZone();
  const { schedule } = scheduled;
  const tasks = (schedule?.tasks ?? []).filter((task) => task.status !== 'done');
  const shown = tasks.slice(0, TASKS_SHOWN);
  const results = (schedule?.runs ?? []).filter((run) => run.status !== 'running').slice(0, RESULTS_SHOWN);
  const nexts = tasks.flatMap((task) => (task.status === 'active' && task.next_run_at !== null ? [Date.parse(task.next_run_at)] : []));
  const working = tasks.some((task) => task.running);
  const badge = working ? (
    <LiveMark beats>working now</LiveMark>
  ) : nexts.length > 0 ? (
    <LiveMark>
      {nexts.length} live{open ? '' : `, next ${soonWords(Math.min(...nexts), now, zone)}`}
    </LiveMark>
  ) : tasks.length > 0 ? (
    'paused'
  ) : undefined;
  return (
    <Panel
      title="Scheduled tasks"
      open={open}
      onToggle={onToggle}
      badge={badge}
      actions={
        tasks.length === 0 && results.length === 0 ? undefined : (
          <>
            <button
              type="button"
              className="icon-btn icon-btn-sm flex-none"
              aria-label="Open scheduled tasks"
              title="Open scheduled tasks"
              aria-haspopup="dialog"
              onClick={() => {
                onOpen({ view: 'list' });
              }}
            >
              <Maximize2 aria-hidden="true" />
            </button>
            <button
              type="button"
              className="icon-btn icon-btn-sm flex-none"
              aria-label="Schedule a task"
              title="Schedule a task"
              aria-haspopup="dialog"
              onClick={() => {
                onOpen({ view: 'new' });
              }}
            >
              <Plus aria-hidden="true" />
            </button>
          </>
        )
      }
    >
      {schedule === null ? (
        scheduled.error === null ? (
          <p className="env-note" aria-busy="true">
            Reading…
          </p>
        ) : (
          <ErrorNotice error={scheduled.error} />
        )
      ) : (
        <>
          {tasks.length === 0 ? (
            <div className="env-line">
              <button
                type="button"
                className="env-main"
                aria-haspopup="dialog"
                onClick={() => {
                  onOpen({ view: 'new' });
                }}
              >
                <Plus aria-hidden="true" />
                Schedule a task
              </button>
            </div>
          ) : (
            <ul>
              {shown.map((task) => (
                <TaskLine key={task.id} task={task} now={now} zone={zone} scheduled={scheduled} onOpen={onOpen} />
              ))}
            </ul>
          )}
          {tasks.length > shown.length ? (
            <button
              type="button"
              className="sched-more"
              onClick={() => {
                onOpen({ view: 'list' });
              }}
            >
              {tasks.length - shown.length} more
            </button>
          ) : null}
          {results.length === 0 ? null : (
            <ul className="sched-results" aria-label="Last results">
              {results.map((run) => (
                <Result key={run.id} run={run} onOpen={onOpen} onFile={onFile} />
              ))}
            </ul>
          )}
        </>
      )}
    </Panel>
  );
}

/** Props of {@link TaskLine}. */
interface TaskLineProps {
  /** The task. */
  task: Task;
  /** The moment it is now. */
  now: number;
  /** The viewer's time zone. */
  zone: string;
  /** The actions. */
  scheduled: Scheduled;
  /** Opens the dialog. */
  onOpen: (view: ScheduleView) => void;
}

/**
 * Renders one task's row.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function TaskLine({ task, now, zone, scheduled, onOpen }: TaskLineProps) {
  const paused = task.status === 'paused';
  const when = paused
    ? 'paused'
    : task.next_run_at === null
      ? ''
      : whenWords(Date.parse(task.next_run_at), now, zone, true);
  const failure = scheduled.failures.get(task.id);
  const [running, setRunning] = useState<'idle' | 'asking' | 'declined'>('idle');
  const question = postQuestion(task);
  if (running === 'asking' && question !== null && !task.running) {
    return (
      <li>
        <div className="env-line sched-asking">
          <RunConfirm
            question={question}
            buttonClass="sched-answer"
            onYes={() => {
              setRunning('idle');
              void scheduled.runNow(task);
            }}
            onNo={() => {
              setRunning('declined');
            }}
          />
        </div>
      </li>
    );
  }
  return (
    <li>
      <div className="env-line">
        <button
          type="button"
          className="env-main"
          data-dim={paused ? 'true' : undefined}
          aria-haspopup="dialog"
          onClick={() => {
            onOpen({ view: 'task', id: task.id });
          }}
        >
          <TaskMark task={task} />
          <span className="truncate">{task.title}</span>
        </button>
        <span className="env-end">
          {task.running ? (
            <span className="sched-running">
              <LiveMark beats>working now</LiveMark>
            </span>
          ) : (
            <>
              <span className="env-value">{paused || when === '' ? when : <LiveMark>{when}</LiveMark>}</span>
              <span className="env-actions">
                <button
                  type="button"
                  className="icon-btn icon-btn-sm"
                  aria-label={`Run ${task.title} now`}
                  title={task.repeats === null ? 'Run now, in place of its set time' : 'Run now'}
                  autoFocus={running === 'declined'}
                  onClick={() => {
                    if (question === null) {
                      void scheduled.runNow(task);
                    } else {
                      setRunning('asking');
                    }
                  }}
                >
                  <Play aria-hidden="true" />
                </button>
                <button
                  type="button"
                  className="icon-btn icon-btn-sm"
                  aria-label={paused ? `Resume ${task.title}` : `Pause ${task.title}`}
                  title={paused ? 'Resume' : 'Pause'}
                  onClick={() => {
                    void scheduled.setPaused(task, !paused);
                  }}
                >
                  {paused ? <span className="sched-resume">Resume</span> : <Pause aria-hidden="true" />}
                </button>
              </span>
            </>
          )}
        </span>
      </div>
      {failure === undefined ? null : (
        <p className="env-note text-bad" role="alert">
          {failure}
        </p>
      )}
    </li>
  );
}

/** Props of {@link Result}. */
interface ResultProps {
  /** The run. */
  run: Run;
  /** Opens the dialog. */
  onOpen: (view: ScheduleView) => void;
  /** Opens a file. */
  onFile: OpenFile;
}

/**
 * Renders what one run came to: its task, then "needs you" or the like where it did not simply
 * finish, then what it made.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function Result({ run, onOpen, onFile }: ResultProps) {
  const fell = run.status === 'done' ? null : STATUS_WORDS[run.status].toLowerCase();
  return (
    <li className="sched-result">
      <button
        type="button"
        className="sched-result-title"
        aria-haspopup="dialog"
        onClick={() => {
          onOpen({ view: 'task', id: run.task_id });
        }}
      >
        {run.task_title}
      </button>
      {fell === null ? null : <span data-status={run.status}>{fell}</span>}
      <RunLinks run={run} onFile={onFile} most={1} />
      {fell === null && run.links.length === 0 ? <span>done</span> : null}
    </li>
  );
}
