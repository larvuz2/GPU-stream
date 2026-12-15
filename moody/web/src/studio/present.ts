/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the studio presents what the catalog and the control plane name: a discipline's name, an
 * app's status, the plan's progress, a limit of a turn, the agent's loops and models, a library
 * tag, how long ago something happened and how long a turn worked, the start or the end of a note
 * of the agent's reasoning, opening a stream or a file in a new tab, and what a GPU engine's
 * machine says while it is made ready.
 * @module
 */
import type { AgentModels, PlanItem, PlanStatus, Session, TurnLimit } from '../lib/api';
import {
  brand,
  catalog,
  featuredModel,
  findApp,
  findDiscipline,
  findLoop,
  findProvider,
  findTier,
  isGameApp,
  isOwnLicense,
  settingApp,
  type CatalogApp,
} from '../lib/catalog';
import { creditCount, usd } from '../lib/format';

/** What a starting engine on a GPU tier says, wherever its start shows. */
export const GPU_STARTING = 'Getting a GPU machine ready';

/**
 * Roughly how long a GPU engine's machine takes to be ready: Modal places a GPU machine and loads the
 * engine's image onto it, measured from 37 seconds, where that machine already held the image, to three
 * and a half minutes, where it did not (Unreal's, 66 GB).
 */
export const GPU_STARTING_TIME = '~2 min';

/**
 * Whether an engine is starting on a tier with a GPU, whose machine takes minutes rather than seconds.
 *
 * @param engine The engine.
 * @returns Whether it is starting there.
 */
export function startingOnGpu(engine: Session): boolean {
  return engine.status === 'starting' && (findTier(engine.tier)?.gpu ?? null) !== null;
}

/**
 * The name of a discipline.
 *
 * @param id The discipline's identifier.
 * @returns Its catalog name, or the identifier for one the catalog no longer lists.
 */
export function disciplineName(id: string): string {
  return findDiscipline(id)?.name ?? id;
}

/**
 * Whether an app can be started as an engine: an available one; a team one, which the control
 * plane admits for the team's accounts and refuses for anyone else; or one with a part on the
 * person's own license, which starts for anyone and brings that part once the license is linked.
 * A game played in the game frame is never started: a project whose kind names it has it already.
 *
 * @param app The catalog app.
 * @returns `true` for an app that can be asked for.
 */
export function canStart(app: CatalogApp): boolean {
  return !isGameApp(app) && (app.status === 'available' || app.status === 'team' || isOwnLicense(app));
}

/**
 * The apps a person's settings set aside: of the engines a setting chooses between, every one but
 * the one that applies and the one its default stands for.
 *
 * An engine a setting switches to is offered by the form that starts an engine by hand once the
 * person has switched to it, so Settings is where it is turned on. The one that applies is the app
 * the person's value stands for where it can be started, and the one the setting's default stands
 * for otherwise, which is the rule the control plane tells the agent by (`code_editor` in
 * `agent.py`). The default's engine is offered whatever the value: it has work the setting does
 * not choose, as the Cut Room cuts a film's shots whichever engine edits videos by code.
 *
 * @param values The person's settings, each with the value that applies, or `undefined` while
 *   the account is not read, which sets aside as the defaults do.
 * @returns The identifiers of the apps not to offer.
 */
export function appsSetAside(values: Readonly<Record<string, boolean | string>> | undefined): Set<string> {
  const aside = new Set<string>();
  for (const setting of catalog.settings) {
    if (setting.apps === undefined) {
      continue;
    }
    const startable = (id: string | undefined): string | undefined => {
      const app = id === undefined ? undefined : findApp(id);
      return app !== undefined && canStart(app) ? app.id : undefined;
    };
    const value = values !== undefined && Object.hasOwn(values, setting.id) ? values[setting.id] : undefined;
    const usual = startable(settingApp(setting, setting.default));
    const applies = startable(settingApp(setting, value ?? setting.default)) ?? usual;
    for (const id of Object.values(setting.apps)) {
      if (id !== applies && id !== usual) {
        aside.add(id);
      }
    }
  }
  return aside;
}

/**
 * The plan's progress, for the line an earlier turn's plan folds to.
 *
 * @param items The plan.
 * @returns Text such as `3 of 7`, or `undefined` for an empty plan.
 */
export function planProgress(items: PlanItem[]): string | undefined {
  return items.length === 0 ? undefined : `${items.filter((item) => item.status === 'done').length} of ${items.length}`;
}

/** How a step of a plan is drawn: its status, or `underway` for the step a running turn is on. */
export type PlanStepShown = PlanStatus | 'underway';

/**
 * How a step of a plan is drawn. The active step of a running turn is under way; once the turn has
 * ended (finished, stopped by the person, or stopped at a limit or its time) no step is, and the
 * step it was on reads as one not started, since nothing works on it until the person writes again.
 *
 * @param status The step's status as the agent last wrote it.
 * @param running Whether its turn is running.
 * @param ended Whether its turn has ended.
 * @returns How it is drawn.
 */
export function planStepShown(status: PlanStatus, running: boolean, ended: boolean): PlanStepShown {
  if (status !== 'active') {
    return status;
  }
  if (ended) {
    return 'pending';
  }
  return running ? 'underway' : 'active';
}

/**
 * A limit of a turn, as a person reads it.
 *
 * @param limit Which limit it is.
 * @param value Its value.
 * @returns Text such as `$15` or `200 steps`.
 */
export function limitText(limit: TurnLimit, value: number): string {
  return limit === 'budget' ? usd(value) : `${creditCount(value)} ${value === 1 ? 'step' : 'steps'}`;
}

/**
 * What the page calls a loop of the agent.
 *
 * @param value The loop, by the value of its setting.
 * @param offer What the control plane offers, where it has answered.
 * @returns The control plane's label, else the catalog's, else the value itself.
 */
export function loopName(value: string, offer: AgentModels | null): string {
  return offer?.loops.find((loop) => loop.value === value)?.label ?? findLoop(value)?.label ?? value;
}

/**
 * What the page calls a model.
 *
 * The control plane's list names every model it offers; a model it no longer offers (one of a
 * log written before its provider's key was taken away) still reads by the catalog's label where
 * the catalog features it.
 *
 * @param id The model's identifier.
 * @param offer What the control plane offers, where it has answered.
 * @returns The model's label, or its identifier where neither names it.
 */
export function modelName(id: string, offer: AgentModels | null): string {
  return offer?.models.find((model) => model.id === id)?.label ?? featuredModel(id)?.label ?? id;
}

/**
 * What the page calls a provider of models.
 *
 * @param id The provider's identifier, as a model names it.
 * @returns The catalog's label, or the identifier for a provider it does not list.
 */
export function providerName(id: string): string {
  return findProvider(id)?.label ?? id;
}

/**
 * Normalizes a tag as prompts name it: lowercase, without the `@`, words joined by hyphens.
 *
 * @param text The tag as typed.
 * @returns The tag.
 */
export function normalizeTag(text: string): string {
  return text
    .trim()
    .replace(/^@+/, '')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}_-]+/gu, '-')
    .replace(/^-+|-+$/g, '');
}

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;
const monthDay = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' });

/**
 * Writes how long ago a moment was, as briefly as a list row allows.
 *
 * @param iso An ISO 8601 timestamp.
 * @param now The current time, in milliseconds since the epoch.
 * @returns Text such as `now`, `5m`, `3h`, `2d`, or `Nov 21`.
 */
export function ago(iso: string, now: number): string {
  const then = Date.parse(iso);
  if (Number.isNaN(then)) {
    return '';
  }
  const elapsed = Math.max(0, now - then);
  if (elapsed < MINUTE) {
    return 'now';
  }
  if (elapsed < HOUR) {
    return `${Math.floor(elapsed / MINUTE)}m`;
  }
  if (elapsed < DAY) {
    return `${Math.floor(elapsed / HOUR)}h`;
  }
  return elapsed < 7 * DAY ? `${Math.floor(elapsed / DAY)}d` : monthDay.format(then);
}

/**
 * Writes how long ago a moment was, in words, as the footer under an answer says it.
 *
 * @param iso An ISO 8601 timestamp.
 * @param now The current time, in milliseconds since the epoch.
 * @returns Text such as `just now`, `8 minutes ago`, `3 hours ago`, `2 days ago`, or `Nov 21`.
 */
export function agoText(iso: string, now: number): string {
  const then = Date.parse(iso);
  if (Number.isNaN(then)) {
    return '';
  }
  const elapsed = Math.max(0, now - then);
  const count = (amount: number, unit: string): string => `${amount} ${unit}${amount === 1 ? '' : 's'} ago`;
  if (elapsed < MINUTE) {
    return 'just now';
  }
  if (elapsed < HOUR) {
    return count(Math.floor(elapsed / MINUTE), 'minute');
  }
  if (elapsed < DAY) {
    return count(Math.floor(elapsed / HOUR), 'hour');
  }
  return elapsed < 7 * DAY ? count(Math.floor(elapsed / DAY), 'day') : monthDay.format(then);
}

/**
 * Writes how long a turn worked, to the second under an hour.
 *
 * @param seconds The span, in seconds.
 * @returns Text such as `12s`, `4m 12s`, or `1h 5m`.
 */
export function workedText(seconds: number): string {
  const whole = Math.max(0, Math.round(seconds));
  const hours = Math.floor(whole / 3600);
  const minutes = Math.floor((whole % 3600) / 60);
  if (hours > 0) {
    return `${hours}h ${minutes}m`;
  }
  return minutes > 0 ? `${minutes}m ${whole % 60}s` : `${whole}s`;
}

/** How much of a note its folded line shows, in characters. */
const PREVIEW_LENGTH = 140;

/**
 * The start of a note, for a line that shows it folded.
 *
 * @param text The note.
 * @returns Its first line, cut to the preview's length.
 */
export function noteHead(text: string): string {
  const line = text.trimStart().split('\n', 1)[0] ?? '';
  return line.length > PREVIEW_LENGTH ? `${line.slice(0, PREVIEW_LENGTH).trimEnd()}…` : line;
}

/**
 * The latest words of a note still being written, for a line that shows it folded.
 *
 * @param text The note so far.
 * @returns Its end, cut at a word to the preview's length.
 */
export function noteTail(text: string): string {
  const flat = text.replace(/\s+/g, ' ').trim();
  if (flat.length <= PREVIEW_LENGTH) {
    return flat;
  }
  const cut = flat.slice(-PREVIEW_LENGTH);
  return `…${cut.slice(cut.indexOf(' ') + 1)}`;
}

/**
 * Opens a link minted on demand in a new tab: a stream, or one of the project's files.
 *
 * The tab is opened before the link is asked for, while the click still counts as the person's
 * gesture: a tab opened after the request returns is a pop-up to the browser, and is blocked.
 *
 * @param mint Mints the link.
 * @param name What the link opens, an app or a file, for the waiting tab's title.
 * @param tab The tab to send to the link, where the caller opened it within the click to learn
 *   whether the browser allows one; one is opened here otherwise.
 * @returns The link when the browser refused the tab, for the person to follow; `null` otherwise.
 * @throws ApiError When the link could not be minted; the waiting tab is closed first.
 */
export async function openMintedTab(
  mint: () => Promise<string>,
  name: string,
  tab: Window | null = window.open('', '_blank'),
): Promise<string | null> {
  if (tab !== null) {
    tab.document.title = `Opening ${name} — ${brand}`;
  }
  try {
    const url = await mint();
    if (tab === null) {
      return url;
    }
    tab.opener = null;
    tab.location.replace(url);
    return null;
  } catch (failure) {
    tab?.close();
    throw failure;
  }
}

/** The media fragment a video without a poster starts at, so its first painted frame is a real one. */
const POSTER_FRAGMENT = '#t=0.1';

/**
 * A video's address as its player takes it, so that the player shows a picture before it plays.
 *
 * The studio's player and a video's still apply it themselves (`VideoPlayer.tsx`), so a caller
 * hands them the file's address as it holds it.
 *
 * A video with a poster is shown by it. Without one, the address carries a media fragment that
 * starts it a tenth of a second in: with `preload="metadata"`, WebKit then paints that frame where
 * it would otherwise paint black, and Chromium paints it in place of a first frame that is itself
 * black where a film fades in, neither downloading the film to do it. The fragment is a start,
 * not a limit: the player still seeks back to zero, and a tenth of a second is below what a person
 * notices where play begins or a caller following `currentTime` reads.
 *
 * @param url The file's address.
 * @param poster The picture shown before it plays, where there is one.
 * @returns The address, with the fragment where there is no poster and it names no fragment.
 */
export function videoAddress(url: string, poster?: string): string {
  return poster !== undefined || url.includes('#') ? url : url + POSTER_FRAGMENT;
}

/**
 * The name a subagent is shown by: the job as the agent that started it named it.
 *
 * Any agent may start any number of subagents on jobs of its own naming, and several of one kind
 * at once, so the kind ("Research agent") tells them apart no better than a role does people on
 * the same shift. The job's name says what this one is doing. One whose job has no name falls
 * back to its kind.
 *
 * @param agent The subagent's job and kind.
 * @returns The name.
 */
export function subagentName(agent: { task: string; title: string }): string {
  return agent.task.trim() === '' ? agent.title : agent.task;
}
