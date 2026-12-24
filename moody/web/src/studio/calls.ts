/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Folds the agent's steps into stretches, so the work between two things it shows the person
 * reads as one line and not as a row per step.
 *
 * The person reads what the agent says, shows, and asks; the steps between (its thoughts and its
 * tool calls) are how it got there. A stretch is a run of consecutive steps, and anything else
 * ends it: the agent's words, a result it shows (a preview card, a call's generated media), a
 * card, a question, an approval, a line for a change to the library, the plan, or an engine, a
 * message the person sent while it worked, and the turn's end. A preview that is a `step` (a
 * screenshot of the work under way) belongs to its stretch, drawn as a small picture beside it
 * rather than a card, so screenshots taken between commands sit in one row.
 *
 * A stretch's line says what it was once ({@link stretchLabel}), as one count in plain words:
 * "12 FilmCraft commands" where every call was a command of one engine's channel
 * ({@link CHANNEL_TOOLS}), the app read from the title the control plane gives such a call
 * (`App: command`), and "5 steps" for any other mix, which holds for every tool and every project.
 * The mark beside it says where it stands, so the line needs no verb, and it counts the calls the
 * turn's end stopped. A call that failed is the agent's to work past, and it usually has: the
 * folded line reads as a run like any other, and the failed call is marked as such where the
 * stretch unfolds, on its own row.
 *
 * A call that worked and whose result the person sees as an entry of its own ({@link SHOWN_TOOLS})
 * has no line: the picture, the card, or the line for the change is what it did.
 *
 * The fold is the view's alone: `transcript.ts` keeps every step as an entry of its own, which is
 * what the library's Process tab and the versions read.
 * @module
 */
import type { ToolState, TranscriptItem } from './transcript';

/** A tool call, as the conversation and a subagent's card hold it. */
export type Call = Extract<TranscriptItem, { type: 'tool' }>;

/** One step of the agent's work: a thought, or a tool call. */
export type Step = Extract<TranscriptItem, { type: 'thinking' | 'tool' }>;

/** A preview, which as a `step` is a picture of the work under way. */
export type Picture = Extract<TranscriptItem, { type: 'preview' }>;

/** Consecutive steps, and the pictures taken among them, shown as one line. */
export interface Stretch {
  type: 'stretch';
  /** The key of its first entry, which it keeps while it grows. */
  key: string;
  /** Whether it starts a run of the agent's entries, as its first entry does. */
  first: boolean;
  /** The steps, in order. */
  steps: Step[];
  /** The pictures, in order. */
  pictures: Picture[];
}

/**
 * The tools that call a method of an engine's command channel, each titled `App: command` by the
 * control plane, the app being the engine's.
 */
const CHANNEL_TOOLS: ReadonlySet<string> = new Set(['filmcraft', 'engine_call']);

/** What a command channel's summary adds to the call's title once it worked: nothing but this. */
const DONE_SUFFIX = ' done';

/**
 * The tools whose result is an entry the person sees: a preview's card or picture, a question, a
 * card, a published page's card, and the line for a change to the plan, the library, an engine, or
 * the account's memory.
 */
const SHOWN_TOOLS: ReadonlySet<string> = new Set([
  'preview',
  'engine_screenshot',
  'ask_user',
  'show_ui',
  'artifact',
  'update_plan',
  'library_upsert',
  'library_keep',
  'engine_start',
  'engine_stop',
  'memory_save',
  'memory_forget',
  'skill_save',
]);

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
 * Whether an entry belongs to a stretch: a thought, a call that brought no media (a generation's
 * media are a result, shown under its own row), or a picture of the work under way.
 *
 * @param entry The entry.
 * @returns `true` where it folds into a stretch.
 */
function inStretch(entry: TranscriptItem): entry is Step | Picture {
  return (
    entry.type === 'thinking' ||
    (entry.type === 'tool' && entry.media.length === 0) ||
    (entry.type === 'preview' && entry.step)
  );
}

/**
 * Folds each run of consecutive steps into one {@link Stretch}, in the conversation or in a
 * subagent's card.
 *
 * @param entries The entries, in order, as the view shows them: anything left out of view (a
 *   folded preview) already taken out, and anything shown in its place kept, since it ends a
 *   stretch.
 * @param results Whether what the calls came to is among the entries, as in the conversation and
 *   not in a subagent's card: a finished call of {@link SHOWN_TOOLS} is then left out, and what
 *   follows it takes its place (its key, and the agent's mark where it began a run).
 * @returns The entries with every run of steps in one stretch, where its first entry was.
 */
export function foldStretches<T extends TranscriptItem>(entries: readonly T[], results = false): (T | Stretch)[] {
  const shown: (T | Stretch)[] = [];
  let open: Stretch | null = null;
  let left: Call | null = null;
  for (const item of entries) {
    const entry: TranscriptItem = item;
    if (results && entry.type === 'tool' && entry.state === 'ok' && SHOWN_TOOLS.has(entry.tool)) {
      left ??= open === null ? entry : null;
      continue;
    }
    if (!inStretch(entry)) {
      open = null;
      shown.push(left?.first === true && 'first' in item ? { ...item, first: true } : item);
    } else {
      if (open === null) {
        open = {
          type: 'stretch',
          key: left?.key ?? entry.key,
          first: entry.first || left?.first === true,
          steps: [],
          pictures: [],
        };
        shown.push(open);
      }
      if (entry.type === 'preview') {
        open.pictures.push(entry);
      } else {
        open.steps.push(entry);
      }
    }
    left = null;
  }
  return shown;
}

/** What a stretch's line says: what it was, and where it stands. */
export interface StretchLabel {
  /** Its calls as one count, or `''` for a stretch of thoughts alone. */
  text: string;
  /** Its mark: running while any call runs, else stopped where any was, else done; never failed. */
  state: Exclude<ToolState, 'failed'>;
  /** How many were stopped. */
  stopped: number;
}

/**
 * What a stretch's line says, in words that hold for every tool.
 *
 * @param steps The stretch's steps.
 * @returns The label.
 */
export function stretchLabel(steps: readonly Step[]): StretchLabel {
  const calls = steps.filter((step) => step.type === 'tool');
  const count = (state: ToolState): number => calls.filter((call) => call.state === state).length;
  const apps = new Set(calls.map(channelApp));
  const [app] = apps;
  const noun = apps.size === 1 && app != null ? `${app} command` : 'step';
  const stopped = count('stopped');
  return {
    text: calls.length === 0 ? '' : `${calls.length} ${noun}${calls.length === 1 ? '' : 's'}`,
    state: count('running') > 0 ? 'running' : stopped > 0 ? 'stopped' : 'ok',
    stopped,
  };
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
