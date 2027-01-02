/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Folds a project's event log into the conversation the center pane shows.
 *
 * The log is a flat list of what happened, in order (`moody/STUDIO.md`, `Event`); the conversation
 * is what a person reads: their messages, the agent's reply as prose, its reasoning as notes, a
 * card per tool call, a block of cards per group of subagents, its questions, approvals, and
 * interactive cards, its plan, and a line for each change it made to the library or an engine.
 * The fold is a pure function of the events, so a page that polls only appends and re-folds:
 *
 * - Consecutive `text` events of one turn are paragraphs of one reply, a blank line apart, and so
 *   are consecutive `thinking` events of one note; any entry between them starts a new one, so
 *   prose around a tool call reads in order. An event that names a `block` replaces the earlier
 *   event of that block where it stands, which is how an answer grows while it is written, and an
 *   entry is `streaming` while one of its blocks is `partial`.
 * - A `thinking` event with `now` of `writing` says how far a call being written has come: a
 *   `writing` entry of its own, which its last, empty event drops. One with `now` of `running` is no
 *   entry: it is the `progress` line of the call it names.
 * - A `tool_start` opens a card and the `tool_end` naming its `call_id` closes it with its outcome
 *   and media; a call the person's Stop ended is stopped, never failed. A picture among its media
 *   that a `ui` card of the same turn shows, the same file in storage, is marked as the card's
 *   (`onCard`), so the conversation draws it once, on the card. A call whose turn presents a result
 *   of its own (a `ui` card, a preview that is no step, an artifact, or files to take away) is a
 *   step of the work (`process`), whose pictures the conversation draws small beside that result.
 * - An `agent` event is a subagent's whole card. The subagents of one `group` are one block, where
 *   the first of them arrived, and the latest event for an `agent_id` is its card. A subagent's own
 *   `tool_start`, `tool_end`, `text`, and `thinking` events (those carrying its `agent_id`) are
 *   folded the same way into its card's `entries`, never into the conversation; one naming a
 *   subagent no `agent` event has introduced is left out, since there is no card to put it in.
 *   Anything else a subagent wrote (an asset in the library, an approval it waits on) is the
 *   conversation's.
 * - A `user_message` the person sent while a turn ran (`queued`) stands where it was sent, `queued`
 *   until a `message_read` names it, and then is a message like any other. One whose turn ended
 *   without reading it is `unsent`, unless the next turn opens with it: such an opening names the
 *   messages it carries (`messages`), which wait again until that turn reads them, and is no
 *   message of its own, since its words are theirs. One that names a repository just `linked` is
 *   the studio's note to the agent, not the person's words, and is a line saying the repository was
 *   linked: it answers no `ask` and locks in no card.
 * - An `ask` is answered by the person's next message, whichever way it was sent: a choice button
 *   or the composer. The option it names as `recommended` is kept as the agent's recommendation
 *   where it is one of the options offered, and so is how long the person has before the page
 *   answers with it (`decide_seconds`), counted from the event's time.
 * - An `approval` is answered by its `approval_result`.
 * - A `memory` event is an item of its own where it happened: a change the agent made to the
 *   account's memory (a note saved, updated, or forgotten, a skill saved), which the person can
 *   undo or correct, the notes learned from their sessions, or a skill the agent suggests keeping, which the person keeps whenever they
 *   like; the turn does not wait on it.
 * - An `error` is a line of its own. One that names the `limit` of the person's the turn stopped
 *   at keeps it, since that line is no failure and offers the setting; so does one that stopped
 *   because the credits ran out (`credits`), which offers the way to more.
 * - An `artifact` is a card for the page the agent published. Each event is a card of its own,
 *   and a card of an older version opens the newest one, which {@link newestArtifacts} reads.
 * - A `user_message` with `scheduled` is a task's run opening a turn, a `scheduled` entry: it answers
 *   no question, locks no card, and is no reply to a message left while the person was away. A
 *   `schedule` event of a task made is a `scheduleCard` entry; its other actions draw nothing. The
 *   tasks a turn makes with only its steps and reasoning between them share one entry.
 * - A `ui` card is locked in by a later `user_message` whose `ui` names it, with that message's
 *   value; one not locked in is `current` until the person sends anything else.
 * - A `preview` is a card of work in progress. Each one knows how many previews its turn showed
 *   after it (`later`), which is what lets the conversation keep a long turn light: it shows the
 *   newest few of a turn and folds the ones before them behind one line. A preview that is a
 *   `step` (a look at the work under way, such as a screenshot) is drawn small and never folds,
 *   so it neither counts nor is counted.
 * - A `library` event that hands over a file the person asked for (`asked`, on an entry that is a
 *   file to take away, `takeAway` in `kinds.ts`: an archive, a document, any file the conversation
 *   does not play or show) is no line of its own: the files a turn hands over are one `files`
 *   entry, the turn's answer, each entry once as it last changed. A file the agent kept unasked is
 *   a step of its work, so it is a line as any other entry is. The files' entry
 *   stands after the turn's last words written once the first was kept, so it reads with the reply
 *   that says what is in it, or where the first was kept where no words followed; the steps that
 *   made it fold above it ({@link withFiles}).
 * - A `turn_end` is an entry of its own (`end`): when the turn ended, how long it took, and its
 *   `usage`, which the control plane writes just before it.
 * - An `away` event is the message the agent left after working while the person was away: an
 *   entry of its own, where it stands, that belongs to no turn, so it has no footer of a turn and
 *   runs nothing. Its options stay open until the person writes anything after it (`reply` then
 *   holds their words), and a question asked before it is no longer the open one. Nothing chooses
 *   one for the person. A take card it names (`take`) is a `ui` event written after it, and is part
 *   of the message rather than an entry of its own.
 * - The `sketch` events of one `id` are one entry, the newest of them at the place of the first. It
 *   is no part of the agent's answer: it takes no mark, and the entries around it are as though it
 *   were not there.
 * - A turn's `plan` events are one entry, however many times the turn wrote the plan, holding the
 *   newest list under the key of the first, so a step ticking off changes that entry rather than
 *   adding one. It stands at the end of the turn's work: after the turn's last entry, but before
 *   the question, approval, or card the turn ends on and before its `end`, so while the agent
 *   works it is the last thing above the step under way. A turn whose newest plan is empty (the
 *   agent cleared it) has none. Each knows whether its turn is the conversation's newest
 *   (`latest`), which alone shows its plan in full, and whether the turn has ended.
 *
 * A turn's end closes what the turn left open, so nothing spins forever after a stop or a failure:
 * a tool call still running and a subagent still working were stopped, a block still being written
 * is as long as it got, and an approval nobody answered has expired.
 *
 * {@link agentActivity} reads from the fold what the agent is doing right now,
 * {@link processMedia} every picture, video, and sound the session showed, which the library
 * gathers under Process, and {@link versions} the versions of the piece itself, which the Latest
 * module plays.
 * @module
 */
import type {
  AgentState,
  ArtifactData,
  ApprovalOutcome,
  Asset,
  AwayData,
  LibraryData,
  ScheduleData,
  TaskAsked,
  Media,
  MovieTimeline,
  PlanItem,
  PreviewItem,
  Session,
  StudioEvent,
  TurnId,
  StopLimit,
  StopProgress,
  UiData,
  UsageData,
  VersionEdit,
} from '../lib/api';
import { cardMedia, fileAddress } from '../lib/api';
import type { MemoryEventData } from '../lib/memory';
import type { Sketch } from '../lib/sketch';
import { fileKind, mediaName, takeAway } from './kinds';
import { retakenShot } from './movie';
import { CATALOG } from './ui/catalog';
import { idOf, instantOf, readTree, walk } from './ui/tree';

/** A tool call's state. */
export type ToolState = 'running' | 'ok' | 'failed' | 'stopped';

/**
 * Where a message the person sent while a turn ran stands: waiting for the agent to read it, or
 * left unread by a turn that ended without it (one the person stopped).
 */
export type QueueState = 'queued' | 'unsent';

/** What a locked interactive card was locked in with. */
export interface Locked {
  /** The card's state, as the person left it. */
  value: unknown;
}

/** A take card a message left while the person was away shows: its `ui` entry, drawn inside it. */
export interface AwayCard {
  /** The card. */
  ui: UiData;
  /** What the person locked in, or `null` while it is open. */
  locked: Locked | null;
  /** Whether nothing the person sent has followed it, so it can still be answered. */
  current: boolean;
}

/** One entry of the conversation. */
export type TranscriptItem =
  | {
      type: 'user';
      key: string;
      text: string;
      /** Whether the message locked an interactive card in: its text then says what was locked. */
      lock: boolean;
      /** Where a message sent while a turn ran stands until the agent reads it, or `null` once read or never queued. */
      queue: QueueState | null;
      /** The library entries the message attaches, by identifier, in order. */
      attachments: readonly string[];
    }
  | {
      /** The message that opens a scheduled task's run: its instructions, not words the person typed. */
      type: 'scheduled';
      key: string;
      taskId: string;
      runId: string;
      title: string;
      /** When the run was due, as an ISO 8601 timestamp. */
      dueAt: string;
      text: string;
    }
  /** The scheduled tasks just made together, in the order they were; never empty. */
  | { type: 'scheduleCard'; key: string; tasks: ScheduleData['task'][] }
  | { type: 'agent'; key: string; text: string; streaming: boolean; first: boolean }
  | {
      type: 'thinking';
      key: string;
      text: string;
      streaming: boolean;
      first: boolean;
      /** When it began, as an ISO 8601 timestamp. */
      at: string;
      /** Whether it is no reasoning but how far a call being written has come. */
      writing: boolean;
    }
  | {
      type: 'tool';
      key: string;
      /** When it started, as an ISO 8601 timestamp. */
      at: string;
      tool: string;
      title: string;
      /** What the tool looks like while it runs, as one of the catalog's `activities`. */
      activity: string;
      /** How long the call usually takes, in seconds, where the control plane can say; else `null`. */
      expectedSeconds: number | null;
      /** The last line its command put out, while it runs. */
      progress?: string;
      state: ToolState;
      summary: string | null;
      media: Media[];
      /**
       * The addresses, without their signatures ({@link fileAddress}), of the pictures among `media`
       * that a card of the same turn shows, which the conversation then draws on the card alone.
       */
      onCard: readonly string[];
      /**
       * Whether its media are steps of the work: its turn presents a result of its own (a card, a
       * preview that is no step, a page, or files to take away), which is then what the
       * conversation draws large, and this call's pictures small ({@link presentingTurns}).
       */
      process: boolean;
      first: boolean;
    }
  | {
      type: 'ask';
      key: string;
      question: string;
      options: string[];
      /** The option the agent would choose, or `null` where it named none of them. */
      recommended: string | null;
      /** How long the person has before the page answers with the recommendation, in seconds, or `null` for no limit. */
      decideSeconds: number | null;
      /** When it was asked, as an ISO 8601 timestamp, which that time counts from. */
      at: string;
      answer: string | null;
      first: boolean;
    }
  | {
      type: 'agents';
      key: string;
      /** The turn that started them, which closes the ones still working when it ends. */
      turn: TurnId | null;
      agents: Subagent[];
      first: boolean;
    }
  | {
      type: 'approval';
      key: string;
      approvalId: string;
      tool: string;
      title: string;
      detail: string;
      /** Whether a lasting answer is offered: not for a tool that asks every time. */
      lasting: boolean;
      /** The scheduled task it asks about, or `null`. */
      task: TaskAsked | null;
      /** How it ended, or `null` while the agent still waits. */
      outcome: ApprovalOutcome | null;
      first: boolean;
    }
  | {
      type: 'ui';
      key: string;
      ui: UiData;
      /** What the person locked in, or `null` while it is open. */
      locked: Locked | null;
      /** Whether nothing the person sent has followed it, so it can still be answered. */
      current: boolean;
      /** When it was shown, as an ISO 8601 timestamp, which its `decide_seconds` count from. */
      at: string;
      first: boolean;
    }
  | {
      type: 'artifact';
      key: string;
      /** The page as this event published it; the viewer opens the newest version of its `name`. */
      artifact: ArtifactData;
      first: boolean;
    }
  | {
      type: 'preview';
      key: string;
      /** The turn that showed it, whose previews fold together. */
      turn: TurnId | null;
      engineId: string;
      caption: string;
      files: PreviewItem[];
      compare: boolean;
      /** What the agent called it, for a preview that shows a version of the piece itself; else `null`. */
      version: string | null;
      /** Whether it is a look at the work under way (a screenshot), not a result to judge. */
      step: boolean;
      /** How many previews that are results the same turn showed after this one; a step's is 0. */
      later: number;
      first: boolean;
    }
  | {
      type: 'plan';
      key: string;
      /** The steps, as the turn last wrote them; never empty. */
      items: PlanItem[];
      /** Whether its turn is the conversation's newest, whose plan is shown in full. */
      latest: boolean;
      /** Whether its turn has ended, after which no step of it is under way. */
      ended: boolean;
      first: boolean;
    }
  | { type: 'library'; key: string; asset: Asset }
  /** The files the person asked for that a turn kept, in the order it kept them; never empty. */
  | { type: 'files'; key: string; assets: Asset[]; first: boolean }
  | { type: 'engine'; key: string; engine: Session }
  /** A repository linked to the project, whose turn the agent spends saying what it is. */
  | { type: 'linked'; key: string; repo: string }
  | {
      type: 'sketch';
      key: string;
      sketch: Sketch;
      /** When its first event was written, as an ISO 8601 timestamp. */
      at: string;
    }
  /** A change the agent made to the account's memory, or one it suggests, and when, as an ISO 8601 timestamp. */
  | { type: 'memory'; key: string; memory: MemoryEventData; at: string }
  | {
      type: 'end';
      key: string;
      /** When the turn ended, as an ISO 8601 timestamp. */
      at: string;
      /** How long it took, in seconds: its `usage`'s, else from its first event to its end. */
      seconds: number;
      /** What it took, or `null` for a turn whose log has no `usage`. */
      usage: UsageData | null;
      /** What the agent wrote in the turn, as Markdown, its pieces a blank line apart. */
      answer: string;
    }
  | {
      type: 'away';
      key: string;
      /** When it was written, as an ISO 8601 timestamp. */
      at: string;
      /** What the agent wrote, tried, offers, and charged. */
      away: AwayData;
      /** What the person first wrote after it, which closes its options, or `null` while they are open. */
      reply: string | null;
      /** The take card the message shows, once the log has its `ui` event, else `null`. */
      card: AwayCard | null;
    }
  | {
      type: 'error';
      key: string;
      message: string;
      /**
       * What the turn stopped at (a limit of the person's, credits run out, a plan, Epic's license,
       * its time, or their ChatGPT plan's usage limit), or `null` for any other error.
       */
      limit: StopLimit | null;
      /** What the stopped turn leaves, where the control plane told it. */
      progress: StopProgress | null;
    };

/** A tool call, as the conversation and a subagent's card hold it. */
type ToolItem = Extract<TranscriptItem, { type: 'tool' }>;

/** What a subagent's card unfolds to: its own tool calls, notes, and reasoning. */
export type SubagentEntry = Extract<TranscriptItem, { type: 'agent' | 'thinking' | 'tool' }>;

/** A subagent, as its card shows it. */
export interface Subagent {
  /** Its identifier. */
  id: string;
  /** The kind of subagent it is, such as "Research agent". */
  title: string;
  /** The job it was handed, as the agent that started it named it, in a line. */
  task: string;
  /** When it started: when its first event was written, as an ISO 8601 timestamp. */
  since: string;
  /** Where it stands; one still working when its turn ended was stopped. */
  state: AgentState;
  /** What it is doing, as one of the catalog's `activities`. */
  activity: string;
  /** What it is doing now, in a line. */
  detail: string;
  /** How long it has worked, in seconds, or `null` where the log does not say. */
  seconds: number | null;
  /** The tokens it has used, or `null` where the log does not say. */
  tokens: number | null;
  /** What it did, in order. */
  entries: SubagentEntry[];
}

/** The agent's kinds of entry, which share a gutter and show its mark beside the first of a run. */
const AGENT_TYPES: ReadonlySet<TranscriptItem['type']> = new Set([
  'agent',
  'thinking',
  'tool',
  'ask',
  'agents',
  'approval',
  'ui',
  'artifact',
  'preview',
  'plan',
  'files',
]);

/** The kinds of a subagent's events that go in its card. */
const CARD_KINDS: ReadonlySet<StudioEvent['kind']> = new Set(['tool_start', 'tool_end', 'text', 'thinking']);

/** The catalog activity of a tool whose event names none: it is running something. */
const TOOL_ACTIVITY = 'processing';

/**
 * The summary of a call the person's Stop ended (`STOPPED` in `moody/control/turn.py`), which the
 * control plane writes, with `ok` false, for every call in flight when the person stops the turn.
 */
export const STOPPED_SUMMARY = 'Stopped';

/**
 * The state a `tool_end` closes its call with: done, stopped where the person's Stop ended it,
 * else failed.
 *
 * The log marks a call the person stopped only by its summary, the same that the control plane's
 * admin page reads it by (`moody/control/admin.py`), so work the person canceled is never drawn as
 * a failure.
 *
 * @param data The event's data.
 * @returns The call's state.
 */
function endedState(data: { ok: boolean; summary: string | null }): ToolState {
  if (data.ok) {
    return 'ok';
  }
  return data.summary === STOPPED_SUMMARY ? 'stopped' : 'failed';
}

/**
 * The ending that says what a call was charged, as summaries already in the log carry it (`, about
 * 14 credits`, `, under 1 credit reserved`, `, about $0.15`), also before a `; 1 failed`.
 */
const CHARGE_ENDING = /, (?:(?:about [\d,]+|under 1) credits?(?: reserved)?|(?:about |under )?\$\d+\.\d+)(?=$|; )/;

/**
 * A tool's summary as the page shows it, which is without what the call was charged. The charge
 * always follows a comma, so an answer that is an amount by itself (`1,234 credits`, to a person
 * who asked for their balance) stands.
 *
 * @param summary The summary the log holds.
 * @returns The summary without its charge.
 */
export function shownSummary(summary: string | null): string | null {
  return summary?.replace(CHARGE_ENDING, '') ?? null;
}

/** The catalog activity of the agent between two steps, and while it reasons. */
const THINKING_ACTIVITY = 'thinking';

/** One block of a piece of prose: an event's text, and the block it names. */
interface Part {
  /** The block's name within the log, or `null` for an event that names none. */
  block: string | null;
  /** The text. */
  text: string;
  /** Whether the block is still being written. */
  partial: boolean;
}

/** A piece of prose as the fold keeps it: its blocks, and the turn that wrote it. */
interface Prose {
  /** The blocks, in order. */
  parts: Part[];
  /** The turn. */
  turn: TurnId | null;
}

/**
 * Whether an answer is one of a question's options, as a person or the agent wrote it: letter
 * case and the space around it do not tell two answers apart.
 *
 * @param option The option.
 * @param answer The answer, or `undefined` for none.
 * @returns `true` where they are the same answer.
 */
export function sameAnswer(option: string, answer: string | null | undefined): boolean {
  return typeof answer === 'string' && answer.trim().toLowerCase() === option.trim().toLowerCase();
}

/**
 * Whether an entry goes in a subagent's card.
 *
 * @param item The entry.
 * @returns `true` for prose, reasoning, and tool calls.
 */
function isEntry(item: TranscriptItem): item is SubagentEntry {
  return item.type === 'agent' || item.type === 'thinking' || item.type === 'tool';
}

/**
 * Builds the conversation from the event log.
 *
 * @param events The project's events, in log order.
 * @returns The conversation's entries, in order.
 */
export function buildTranscript(events: readonly StudioEvent[]): TranscriptItem[] {
  const own: StudioEvent[] = [];
  const inside = new Map<string, StudioEvent[]>();
  for (const event of events) {
    if (event.agent_id !== undefined && CARD_KINDS.has(event.kind)) {
      const list = inside.get(event.agent_id);
      if (list === undefined) {
        inside.set(event.agent_id, [event]);
      } else {
        list.push(event);
      }
      continue;
    }
    own.push(event);
    if (event.kind === 'turn_end') {
      // A subagent's card closes what it left open as the conversation does.
      for (const list of inside.values()) {
        list.push(event);
      }
    }
  }
  return fold(own, (agentId) => fold(inside.get(agentId) ?? [], () => []).filter(isEntry));
}

/**
 * Folds one speaker's events: the conversation's, or those of one subagent's card.
 *
 * @param events The events, in log order.
 * @param entriesOf Folds what a subagent did, for its card.
 * @returns The entries, in order.
 */
function fold(events: readonly StudioEvent[], entriesOf: (agentId: string) => SubagentEntry[]): TranscriptItem[] {
  const items: TranscriptItem[] = [];
  const tools = new Map<string, number>();
  const openAsks: number[] = [];
  /** Where each message left while the person was away is, until they write. */
  const openAways: number[] = [];
  /** The turn of each tool card still running, to close it when its turn ends. */
  const toolTurns = new Map<number, TurnId | null>();
  /** Where each turn's previews are, in order, so a new one can tell the earlier ones it came. */
  const turnPreviews = new Map<TurnId | null, number[]>();
  /** The blocks of each piece of prose or reasoning, by where it is. */
  const prose = new Map<number, Prose>();
  /** Where each named block is. */
  const blocks = new Map<string, number>();
  /** Where each group's block of subagents is, and where each subagent's card is. */
  const groups = new Map<string, number>();
  const sketches = new Map<string, number>();
  const agentBlocks = new Map<string, number>();
  /** Where each approval still waiting is, and the turn that waits on it. */
  const approvals = new Map<string, { index: number; turn: TurnId | null }>();
  const cards = new Map<string, number>();
  /** Where each message the agent has not read yet is, by its event, and the turn it waits in. */
  const queued = new Map<number, { index: number; turn: TurnId | null }>();
  /** When each turn's first event was written, and the `usage` it reported. */
  const turnStarts = new Map<TurnId | null, string>();
  const usages = new Map<TurnId | null, UsageData>();
  /** The turn of each entry, by where it is, which places each turn's plan among its entries. */
  const turnOf: (TurnId | null)[] = [];
  /** Each turn's plan, as it last wrote it, under the key of its first `plan` event. */
  const plans = new Map<TurnId | null, { key: string; items: PlanItem[] }>();
  /** The files each turn kept to take away, and where the first was kept. */
  const files = new Map<TurnId | null, TurnFiles>();
  const ended = new Set<TurnId | null>();
  let newestTurn: TurnId | null = null;

  /**
   * Takes in a scheduled task just made. It joins the card of those made before it in the same turn
   * where only the agent's steps and reasoning came between, so tasks made together read as one and
   * words said between them part them. A task made outside a turn, as the person's own are, has a
   * card of its own.
   *
   * @param key The key of a card it opens.
   * @param turn The turn that made it, or `null`.
   * @param task The task.
   */
  const made = (key: string, turn: TurnId | null, task: ScheduleData['task']): void => {
    const index = items.findLastIndex((item) => item.type !== 'tool' && item.type !== 'thinking');
    const card = items[index];
    if (turn !== null && card?.type === 'scheduleCard' && turnOf[index] === turn) {
      items[index] = { ...card, tasks: [...card.tasks, task] };
    } else {
      items.push({ type: 'scheduleCard', key, tasks: [task] });
    }
  };

  /**
   * Sets where a queued message stands.
   *
   * @param id The message's event.
   * @param queue Where it stands, or `null` once it is read.
   */
  const standing = (id: number, queue: QueueState | null): void => {
    const waiting = queued.get(id);
    const item = waiting === undefined ? undefined : items[waiting.index];
    if (waiting !== undefined && item?.type === 'user') {
      items[waiting.index] = { ...item, queue };
    }
  };

  /**
   * Writes a piece of prose again from its blocks.
   *
   * @param index Where it is.
   */
  const rewrite = (index: number): void => {
    const item = items[index];
    const kept = prose.get(index);
    if (kept !== undefined && (item?.type === 'agent' || item?.type === 'thinking')) {
      items[index] = {
        ...item,
        text: kept.parts
          .map((part) => part.text)
          .filter((text) => text !== '')
          .join('\n\n'),
        streaming: kept.parts.some((part) => part.partial),
      };
    }
  };

  /**
   * Takes in a piece of the agent's reply or of its reasoning.
   *
   * @param type Which of the two it is.
   * @param event The event.
   */
  const write = (type: 'agent' | 'thinking', event: Extract<StudioEvent, { kind: 'text' | 'thinking' }>): void => {
    const name = event.data.block === undefined ? null : `${type}:${String(event.turn_id)}:${event.data.block}`;
    const part: Part = { block: name, text: event.data.text, partial: event.data.partial === true };
    const known = name === null ? undefined : blocks.get(name);
    const lastIndex = items.length - 1;
    const last = items[lastIndex];
    const writing = event.data.now === 'writing';
    let index: number;
    if (known !== undefined) {
      index = known;
      const kept = prose.get(index);
      if (kept !== undefined) {
        kept.parts = kept.parts.map((other) => (other.block === name ? part : other));
      }
    } else if (
      last?.type === type &&
      prose.get(lastIndex)?.turn === event.turn_id &&
      (last.type !== 'thinking' || last.writing === writing)
    ) {
      index = lastIndex;
      prose.get(index)?.parts.push(part);
    } else {
      index = items.length;
      items.push({ type, key: String(event.id), text: '', streaming: false, first: false, at: event.created_at, writing });
      prose.set(index, { parts: [part], turn: event.turn_id });
    }
    if (name !== null) {
      blocks.set(name, index);
    }
    rewrite(index);
  };

  for (const event of events) {
    const key = String(event.id);
    if (!turnStarts.has(event.turn_id)) {
      turnStarts.set(event.turn_id, event.created_at);
    }
    newestTurn = event.turn_id ?? newestTurn;
    const added = items.length;
    switch (event.kind) {
      case 'user_message': {
        const carried = event.data.messages;
        if (carried !== undefined) {
          // The opening of a turn that carries what an earlier turn left unread: each waits again.
          for (const id of carried) {
            const waiting = queued.get(id);
            if (waiting !== undefined) {
              queued.set(id, { ...waiting, turn: event.turn_id });
              standing(id, 'queued');
            }
          }
          break;
        }
        if (event.data.linked !== undefined) {
          items.push({ type: 'linked', key, repo: event.data.linked });
          break;
        }
        const run = event.data.scheduled;
        if (run !== undefined) {
          // Not the person's words: it answers no question and locks no card.
          items.push({
            type: 'scheduled',
            key,
            taskId: run.task_id,
            runId: run.run_id,
            title: run.title,
            dueAt: run.due_at,
            text: event.data.text,
          });
          break;
        }
        for (const index of openAways.splice(0)) {
          const away = items[index];
          if (away?.type === 'away') {
            items[index] = { ...away, reply: event.data.text };
          }
        }
        for (const index of openAsks.splice(0)) {
          const ask = items[index];
          if (ask?.type === 'ask') {
            items[index] = { ...ask, answer: event.data.text };
          }
        }
        const lock = event.data.ui;
        const lockedIndex = lock === undefined ? undefined : cards.get(lock.ui_id);
        items.forEach((item, index) => {
          if (item.type === 'ui' && (item.current || index === lockedIndex)) {
            items[index] = {
              ...item,
              current: false,
              locked: index === lockedIndex && lock !== undefined ? { value: lock.value } : item.locked,
            };
          }
        });
        if (event.data.queued === true) {
          queued.set(event.id, { index: items.length, turn: event.turn_id });
        }
        items.push({
          type: 'user',
          key,
          text: event.data.text,
          lock: lock !== undefined,
          queue: event.data.queued === true ? 'queued' : null,
          attachments: event.data.attachments ?? [],
        });
        break;
      }
      case 'message_read':
        standing(event.data.event_id, null);
        queued.delete(event.data.event_id);
        break;
      case 'text':
        write('agent', event);
        break;
      case 'thinking': {
        if (event.data.now !== 'running') {
          write('thinking', event);
          break;
        }
        const index = event.data.call_id === undefined ? undefined : tools.get(event.data.call_id);
        const card = index === undefined ? undefined : items[index];
        if (index !== undefined && card?.type === 'tool') {
          items[index] = { ...card, progress: event.data.text };
        }
        break;
      }
      case 'tool_start': {
        tools.set(event.data.call_id, items.length);
        toolTurns.set(items.length, event.turn_id);
        items.push({
          type: 'tool',
          key,
          at: event.created_at,
          tool: event.data.tool,
          title: event.data.title,
          activity: event.data.activity ?? TOOL_ACTIVITY,
          expectedSeconds: event.data.expected_seconds ?? null,
          state: 'running',
          summary: null,
          media: [],
          onCard: [],
          process: false,
          first: false,
        });
        break;
      }
      case 'tool_end': {
        const index = tools.get(event.data.call_id);
        const card = index === undefined ? undefined : items[index];
        const state = endedState(event.data);
        const ended = { state, summary: shownSummary(event.data.summary), media: event.data.media ?? [] };
        if (index !== undefined && card?.type === 'tool') {
          items[index] = { ...card, ...ended };
          toolTurns.delete(index);
        } else {
          // An end whose start this log does not hold still reports what the call came to.
          items.push({
            type: 'tool',
            key,
            at: event.created_at,
            tool: '',
            title: event.data.call_id,
            activity: TOOL_ACTIVITY,
            expectedSeconds: null,
            onCard: [],
            process: false,
            first: false,
            ...ended,
          });
        }
        break;
      }
      case 'agent': {
        const { data } = event;
        const group = `${String(event.turn_id)}:${data.group}`;
        let index = agentBlocks.get(data.agent_id) ?? groups.get(group);
        if (index === undefined) {
          index = items.length;
          items.push({ type: 'agents', key, turn: event.turn_id, agents: [], first: false });
          groups.set(group, index);
        }
        agentBlocks.set(data.agent_id, index);
        const block = items[index];
        if (block?.type === 'agents') {
          const card: Subagent = {
            id: data.agent_id,
            title: data.title,
            task: data.task,
            since: block.agents.find((other) => other.id === data.agent_id)?.since ?? event.created_at,
            state: data.state,
            activity: data.activity,
            detail: data.detail,
            seconds: data.seconds ?? null,
            tokens: data.tokens ?? null,
            entries: [],
          };
          items[index] = {
            ...block,
            agents: block.agents.some((other) => other.id === card.id)
              ? block.agents.map((other) => (other.id === card.id ? card : other))
              : [...block.agents, card],
          };
        }
        break;
      }
      case 'approval':
        approvals.set(event.data.approval_id, { index: items.length, turn: event.turn_id });
        items.push({
          type: 'approval',
          key,
          approvalId: event.data.approval_id,
          tool: event.data.tool,
          title: event.data.title,
          detail: event.data.detail,
          lasting: event.data.always !== false,
          task: event.data.task ?? null,
          outcome: null,
          first: false,
        });
        break;
      case 'approval_result': {
        const waiting = approvals.get(event.data.approval_id);
        const approval = waiting === undefined ? undefined : items[waiting.index];
        if (waiting !== undefined && approval?.type === 'approval') {
          items[waiting.index] = { ...approval, outcome: event.data.decision };
          approvals.delete(event.data.approval_id);
        }
        break;
      }
      case 'ui':
        cards.set(event.data.ui_id, items.length);
        items.push({ type: 'ui', key, ui: event.data, locked: null, current: true, at: event.created_at, first: false });
        break;
      case 'artifact':
        items.push({ type: 'artifact', key, artifact: event.data, first: false });
        break;
      case 'ask':
        openAsks.push(items.length);
        items.push({
          type: 'ask',
          key,
          question: event.data.question,
          options: event.data.options,
          recommended: event.data.options.find((option) => sameAnswer(option, event.data.recommended)) ?? null,
          decideSeconds: event.data.decide_seconds ?? null,
          at: event.created_at,
          answer: null,
          first: false,
        });
        break;
      case 'preview': {
        const step = event.data.step === true;
        if (!step) {
          const earlier = turnPreviews.get(event.turn_id) ?? [];
          for (const index of earlier) {
            const shown = items[index];
            if (shown?.type === 'preview') {
              items[index] = { ...shown, later: shown.later + 1 };
            }
          }
          turnPreviews.set(event.turn_id, [...earlier, items.length]);
        }
        items.push({
          type: 'preview',
          key,
          turn: event.turn_id,
          engineId: event.data.engine_id,
          caption: event.data.caption,
          files: event.data.items,
          compare: event.data.compare,
          version: event.data.version ?? null,
          step,
          later: 0,
          first: false,
        });
        break;
      }
      case 'plan':
        plans.set(event.turn_id, { key: plans.get(event.turn_id)?.key ?? `plan:${key}`, items: event.data.items });
        break;
      case 'library':
        // The sections the agent set show in the library itself; an asset also gets a line here.
        if ('asset' in event.data) {
          const { asset } = event.data;
          const held = files.get(event.turn_id);
          if (!handsOver(event.data) && held?.assets.some((kept) => kept.id === asset.id) !== true) {
            items.push({ type: 'library', key, asset });
          } else if (held === undefined) {
            files.set(event.turn_id, { key: `files:${key}`, at: items.length, assets: [asset] });
          } else {
            held.assets = [...held.assets.filter((kept) => kept.id !== asset.id), asset];
          }
        }
        break;
      case 'engine':
        items.push({ type: 'engine', key, engine: event.data.engine });
        break;
      case 'usage':
        usages.set(event.turn_id, event.data);
        break;
      case 'schedule':
        if (event.data.action === 'created') {
          made(key, event.turn_id, event.data.task);
        }
        break;
      case 'error':
        items.push({
          type: 'error',
          key,
          message: event.data.message,
          limit: event.data.limit ?? null,
          progress: event.data.progress ?? null,
        });
        break;
      case 'turn_end': {
        for (const [index, turn] of toolTurns) {
          const card = items[index];
          if (turn === event.turn_id && card?.type === 'tool' && card.state === 'running') {
            items[index] = { ...card, state: 'stopped' };
            toolTurns.delete(index);
          }
        }
        for (const [index, kept] of prose) {
          if (kept.turn === event.turn_id && kept.parts.some((part) => part.partial)) {
            kept.parts = kept.parts.map((part) => ({ ...part, partial: false }));
            rewrite(index);
          }
        }
        for (const index of new Set(groups.values())) {
          const block = items[index];
          if (block?.type === 'agents' && block.turn === event.turn_id) {
            items[index] = {
              ...block,
              agents: block.agents.map((agent) => (agent.state === 'working' ? { ...agent, state: 'stopped' } : agent)),
            };
          }
        }
        for (const [id, waiting] of approvals) {
          const approval = items[waiting.index];
          if (waiting.turn === event.turn_id && approval?.type === 'approval') {
            items[waiting.index] = { ...approval, outcome: 'expired' };
            approvals.delete(id);
          }
        }
        for (const [id, waiting] of queued) {
          if (waiting.turn === event.turn_id) {
            standing(id, 'unsent');
          }
        }
        ended.add(event.turn_id);
        const usage = usages.get(event.turn_id) ?? null;
        const span = (Date.parse(event.created_at) - Date.parse(turnStarts.get(event.turn_id) ?? event.created_at)) / 1000;
        items.push({
          type: 'end',
          key,
          at: event.created_at,
          seconds: usage?.seconds ?? (Number.isNaN(span) ? 0 : Math.max(0, span)),
          usage,
          answer: [...prose]
            .flatMap(([index, kept]) => {
              const item = items[index];
              return kept.turn === event.turn_id && item?.type === 'agent' && item.text !== '' ? [item.text] : [];
            })
            .join('\n\n'),
        });
        break;
      }
      case 'sketch': {
        const index = sketches.get(event.data.id);
        const shown = index === undefined ? undefined : items[index];
        if (index !== undefined && shown?.type === 'sketch') {
          items[index] = { ...shown, sketch: event.data };
        } else {
          sketches.set(event.data.id, items.length);
          items.push({ type: 'sketch', key: `sketch-${event.data.id}`, sketch: event.data, at: event.created_at });
        }
        break;
      }
      case 'memory':
        items.push({ type: 'memory', key, memory: event.data, at: event.created_at });
        break;
      case 'away':
        // A question from before it is not answered by what the person writes to this.
        openAsks.length = 0;
        openAways.push(items.length);
        items.push({ type: 'away', key, at: event.created_at, away: event.data, reply: null, card: null });
        break;
      case 'screen':
        break;
    }
    turnOf.length = items.length;
    turnOf.fill(event.turn_id, added);
  }

  const carded = cardPictures(items, turnOf);
  const presenting = presentingTurns(items, turnOf, files);
  const [filed, filedTurns] = withFiles(
    items.map((item, index) => {
      if (item.type !== 'tool') {
        return item;
      }
      const turn = turnOf[index] ?? null;
      return withOnCard(presenting.has(turn) ? { ...item, process: true } : item, carded.get(turn));
    }),
    turnOf,
    files,
  );
  const placed = withAwayCards(
    withPlans(filed, filedTurns, plans, newestTurn, ended).filter(
      // Prose every block of which came to nothing has nothing to show.
      (item) => !((item.type === 'agent' || item.type === 'thinking') && item.text === '' && !item.streaming),
    ),
  );
  return placed.map((item, index): TranscriptItem => {
    if (!isAgents(item)) {
      return item;
    }
    const before = placed.slice(0, index).findLast((entry) => entry.type !== 'sketch');
    const first = before === undefined || !AGENT_TYPES.has(before.type);
    if (item.type === 'agents') {
      const shown = carded.get(item.turn);
      return {
        ...item,
        first,
        agents: item.agents.map((agent) => ({
          ...agent,
          entries: entriesOf(agent.id).map((entry) => (entry.type === 'tool' ? withOnCard(entry, shown) : entry)),
        })),
      };
    }
    return { ...item, first };
  });
}

/**
 * Moves each take card a message left while the person was away names into that message, so it is
 * drawn there and nowhere else. A message whose card the log does not have yet shows without it.
 *
 * @param items The entries.
 * @returns The entries, each named card inside its message.
 */
function withAwayCards(items: readonly TranscriptItem[]): TranscriptItem[] {
  const named = new Set(items.flatMap((item) => (item.type === 'away' && item.away.take !== null ? [item.away.take] : [])));
  const cards = new Map(
    items.flatMap((item) =>
      item.type === 'ui' && item.ui.kind === 'take' && named.has(item.ui.ui_id) ? [[item.ui.ui_id, item] as const] : [],
    ),
  );
  if (cards.size === 0) {
    return [...items];
  }
  return items.flatMap((item): TranscriptItem[] => {
    if (item.type === 'ui' && cards.get(item.ui.ui_id) === item) {
      return [];
    }
    const card = item.type === 'away' && item.away.take !== null ? cards.get(item.away.take) : undefined;
    return item.type === 'away' && card !== undefined
      ? [{ ...item, card: { ui: card.ui, locked: card.locked, current: card.current } }]
      : [item];
  });
}

/**
 * The pictures each turn's cards show, each by its address without its signature
 * ({@link fileAddress}), which is its path in storage and so the same in every reading of the log.
 *
 * @param items The entries.
 * @param turnOf The turn of each entry, by where it is.
 * @returns The pictures, by turn; a turn that showed no card has none.
 */
function cardPictures(
  items: readonly TranscriptItem[],
  turnOf: readonly (TurnId | null)[],
): Map<TurnId | null, ReadonlySet<string>> {
  const shown = new Map<TurnId | null, Set<string>>();
  items.forEach((item, index) => {
    if (item.type !== 'ui') {
      return;
    }
    const turn = turnOf[index] ?? null;
    const pictures = shown.get(turn) ?? new Set<string>();
    for (const file of item.ui.media) {
      if (file.kind === 'image') {
        pictures.add(fileAddress(file.url));
      }
    }
    shown.set(turn, pictures);
  });
  return shown;
}

/**
 * The turns that present a result of their own, whose calls' media are then steps of the work.
 *
 * The person sees two kinds of pictures in a turn: the steps the agent took on the way (what its
 * tools generated, kept, or looked at) and what it presents as the outcome (a card it shows, a
 * preview that is no step, a page it published, the files it kept to take away). Where a turn has
 * the second, the conversation draws the first as small thumbnails under their calls and the
 * outcome large, so the result reads as the result; a turn that presents nothing leaves its
 * calls' media as they are, since they are then all the person has of it.
 *
 * @param items The entries.
 * @param turnOf The turn of each entry, by where it is.
 * @param files The files each turn kept to take away.
 * @returns The turns.
 */
function presentingTurns(
  items: readonly TranscriptItem[],
  turnOf: readonly (TurnId | null)[],
  files: ReadonlyMap<TurnId | null, TurnFiles>,
): Set<TurnId | null> {
  const turns = new Set<TurnId | null>(files.keys());
  items.forEach((item, index) => {
    if (item.type === 'ui' || item.type === 'artifact' || (item.type === 'preview' && !item.step)) {
      turns.add(turnOf[index] ?? null);
    }
  });
  return turns;
}

/**
 * A call with the pictures it produced that a card of its turn shows marked as such (`onCard`), so
 * a picture the person meets on the card is not also drawn large under the call that made it. The
 * call keeps its media, which the library's Process tab and the versions read, and its row, which
 * still says what the call did; while no card of the turn shows a picture yet, it is drawn under
 * its call as it lands.
 *
 * @param item The call.
 * @param shown The pictures the cards of the call's turn show, or `undefined` for none.
 * @returns The call, marked where a card shows any of its pictures.
 */
function withOnCard(item: ToolItem, shown: ReadonlySet<string> | undefined): ToolItem {
  if (shown === undefined) {
    return item;
  }
  const onCard = item.media
    .filter((file) => file.kind === 'image' && shown.has(fileAddress(file.url)))
    .map((file) => fileAddress(file.url));
  return onCard.length === 0 ? item : { ...item, onCard };
}

/**
 * Whether a change to the library hands the person a file: they asked for it, and it is one to
 * take away. A file the agent kept on its own is none, whatever its kind.
 *
 * @param data The event's data.
 * @returns `true` where the file is the turn's answer.
 */
function handsOver(data: LibraryData): boolean {
  return 'asset' in data && data.asked === true && takeAway(data.asset) !== undefined;
}

/** The files a turn hands over, as the fold gathers them. */
interface TurnFiles {
  /** The key of the entry they make. */
  key: string;
  /** Where the first was kept: how many entries came before it. */
  at: number;
  /** The entries, each as it last changed, in the order they were first kept. */
  assets: Asset[];
}

/**
 * Puts the files each turn hands over among the conversation's entries: after the last words the
 * turn wrote once the first was kept, or where the first was kept where it wrote none after.
 *
 * @param items The entries, without the files.
 * @param turnOf The turn of each entry, by where it is.
 * @param files Each turn's files.
 * @returns The entries with each turn's files in their place, and the turn of each.
 */
function withFiles(
  items: readonly TranscriptItem[],
  turnOf: readonly (TurnId | null)[],
  files: ReadonlyMap<TurnId | null, TurnFiles>,
): [TranscriptItem[], (TurnId | null)[]] {
  /** The files to put before each place, by that place; `items.length` is the end. */
  const before = new Map<number, [TranscriptItem, TurnId | null]>();
  for (const [turn, kept] of files) {
    const said = items.findLastIndex((item, index) => index >= kept.at && turnOf[index] === turn && item.type === 'agent');
    before.set(said === -1 ? kept.at : said + 1, [{ type: 'files', key: kept.key, assets: kept.assets, first: false }, turn]);
  }
  if (before.size === 0) {
    return [[...items], [...turnOf]];
  }
  const placed = [...items, null].flatMap((item, index): [TranscriptItem, TurnId | null][] => {
    const entry = before.get(index);
    const own: [TranscriptItem, TurnId | null][] = item === null ? [] : [[item, turnOf[index] ?? null]];
    return entry === undefined ? own : [entry, ...own];
  });
  return [placed.map(([item]) => item), placed.map(([, turn]) => turn)];
}

/** The entries a turn can end on that its plan stands above: what waits for the person, and its end. */
const AFTER_PLAN: ReadonlySet<TranscriptItem['type']> = new Set(['ask', 'approval', 'ui', 'end']);

/**
 * Puts each turn's plan among the conversation's entries, at the end of the turn's work: after its
 * last entry but before the question, approval, or card it ends on and before its end. A turn
 * with no entry of its own yet has its plan at the conversation's end.
 *
 * @param items The entries, without the plans.
 * @param turnOf The turn of each entry, by where it is.
 * @param plans Each turn's plan, as it last wrote it, under the key it keeps.
 * @param newestTurn The conversation's newest turn.
 * @param ended The turns that have ended.
 * @returns The entries with every plan that has steps in its place.
 */
function withPlans(
  items: readonly TranscriptItem[],
  turnOf: readonly (TurnId | null)[],
  plans: ReadonlyMap<TurnId | null, { key: string; items: PlanItem[] }>,
  newestTurn: TurnId | null,
  ended: ReadonlySet<TurnId | null>,
): TranscriptItem[] {
  /** The plans to put before each place, by that place; `items.length` is the end. */
  const before = new Map<number, TranscriptItem[]>();
  for (const [turn, plan] of plans) {
    if (plan.items.length === 0) {
      continue;
    }
    let place = turnOf.lastIndexOf(turn) + 1;
    if (place === 0) {
      place = items.length;
    }
    while (place > 0 && turnOf[place - 1] === turn && AFTER_PLAN.has(items[place - 1]?.type ?? 'end')) {
      place -= 1;
    }
    const entry: TranscriptItem = {
      type: 'plan',
      key: plan.key,
      items: plan.items,
      latest: turn === newestTurn,
      ended: ended.has(turn),
      first: false,
    };
    before.set(place, [...(before.get(place) ?? []), entry]);
  }
  if (before.size === 0) {
    return [...items];
  }
  return [...items, null].flatMap((item, index) => [...(before.get(index) ?? []), ...(item === null ? [] : [item])]);
}

/**
 * Whether an entry is one of the agent's, which carries whether it starts a run of them.
 *
 * @param item The entry.
 * @returns `true` for an entry of one of {@link AGENT_TYPES}.
 */
function isAgents(item: TranscriptItem): item is Extract<TranscriptItem, { first: boolean }> {
  return AGENT_TYPES.has(item.type);
}

/** Which previews of a conversation are folded away, and where the line that unfolds them goes. */
export interface PreviewFolds {
  /** The keys of the previews not shown. */
  hidden: ReadonlySet<string>;
  /** By the key of each turn's first folded preview, how many of that turn are folded. */
  lines: ReadonlyMap<string, number>;
}

/**
 * Folds the earlier previews of each turn that showed more than a few.
 *
 * The newest `shown` previews of a turn stay; the ones before them are hidden, behind one line
 * where the first of them was, unless the person unfolded that turn.
 *
 * @param items The conversation.
 * @param shown How many previews of a turn stay in view.
 * @param unfolded The turns the person unfolded, as strings.
 * @returns What is hidden, and where each turn's line goes.
 */
export function foldPreviews(
  items: readonly TranscriptItem[],
  shown: number,
  unfolded: ReadonlySet<string>,
): PreviewFolds {
  const hidden = new Set<string>();
  const lines = new Map<string, number>();
  const counted = new Set<string>();
  for (const item of items) {
    if (item.type !== 'preview' || item.later < shown || unfolded.has(String(item.turn))) {
      continue;
    }
    hidden.add(item.key);
    const turn = String(item.turn);
    if (!counted.has(turn)) {
      // The first preview of a turn has every other one after it.
      counted.add(turn);
      lines.set(item.key, item.later + 1 - shown);
    }
  }
  return { hidden, lines };
}

/** A subagent at work, with where its card stands, which picks the pattern its loader plays. */
export interface WorkingSubagent {
  /** The subagent. */
  agent: Subagent;
  /** The key of the group of subagents it started with. */
  group: string;
  /** Its place in that group. */
  place: number;
}

/**
 * The subagents at work now, in the order they started.
 *
 * A subagent's card is in the `agents` item of the turn that started it, and one still working
 * when its turn ended is closed there ({@link buildTranscript}), so a card still marked working is
 * one at work. The right column shows these and only these: a subagent is worth a place there
 * while it works, and the conversation keeps every card that ended.
 *
 * @param items The transcript.
 * @returns The working subagents, each with the group and place its card has.
 */
export function workingSubagents(items: readonly TranscriptItem[]): WorkingSubagent[] {
  return items.flatMap((item) =>
    item.type === 'agents'
      ? item.agents.flatMap((agent, place) => (agent.state === 'working' ? [{ agent, group: item.key, place }] : []))
      : [],
  );
}

/**
 * Whether the conversation ends on a question the person has not answered. A message the agent
 * left while the person was away supersedes a question before it, so no key or count answers it.
 *
 * @param items The conversation.
 * @returns The open question, or `undefined`.
 */
export function openQuestion(items: readonly TranscriptItem[]): Extract<TranscriptItem, { type: 'ask' }> | undefined {
  for (let index = items.length - 1; index >= 0; index -= 1) {
    const item = items[index];
    if (item?.type === 'user' || item?.type === 'away') {
      return undefined;
    }
    if (item?.type === 'ask' && item.answer === null) {
      return item;
    }
  }
  return undefined;
}

/** What the agent is doing right now. */
export interface Activity {
  /** What it looks like, as one of the catalog's `activities`. */
  activity: string;
  /** What it is doing, in the words of the tool it is running, or `null` while it is thinking. */
  detail: string | null;
}

/**
 * What the agent itself is doing while its turn runs, from the entries since the person's last
 * message.
 *
 * A tool it is running says so, the latest one where several run at once; with none running it
 * is thinking, which is also what it does between two steps. There is nothing to say while
 * something else on screen already says it: an approval waiting for the person, the answer or a
 * note of its reasoning being written, or subagents still at work, whose block counts them.
 *
 * @param items The conversation.
 * @returns The activity, or `null` while another entry shows what is going on.
 */
export function agentActivity(items: readonly TranscriptItem[]): Activity | null {
  const since = items.slice(items.findLastIndex((item) => item.type === 'user' || item.type === 'scheduled') + 1);
  if (since.some((item) => item.type === 'approval' && item.outcome === null)) {
    return null;
  }
  const running = since.findLast((item) => item.type === 'tool' && item.state === 'running');
  if (running?.type === 'tool') {
    return { activity: running.activity, detail: running.title };
  }
  // The plan stands after the agent's newest words, which may still be being written.
  const last = since.findLast((item) => item.type !== 'plan' && item.type !== 'sketch');
  if ((last?.type === 'agent' || last?.type === 'thinking') && last.streaming) {
    return null;
  }
  if (since.some((item) => item.type === 'agents' && item.agents.some((agent) => agent.state === 'working'))) {
    return null;
  }
  return { activity: THINKING_ACTIVITY, detail: null };
}

/** An entry of the conversation another part of the page leads to, such as a file's under Process. */
export interface Reveal {
  /** The entry's key. */
  key: string;
  /** The subagent whose card holds what is led to, or `null` for the entry itself. */
  agentId: string | null;
  /** Which request this is, so asking for the same entry again leads there again. */
  seq: number;
}

/** A picture, video, or sound the session showed, and where in the conversation it appeared. */
export interface ProcessEntry {
  /** A key of its own among the session's media. */
  key: string;
  /** The file. */
  media: Media;
  /** What showed it: the tool call's title, the preview's caption, or the card's title. */
  caption: string;
  /** The key of the conversation's entry it appeared in. */
  itemKey: string;
  /** The subagent whose card holds it, for a file one of a subagent's tools returned. */
  agentId: string | null;
}

/**
 * Whether a file is something to look at or listen to, rather than a document to open.
 *
 * @param media The file.
 * @returns `true` for a picture, a video, or a sound.
 */
function isShown(media: Media): boolean {
  return media.kind === 'image' || media.kind === 'video' || media.kind === 'audio';
}

/**
 * Gathers every picture, video, and sound the session showed: what the agent's and its subagents'
 * tools returned, the previews (an engine's screenshots among them), and what interactive cards
 * show.
 *
 * @param items The conversation.
 * @returns The files, newest first, each with the entry that leads back to it.
 */
export function processMedia(items: readonly TranscriptItem[]): ProcessEntry[] {
  const entries: ProcessEntry[] = [];
  const add = (files: readonly Media[], caption: string, itemKey: string, agentId: string | null, scope: string): void => {
    files.forEach((media, index) => {
      if (isShown(media)) {
        entries.push({ key: `${scope}:${index}`, media, caption, itemKey, agentId });
      }
    });
  };
  for (const item of items) {
    switch (item.type) {
      case 'tool':
        add(item.media, item.title, item.key, null, item.key);
        break;
      case 'preview':
        add(item.files, item.caption, item.key, null, item.key);
        break;
      case 'ui':
        add(
          item.ui.media.flatMap((file) => cardMedia(file) ?? []),
          item.ui.title,
          item.key,
          null,
          item.key,
        );
        break;
      case 'agents':
        for (const agent of item.agents) {
          for (const entry of agent.entries) {
            if (entry.type === 'tool') {
              add(entry.media, entry.title, item.key, agent.id, `${agent.id}:${entry.key}`);
            }
          }
        }
        break;
      default:
        break;
    }
  }
  return entries.reverse();
}

/** A version of the piece the session showed, to play or to look at again. */
export interface Version {
  /** A key of its own among the versions. */
  key: string;
  /** The file to play: a video or a sound, else a picture, else a document, by what the version holds. */
  media: Media;
  /** What the agent called the version, or `null` for a file that stands in where none was named. */
  label: string | null;
  /** What showed it, in the agent's words. */
  caption: string;
  /** The key of the conversation's entry it appeared in. */
  itemKey: string;
  /** The edit the file is the render of, where the project's history holds one; else `null`. */
  edit: VersionEdit | null;
  /** How long the file plays, in seconds, where that is known; else `null`. */
  seconds: number | null;
  /** The file's width over its height on screen, where both are known; else `null`. */
  aspect: number | null;
}

/**
 * The name a version goes by, whatever kind of file plays it.
 *
 * What the agent called it, else its file's own name ({@link mediaName}), and only where neither
 * is known the words that showed it: a stand-in that a tool returned carries its call's title as
 * its caption ("Generating 1 instrumental"), which names the step, not the file.
 *
 * @param version The version.
 * @returns Its name.
 */
export function versionName(version: Version): string {
  return version.label ?? mediaName(version.media) ?? version.caption;
}

/** The kinds of file a version is played by, the first a preview holds winning. */
const PLAYED_BY: readonly Media['kind'][] = ['video', 'audio', 'image'];

/** A finished media card has files to show and asks for no further input. */
function deliversMedia(ui: UiData): boolean {
  if (ui.submit !== null || instantOf(ui) || ui.media.length === 0 || ui.kind !== 'components') {
    return false;
  }
  const root = readTree(ui.spec);
  return root === null || !walk(root).some((node) => idOf(node) !== null && CATALOG.components[node.type]?.input !== undefined);
}

/**
 * Finds the first finished result in log order. An earlier result in history consumes the
 * greeting too, so opening a project or filling older pages cannot replay a celebration.
 *
 * @param events The conversation's ordered log.
 * @param firstLiveId The first event since catching up, or null while reading history.
 * @returns The delivery row's key if it arrived live, otherwise null.
 */
export function firstDelivery(events: readonly StudioEvent[], firstLiveId: number | null): string | null {
  if (firstLiveId === null) return null;
  for (const event of events) {
    if (event.kind === 'library' && handsOver(event.data)) {
      return event.id >= firstLiveId ? `files:${String(event.id)}` : null;
    }
    if (event.kind === 'artifact' || (event.kind === 'ui' && deliversMedia(event.data))) {
      return event.id >= firstLiveId ? String(event.id) : null;
    }
  }
  return null;
}

/**
 * The first video on a finished media card, for the version list and the Screen (`work.ts`).
 *
 * @param ui The card.
 * @returns The video, or `null` for a card that delivers none or asks something.
 */
export function deliveredVideo(ui: UiData): Media | null {
  if (!deliversMedia(ui)) return null;
  return ui.media.flatMap((file) => cardMedia(file) ?? []).find((media) => media.kind === 'video') ?? null;
}

/**
 * The versions of the piece the session has shown, the newest first.
 *
 * A version is a preview the agent called one (`version`), played by the file that carries the
 * version's edit, failing that its first video, failing that its first sound, failing that its
 * first picture, failing that its first document (a PDF, a script, a brief: `fileKind`), so a
 * document the person asked for is a version only where the agent named it one. A card that
 * delivers a video ({@link deliveredVideo}) is a version too, in its place among the previews,
 * so the finished piece is the newest once it is delivered; it is named by its file. Where nothing
 * names a version, the newest video or sound the session showed stands in as the only one, so
 * there is something to play as soon as anything that plays has been shown.
 *
 * @param items The conversation.
 * @returns The versions, or none while the session has shown nothing that plays.
 */
export function versions(items: readonly TranscriptItem[]): Version[] {
  const named: Version[] = [];
  for (const item of items) {
    if (item.type === 'ui') {
      const delivered = deliveredVideo(item.ui);
      if (delivered !== null) {
        named.push({
          key: item.key,
          media: delivered,
          label: null,
          caption: item.ui.title,
          itemKey: item.key,
          edit: null,
          seconds: null,
          aspect: null,
        });
      }
      continue;
    }
    if (item.type !== 'preview' || item.version === null) {
      continue;
    }
    const media =
      item.files.find((file) => file.edit !== undefined) ??
      PLAYED_BY.map((kind) => item.files.find((file) => file.kind === kind)).find((file) => file !== undefined) ??
      item.files.find((file) => fileKind(file) === 'document');
    if (media !== undefined) {
      named.push({
        key: item.key,
        media,
        label: item.version,
        caption: item.caption,
        itemKey: item.key,
        edit: media.edit ?? null,
        seconds: media.seconds ?? null,
        aspect: media.width !== undefined && media.height !== undefined ? media.width / media.height : null,
      });
    }
  }
  if (named.length > 0) {
    return named.reverse();
  }
  const newest = processMedia(items).find((entry) => entry.media.kind === 'video' || entry.media.kind === 'audio');
  return newest === undefined
    ? []
    : [
        {
          key: newest.key,
          media: newest.media,
          label: null,
          caption: newest.caption,
          itemKey: newest.itemKey,
          edit: null,
          seconds: null,
          aspect: null,
        },
      ];
}

/** The newest render of a movie the session showed, with the timeline it was made from. */
export interface MovieShown {
  /** A key of its own: the preview's, and the file's place in it. */
  key: string;
  /** The render. */
  media: PreviewItem;
  /** Its timeline. */
  timeline: MovieTimeline;
  /** What the agent called it, where it named it a version; else `null`. */
  label: string | null;
  /** What showed it, in the agent's words. */
  caption: string;
  /** The key of the conversation's entry it appeared in. */
  itemKey: string;
  /** The bars of its sound, from 0 to 100, where its timeline or its edit carries them; else `null`. */
  sound: readonly number[] | null;
  /**
   * The shot it made again, which the Screen opens at: the one whose takes changed since the
   * render of the same edit shown before it ({@link retakenShot}); else `null`.
   */
  retaken: string | null;
}

/**
 * The newest render of a movie the session showed: the last file of a preview that carries a
 * timeline (`timeline`, read leniently where the event is read), with the shot it made again
 * where the render of the same edit shown before it differs in that shot's takes.
 *
 * @param items The conversation.
 * @returns The movie, or `null` while no preview has carried a timeline.
 */
export function newestMovie(items: readonly TranscriptItem[]): MovieShown | null {
  for (let index = items.length - 1; index >= 0; index -= 1) {
    const item = items[index];
    if (item?.type !== 'preview') {
      continue;
    }
    const place = item.files.findLastIndex((file) => file.timeline !== undefined);
    const media = item.files[place];
    if (media?.timeline !== undefined) {
      const { timeline } = media;
      return {
        key: `${item.key}:${String(place)}`,
        media,
        timeline,
        label: item.version,
        caption: item.caption,
        itemKey: item.key,
        sound: timeline.sound ?? media.edit?.sound ?? null,
        retaken: retakenShot(timelineBefore(items, index, timeline.edit), timeline)?.id ?? null,
      };
    }
  }
  return null;
}

/**
 * The timeline of an edit a preview before a place in the conversation carried: the last one shown.
 *
 * @param items The conversation.
 * @param before The place, whose own preview is not looked at.
 * @param edit The edit's name.
 * @returns The timeline, or `null` where no earlier preview carried one of that edit.
 */
function timelineBefore(items: readonly TranscriptItem[], before: number, edit: string): MovieTimeline | null {
  for (let index = before - 1; index >= 0; index -= 1) {
    const item = items[index];
    const timeline = item?.type === 'preview' ? item.files.findLast((file) => file.timeline?.edit === edit)?.timeline : undefined;
    if (timeline !== undefined) {
      return timeline;
    }
  }
  return null;
}

/** One version of a page the agent published: the event that published it, and the page. */
export interface ArtifactVersion {
  /** The event's identifier, which tells one version from the next whatever its addresses. */
  id: number;
  /** The page. */
  artifact: ArtifactData;
}

/**
 * The newest version of each page the agent published, by the page's `name`.
 *
 * @param events The project's events, in log order.
 * @returns The newest `artifact` event of each name.
 */
export function newestArtifacts(events: readonly StudioEvent[]): ReadonlyMap<string, ArtifactVersion> {
  const newest = new Map<string, ArtifactVersion>();
  for (const event of events) {
    if (event.kind === 'artifact') {
      newest.set(event.data.name, { id: event.id, artifact: event.data });
    }
  }
  return newest;
}
