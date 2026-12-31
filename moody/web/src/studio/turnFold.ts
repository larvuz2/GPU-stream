/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * One line per answer: which entries of the conversation fold away behind a turn's progress line
 * or its "Worked for" row, and what that progress line says.
 *
 * {@link foldTurns} gathers each turn's work (the stretches of steps, the helpers, the lines for
 * changes to the library and engines, the plan, and the tool rows) into one {@link Work}. What a
 * person reads or acts on stays where it is: their messages, the agent's words, questions,
 * approvals, cards, errors, and finished media. A generated picture or video keeps its place in
 * the conversation while its row folds. A turn ends on its `end` entry, whose footer opens the
 * work; a turn under way has its work behind the progress line; and work that no end closed (a log
 * older than turn ends) gets a row of its own.
 *
 * {@link progressOf} reads what the line says while a turn runs: one thing being made, one clock
 * (the time left where the control plane knows how long such a step takes, else how long the turn
 * has run), and a bar only where progress is known.
 * @module
 */
import { clock } from '../lib/format';
import type { StudioEvent } from '../lib/api';
import { fileAddress } from '../lib/api';
import { showActivity } from './activity';
import type { Call, Stretch } from './calls';
import { stepWords } from './toolWords';
import { agentActivity, workingSubagents, type TranscriptItem } from './transcript';

/** An entry as the conversation draws it, a run of steps folded into one. */
export type Row = TranscriptItem | Stretch;

/** A turn's folded work. */
export interface Work {
  /** The key of its first entry, which it keeps while the turn grows, so an open fold stays open. */
  key: string;
  /** The entries, in order. */
  entries: Row[];
}

/** The conversation with each turn's work taken out of it. */
export interface TurnFold {
  /** What stays in view, a {@link Work} without an end marking itself with a `loose` row. */
  rows: (Row | { type: 'work'; key: string; work: Work })[];
  /** The work each `end` entry opens, by that entry's key. */
  ended: ReadonlyMap<string, Work>;
  /** The work of the turn under way, or `null` while no turn runs or it has none. */
  live: Work | null;
}

/**
 * The pictures, videos, and sounds of a tool call that are results to keep in view, rather than
 * steps of the work (`process`) or pictures a card of the turn shows (`onCard`).
 *
 * @param call The call.
 * @returns Its files to draw.
 */
export function resultMedia(call: Call): Call['media'] {
  return call.process ? [] : call.media.filter((file) => !call.onCard.includes(fileAddress(file.url)));
}

/**
 * Whether an entry is work that folds away.
 *
 * @param entry The entry.
 * @returns `true` for a step, the helpers, the plan, and a change to the library or an engine that did not fail.
 */
function isWork(entry: Row): boolean {
  switch (entry.type) {
    case 'stretch':
    case 'agents':
    case 'library':
    case 'plan':
    case 'tool':
      return true;
    case 'engine':
      return entry.engine.status !== 'failed';
    default:
      return false;
  }
}

/**
 * Folds each turn's work away.
 *
 * @param entries The conversation as shown, its steps already in stretches (`foldStretches`).
 * @param running Whether a turn is under way, which is the last one.
 * @returns What stays in view, the work each end opens, and the work of the turn under way.
 */
export function foldTurns(entries: readonly Row[], running: boolean): TurnFold {
  const rows: TurnFold['rows'] = [];
  const ended = new Map<string, Work>();
  let gathered: Row[] = [];
  let markPending = false;
  const take = (): Work | null => {
    const [head] = gathered;
    const work = head === undefined ? null : { key: `work:${head.key}`, entries: gathered };
    gathered = [];
    markPending = false;
    return work;
  };
  const flush = (): void => {
    const work = take();
    if (work !== null) {
      rows.push({ type: 'work', key: work.key, work });
    }
  };
  for (const entry of entries) {
    if (entry.type === 'end') {
      const work = take();
      if (work !== null) {
        ended.set(entry.key, work);
      }
      rows.push(entry);
      continue;
    }
    if (entry.type === 'scheduled' || entry.type === 'away') {
      flush();
    }
    if (!isWork(entry)) {
      rows.push(markPending && 'first' in entry ? { ...entry, first: true } : entry);
      markPending &&= !('first' in entry);
      continue;
    }
    const media = entry.type === 'tool' ? resultMedia(entry) : [];
    if (entry.type === 'tool' && media.length > 0) {
      // The files stay where they are; the call's row is work.
      rows.push(markPending ? { ...entry, first: true } : entry);
      markPending = false;
      gathered.push({ ...entry, media: [], first: false });
    } else {
      markPending ||= 'first' in entry && entry.first;
      gathered.push('first' in entry ? { ...entry, first: false } : entry);
    }
  }
  if (running) {
    return { rows, ended, live: take() };
  }
  flush();
  return { rows, ended, live: null };
}

/**
 * Whether a turn's work holds an entry another part of the page leads to.
 *
 * @param work The work.
 * @param key The entry's key.
 * @returns `true` where it, a step of it, or a picture of it has that key.
 */
export function holdsEntry(work: Work, key: string): boolean {
  return work.entries.some(
    (entry) =>
      entry.key === key ||
      (entry.type === 'stretch' && [...entry.steps, ...entry.pictures].some((part) => part.key === key)),
  );
}

/** What the progress line says. */
export interface Progress {
  /** What is being made, in plain words. */
  words: string;
  /** The time: `about 3 min left`, or how long the turn has run, or `''` while it waits on the person. */
  time: string;
  /** How far along, from 0 to 1, or `null` where that is not known. */
  fraction: number | null;
  /** The activity whose face the eyes play. */
  activity: string;
}

/**
 * When the turn under way began: the time of the first event after the last turn ended.
 *
 * @param events The project's events.
 * @returns The time in milliseconds since the epoch, or `null` where there is none.
 */
export function turnStarted(events: readonly StudioEvent[]): number | null {
  const after = events.findLastIndex((event) => event.kind === 'turn_end') + 1;
  const at = Date.parse(events[after]?.created_at ?? '');
  return Number.isNaN(at) ? null : at;
}

/**
 * The time left of a step that usually takes a known time, said coarsely.
 *
 * @param left Seconds left, which is negative once it runs longer than usual.
 * @returns Such as `about 3 min left`.
 */
function leftText(left: number): string {
  if (left <= 0) {
    return 'taking longer than usual';
  }
  return left < 60 ? 'less than a minute left' : `about ${String(Math.ceil(left / 60))} min left`;
}

/**
 * Says what the turn under way is doing.
 *
 * @param items The conversation, whose turn is running.
 * @param started When the turn began ({@link turnStarted}), or `null`.
 * @param now The time now, in milliseconds since the epoch.
 * @returns The line's words, time, bar, and activity.
 */
export function progressOf(items: readonly TranscriptItem[], started: number | null, now: number): Progress {
  const turn = items.slice(items.findLastIndex((item) => item.type === 'end') + 1);
  const ran = started === null ? '' : clock(Math.max(0, now - started));
  const done = (words: string, activity: string, time = ran, fraction: number | null = null): Progress => ({
    words,
    time,
    fraction,
    activity,
  });
  if (turn.some((item) => item.type === 'approval' && item.outcome === null)) {
    return done('Waiting for your approval', 'thinking', '');
  }
  const plan = turn.findLast((item) => item.type === 'plan');
  const steps = plan?.type === 'plan' ? plan.items : [];
  const fraction = steps.length > 1 ? steps.filter((step) => step.status === 'done').length / steps.length : null;
  const call = turn.findLast((item) => item.type === 'tool' && item.state === 'running');
  if (call?.type === 'tool') {
    const words = stepWords(call.tool, call.title);
    const began = Date.parse(call.at);
    if (call.expectedSeconds !== null && !Number.isNaN(began)) {
      const spent = (now - began) / 1000;
      // Short of full until the call ends, since a usual length is not a promise.
      return done(words, call.activity, leftText(call.expectedSeconds - spent), Math.min(0.96, spent / call.expectedSeconds));
    }
    return done(words, call.activity, ran, fraction);
  }
  const writing = turn.findLast((item) => item.type === 'thinking' && item.writing);
  if (writing?.type === 'thinking') {
    return done(`Writing · ${writing.text}`, 'thinking', ran, fraction);
  }
  const step = steps.find((candidate) => candidate.status === 'active');
  if (step !== undefined) {
    return done(step.title, 'processing', ran, fraction);
  }
  const helpers = workingSubagents(items).length;
  if (helpers > 0) {
    return done(helpers === 1 ? 'A helper is working' : `${String(helpers)} helpers are working`, 'processing', ran, fraction);
  }
  const doing = agentActivity(items);
  if (doing === null) {
    return done('Writing to you', 'thinking', ran, fraction);
  }
  return done(showActivity(doing.activity).label, doing.activity, ran, fraction);
}
