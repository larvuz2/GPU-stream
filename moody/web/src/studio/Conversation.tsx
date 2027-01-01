/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The center pane's conversation, folded from the project's event log (`transcript.ts`).
 *
 * A scheduled run's turn opens with a quiet line naming the task in place of a message of the
 * person's, and a task just created is drawn as a small card (`schedule/ScheduledLine.tsx`).
 *
 * The person's messages sit on the right; the agent's entries share a gutter on the left, its mark
 * beside the first of each run: its prose, a block of cards for the subagents it handed work to
 * (`AgentsBlock.tsx`), its questions as a quiet list of small choices that answer by sending the
 * choice, the one the agent recommends marked as such, and the media its tools produced, inline,
 * but for a picture a card of the same turn shows, which is drawn on the card alone once the card
 * is there (`onCard` in `transcript.ts`). A
 * question is the next step, not the answer, so an open one is the last and quietest entry of its
 * turn, after the words and media the turn showed whatever order they came in ({@link questionLast}).
 * The newest question or card of an ended turn that carries `decide_seconds` counts down to its
 * recommendation and goes ahead on it at zero, unless the person acts on it or types in the composer
 * first (`decide.ts`, `Countdown.tsx`).
 * Its steps (thoughts and tool calls) between two things it shows the person are a stretch
 * (`calls.ts`), drawn as one quiet line set as its reasoning is (`ToolCard.tsx`): "12 FilmCraft
 * commands" or "5 steps", which unfolds to every step in order, a failed one marked there. The
 * agent's plan is one entry per turn that wrote one (`PlanCard.tsx`). A change the agent made to the
 * library or an engine reads as a line that leads to it; an entry it added to the library reads as
 * one quiet line with the square that stands for the entry (`AssetThumb.tsx`), which opens it, and
 * the icon that downloads its newest file where that is a picture, a video, or a sound. A change the
 * agent made to the account's memory reads as a small icon and two words, whose detail on hover says
 * what changed, undoes it, and takes a comment (`MemoryLine.tsx`). A file to take away (an archive,
 * a document) that the person asked for is no such line but the turn's answer, a block with its menu
 * beside the reply (`FileCard.tsx`); one the
 * agent kept on its own is such a line, with no download, which the Library panel offers. A
 * message just sent shows at once,
 * dimmed until the log has it. One sent while the agent works stands where it was sent, between
 * the agent's entries, dimmed and marked Queued until the agent reads it; then it reads as any
 * other message. A web address in their words is a link; the rest of them show as typed. One its turn ended without reading, which a turn the person stopped leaves, says
 * so. The files a message attaches show above its words, a picture as a thumbnail and any other
 * file as a chip, each opening its entry in the library (`Attachments.tsx`), dimmed with the
 * message while it waits; a message of files alone is those and no bubble.
 *
 * What the agent reasons is a quiet note that unfolds (`ThinkingNote.tsx`), its sparkle and its
 * own words with no label, and its answer grows while it is written, what each snapshot adds typed
 * out until the next arrives (`reveal.ts`), ending in a caret until it is whole. Before a tool that costs or changes something it asks, as a card with three answers
 * (`ApprovalCard.tsx`). Under a finished turn's last entry is its footer, shown while that entry
 * is hovered or holds focus (always where nothing hovers): a button that copies the turn's answer
 * as Markdown, how long ago the turn ended, and how long it worked, which opens what it did and
 * whose title holds the tokens,
 * cost, loop, and model its `usage` names (by the names the control plane offers them under,
 * `AgentModels`), and its subagents. A turn that stopped
 * at one of the person's own limits (an `error` that names the `limit`) is no failure: its line is
 * a caution, not an error, and offers the dialog where that limit is set, beside the message where
 * both fit on a line and under it on a phone. A cloud engine or a video refused to an account with
 * neither a plan nor credits bought or granted (`limit: 'plan'`: its free sign-up credits do not
 * open them) is a quiet line saying so, with the way to a plan, since the turn goes on past it. An
 * agent's publish or share of an Unreal game refused for want of the person's agreement to Epic's
 * license (`limit: 'unreal_license'`) is the same quiet line, whose action opens the agreement
 * through the studio's gate (`unrealGate.ts`), since only the person can agree. A turn that stopped
 * at the usage limit of the person's ChatGPT plan (`limit: 'chatgpt_plan'`) is a caution whose way
 * on is ChatGPT's own usage settings (**Manage usage**), since only there is that limit reviewed.
 *
 * What the agent did while the person was away (`away`) is a message of its own with its pictures
 * and next steps (`AwayMessage.tsx`). A project opened on one brings it into view as it does a
 * card, by its start where it is taller than the view.
 *
 * A sketch (`Sketch.tsx`) stands where it was first written, right after the person's message: a
 * frame where lines are being drawn, then the picture. It takes no mark and is no part of the
 * agent's answer; one that is gone closes and leaves nothing.
 *
 * A page the agent published (`artifact`) is a small card that opens it beside the conversation
 * (`ArtifactViewer.tsx`); the card of an older version opens the newest.
 *
 * An interactive card (`ui`) is drawn by `ui/UiCard.tsx`, a take card (kind `take`) by
 * `take/TakeCard.tsx`. This module decides when it can be answered (it is the newest thing the agent showed, no turn is running, and it is not locked
 * in), sends its state as the person's next message when they lock it in, and shows it locked
 * from that moment, before the log has the message. The message itself reads as one compact line
 * naming the card and what was chosen, never as the state's JSON.
 *
 * One answer says what it is doing once (`turnFold.ts`, `ProgressLine.tsx`). While a turn runs, one
 * line under the newest entry says what is being made now in plain words, with one clock (or how
 * long is left, where the call's usual length is known), a thin bar where progress is known, and the
 * pixel eyes; its steps, helpers, thoughts, plan, and "Added" lines are behind it, one press away.
 * Once the turn has ended, "Worked for 8 min" in its footer opens the same list. Errors, approvals,
 * questions, cards, and finished media are never behind either.
 *
 * Work in progress the agent shows as a result is a card of its own (`PreviewCard.tsx`). A turn
 * that showed many keeps its newest few in view and folds the earlier ones behind "Show earlier previews",
 * so a long session stays light to scroll and to load (`foldPreviews`).
 *
 * The view follows the newest entry while the person is at the bottom, and stays where they are
 * when they have scrolled up to read, with "Jump to present" as the way back to the end once they
 * are far from it ({@link FAR_VIEWS}): a few lines up, the end is a flick away and a button would
 * only cover what they read. A scroll
 * ends the following only where it moves the view up: the conversation growing under the view
 * (earlier pages filling in above, a picture arriving) is no sign that the person left, so a long
 * session opens on its end and keeps to it while the rest of it loads. Where they read is held
 * in place while the conversation changes above it, by this module in every browser
 * ({@link keepInPlace}): Safari does not anchor the scroll at all and the others give it up near
 * the top of what has loaded, where a page of earlier entries arriving above would carry the view
 * back by that page's whole height, so their anchoring is turned off for the conversation
 * (`studio.css`) rather than run beside this. The view also stays where it is
 * when the person unfolds something (a subagent's card, a tool call): what they opened grows under
 * their pointer rather than being pushed out of view by a jump to the end. Two things bring the
 * end back into view wherever the person is reading: an approval, since the agent's turn waits on
 * it, and a message the person sends, since it and the answer to it are what they look for next.
 * Following ends on the last line, with one exception: a card the conversation ends on that is
 * taller than the view (the card that asks a project's kind, on a phone) is brought into view by
 * its start, once, and left where the person then scrolls it, since a card is read from its top;
 * while any of that card is in view the person is at the present, and no way back is offered.
 *
 * A project with no messages opens on a welcome, or, where it was started in a style of the style
 * library, on that style's question of what the video is about (`StyleQuestion.tsx`), written by
 * the page: nothing is sent until the person answers, and the question stays above their answer.
 *
 * Another part of the page can lead to an entry (`reveal`, from a file under the library's
 * Process tab): the entry is unfolded where it was folded away, scrolled to, and lit for a moment.
 * The scroll to it outranks following the end until it arrives or the person scrolls themselves,
 * and gives way only to what brings the end back.
 *
 * Media in the log are served from signed addresses that expire. One that fails to load here
 * reports it (`onStale`), which re-reads the log for fresh addresses; a file whose address then
 * changed is loaded again, since its address is part of its identity in every list.
 * @module
 */
import { useEffect, useId, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { ArrowDown, Check, ChevronRight, CircleAlert, Clock, Copy, Lock, MonitorPlay, Play, Sparkles } from 'lucide-react';
import { MoodyFace } from '../components/Moody';
import { ArtifactCard } from './ArtifactViewer';
import { MoodyEyes } from '../components/MoodyEyes';
import type { AgentModels, ApprovalDecision, Asset, Me, Project, Session, TurnLimit, UiData } from '../lib/api';
import { standingStop } from '../lib/stop';
import type { MemoryWrites } from '../lib/memory';
import { catalog, findApp, findTier, startsFor } from '../lib/catalog';
import { cx } from '../lib/cx';
import { chargeText, midSentence, price, shortDateTime, tagText, tokenCount } from '../lib/format';
import { showActivity } from './activity';
import { AgentsBlock } from './AgentsBlock';
import { MANAGE_USAGE_URL, ranOnPlan } from './chatgptPlan';
import { useCreditsWay } from './billing/credits';
import { ApprovalCard } from './ApprovalCard';
import { AwayMessage } from './AwayMessage';
import { AssetThumb } from './AssetThumb';
import { MessageAttachments } from './Attachments';
import { MemoryLine } from './MemoryLine';
import { splitAddresses } from './markdown';
import { GitHubMark } from './Menu';
import { foldStretches } from './calls';
import { CatchingUp, ConnectionNotice } from './Connection';
import { Countdown, type DecideClock } from './Countdown';
import type { DraftStore } from './draft';
import { FileCards } from './FileCard';
import { SaveLink } from './FileLink';
import { takeAway } from './kinds';
import { ErrorNotice, Notice } from './Notice';
import { Placeholder } from './Placeholder';
import { DisciplineIcon } from '../components/DisciplineIcon';
import { useNow } from './hooks';
import { agoText, disciplineName, loopName, modelName, workedText } from './present';
import { PlanCard, PlanLine } from './PlanCard';
import { StopCard } from './StopCard';
import { ContinueWork, Starts } from './Starts';
import { PreviewCard } from './PreviewCard';
import { SketchFigure } from './Sketch';
import { Prose } from './Prose';
import { useReveal } from './reveal';
import { ScheduledCard, ScheduledLine } from './schedule/ScheduledLine';
import { StyleOpening } from './StyleQuestion';
import { ThinkingNote } from './ThinkingNote';
import { StretchRow, ToolCard, Waited } from './ToolCard';
import { ProgressLine } from './ProgressLine';
import { foldTurns, holdsEntry, type Work } from './turnFold';
import { useUnrealGate } from './unrealGate';
import { useChosenStyle } from './useChosenStyle';
import type { UploadFile } from './ui/context';
import type { Attaching } from './useAttachments';
import { UiCard } from './ui/UiCard';
import { TakeCard } from './take/TakeCard';
import { TakeServicesContext, type TakeServices } from './take/context';
import { viewerItems } from './viewer/items';
import { Viewable } from './viewer/Viewable';
import {
  firstDelivery,
  foldPreviews,
  openQuestion,
  sameAnswer,
  type Activity,
  type Locked,
  type QueueState,
  type Reveal,
  type TranscriptItem,
} from './transcript';
import type { ProjectData } from './useProject';

/** How close to the bottom, in pixels, still counts as following the conversation. */
const FOLLOW_SLACK_PX = 96;
/** How far above the end, in heights of the view, the person is before the way back to it is offered. */
const FAR_VIEWS = 2;

/** How long after a click or a key press a change of height counts as the person's own doing. */
const OWN_CHANGE_MS = 600;

/** The room left above a card that is brought into view by its start, in pixels. */
const CARD_MARGIN_PX = 12;

/**
 * How long the scroll that leads to an entry is given to arrive, in milliseconds: longer than a
 * smooth scroll takes however far it goes (Chromium ended one of 92,368 pixels in 1,524).
 */
const LEAD_MS = 2000;

/**
 * Finds the list of the conversation's entries.
 *
 * @param element The conversation's scrolling element.
 * @returns The list, or `null` before the conversation has one.
 */
function entryList(element: Element): Element | null {
  return element.querySelector('ol[aria-label="Conversation"]');
}

/**
 * Finds the conversation's last entry, where it is a card.
 *
 * @param element The conversation's scrolling element.
 * @returns The card's entry, or `null` where the conversation ends on something else: a message,
 *   the agent's words, or the line that says what it is doing.
 */
function lastCard(element: Element): Element | null {
  const last = entryList(element)?.lastElementChild;
  return last?.hasAttribute('data-card') === true ? last : null;
}

/**
 * Brings the conversation's end into view: its last line, or, for a card it ends on that is taller
 * than the view, the card's start.
 *
 * @param element The conversation's scrolling element.
 * @param held The card the view was last brought to the start of, which is then left where the
 *   person scrolls it; this records the one it brings into view.
 * @param toLastLine Whether the last line is wanted whatever the conversation ends on, as when the
 *   person has just sent a message.
 * @returns Whether the end was brought into view, which it is not for a card left where the
 *   person scrolled it.
 */
function toEnd(element: HTMLElement, held: { current: string | null }, toLastLine: boolean): boolean {
  const card = toLastLine ? null : lastCard(element);
  if (card !== null) {
    const key = card.getAttribute('data-entry');
    if (held.current === key) {
      return false;
    }
    const view = element.getBoundingClientRect();
    const box = card.getBoundingClientRect();
    if (box.height > view.height - CARD_MARGIN_PX) {
      held.current = key;
      element.scrollTop += box.top - view.top - CARD_MARGIN_PX;
      return true;
    }
  }
  element.scrollTop = element.scrollHeight;
  return true;
}

/** A mark on what the person reads: an entry, and how far into the conversation it starts. */
interface Mark {
  /** The entry. */
  entry: Element;
  /** The entry's start, in pixels from the start of everything the conversation scrolls. */
  at: number;
}

/** An entry the view is being led to, and when the scroll to it began. */
interface Lead {
  /** The entry, or the card within it. */
  target: Element;
  /** When the scroll to it last began, in milliseconds on the page's clock. */
  since: number;
}

/**
 * Measures how far into the conversation an entry starts, which changes only when what stands
 * above the entry does, and not when the view scrolls.
 *
 * @param element The conversation's scrolling element.
 * @param entry The entry.
 * @returns The distance in pixels.
 */
function startWithin(element: Element, entry: Element): number {
  return entry.getBoundingClientRect().top - element.getBoundingClientRect().top + element.scrollTop;
}

/**
 * Marks where the person reads: every entry in view, from the first that reaches into it. One
 * mark would not do, since a page of earlier entries can draw the first entries of what had
 * loaded anew: a run of steps that page brings the rest of, and the line that unfolds a turn's
 * earlier previews. The first is found by halving: the entries stand in order, and a long session
 * has thousands of them.
 *
 * @param element The conversation's scrolling element.
 * @returns The marks, first in view first; none for a conversation with no entries.
 */
function readingMarks(element: Element): Mark[] {
  const entries = entryList(element)?.children;
  if (entries === undefined) {
    return [];
  }
  const view = element.getBoundingClientRect();
  let low = 0;
  let high = entries.length - 1;
  while (low < high) {
    const middle = Math.floor((low + high) / 2);
    const box = entries.item(middle)?.getBoundingClientRect();
    if (box !== undefined && box.bottom > view.top) {
      high = middle;
    } else {
      low = middle + 1;
    }
  }
  const marks: Mark[] = [];
  for (let entry = entries.item(low); entry !== null; entry = entry.nextElementSibling) {
    if (marks.length > 0 && entry.getBoundingClientRect().top >= view.bottom) {
      break;
    }
    marks.push({ entry, at: startWithin(element, entry) });
  }
  return marks;
}

/**
 * Puts what the person reads back where it stood once the conversation has changed above it: the
 * view moves by as much as the first entry in view did. It is kept by that entry's start, so a
 * change inside the entry above the part in view (a picture arriving, its text wrapping anew at
 * another width) still moves what is read.
 *
 * @param element The conversation's scrolling element.
 * @param marks The marks last made ({@link readingMarks}); the first whose entry is still drawn is used.
 * @returns Whether the view was moved.
 */
function keepInPlace(element: HTMLElement, marks: readonly Mark[]): boolean {
  const mark = marks.find((candidate) => candidate.entry.isConnected);
  const moved = mark === undefined ? 0 : startWithin(element, mark.entry) - mark.at;
  if (Math.abs(moved) < 1) {
    return false;
  }
  element.scrollTop += moved;
  return true;
}

/**
 * Puts the view where it belongs once the conversation has changed: on its end while the person
 * follows it, and otherwise where they were reading. A scroll that leads to an entry starts from
 * the end, where the person still follows, so while it is under way the view is not brought back
 * to the end; and since moving the view ends that scroll, it starts again.
 *
 * @param element The conversation's scrolling element.
 * @param following Whether the person follows the conversation.
 * @param toLastLine Whether the last line is wanted whatever the conversation ends on.
 * @param held The card the view was last brought to the start of ({@link toEnd}).
 * @param place Where the person reads, which is marked again as the view now stands.
 * @param lead The entry the view is being led to, or `null` for none.
 */
function settle(
  element: HTMLElement,
  following: boolean,
  toLastLine: boolean,
  held: { current: string | null },
  place: { current: Mark[] },
  lead: Lead | null,
): void {
  const led = lead !== null && lead.target.isConnected && performance.now() - lead.since < LEAD_MS ? lead : null;
  const moved = !(following && led === null && toEnd(element, held, toLastLine)) && keepInPlace(element, place.current);
  place.current = readingMarks(element);
  if (moved && led !== null) {
    led.since = performance.now();
    led.target.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }
}

/** How many previews of one turn stay in view; the ones before them fold away. */
const PREVIEWS_IN_VIEW = 3;

/**
 * Moves the open question after everything its turn showed, so it reads as the turn's last word.
 *
 * The agent can ask before it writes its answer or before a result it made arrives, which would
 * put the question above them. The open question has no message of the person's after it
 * ({@link openQuestion}), so everything after it is its turn's: the question goes after all of
 * that but the turn's end, whose footer stays under the turn's last entry. The agent's mark moves
 * with the start of the run: the entry that followed the question takes it where the question had
 * it, and the question takes it where it now follows something that is not the agent's.
 *
 * @param items The conversation.
 * @param question Its open question, if it has one.
 * @returns The conversation with the open question after its turn's other entries.
 */
function questionLast(
  items: readonly TranscriptItem[],
  question: Extract<TranscriptItem, { type: 'ask' }> | undefined,
): readonly TranscriptItem[] {
  const from = question === undefined ? -1 : items.indexOf(question);
  if (question === undefined || from === -1) {
    return items;
  }
  // A scheduled run after it is a turn of its own, which the question stays above.
  const run = items.findIndex((item, index) => index > from && item.type === 'scheduled');
  const end = run === -1 ? items.length : run;
  let to = end;
  while (to > from + 1 && items[to - 1]?.type === 'end') {
    to -= 1;
  }
  if (items.slice(from + 1).some((item) => item.type === 'away')) {
    return items;
  }
  if (to === from + 1) {
    return items;
  }
  const between = items.slice(from + 1, to).map((item, index) =>
    index === 0 && question.first && 'first' in item ? { ...item, first: true } : item,
  );
  const before = between.at(-1);
  const moved = { ...question, first: before === undefined || !('first' in before) };
  return [...items.slice(0, from), ...between, moved, ...items.slice(to)];
}

/** Props of {@link Conversation}. */
interface ConversationProps {
  /** The open project. */
  project: Project;
  /**
   * The style the project was started in from the style library, or `undefined` for none: a
   * project of a style with no messages yet opens on the style's question (`StyleQuestion.tsx`).
   */
  styleId?: string;
  /** Its live data. */
  data: ProjectData;
  /** The conversation, folded from the project's events. */
  items: TranscriptItem[];
  /** An entry another part of the page leads to, or `null`. */
  reveal: Reveal | null;
  /** Reports that a file of the log failed to load, as an expired address does. */
  onStale: () => void;
  /**
   * The library's tags, lowercase and without the `@` (`normalizeTag`), which become references in
   * the agent's prose.
   */
  tags: ReadonlySet<string>;
  /** Whether the agent can take a message now. */
  canSend: boolean;
  /** Opens the asset a tag names. */
  onTag: (tag: string) => void;
  /** Opens an asset. */
  onOpenAsset: (id: string) => void;
  /** Shows an engine on the screen. */
  onShowEngine: (id: string) => void;
  /** Opens the newest version of a page the agent published, by its name, beside the conversation. */
  onOpenArtifact: (name: string) => void;
  /** Sends a choice the agent offered. */
  onChoose: (text: string) => Promise<void>;
  /** Answers an approval the running turn waits on. */
  onApprove: (approvalId: string, decision: ApprovalDecision) => Promise<void>;
  /** Opens Settings on the Agent tab, at the limit a turn reached, or `null` where there are none to set. */
  onLimits: ((reached: TurnLimit) => void) | null;
  /**
   * Sends what undoes or corrects a change the agent made to the account's memory, or keeps one it
   * suggested, or `null` where nothing can be sent.
   */
  memoryWrites: MemoryWrites | null;
  /** What a take card asks the control plane as the person edits it, or `null` where nothing can be asked. */
  takeServices?: TakeServices | null;
  /** Opens Settings on the Memory tab, or `null` where it cannot be opened. */
  onOpenMemory: (() => void) | null;
  /** Opens Settings where work done while the person is away is turned off, or `null` where it cannot. */
  onAwaySettings: (() => void) | null;
  /**
   * Locks an interactive card in with its state, as the person's next message.
   *
   * @param ui The card.
   * @param value Its state.
   * @param attached Whether the message carries the files the person is attaching ({@link attachments}).
   */
  onLock: (ui: UiData, value: unknown, attached?: boolean) => Promise<void>;
  /**
   * Takes a file a card's upload input was given into the project's library, in the section the
   * card names, and answers with the entry it made. Rejects with the reason in words the person
   * can read, which the card shows as they are.
   */
  onUpload: UploadFile;
  /**
   * The files the person is attaching to their next message, the composer's, which a card's answer
   * may add to and be sent with (a style of their own on a style picker, with its picture).
   */
  attachments: Attaching;
  /** Sends a ready start of an empty project. */
  onStart: (ask: string) => void;
  /** Attaches the files a ready start takes, with its words in the composer. */
  onStartFiles: (files: File[], ask: string) => void;
  /** The session left unfinished elsewhere, which an empty project offers to go on with, or `null`. */
  left: Project | null;
  /** Goes on with it. */
  onContinue: (project: Project) => void;
  /** The account, or `null` while it loads, which says whether a stopped turn can go on. */
  me: Me | null;
  /** Puts the project's game on screen to play, for a project that has one; else `null`. */
  onPlay: (() => void) | null;
  /** The loops and models the control plane offers, which name a turn's in its footer; `null` until read. */
  agent: AgentModels | null;
  /** What is being written in the composer, where typing stops a question's count (`Countdown.tsx`). */
  draft: DraftStore;
}

/**
 * Renders the conversation.
 *
 * @param props The component's props.
 * @returns The scrolling conversation.
 */
export function Conversation(props: ConversationProps) {
  const { project, data, items, reveal, onStale, canSend } = props;
  const question = openQuestion(items);
  const delivery = useMemo(() => firstDelivery(data.events, data.firstLiveId), [data.events, data.firstLiveId]);
  // Only the newest question or card counts down to its recommendation, and a message left while the
  // person was away is newer than both, so nothing before it goes ahead on its own.
  const deciding = items.findLast((item) => item.type === 'ask' || item.type === 'ui' || item.type === 'away')?.key ?? null;
  const [unfolded, setUnfolded] = useState<ReadonlySet<string>>(() => new Set());
  const folds = useMemo(() => foldPreviews(items, PREVIEWS_IN_VIEW, unfolded), [items, unfolded]);
  // A folded preview is out of view and ends no stretch; the line that unfolds them is in view, and does.
  const shown = useMemo(
    () =>
      foldStretches(
        questionLast(items, question).filter((item) => !folds.hidden.has(item.key) || folds.lines.has(item.key)),
        true,
      ),
    [items, question, folds],
  );
  const turns = useMemo(() => foldTurns(shown, data.running), [shown, data.running]);
  const [openWork, setOpenWork] = useState<ReadonlySet<string>>(() => new Set());
  const listId = useId();
  /**
   * Folds or unfolds a turn's work.
   *
   * @param key The work's key.
   */
  const toggleWork = (key: string): void => {
    setOpenWork((keys) => {
      const next = new Set(keys);
      if (!next.delete(key)) {
        next.add(key);
      }
      return next;
    });
  };
  const scroller = useRef<HTMLDivElement>(null);
  const [following, setFollowing] = useState(true);
  // The plan keeps its key while it changes, so the newest entry is the newest other than it.
  const newest = items.findLast((item) => item.type !== 'plan')?.key;
  // The card the conversation ends on, while any of it is in view.
  const [onCard, setOnCard] = useState<string | null>(null);
  const touched = useRef(Number.NEGATIVE_INFINITY);
  const held = useRef<string | null>(null);
  // Where the view last stood, which tells the person moving it up from the conversation growing.
  const stood = useRef(0);
  const place = useRef<Mark[]>([]);
  const lead = useRef<Lead | null>(null);
  // A card the conversation ends on is the present too, until something newer follows it.
  const [far, setFar] = useState(false);
  const away = !following && far && onCard !== newest;

  const waiting = useMemo(
    () => items.findLast((item) => item.type === 'approval' && item.outcome === null)?.key ?? null,
    [items],
  );

  useLayoutEffect(() => {
    const element = scroller.current;
    if (element === null) {
      return;
    }
    if (data.pending !== null || waiting !== null) {
      // What brings the end back into view outranks being led to an entry.
      lead.current = null;
    }
    settle(element, following, data.pending !== null, held, place, lead.current);
  }, [items, data.pending, data.running, following, waiting]);

  const [shownWaiting, setShownWaiting] = useState<string | null>(null);
  if (waiting !== shownWaiting) {
    setShownWaiting(waiting);
    if (waiting !== null) {
      // Following again brings the conversation's end, where the approval is, into view.
      setFollowing(true);
    }
  }
  const sending = data.pending !== null;
  const [wasSending, setWasSending] = useState(false);
  if (sending !== wasSending) {
    setWasSending(sending);
    if (sending) {
      setFollowing(true);
    }
  }

  // The view keeps its place when its height changes too: focus mode resizing it, or an image
  // loading above the newest entry.
  useEffect(() => {
    const element = scroller.current;
    if (element === null) {
      return;
    }
    const observer = new ResizeObserver(() => {
      if (following && performance.now() - touched.current < OWN_CHANGE_MS) {
        setFollowing(element.scrollHeight - element.scrollTop - element.clientHeight < FOLLOW_SLACK_PX);
        return;
      }
      settle(element, following, false, held, place, lead.current);
    });
    observer.observe(element);
    if (element.firstElementChild !== null) {
      observer.observe(element.firstElementChild);
    }
    return () => {
      observer.disconnect();
    };
  }, [following]);

  const [revealed, setRevealed] = useState(0);
  if (reveal !== null && reveal.seq !== revealed) {
    setRevealed(reveal.seq);
    const led = items.find((item) => item.key === reveal.key);
    if (led?.type === 'preview' && folds.hidden.has(led.key)) {
      setUnfolded(new Set(unfolded).add(String(led.turn)));
    }
    // An entry folded with its turn's work is led to by unfolding that work.
    const holding = [...turns.ended.values(), ...turns.rows.flatMap((row) => (row.type === 'work' ? [row.work] : [])), turns.live]
      .filter((work) => work !== null)
      .find((work) => holdsEntry(work, reveal.key));
    if (holding !== undefined) {
      setOpenWork(new Set(openWork).add(holding.key));
    }
  }
  useEffect(() => {
    if (reveal === null) {
      return;
    }
    const entry = scroller.current?.querySelector(`[data-entry="${CSS.escape(reveal.key)}"]`);
    const card = reveal.agentId === null ? null : entry?.querySelector(`[data-agent="${CSS.escape(reveal.agentId)}"]`);
    const target = card ?? entry;
    if (target === null || target === undefined) {
      return;
    }
    // Being led here is the person's own doing: the view goes to the entry and stays on it.
    touched.current = performance.now();
    lead.current = { target, since: touched.current };
    target.scrollIntoView({ block: 'center', behavior: 'smooth' });
    target.setAttribute('data-revealed', 'true');
    const done = (): void => {
      target.removeAttribute('data-revealed');
    };
    target.addEventListener('animationend', done, { once: true });
    return () => {
      target.removeEventListener('animationend', done);
      done();
    };
  }, [reveal]);

  // A file that fails to load does not say so to its ancestors, so the failure is caught on its way down.
  useEffect(() => {
    const element = scroller.current;
    if (element === null) {
      return;
    }
    const onError = (event: Event): void => {
      if (event.target instanceof HTMLImageElement || event.target instanceof HTMLMediaElement) {
        onStale();
      }
    };
    element.addEventListener('error', onError, true);
    return () => {
      element.removeEventListener('error', onError, true);
    };
  }, [onStale]);

  /** Notes where the view stands, which decides whether new entries scroll into view and whether a way back is offered. */
  function onScroll(): void {
    const element = scroller.current;
    if (element === null) {
      return;
    }
    const below = element.scrollHeight - element.scrollTop - element.clientHeight;
    const atBottom = below < FOLLOW_SLACK_PX;
    setFar(below > element.clientHeight * FAR_VIEWS);
    const up = element.scrollTop < stood.current;
    stood.current = element.scrollTop;
    const card = lastCard(element);
    const key = card?.getAttribute('data-entry') ?? null;
    if (atBottom) {
      setFollowing(true);
    } else if (up || (key !== null && key === held.current)) {
      // Moving up is the person's doing, and a card the view was put on the start of is theirs to read.
      setFollowing(false);
    }
    setOnCard(card !== null && card.getBoundingClientRect().top < element.getBoundingClientRect().bottom ? key : null);
    place.current = readingMarks(element);
  }

  /** Follows the conversation again, which brings its end into view at once. */
  function toPresent(): void {
    // A card the conversation ends on is brought in afresh, by its start where it is taller than the view.
    held.current = null;
    lead.current = null;
    setFollowing(true);
  }

  /**
   * Notes that the person acted on the conversation, so what changes next is their own doing and
   * nothing leads them on.
   */
  function onTouch(): void {
    touched.current = performance.now();
    lead.current = null;
  }

  /** Lets the person scroll away from an entry the view is being led to. */
  function onWheel(): void {
    lead.current = null;
  }

  const empty = items.length === 0 && data.pending === null;
  // The stop the conversation ends on is told by one card under it, not by its line in the middle.
  const stop = data.running || data.pending !== null ? null : standingStop(items, project.plan);
  // The style's question, once asked in this empty conversation, stays above what the person answers it with.
  const [askedStyle, setAskedStyle] = useState(false);
  if (!askedStyle && empty && props.styleId !== undefined && data.eventsStatus === 'ready') {
    setAskedStyle(true);
  }
  const chosenStyle = useChosenStyle(askedStyle ? props.styleId : undefined);
  const styleQuestion =
    chosenStyle === undefined ? null : (
      <AgentRow first>
        <StyleOpening style={chosenStyle} />
      </AgentRow>
    );
  const view = (
    <div className="relative min-h-0 flex-1">
      <div
        ref={scroller}
        className="conversation thin-scroll h-full overflow-y-auto"
        aria-busy={data.eventsStatus === 'loading'}
        onScroll={onScroll}
        onPointerDownCapture={onTouch}
        onKeyDownCapture={onTouch}
        onWheelCapture={onWheel}
      >
        <div className="mx-auto w-full max-w-[46rem] px-4 pt-6 pb-8 sm:px-6">
          {data.eventsStatus === 'loading' ? (
            <Placeholder shape="conversation" />
          ) : data.eventsStatus === 'missing' ? (
            <div className="pt-6">
              <Notice tone="info" title="The agent is on its way.">
                This server does not run the studio&rsquo;s agent yet, so the conversation cannot start here. Engines,
                the library, and GitHub appear as their parts arrive.
              </Notice>
            </div>
          ) : empty && !askedStyle ? (
            <Welcome
              project={project}
              canSend={canSend}
              onStart={props.onStart}
              onStartFiles={props.onStartFiles}
              left={props.left}
              onContinue={props.onContinue}
              onPlay={props.onPlay}
            />
          ) : (
            <ol className="grid grid-cols-1 gap-y-3" aria-label="Conversation">
              {styleQuestion}
              {turns.rows.map((item) => {
                if (item.key === stop?.key) {
                  return null;
                }
                if (item.type === 'work') {
                  return (
                    <li key={item.key} className="pl-10">
                      <button
                        type="button"
                        className="work-toggle"
                        aria-expanded={openWork.has(item.key)}
                        onClick={() => {
                          toggleWork(item.key);
                        }}
                      >
                        Steps
                        <ChevronRight className="work-chevron" aria-hidden="true" />
                      </button>
                      {openWork.has(item.key) ? (
                        <WorkList work={item.work} props={props} />
                      ) : null}
                    </li>
                  );
                }
                if (item.type === 'stretch') {
                  return null;
                }
                const folded = folds.lines.get(item.key);
                if (item.type === 'preview' && folded !== undefined) {
                  return (
                    <li key={item.key} className="pl-10">
                      <button
                        type="button"
                        className="flex items-center gap-2 rounded-lg text-xs text-lavender/80 hover:text-lavender"
                        onClick={() => {
                          // The previews unfold where this line stood, so what is below it is not put back.
                          place.current = [];
                          setUnfolded((turns) => new Set(turns).add(String(item.turn)));
                        }}
                      >
                        <ChevronRight className="size-3.5" aria-hidden="true" />
                        Show {folded} earlier {folded === 1 ? 'preview' : 'previews'}
                      </button>
                    </li>
                  );
                }
                if (item.type === 'end') {
                  const work = turns.ended.get(item.key);
                  return (
                    <TurnFooter
                      key={item.key}
                      end={item}
                      agent={props.agent}
                      work={
                        work === undefined
                          ? null
                          : {
                              open: openWork.has(work.key),
                              onToggle: () => {
                                toggleWork(work.key);
                              },
                              list: <WorkList work={work} props={props} />,
                            }
                      }
                    />
                  );
                }
                return (
                  <Entry
                    key={item.key}
                    item={item}
                    celebrate={item.key === delivery}
                    open={item.key === question?.key}
                    deciding={item.key === deciding}
                    bare
                    {...props}
                  />
                );
              })}
              {data.pending === null ? null : data.pending.ui === undefined ? (
                <UserMessage
                  text={data.pending.text}
                  queue={data.pending.queued ? 'queued' : null}
                  attachments={data.pending.attachments ?? []}
                  assets={data.library?.assets ?? null}
                  onOpen={props.onOpenAsset}
                  pending
                />
              ) : (
                <LockLine
                  text={data.pending.text}
                  attachments={data.pending.attachments ?? []}
                  assets={data.library?.assets ?? null}
                  onOpen={props.onOpenAsset}
                  pending
                />
              )}
              {stop === null ? null : (
                <StopCard
                  key={stop.key}
                  limit={stop.limit}
                  left={stop.progress?.left}
                  name={project.name}
                  plan={project.plan}
                  assets={data.library?.assets ?? null}
                  me={props.me}
                  canSend={canSend}
                  onGoOn={props.onStart}
                  onOpen={(asset) => {
                    props.onOpenAsset(asset.id);
                  }}
                  onLimits={
                    props.onLimits === null || (stop.limit !== 'budget' && stop.limit !== 'steps')
                      ? null
                      : () => {
                          props.onLimits?.(stop.limit === 'budget' ? 'budget' : 'steps');
                        }
                  }
                />
              )}
              {data.running ? (
                <li className="mt-2">
                  <ProgressLine
                    items={items}
                    events={data.events}
                    listId={listId}
                    open={turns.live === null ? null : openWork.has(turns.live.key)}
                    onToggle={() => {
                      if (turns.live !== null) {
                        toggleWork(turns.live.key);
                      }
                    }}
                  />
                  {turns.live !== null && openWork.has(turns.live.key) ? (
                    <div id={listId} className="pl-10">
                      <WorkList work={turns.live} props={props} />
                    </div>
                  ) : null}
                </li>
              ) : null}
            </ol>
          )}
          <CatchingUp active={data.catchingUp} />
        </div>
      </div>
      {away ? (
        <button
          type="button"
          className="btn btn-ghost btn-sm absolute bottom-3 left-1/2 -translate-x-1/2 bg-ink-800/90 shadow-xl backdrop-blur"
          onClick={toPresent}
        >
          <ArrowDown className="size-4" aria-hidden="true" />
          Jump to present
        </button>
      ) : null}
    </div>
  );
  return (
    <>
      {view}
      <ConnectionNotice
        connection={data.connection}
        trying={data.trying}
        onRetry={data.retry}
        onDismiss={data.dismissConnection}
      />
    </>
  );
}

/** Props of {@link Answer}. */
interface AnswerProps {
  /** The answer, in Markdown, as the latest snapshot has it. */
  text: string;
  /** The library's tags, which become references. */
  tags: ReadonlySet<string>;
  /** Opens the asset a tag names. */
  onTag: (tag: string) => void;
  /** Whether it is still being written. */
  streaming: boolean;
}

/**
 * Renders the agent's answer, revealing what each snapshot adds while it is written; a post on X
 * it links to shows as the post once the answer is whole (`rich/XPost.tsx`).
 *
 * @param props The component's props.
 * @returns The answer's prose.
 */
function Answer({ text, tags, onTag, streaming }: AnswerProps) {
  return <Prose text={useReveal(text, streaming)} tags={tags} onTag={onTag} streaming={streaming} posts />;
}

/** Props of {@link ActivityLine}. */
interface ActivityLineProps {
  /** What the agent is doing. */
  activity: Activity;
  /** When the last thing showed, as an ISO 8601 timestamp, where the line says how long ago. */
  since?: string;
}

/**
 * Renders the line that says what the agent is doing right now.
 *
 * @param props The component's props.
 * @returns The list item.
 */
export function ActivityLine({ activity, since }: ActivityLineProps) {
  const shown = showActivity(activity.activity);
  return (
    <li className="activity-line mt-2" role="status">
      <span className="flex w-7 flex-none justify-center">
        <MoodyEyes expression={shown.expression} tone="active" />
      </span>
      <span className="text-lavender">{shown.label}…</span>
      {activity.detail === null ? null : <span className="min-w-0 truncate text-faint">{activity.detail}</span>}
      {since === undefined ? null : <Waited since={since} />}
    </li>
  );
}

/** Props of {@link UserMessage}. */
interface UserMessageProps {
  /** The message. */
  text: string;
  /** Where a message sent while the agent worked stands until it reads it, or `null` for one it read. */
  queue: QueueState | null;
  /** The library entries it attaches, by identifier, in order. */
  attachments: readonly string[];
  /** The library's entries, which its attachments are found among; `null` while it loads. */
  assets: readonly Asset[] | null;
  /** Opens an entry in the Library panel. */
  onOpen: (id: string) => void;
  /** Whether the log does not have it yet. */
  pending?: boolean;
}

/**
 * Renders a message of the person's: the files it attaches, then its words, all dimmed while the
 * log does not have it or the agent has not read it yet, with a quiet line under it that says
 * which. A message of files alone has no bubble.
 *
 * @param props The component's props.
 * @returns The list item.
 */
export function UserMessage({ text, queue, attachments, assets, onOpen, pending = false }: UserMessageProps) {
  return (
    <li className={pending ? 'mt-5' : 'mt-5 first:mt-0'}>
      <MessageAttachments ids={attachments} assets={assets} onOpen={onOpen} pending={pending || queue !== null} />
      {text === '' ? null : (
        <div className="message-user" data-pending={pending ? true : undefined} data-queue={queue ?? undefined}>
          {splitAddresses(text).map((piece, index) =>
            typeof piece === 'string' ? (
              piece
            ) : (
              <a key={index} href={piece.href} target="_blank" rel="noopener noreferrer" className="link">
                {piece.text}
              </a>
            ),
          )}
        </div>
      )}
      {queue === null ? null : (
        <p className="message-queue">
          {queue === 'queued' ? (
            <>
              <Clock className="size-3" aria-hidden="true" />
              Queued
            </>
          ) : (
            'Not read: its turn ended first'
          )}
        </p>
      )}
    </li>
  );
}

/** Props of {@link LockLine}. */
interface LockLineProps {
  /** The message: what was locked in, as the card worded it (`ui/answer.ts`, `describeAnswer`). */
  text: string;
  /** The library entries it attaches, by identifier, in order: the picture of a style of their own. */
  attachments: readonly string[];
  /** The library's entries, which its attachments are found among; `null` while it loads. */
  assets: readonly Asset[] | null;
  /** Opens an entry in the Library panel. */
  onOpen: (id: string) => void;
  /** Whether the message is sent but not in the log yet. */
  pending?: boolean;
}

/**
 * Renders the person's message that locked an interactive card in, as one compact line, under the
 * files it attaches where it carries any.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function LockLine({ text, attachments, assets, onOpen, pending = false }: LockLineProps) {
  return (
    <li className="mt-5 first:mt-0">
      <MessageAttachments ids={attachments} assets={assets} onOpen={onOpen} pending={pending} />
      <div className="lock-line" data-pending={pending ? true : undefined} title={text}>
        <Lock className="size-3.5 flex-none text-lime" aria-hidden="true" />
        <span className="min-w-0 truncate">{text}</span>
      </div>
    </li>
  );
}

/** Props of {@link UiEntry}. */
interface UiEntryProps {
  /** The card. */
  ui: UiData;
  /** What the card's changes not yet sent are kept under in this browser: the project and the card. */
  remember: string;
  /** What the person locked in, as the log or a message just sent has it, or `null`. */
  locked: Locked | null;
  /** Whether the card can be answered now. */
  live: boolean;
  /** Locks the card in. */
  onLock: ConversationProps['onLock'];
  /** Takes a file the card's upload input was given into the library. */
  onUpload: ConversationProps['onUpload'];
  /** The files the person is attaching to their next message. */
  attachments: Attaching;
  /** What the card is told about counting down to its default, where it has `decide_seconds`. */
  decide: DecideClock;
}

/**
 * Renders an interactive card, and what locking it in failed with, if it did.
 *
 * @param props The component's props.
 * @returns The card.
 */
function UiEntry({ ui, remember, locked, live, onLock, onUpload, attachments, decide }: UiEntryProps) {
  const [error, setError] = useState<unknown>(null);
  return (
    <>
      <UiCard
        ui={ui}
        remember={remember}
        locked={locked}
        live={live}
        onSubmit={(value, attached) => {
          setError(null);
          onLock(ui, value, attached).catch((failure: unknown) => {
            setError(failure);
          });
        }}
        onUpload={onUpload}
        attachments={attachments}
        decide={decide}
      />
      {error === null ? null : (
        <div className="mt-2">
          <ErrorNotice error={error} />
        </div>
      )}
    </>
  );
}

/** Props of {@link TakeEntry}. */
interface TakeEntryProps {
  /** The card, of kind `take`. */
  ui: UiData;
  /** What the card's changes not yet sent are kept under in this browser. */
  remember: string;
  /** What the person locked in, or `null`. */
  locked: Locked | null;
  /** Whether the card can be answered now. */
  live: boolean;
  /** Whether its answer can be sent again now. */
  again: boolean;
  /** Locks the card in. */
  onLock: ConversationProps['onLock'];
  /** What the card asks the control plane, or `null`. */
  services: TakeServices | null;
  /** The files the person is attaching to their next message. */
  attachments: Attaching;
}

/**
 * Renders a take card (`take/TakeCard.tsx`), and what sending its answer failed with, if it did.
 *
 * @param props The component's props.
 * @returns The card.
 */
function TakeEntry({ ui, remember, locked, live, again, onLock, services, attachments }: TakeEntryProps) {
  const [error, setError] = useState<unknown>(null);
  return (
    <TakeServicesContext value={services}>
      <TakeCard
        ui={ui}
        remember={remember}
        locked={locked}
        live={live}
        again={again}
        attachments={attachments}
        onSubmit={(value, attached) => {
          setError(null);
          onLock(ui, value, attached).catch((failure: unknown) => {
            setError(failure);
          });
        }}
      />
      {error === null ? null : (
        <div className="mt-2">
          <ErrorNotice error={error} />
        </div>
      )}
    </TakeServicesContext>
  );
}

/** Props of {@link WorkList}. */
interface WorkListProps {
  /** The turn's folded work. */
  work: Work;
  /** The conversation's props, which its entries are drawn with. */
  props: ConversationProps;
}

/**
 * Renders a turn's folded work: every step, helper card, plan, and line, in order. A stretch of
 * steps is one line that unfolds to each step.
 *
 * @param props The component's props.
 * @returns The list.
 */
function WorkList({ work, props }: WorkListProps) {
  const list = useRef<HTMLOListElement>(null);
  // A list opened at the end of the view grows below it, so the view is moved just far enough to show it.
  useEffect(() => {
    list.current?.scrollIntoView({ block: 'nearest' });
  }, []);
  return (
    <ol ref={list} className="work-list" aria-label="What was done">
      {work.entries.map((item) =>
        item.type === 'stretch' ? (
          <AgentRow key={item.key} first={false} entry={item.key}>
            <StretchRow stretch={item} live={false} />
          </AgentRow>
        ) : (
          <Entry key={item.key} item={item} celebrate={false} open={false} deciding={false} {...props} />
        ),
      )}
    </ol>
  );
}

/** Props of {@link TurnFooter}. */
interface TurnFooterProps {
  /** The turn's end. */
  end: Extract<TranscriptItem, { type: 'end' }>;
  /** The loops and models the control plane offers, which name the turn's; `null` until read. */
  agent: AgentModels | null;
  /** The turn's folded work, which the footer's time opens, or `null` where it has none. */
  work: { open: boolean; onToggle: () => void; list: ReactNode } | null;
}

/**
 * Renders the quiet footer under a finished turn's answer, shown under the latest turn, and under
 * an earlier one while the answer or the footer is hovered or holds focus: a button that copies
 * the turn's answer as Markdown, how long ago the turn ended (kept current, the exact time as its
 * title), and how long it worked, whose title holds what it took (its tokens, cost, loop, model,
 * and subagents) for whoever wants them. The cost is the credits the turn was charged; a turn that
 * ran on the person's own Claude key names that instead, since Anthropic bills it to them and it
 * costs no credits here, as a turn that ran on their ChatGPT plan names the plan (`ranOnPlan`), and
 * a turn of a log that records no credits shows its cost in dollars.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function TurnFooter({ end, agent, work }: TurnFooterProps) {
  const now = useNow(true, 30_000);
  const [copied, setCopied] = useState(false);
  const { usage } = end;
  const took =
    usage === null
      ? []
      : [
          `${tokenCount(usage.input_tokens)} tokens read, ${tokenCount(usage.output_tokens)} written`,
          usage.own_key === true
            ? ranOnPlan(usage)
              ? 'Ran on your ChatGPT plan'
              : 'Ran on your Claude key'
            : usage.credits === undefined
              ? price(usage.cost_usd)
              : chargeText(usage.credits),
          usage.loop === undefined || usage.loop === null ? null : loopName(usage.loop, agent),
          usage.model === undefined || usage.model === null ? null : modelName(usage.model, agent),
          usage.agents === 0 ? null : `${usage.agents} ${usage.agents === 1 ? 'subagent' : 'subagents'}`,
        ].filter((part) => part !== null);
  const worked = `Worked for ${workedText(end.seconds)}`;
  const detail = took.length === 0 ? undefined : took.join(' · ');
  const footer = (
    <li className={cx('turn-footer pl-10', work !== null && 'turn-footer-work')}>
      {end.answer === '' ? null : (
        <button
          type="button"
          className="turn-copy"
          aria-label={copied ? 'Copied' : 'Copy the answer'}
          title={copied ? 'Copied' : 'Copy'}
          onClick={() => {
            void navigator.clipboard.writeText(end.answer).then(() => {
              setCopied(true);
              window.setTimeout(() => {
                setCopied(false);
              }, 1500);
            });
          }}
        >
          {copied ? <Check className="size-3.5" aria-hidden="true" /> : <Copy className="size-3.5" aria-hidden="true" />}
        </button>
      )}
      <time dateTime={end.at} title={shortDateTime(end.at)}>
        {agoText(end.at, now)}
      </time>
      <span aria-hidden="true">·</span>
      {work === null ? (
        <span title={detail}>{worked}</span>
      ) : (
        <button type="button" className="work-toggle" aria-expanded={work.open} title={detail} onClick={work.onToggle}>
          {worked}
          <ChevronRight className="work-chevron" aria-hidden="true" />
        </button>
      )}
    </li>
  );
  return work?.open === true ? (
    <>
      {footer}
      <li className="pl-10">{work.list}</li>
    </>
  ) : (
    footer
  );
}

/** Props of {@link Welcome}. */
interface WelcomeProps {
  /** The open project. */
  project: Project;
  /** Whether the agent can take a message now. */
  canSend: boolean;
  /** Sends a ready start's words. */
  onStart: (ask: string) => void;
  /** Attaches the files a start takes, with its words in the composer to send. */
  onStartFiles: (files: File[], ask: string) => void;
  /** The session left unfinished elsewhere, or `null`. */
  left: Project | null;
  /** Goes on with it. */
  onContinue: (project: Project) => void;
  /** Puts the project's game on screen to play, for a project that has one; else `null`. */
  onPlay: (() => void) | null;
}

/**
 * Renders the opening of a project with no conversation yet: the way back to the work left
 * unfinished elsewhere, for a game played in the tab the way to play it (which on a narrow screen
 * is the one way to the game from here), and the ready starts of the project's kind.
 *
 * @param props The component's props.
 * @returns The welcome.
 */
function Welcome({ project, canSend, onStart, onStartFiles, left, onContinue, onPlay }: WelcomeProps) {
  return (
    <div className="flex flex-col items-center pt-[8vh] text-center">
      <span className="icon-tile size-12 rounded-2xl">
        <DisciplineIcon id={project.discipline} className="size-6" />
      </span>
      <h2 className="display mt-5 text-2xl sm:text-3xl">{project.name === catalog.untitled ? 'What shall we make?' : project.name}</h2>
      <p className="lede mt-2 max-w-md text-sm">
        {project.discipline === ''
          ? 'A new project.'
          : project.format === ''
          ? `A new project in ${disciplineName(project.discipline)}.`
          : `${/^[aeiou]/i.test(project.format) ? 'An' : 'A'} ${midSentence(project.format)} in ${disciplineName(project.discipline)}.`}{' '}
        Press one to start, or write your own.
      </p>
      {onPlay === null ? null : (
        <button type="button" className="btn btn-primary mt-6" onClick={onPlay}>
          <Play className="size-4" aria-hidden="true" />
          Play
        </button>
      )}
      <div className="mt-6 grid w-full max-w-md gap-2 text-left">
        {left === null ? null : <ContinueWork project={left} onContinue={onContinue} />}
        <Starts
          starts={startsFor(project.discipline, project.format)}
          disabled={!canSend}
          onAsk={onStart}
          onFiles={onStartFiles}
        />
      </div>
    </div>
  );
}

/** Props of {@link Entry}. */
interface EntryProps extends Omit<ConversationProps, 'items' | 'onStale'> {
  /** The entry. */
  item: TranscriptItem;
  /** Whether this entry is the first live delivery. */
  celebrate: boolean;
  /** Whether it is the question the person has yet to answer. */
  open: boolean;
  /** Whether it is the newest question or card, the one that may count down to its recommendation. */
  deciding: boolean;
  /** Whether a call draws its files alone, its row being part of the turn's folded work. */
  bare?: boolean;
}

/**
 * How an interactive card stands: what it was locked in with, counting an answer on its way, and
 * whether it can be answered.
 *
 * @param card The card.
 * @param data The project's live data.
 * @param canSend Whether the agent can take a message now.
 * @returns Its lock and whether it is live.
 */
function cardStanding(
  card: { ui: UiData; locked: Locked | null; current: boolean },
  data: ProjectData,
  canSend: boolean,
): { locked: Locked | null; live: boolean } {
  const sent = data.pending?.ui?.ui_id === card.ui.ui_id ? { value: data.pending.ui.value } : null;
  const locked = card.locked ?? sent;
  return { locked, live: card.current && locked === null && canSend && !data.running };
}

/**
 * Renders one entry of the conversation.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function Entry({
  item,
  celebrate,
  project,
  open,
  deciding,
  draft,
  data,
  canSend,
  tags,
  onTag,
  onOpenAsset,
  onShowEngine,
  onOpenArtifact,
  onChoose,
  onApprove,
  onLimits,
  memoryWrites,
  onOpenMemory,
  onAwaySettings,
  onLock,
  onUpload,
  attachments,
  reveal,
  agent,
  takeServices,
  bare = false,
}: EntryProps) {
  switch (item.type) {
    case 'user':
      return item.lock ? (
        <LockLine
          text={item.text}
          attachments={item.attachments}
          assets={data.library?.assets ?? null}
          onOpen={onOpenAsset}
        />
      ) : (
        <UserMessage
          text={item.text}
          queue={item.queue}
          attachments={item.attachments}
          assets={data.library?.assets ?? null}
          onOpen={onOpenAsset}
        />
      );
    case 'scheduled':
      return (
        <ScheduledLine entry={item.key} taskId={item.taskId} title={item.title} dueAt={item.dueAt} text={item.text} />
      );
    case 'scheduleCard':
      return <ScheduledCard tasks={item.tasks} />;
    case 'agent':
      return (
        <AgentRow first={item.first}>
          <Answer text={item.text} tags={tags} onTag={onTag} streaming={item.streaming} />
        </AgentRow>
      );
    case 'thinking':
      return (
        <AgentRow first={item.first}>
          <ThinkingNote text={item.text} streaming={item.streaming} />
        </AgentRow>
      );
    case 'approval':
      return (
        <AgentRow first={item.first}>
          <ApprovalCard
            title={item.title}
            detail={item.detail}
            tool={item.tool}
            lasting={item.lasting}
            task={item.task}
            outcome={item.outcome}
            live={canSend && data.running}
            onDecide={(decision) => onApprove(item.approvalId, decision)}
          />
        </AgentRow>
      );
    case 'ui': {
      const { locked, live } = cardStanding(item, data, canSend);
      if (item.ui.kind === 'take') {
        return (
          <AgentRow first={item.first} celebrate={celebrate} entry={item.key} card>
            <TakeEntry
              ui={item.ui}
              remember={`${project.id}:${item.ui.ui_id}`}
              locked={locked}
              live={live}
              again={locked !== null && canSend && !data.running && data.pending === null}
              onLock={onLock}
              services={takeServices ?? null}
              attachments={attachments}
            />
          </AgentRow>
        );
      }
      return (
        <AgentRow first={item.first} celebrate={celebrate} entry={item.key} card>
          <UiEntry
            ui={item.ui}
            remember={`${project.id}:${item.ui.ui_id}`}
            locked={locked}
            live={live}
            onLock={onLock}
            onUpload={onUpload}
            attachments={attachments}
            decide={{
              remember: `${project.id}:${item.ui.ui_id}`,
              at: item.at,
              armed: deciding && live && data.pending === null,
              touches: 0,
              draft,
              confirm: data.readFresh,
            }}
          />
        </AgentRow>
      );
    }
    case 'artifact':
      return (
        <AgentRow first={item.first} celebrate={celebrate} entry={item.key}>
          <ArtifactCard artifact={item.artifact} onOpen={onOpenArtifact} />
        </AgentRow>
      );
    case 'end':
      return <TurnFooter end={item} agent={agent} work={null} />;
    case 'tool':
      return (
        <AgentRow first={item.first} entry={item.key}>
          <ToolCard call={item} bare={bare} />
        </AgentRow>
      );
    case 'agents':
      return (
        <AgentRow first={item.first} entry={item.key}>
          <AgentsBlock
            agents={item.agents}
            tags={tags}
            onTag={onTag}
            reveal={reveal?.key === item.key ? reveal : null}
          />
        </AgentRow>
      );
    case 'ask':
      return (
        <AgentRow first={item.first}>
          <AskCard
            question={item.question}
            options={item.options}
            recommended={item.recommended}
            answer={item.answer}
            live={open && canSend && !data.running}
            onChoose={onChoose}
            decideSeconds={item.decideSeconds}
            clock={{
              remember: `${project.id}:${item.key}`,
              at: item.at,
              armed: deciding && open && canSend && !data.running && data.pending === null,
              touches: 0,
              draft,
              confirm: data.readFresh,
            }}
          />
        </AgentRow>
      );
    case 'preview': {
      const engine = data.engines.find((candidate) => candidate.id === item.engineId);
      return (
        <AgentRow first={item.first} entry={item.key}>
          <PreviewCard
            caption={item.caption}
            files={item.files}
            compare={item.compare}
            engine={engine === undefined ? null : (findApp(engine.app)?.name ?? engine.app)}
          />
        </AgentRow>
      );
    }
    case 'plan':
      return (
        <AgentRow first={item.first} entry={item.key}>
          {item.latest ? (
            <PlanCard items={item.items} running={data.running && !item.ended} ended={item.ended} />
          ) : (
            <PlanLine items={item.items} />
          )}
        </AgentRow>
      );
    case 'library':
      return <LibraryLine asset={item.asset} onOpenAsset={onOpenAsset} />;
    case 'files':
      return (
        <AgentRow first={item.first} celebrate={celebrate} entry={item.key}>
          <FileCards assets={item.assets} onOpenAsset={onOpenAsset} />
        </AgentRow>
      );
    case 'away': {
      const card = item.card;
      const standing = card === null ? null : cardStanding(card, data, canSend);
      return (
        // Marked as a card, so a project that opens on one taller than the view starts at its words.
        <AgentRow first entry={item.key} card>
          <AwayMessage
            away={item.away}
            at={item.at}
            reply={item.reply}
            assets={data.library?.assets ?? null}
            tags={tags}
            onTag={onTag}
            live={canSend && !data.running && data.pending === null}
            onChoose={onChoose}
            onTurnOff={onAwaySettings}
            take={
              card === null || standing === null ? null : (
                <TakeEntry
                  ui={card.ui}
                  remember={`${project.id}:${card.ui.ui_id}`}
                  locked={standing.locked}
                  live={standing.live}
                  again={standing.locked !== null && canSend && !data.running && data.pending === null}
                  onLock={onLock}
                  services={takeServices ?? null}
                  attachments={attachments}
                />
              )
            }
          />
        </AgentRow>
      );
    }
    case 'sketch':
      return (
        <SketchFigure key={item.key} sketch={item.sketch} at={item.at} place="chat">
          {(frame) => (
            <li className="mt-2 pl-10" data-entry={item.key}>
              {frame}
            </li>
          )}
        </SketchFigure>
      );
    case 'engine':
      return <EngineLine engine={item.engine} onShowEngine={onShowEngine} />;
    case 'linked':
      return <LinkedLine repo={item.repo} />;
    case 'memory':
      return (
        <MemoryLine
          event={item.memory}
          at={item.at}
          projectId={project.id}
          remember={`${project.id}:${item.key}`}
          writes={memoryWrites}
          onOpen={onOpenMemory}
        />
      );
    case 'error': {
      const { limit } = item;
      if (limit === 'credits') {
        return <CreditsStop message={item.message} />;
      }
      if (limit === 'plan') {
        return <PlanStop message={item.message} />;
      }
      if (limit === 'unreal_license') {
        return <UnrealLicenseStop message={item.message} />;
      }
      if (limit === 'chatgpt_plan') {
        return <ChatGPTPlanStop message={item.message} />;
      }
      if (limit === 'time' || limit === 'video') {
        // No setting moves the time a turn may run or what is kept for a free video, so its notice offers no way to.
        return (
          <li className="pl-10" data-limit={limit}>
            <Notice tone="warn">{item.message}</Notice>
          </li>
        );
      }
      return limit === null ? (
        <li className="pl-10">
          <Notice tone="bad">{item.message}</Notice>
        </li>
      ) : (
        <li className="pl-10" data-limit={limit}>
          <Notice tone="warn">
            <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3">
              <span className="min-w-56 flex-1">{item.message}</span>
              {onLimits === null ? null : (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm -my-1 flex-none"
                  onClick={() => {
                    onLimits(limit);
                  }}
                >
                  Change limits
                </button>
              )}
            </div>
          </Notice>
        </li>
      );
    }
  }
}

/**
 * Renders the line of a turn that stopped because the account's credits ran out, with the way to
 * more of them ("Choose a plan" or "Top up").
 *
 * @param props The component's props.
 * @param props.message What the control plane said.
 * @returns The list item.
 */
function CreditsStop({ message }: { message: string }) {
  const way = useCreditsWay();
  return (
    <li className="pl-10" data-limit="credits">
      <Notice tone="warn">
        <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3">
          <span className="min-w-56 flex-1">{message}</span>
          {way === null ? null : (
            <button type="button" className="btn btn-ghost btn-sm -my-1 flex-none" onClick={way.open}>
              {way.label}
            </button>
          )}
        </div>
      </Notice>
    </li>
  );
}

/**
 * Renders the line of a turn that stopped at the usage limit of the person's ChatGPT plan, with
 * ChatGPT's usage settings as the way on, where the plan's limit is reviewed.
 *
 * @param props The component's props.
 * @param props.message What the control plane said.
 * @returns The list item.
 */
function ChatGPTPlanStop({ message }: { message: string }) {
  return (
    <li className="pl-10" data-limit="chatgpt_plan">
      <Notice tone="warn">
        <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-3">
          <span className="min-w-56 flex-1">{message}</span>
          <a
            className="btn btn-ghost btn-sm -my-1 flex-none"
            href={MANAGE_USAGE_URL}
            target="_blank"
            rel="noopener noreferrer"
          >
            Manage usage
          </a>
        </div>
      </Notice>
    </li>
  );
}

/**
 * Renders the quiet line an agent's publish or share of an Unreal game leaves where the person has
 * not agreed to Epic's license: the control plane's sentence and one action that opens the
 * agreement the Share popover asks with.
 *
 * @param props The component's props.
 * @param props.message What the control plane said.
 * @returns The list item.
 */
function UnrealLicenseStop({ message }: { message: string }) {
  const gate = useUnrealGate();
  return (
    <li className="plan-stop pl-10" data-limit="unreal_license">
      <span className="min-w-0 flex-1">{message}</span>
      <button
        type="button"
        className="link flex-none font-semibold"
        onClick={() => {
          void gate.agree();
        }}
      >
        Review
      </button>
    </li>
  );
}

/**
 * Renders the quiet line a step that needs a plan leaves in the conversation (a cloud engine, a
 * video), with the way to one. The turn goes on past it, so it is no warning: one line in the
 * agent's gutter, its words and the button that opens the plans.
 *
 * @param props The component's props.
 * @param props.message What the control plane said.
 * @returns The list item.
 */
function PlanStop({ message }: { message: string }) {
  const way = useCreditsWay();
  return (
    <li className="plan-stop pl-10" data-limit="plan">
      <Sparkles className="size-3.5 flex-none text-lavender" aria-hidden="true" />
      <span className="min-w-0 flex-1">{message}</span>
      {way === null ? null : (
        <button type="button" className="link flex-none font-semibold" onClick={way.open}>
          {way.label}
        </button>
      )}
    </li>
  );
}

/** Props of {@link AgentRow}. */
interface AgentRowProps {
  /** Whether it starts a run of the agent's entries, which shows its mark. */
  first: boolean;
  /** Give the first finished delivery its own face even midway through a run. */
  celebrate?: boolean;
  /** What stands in the gutter instead of the mark: the eyes, for an entry still under way. */
  mark?: ReactNode;
  /** The entry's key, for an entry another part of the page can lead to. */
  entry?: string;
  /** Whether the entry is a card the person answers, which the view brings in by its start. */
  card?: boolean;
  /** The entry. */
  children: ReactNode;
}

/**
 * Renders an entry of the agent's in its gutter.
 *
 * @param props The component's props.
 * @returns The list item.
 */
export function AgentRow({ first, celebrate = false, mark, entry, card = false, children }: AgentRowProps) {
  return (
    <li className={cx('flex gap-3', first && 'mt-5 first:mt-0')} data-entry={entry} data-card={card ? '' : undefined}>
      {mark === undefined ? (
        <span className="w-7 flex-none pt-0.5">
          {first || celebrate ? (
            <span className="agent-mark" title="Agent">
              <MoodyFace className={celebrate ? 'h-6 w-6.5' : 'h-6'} celebrate={celebrate} />
            </span>
          ) : null}
        </span>
      ) : (
        <span className="flex w-7 flex-none justify-center">{mark}</span>
      )}
      <div className="min-w-0 flex-1">{children}</div>
    </li>
  );
}

/** Props of {@link AskCard}. */
interface AskCardProps {
  /** The question. */
  question: string;
  /** The answers offered. */
  options: string[];
  /** The answer the agent would give, one of the options, or `null`. */
  recommended: string | null;
  /** The person's answer, once given. */
  answer: string | null;
  /** Whether the choices can be sent now. */
  live: boolean;
  /** Sends a choice. */
  onChoose: (text: string) => Promise<void>;
  /** How long the person has before the recommendation is sent for them, in seconds, or `null` for no limit. */
  decideSeconds: number | null;
  /** What the conversation says of counting down. */
  clock: DecideClock;
}

/**
 * Renders the agent's question with its answers as buttons.
 *
 * A question is the next step the agent offers, never its answer, so it is the quietest thing in
 * the turn: no box or ground of its own, a small label and question, and its options as numbered
 * buttons under them, 44px tall on a touch screen or a phone, so the answer and the media above stay
 * what the eye lands on. The option the agent would choose says so after
 * its text, as a quiet "(recommended)" in the agent's lavender: it is the agent's word, not an
 * action, so it never takes the lime of what the person does, and it stays on the option once the
 * question is answered, whichever answer was given. Agreeing is one click on that option, or Enter
 * in the empty composer (`Composer.tsx`), which the composer's placeholder alone says while the
 * question is open.
 *
 * A question that carries `decide_seconds` and is the newest thing asked counts down to its
 * recommendation, in a line under the options that names what it will send and offers "Wait"
 * (`Countdown.tsx`), never between two options, where it would read as the next one's, and at zero
 * sends that option as a click on it would. A pointer down, a key, or the focus moving anywhere in
 * the question stops it for good, and so does typing in the composer.
 *
 * @param props The component's props.
 * @returns The question and its options.
 */
function AskCard({ question, options, recommended, answer, live, onChoose, decideSeconds, clock }: AskCardProps) {
  const [sending, setSending] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [touches, setTouches] = useState(0);

  /** Counts an action of the person's inside the question, which stops its count. */
  function touch(): void {
    setTouches((count) => count + 1);
  }

  /**
   * Sends a choice as the person's message.
   *
   * @param option The choice.
   */
  async function choose(option: string): Promise<void> {
    setSending(option);
    setError(null);
    try {
      await onChoose(option);
    } catch (failure) {
      setError(failure);
    } finally {
      setSending(null);
    }
  }

  const answered = answer !== null;
  return (
    <div className="ask" onPointerDownCapture={touch} onKeyDownCapture={touch} onFocusCapture={touch}>
      <p className="ai-label ask-label">Moody asks</p>
      <p className="ask-question">{question}</p>
      <ul className="ask-options">
        {options.map((option, index) => {
          const chosen = answered && sameAnswer(option, answer);
          return (
            <li key={option}>
              <button
                type="button"
                className="ask-option"
                data-chosen={answered ? chosen : undefined}
                data-recommended={option === recommended ? true : undefined}
                disabled={!live || answered || sending !== null}
                onClick={() => {
                  void choose(option);
                }}
              >
                <span className="ask-key" aria-hidden="true">
                  {chosen ? <Check className="size-2.5 text-fg" /> : index + 1}
                </span>
                <span className="min-w-0 flex-1">
                  {option}
                  {option === recommended ? <span className="ask-recommended"> (recommended)</span> : null}
                </span>
                {sending === option ? <span className="spinner size-3" aria-hidden="true" /> : null}
              </button>
            </li>
          );
        })}
      </ul>
      {recommended === null ? null : (
        <Countdown
          seconds={decideSeconds}
          what={recommended}
          clock={{ ...clock, armed: clock.armed && !answered && sending === null, touches: clock.touches + touches }}
          onDecide={() => {
            void choose(recommended);
          }}
        />
      )}
      {error === null ? null : (
        <div className="mt-3">
          <ErrorNotice error={error} />
        </div>
      )}
    </div>
  );
}

/** Props of {@link LibraryLine}. */
interface LibraryLineProps {
  /** The asset added or changed. */
  asset: Asset;
  /** Opens it. */
  onOpenAsset: (id: string) => void;
}

/**
 * Renders the line that says the agent put an asset in the library: a quiet button, set as the
 * agent's reasoning and its calls are, that opens the entry, beside the square that stands for it,
 * its picture or the icon of what it is, and ended by the icon that downloads its newest file
 * where that is one the conversation plays or shows. An archive or a document has no download
 * here: the person did not ask for it, or it would be a card (`FileCard.tsx`), and the Library
 * panel opens and downloads it. Keeping a file in the library is a step of the work, so its picture stays that
 * small square, which opens the entry's files in the media viewer (`viewer/`) where it has any the
 * viewer shows, the words still opening the entry.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function LibraryLine({ asset, onOpenAsset }: LibraryLineProps) {
  const [newest] = asset.media;
  const files = viewerItems(asset.media, asset.name);
  const thumb = <AssetThumb asset={asset} className="size-7 flex-none rounded-md" iconClassName="size-3.5" />;
  return (
    <li className="flex items-center gap-1 pl-10">
      {files.length === 0 ? null : (
        <Viewable items={files} className="flex-none rounded-md" label={`Open ${asset.name} larger`}>
          {thumb}
        </Viewable>
      )}
      <button
        type="button"
        className="library-line min-w-0"
        onClick={() => {
          onOpenAsset(asset.id);
        }}
      >
        {files.length === 0 ? thumb : null}
        <span className="min-w-0 truncate">
          Added <span className="library-line-name">{asset.name}</span>
          {asset.tag === null || asset.tag === '' ? null : (
            <span className="library-line-tag"> {tagText(asset.tag)}</span>
          )}{' '}
          to {asset.section}
        </span>
      </button>
      {newest === undefined || takeAway(asset) !== undefined ? null : <SaveLink media={newest} />}
    </li>
  );
}

/** Props of {@link LinkedLine}. */
interface LinkedLineProps {
  /** The repository, as `owner/name`. */
  repo: string;
}

/**
 * Renders the line that says a repository was linked to the project, where the studio's note to the
 * agent stands: the agent's answer under it says what the repository is.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function LinkedLine({ repo }: LinkedLineProps) {
  return (
    <li className="pl-10">
      <span className="flex flex-wrap items-center gap-2 text-xs text-faint">
        <GitHubMark className="size-3.5" />
        <span>
          Linked <span className="mono break-all">{repo}</span>
        </span>
      </span>
    </li>
  );
}

/** Props of {@link EngineLine}. */
interface EngineLineProps {
  /** The engine as it now stands. */
  engine: Session;
  /** Shows it on the screen. */
  onShowEngine: (id: string) => void;
}

/** How an engine's state reads in a sentence. */
const ENGINE_PHRASES: Readonly<Record<Session['status'], string>> = {
  queued: 'is waiting for a workstation',
  starting: 'is starting',
  running: 'is running',
  ended: 'stopped',
  failed: 'failed to start',
};

/**
 * Renders the line that says the agent started or changed an engine.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function EngineLine({ engine, onShowEngine }: EngineLineProps) {
  const app = findApp(engine.app)?.name ?? engine.app;
  const tier = findTier(engine.tier)?.name;
  const failed = engine.status === 'failed';
  return (
    <li className="pl-10">
      <span className={cx('flex flex-wrap items-center gap-2 text-xs', failed ? 'text-bad' : 'text-faint')}>
        {failed ? (
          <CircleAlert className="size-3.5" aria-hidden="true" />
        ) : (
          <MonitorPlay className="size-3.5" aria-hidden="true" />
        )}
        <span>
          {app} {ENGINE_PHRASES[engine.status]}
          {tier === undefined || engine.status === 'ended' || failed ? '' : ` on ${tier}`}
        </span>
        {engine.status === 'running' ? (
          <button
            type="button"
            className="link text-xs"
            onClick={() => {
              onShowEngine(engine.id);
            }}
          >
            Show on screen
          </button>
        ) : null}
      </span>
    </li>
  );
}
