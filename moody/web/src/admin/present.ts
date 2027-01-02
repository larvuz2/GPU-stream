/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the admin page names what the control plane answers by id: apps, disciplines, tiers, loops,
 * and models by the catalog's names, a turn's outcome and an engine's status by a word and a dot,
 * and a period by what it covers; and how it writes and reads margins and fractional credits.
 *
 * The control plane's answers carry ids, never names, so a name the catalog changes reads the new
 * way here without a deploy of the control plane; an id the catalog does not list is shown as it is.
 * @module
 */
import { featuredModel, findApp, findDiscipline, findLoop, findTier } from '../lib/catalog';
import type { Outcome, Period } from './api';

/**
 * Names an app.
 *
 * @param id The app's id.
 * @returns The catalog's name, or the id.
 */
export function appName(id: string): string {
  return findApp(id)?.name ?? id;
}

/**
 * Names a discipline.
 *
 * @param id The discipline's id.
 * @returns The catalog's name, or the id.
 */
export function disciplineName(id: string): string {
  return findDiscipline(id)?.name ?? id;
}

/**
 * Names a machine tier, the agent's own computer, or the person's browser.
 *
 * @param id The tier's id, `workspace`, or `browser`.
 * @returns The catalog's name, that computer's, `Browser`, or the id.
 */
export function tierName(id: string): string {
  return { browser: 'Browser', workspace: 'Agent’s computer' }[id] ?? findTier(id)?.name ?? id;
}

/**
 * Names the loop a turn ran on.
 *
 * @param value The loop's value, or `null` for a turn that has not reported.
 * @returns The catalog's label, the value, or a dash.
 */
export function loopName(value: string | null): string {
  return value === null ? '—' : (findLoop(value)?.label ?? value);
}

/**
 * Names the model that answered a turn.
 *
 * @param id The model's id, or `null` for a turn that has not reported.
 * @returns The catalog's label for a model it features, the id, or a dash.
 */
export function modelName(id: string | null): string {
  return id === null ? '—' : (featuredModel(id)?.label ?? id);
}

/** Writes a UTC day as the page shows it. */
const dayFormat = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });

/**
 * Writes a UTC day of the overview's series.
 *
 * @param day The day, `YYYY-MM-DD`.
 * @returns Text such as `Nov 23`.
 */
export function dayText(day: string): string {
  return dayFormat.format(new Date(`${day}T00:00:00Z`));
}

/** What a status dot is: the site's dot class that colors it, and the word beside it. */
export interface StatusLook {
  /** The dot's class, from the site's status colors (`.dot-*`). */
  dot: string;
  /** The word that says the same as the color, so color is never the only signal. */
  label: string;
}

/** How each way a turn ended is shown. */
export const OUTCOME_LOOKS: Record<Outcome, StatusLook> = {
  answered: { dot: 'dot-done', label: 'Answered' },
  error: { dot: 'dot-bad', label: 'Error' },
  limit: { dot: 'dot-warn', label: 'Limit' },
  stopped: { dot: 'dot-idle', label: 'Stopped' },
  running: { dot: 'dot-busy', label: 'Running' },
};

/**
 * Shows where an engine stands: a session's status, or what a page said of an app in the browser.
 *
 * @param status The status.
 * @returns Its dot and word.
 */
export function engineLook(status: string): StatusLook {
  switch (status) {
    case 'running':
    case 'ready':
      return { dot: 'dot-live', label: status === 'ready' ? 'Open' : 'Running' };
    case 'queued':
    case 'starting':
      return { dot: 'dot-busy', label: status === 'queued' ? 'Queued' : 'Starting' };
    case 'failed':
      return { dot: 'dot-bad', label: 'Failed' };
    case 'ended':
    case 'closed':
      return { dot: 'dot-idle', label: status === 'closed' ? 'Closed' : 'Ended' };
    default:
      return { dot: 'dot-idle', label: status };
  }
}

/** What each period is called in the picker and in a sentence. */
export const PERIOD_NAMES: Record<Period, { short: string; phrase: string }> = {
  1: { short: 'Today', phrase: 'today' },
  7: { short: '7 days', phrase: 'in the last 7 days' },
  30: { short: '30 days', phrase: 'in the last 30 days' },
  90: { short: '90 days', phrase: 'in the last 90 days' },
};

/**
 * Names a person: their name and address, or the address alone.
 *
 * @param person The person.
 * @param person.name What they are called, or empty.
 * @param person.email The address they sign in with.
 * @returns Text such as `Alice Archer` or `alice@example.com`.
 */
export function personName({ name, email }: { name: string; email: string }): string {
  return name === '' ? email || 'Unknown' : name;
}

/** Writes a margin as it is set: whole, or to one decimal where it has one. */
const marginFormat = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1, useGrouping: false });

/**
 * Writes a margin as the operator types it, without its sign.
 *
 * @param percent The margin, in percent.
 * @returns Text such as `20` or `12.5`.
 */
export function marginNumber(percent: number): string {
  return marginFormat.format(percent);
}

/** Writes a margin that was earned, always to one decimal so a column of them lines up. */
const earnedFormat = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 });

/**
 * Writes what was earned as a percent of what it cost.
 *
 * @param earned What was earned, in US dollars.
 * @param cost What it cost, in US dollars.
 * @returns Text such as `19.8%`, or a dash where nothing was spent.
 */
export function earnedPercent(earned: number, cost: number): string {
  return cost > 0 ? `${earnedFormat.format((earned / cost) * 100)}%` : '—';
}

/**
 * Reads a margin the operator typed: a number from 0 to 100, whole or to one decimal, with or
 * without its `%`.
 *
 * @param text What was typed.
 * @returns The margin, or `null` where it is not one.
 */
export function parseMargin(text: string): number | null {
  const match = /^(\d{1,3}(?:[.,]\d)?)\s*%?$/.exec(text.trim());
  if (match?.[1] === undefined) {
    return null;
  }
  const percent = Number(match[1].replace(',', '.'));
  return percent <= 100 ? percent : null;
}
