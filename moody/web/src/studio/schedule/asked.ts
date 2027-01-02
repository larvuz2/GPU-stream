/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the approval card of a scheduled task says, pure so that it is checked under Node
 * (`asked.test.ts`).
 *
 * The card asks one question ("Activate this automated task?"), says what the task does in a
 * sentence or two, then when it runs and what it may do without asking. The sentence is the agent's;
 * the rest is read from the task itself, so nothing the agent leaves out of its sentence is left off
 * the card. What each run is told is kept folded, for whoever wants to read it.
 *
 * A series of tasks that each run once is one card: the question counts them, and its runs are listed
 * with their times, each by day and clock, since a count of hours would hide the minutes that set them
 * apart. A rule that varies its minute is said without a next time, which is its slot and not the
 * moment it runs.
 *
 * A log also holds approvals with a title and a detail alone ("Scheduling a task: Weekly cut", "Runs
 * Every day at 09:00 (Europe/Lisbon), next tomorrow at 09:00. It is told: …"). They are read into the
 * same card, with the task's name where the sentence would be.
 * @module
 */
import { TASK_ASKS, type TaskAsk, type TaskAsked } from '../../lib/api';
import { mayWords } from './words';
import { datedWords, whenWords, zoneWords } from './when';

/** What one line of the card is about, which picks its mark; a network's is its own. */
export type AskedMark = 'when' | 'video' | 'nothing' | 'may' | { network: string };

/** One line of the card. */
export interface AskedLine {
  mark: AskedMark;
  text: string;
}

/** One run of a series, as the card lists it. */
export interface AskedRun {
  /** Its name. */
  title: string;
  /** When it runs, or `''` once the card is answered. */
  time: string;
  /** What it is told. */
  instructions: string;
}

/** The card's words. */
export interface AskedView {
  /** What is asked. */
  question: string;
  /** The answer that says yes. */
  yes: string;
  /** What the card says once that was the answer. */
  done: string;
  /** The task's name in the person's list, or `''` where `summary` is all there is. */
  name: string;
  /** What the task does, in a sentence or two. */
  summary: string;
  /** When it runs, then what it may do without asking. */
  lines: AskedLine[];
  /** The runs of a series, which belong to the line of when; empty for a single task. */
  runs: AskedRun[];
  /** What each run is told, or `''`; a series' runs hold their own. */
  instructions: string;
}

/** The question, its yes, and what follows it, for each thing the agent can ask to do with a task. */
const QUESTIONS: Readonly<Record<TaskAsk, Pick<AskedView, 'question' | 'yes' | 'done'>>> = {
  create: { question: 'Activate this automated task?', yes: 'Activate', done: 'Activated' },
  update: { question: 'Change this automated task?', yes: 'Change it', done: 'Changed' },
  resume: { question: 'Activate this automated task again?', yes: 'Activate', done: 'Activated' },
  run_now: { question: 'Run this automated task now?', yes: 'Run now', done: 'Started' },
};

/** How the title of an approval without a task begins, for each thing asked. */
const TITLED: Readonly<Record<TaskAsk, string>> = {
  create: 'Scheduling a task',
  update: 'Changing a scheduled task',
  resume: 'Resuming a scheduled task',
  run_now: 'Running a scheduled task now',
};
/** What stands before the instructions in the detail of such an approval. */
const TOLD = 'It is told:';

/** @returns The words with a capital first letter. */
function capital(words: string): string {
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/**
 * When a task runs, in a line.
 *
 * @param task The task.
 * @param now The moment it is now.
 * @param zone The viewer's time zone.
 * @param waiting Whether the card still waits: once it is answered its next run is left out, since that time passes.
 * @returns The words, such as "Every 4 hours, first today at 14:48", or "Runs 8 times, first today at 14:00".
 */
function whenLine(task: TaskAsked, now: number, zone: string, waiting: boolean): string {
  const runs = task.runs?.length ?? 0;
  if (runs > 0) {
    const count = runs === 1 ? 'Runs once' : `Runs ${String(runs)} times`;
    if (!waiting || task.next_run_at === null) {
      return count;
    }
    return `${count}, ${runs === 1 ? '' : 'first '}${whenWords(Date.parse(task.next_run_at), now, zone)}`;
  }
  if (task.action === 'run_now') {
    return task.repeats_text === null ? 'Right away, in place of its set time' : 'Right away, once more than its schedule';
  }
  // A rule that names a time of day keeps the task's own clock, which is said where the viewer's differs.
  const elsewhere = task.repeats_text !== null && /\d:\d/.test(task.repeats_text) && task.timezone !== zone;
  const rhythm = task.repeats_text === null ? 'Once' : `${task.repeats_text}${elsewhere ? `, ${zoneWords(task.timezone)}` : ''}`;
  if (task.next_run_at === null) {
    return `${rhythm}, when you resume it`;
  }
  if (task.varies === true) {
    return rhythm;
  }
  const next = whenWords(Date.parse(task.next_run_at), now, zone);
  if (task.repeats_text === null) {
    return waiting ? `Once, ${next}` : rhythm;
  }
  return waiting ? `${rhythm}, ${task.action === 'create' ? 'first' : 'next'} ${next}` : rhythm;
}

/** @returns What the card asks: the action's words, or, for a series, how many tasks it activates. */
function asks(task: TaskAsked): Pick<AskedView, 'question' | 'yes' | 'done'> {
  const words = QUESTIONS[task.action];
  const count = task.runs?.length ?? 0;
  return count > 1 ? { ...words, question: `Activate these ${String(count)} automated tasks?` } : words;
}

/** @returns What a task may do without asking, a line for each social it posts to and one for video. */
function mayLines(task: TaskAsked): AskedLine[] {
  const posts = task.may_post.flatMap((social) =>
    mayWords({ may_post: [social], may_make_video: false }).map((text) => ({ mark: { network: social.network }, text })),
  );
  const rest = task.may_make_video || posts.length === 0 ? mayWords({ may_post: [], may_make_video: task.may_make_video }) : [];
  return [...posts, ...rest.map((text): AskedLine => ({ mark: task.may_make_video ? 'video' : 'nothing', text }))];
}

/**
 * Reads an approval that carries no task into the card.
 *
 * @param title The approval's title.
 * @param detail Its detail.
 * @returns The card's words, or `null` where the two are not a scheduled task's.
 */
function fromWords(title: string, detail: string): AskedView | null {
  const action = TASK_ASKS.find((one) => title.startsWith(TITLED[one]));
  if (action === undefined) {
    return null;
  }
  const told = detail.indexOf(TOLD);
  const facts = (told === -1 ? detail : detail.slice(0, told)).trim();
  const [, when = '', may = ''] = /^(?:Runs )?(.+?)\.(?:\s+(.*))?$/s.exec(facts) ?? [];
  const lines: AskedLine[] = [
    // The zone's identifier, as "(Europe/Lisbon)", is left out.
    { mark: 'when', text: capital(when.replace(/ \([\w+-]+(?:\/[\w+-]+)*\)/, '')) },
    { mark: 'may', text: may },
  ];
  return {
    ...QUESTIONS[action],
    name: '',
    summary: title.slice(TITLED[action].length).replace(/^:\s*/, ''),
    lines: lines.filter((line) => line.text !== ''),
    runs: [],
    instructions: told === -1 ? '' : detail.slice(told + TOLD.length).trim(),
  };
}

/**
 * The words of the card that asks about a scheduled task.
 *
 * @param approval The approval's title and detail, and the task where it carries one.
 * @param now The moment it is now.
 * @param zone The viewer's time zone.
 * @param waiting Whether the card still waits for its answer.
 * @returns The words, or `null` for an approval that cannot be read as a task's.
 */
export function askedView(
  approval: { title: string; detail: string; task: TaskAsked | null },
  now: number,
  zone: string,
  waiting: boolean,
): AskedView | null {
  const { task } = approval;
  return task === null
    ? fromWords(approval.title, approval.detail)
    : {
        ...asks(task),
        name: task.title,
        summary: task.summary,
        lines: [{ mark: 'when', text: whenLine(task, now, zone, waiting) }, ...mayLines(task)],
        runs: (task.runs ?? []).map((run) => ({
          title: run.title,
          time: waiting ? datedWords(Date.parse(run.next_run_at), now, zone) : '',
          instructions: run.instructions,
        })),
        instructions: task.instructions,
      };
}
