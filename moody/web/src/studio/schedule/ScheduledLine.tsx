/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A scheduled task in the conversation: the line that opens a run's turn, and the card of a task
 * just made.
 *
 * A run's opening message is the task's instructions, not words the person typed, so it is one quiet
 * line with a clock, "Scheduled · Post the teaser · 09:00", whose title opens the task and whose
 * arrow unfolds the instructions. A `schedule` event of a task made is a small card: its title, when
 * it runs, and what it may do, which a press opens, with a green light while the task is live.
 * @module
 */
import { useContext, useId, useState } from 'react';
import { ChevronRight, Clock } from 'lucide-react';
import type { ScheduleData } from '../../lib/api';
import { useNow } from '../hooks';
import { ScheduleContext } from './context';
import { LiveMark } from './parts';
import { mayWords } from './words';
import { clock, dayWords, ownZone, wallAt, whenWords } from './when';
import './schedule.css';

/** Props of {@link ScheduledLine}. */
interface ScheduledLineProps {
  /** The entry's key, which another part of the page leads to it by. */
  entry: string;
  /** The task. */
  taskId: string;
  /** Its title. */
  title: string;
  /** When the run was due, as an ISO 8601 timestamp. */
  dueAt: string;
  /** The instructions. */
  text: string;
}

/**
 * Renders the line that opens a run's turn.
 *
 * @param props The component's props.
 * @returns The list item.
 */
export function ScheduledLine({ entry, taskId, title, dueAt, text }: ScheduledLineProps) {
  const link = useContext(ScheduleContext);
  const [open, setOpen] = useState(false);
  const bodyId = useId();
  const now = useNow(true, 60_000);
  const at = Date.parse(dueAt);
  const zone = ownZone();
  const day = dayWords(at, now, zone);
  const when = `${day === 'Today' ? '' : `${day} `}${clock(wallAt(at, zone))}`;
  return (
    <li className="mt-5 pl-10 first:mt-0" data-entry={entry}>
      <div className="sched-line">
        <Clock aria-hidden="true" />
        <span className="max-sm:sr-only">Scheduled</span>
        <span className="max-sm:hidden" aria-hidden="true">
          ·
        </span>
        {link === null ? (
          <span className="sched-line-title">{title}</span>
        ) : (
          <button
            type="button"
            className="sched-line-title"
            aria-haspopup="dialog"
            onClick={() => {
              link.open(taskId);
            }}
          >
            {title}
          </button>
        )}
        <span aria-hidden="true">·</span>
        <span className="whitespace-nowrap tabular-nums">{when}</span>
        <button
          type="button"
          className="sched-line-fold"
          aria-expanded={open}
          aria-controls={bodyId}
          aria-label={open ? 'Hide the instructions' : 'Show the instructions'}
          onClick={() => {
            setOpen(!open);
          }}
        >
          <ChevronRight aria-hidden="true" />
        </button>
      </div>
      {open ? (
        <p id={bodyId} className="sched-line-body">
          {text}
        </p>
      ) : null}
    </li>
  );
}

/** Props of {@link ScheduledCard}. */
interface ScheduledCardProps {
  /** The task as the event has it. */
  task: ScheduleData['task'];
}

/**
 * Renders the card of a task just made.
 *
 * @param props The component's props.
 * @returns The list item.
 */
export function ScheduledCard({ task }: ScheduledCardProps) {
  const link = useContext(ScheduleContext);
  const now = useNow(true, 60_000);
  const known = link?.tasks.find((one) => one.id === task.id);
  const zone = ownZone();
  const next = task.next_run_at === null ? null : whenWords(Date.parse(task.next_run_at), now, zone);
  const when = task.repeats_text ?? (next === null ? null : next.charAt(0).toUpperCase() + next.slice(1));
  return (
    <li className="pl-10">
      <button
        type="button"
        className="sched-card"
        aria-haspopup="dialog"
        disabled={link === null}
        onClick={() => {
          link?.open(task.id);
        }}
      >
        <Clock aria-hidden="true" />
        <span className="min-w-0 flex-1">
          <span className="sched-card-title">{task.title}</span>
          <span className="sched-card-line">
            {[when, ...(known === undefined ? [] : mayWords(known))].filter((part) => part !== null).join(' · ')}
          </span>
        </span>
        {known?.status === 'active' ? (
          <span className="sched-card-live">
            <LiveMark>Live</LiveMark>
          </span>
        ) : null}
      </button>
    </li>
  );
}
