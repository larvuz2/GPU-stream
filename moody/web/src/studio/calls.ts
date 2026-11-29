/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Folds the agent's tool calls into the rows the conversation shows, so twenty edits in one app
 * read as one line and not as twenty.
 *
 * The person reads what the agent says, thinks, shows, and asks; the calls between are how it got
 * there, worth a glance and a click rather than a line each. So:
 *
 * - A run is consecutive calls of one kind ({@link callKind}): the same tool, and for a call of
 *   an engine's command channel ({@link CHANNEL_TOOLS}) the same app, read from the title the
 *   control plane gives such a call (`App: command`, `Agent.title` in `moody/control/agent.py`),
 *   so FilmCraft's commands fold together whichever of the two tools ran them. Anything else the
 *   person sees ends a run: the agent's words, a note of its reasoning, a card, media, a question,
 *   an approval, a line for a change to the library, the plan, or an engine, a message the person
 *   sent while the agent worked, which stands where they sent it between the calls before it and
 *   the calls after, and a call of another kind, whose row would otherwise read as part of the
 *   run.
 * - A call that brought media stands alone, its pictures and sounds under its own row where they
 *   came, and so does every call of a tool that brings them as it ends ({@link MEDIA_TOOLS}), so a
 *   generation still under way never joins a row it would leave once its file arrives. A call
 *   whose start the log does not hold (no tool) stands alone too, as nothing says what kind it is.
 * - A run of one call is that call, drawn as before.
 *
 * A run's row says what it did once ({@link runLabel}) and where it stands ({@link runStatus}):
 * working while any of its calls runs, else how many failed and how many were stopped, else done.
 * A failure is never folded out of sight: the row counts the calls that failed, and unfolded it
 * lists every call with its title and what it came to ({@link callOutcome}).
 *
 * The fold is the view's alone: `transcript.ts` keeps every call as an entry of its own, which is
 * what the activity line, the library's Process tab, and the versions read.
 * @module
 */
import type { ToolState, TranscriptItem } from './transcript';

/** A tool call, as the conversation and a subagent's card hold it. */
export type Call = Extract<TranscriptItem, { type: 'tool' }>;

/** Consecutive calls of one kind, shown as one row. */
export interface CallRun {
  type: 'calls';
  /** The key of its first call, which the row keeps while the run grows. */
  key: string;
  /** Whether it starts a run of the agent's entries, as its first call does. */
  first: boolean;
  /** The calls, in order: two or more. */
  calls: Call[];
}

/**
 * The tools that call a method of an engine's command channel, each titled `App: command` by the
 * control plane, the app being the engine's.
 */
const CHANNEL_TOOLS: ReadonlySet<string> = new Set(['filmcraft', 'engine_call']);

/** The tools whose end brings media to show: the generations, each result a file of its own. */
const MEDIA_TOOLS: ReadonlySet<string> = new Set(['generate_image', 'generate_video', 'generate_audio']);

/** What a command channel's summary adds to the call's title once it worked: nothing but this. */
const DONE_SUFFIX = ' done';

/**
 * The app whose command channel a call reached, by the title the control plane gave it.
 *
 * @param call The call.
 * @returns The app's name, such as `FilmCraft`, or `null` for a call of any other tool.
 */
function channelApp(call: Call): string | null {
  if (!CHANNEL_TOOLS.has(call.tool)) {
    return null;
  }
  const colon = call.title.indexOf(': ');
  return colon > 0 ? call.title.slice(0, colon) : null;
}

/**
 * What kind of call a call is, which consecutive calls share to fold into one row.
 *
 * @param call The call.
 * @returns The kind: its app for a call of a command channel, else its tool; or `null` for a call
 *   that stands alone.
 */
export function callKind(call: Call): string | null {
  if (call.tool === '' || call.media.length > 0 || MEDIA_TOOLS.has(call.tool)) {
    return null;
  }
  const app = channelApp(call);
  return app === null ? `tool:${call.tool}` : `app:${app}`;
}

/**
 * The row of a run of calls, or the call itself where the run holds one.
 *
 * @param entries The run's entries, as given.
 * @param calls The same entries, as calls.
 * @returns What the view shows for them.
 */
function runOf<T>(entries: readonly T[], calls: readonly Call[]): T | CallRun {
  const [only] = entries;
  const [head] = calls;
  if (entries.length === 1 && only !== undefined) {
    return only;
  }
  return { type: 'calls', key: head?.key ?? '', first: head?.first ?? false, calls: [...calls] };
}

/**
 * Folds each run of consecutive calls of one kind into one row, in the conversation or in a
 * subagent's card.
 *
 * @param entries The entries, in order, as the view shows them: anything left out of view (a
 *   folded preview) already taken out, and anything shown in its place (the line that unfolds
 *   them) kept, since it ends a run.
 * @returns The entries with every run of two or more calls in one {@link CallRun}, where its first
 *   call was.
 */
export function groupCalls<T extends TranscriptItem>(entries: readonly T[]): (T | CallRun)[] {
  const shown: (T | CallRun)[] = [];
  let kind: string | null = null;
  let held: T[] = [];
  let calls: Call[] = [];
  for (const item of entries) {
    const entry: TranscriptItem = item;
    const next = entry.type === 'tool' ? callKind(entry) : null;
    if (entry.type === 'tool' && next !== null && next === kind) {
      held.push(item);
      calls.push(entry);
      continue;
    }
    if (held.length > 0) {
      shown.push(runOf(held, calls));
    }
    if (entry.type === 'tool' && next !== null) {
      kind = next;
      held = [item];
      calls = [entry];
    } else {
      kind = null;
      held = [];
      calls = [];
      shown.push(item);
    }
  }
  if (held.length > 0) {
    shown.push(runOf(held, calls));
  }
  return shown;
}

/** What a run's row says it did: a name for it, and a quiet count. */
export interface RunLabel {
  /** What the calls did, once. */
  text: string;
  /** How many there were, such as `· 14 commands`, `×3`, or `and 2 more`. */
  count: string;
}

/**
 * What a run's row says it did, in words that hold for every tool.
 *
 * Commands of one app's channel are that app's (`FilmCraft`, `· 14 commands`): their titles
 * differ by the command alone, which the row lists once unfolded. Calls of any other tool that all
 * carry one title are that title, counted (`Reading the library`, `×3`); calls whose titles
 * differ, such as entries saved to the library or searches of the web, are the first of them and
 * how many more followed, since the titles name what each call did and only the tool knows the
 * noun for them all.
 *
 * @param calls The run's calls, two or more.
 * @returns The label.
 */
export function runLabel(calls: readonly Call[]): RunLabel {
  const [head] = calls;
  if (head === undefined) {
    return { text: '', count: '' };
  }
  const app = channelApp(head);
  if (app !== null) {
    return { text: app, count: `· ${calls.length} commands` };
  }
  return calls.every((call) => call.title === head.title)
    ? { text: head.title, count: `×${calls.length}` }
    : { text: head.title, count: `and ${calls.length - 1} more` };
}

/**
 * What a call is called in its run's unfolded list: a command of an app's channel by the command
 * alone (`timeline.place`), since the run's row names the app once; any other call by its title.
 *
 * @param call The call.
 * @returns The name.
 */
export function callName(call: Call): string {
  const app = channelApp(call);
  return app === null ? call.title : call.title.slice(app.length + 2);
}

/** Where a run stands, as its row's mark and counts say it. */
export interface RunStatus {
  /** Its mark: running while any call runs, else failed where any failed, else stopped, else done. */
  state: ToolState;
  /** How many of its calls failed. */
  failed: number;
  /** How many were stopped. */
  stopped: number;
}

/**
 * Where a run stands.
 *
 * @param calls The run's calls.
 * @returns Its mark's state and how many of its calls failed and were stopped.
 */
export function runStatus(calls: readonly Call[]): RunStatus {
  const failed = calls.filter((call) => call.state === 'failed').length;
  const stopped = calls.filter((call) => call.state === 'stopped').length;
  const state: ToolState = calls.some((call) => call.state === 'running')
    ? 'running'
    : failed > 0
      ? 'failed'
      : stopped > 0
        ? 'stopped'
        : 'ok';
  return { state, failed, stopped };
}

/**
 * What a call came to, where that says more than its title and its mark.
 *
 * A command channel's call that worked is summed up as its title and "done" (`channel_answer` in
 * `moody/control/agent.py`), which the check beside it already says; every other summary, a
 * failure's reason above all, is the call's own news.
 *
 * @param call The call.
 * @returns The summary, or `null` where there is none or it only repeats the title.
 */
export function callOutcome(call: Call): string | null {
  const summary = call.summary?.trim() ?? '';
  return summary === '' || summary === call.title || summary === `${call.title}${DONE_SUFFIX}` ? null : summary;
}
