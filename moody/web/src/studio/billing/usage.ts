/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the week's allowance reads wherever the studio shows it: the sidebar's ring, its tooltip and
 * popover, and the usage block of Billing.
 *
 * A percent takes one of three tones ({@link toneFor}): the usual ink under {@link WARN_AT}, amber
 * from there, and red from {@link HIGH_AT}, which is a fill on a ring or a bar and never a border
 * on a notice. The percent itself is always written beside the color, so the color is never the
 * only sign. An account without a plan has no allowance, so its ring shows its credits as a state
 * instead ({@link creditsState}): left, low as the sidebar already calls it, or out.
 *
 * The pace ({@link paceText}) compares the share of the allowance used with the share of the week
 * gone, counting at least a day gone so a busy first hour does not read as a week's pace. Every
 * time is written in the person's own time zone and locale; the functions take both as options so
 * their checks can pin them.
 * @module
 */
import type { Health, Me, UsageWeek } from '../../lib/api';
import { isLow, spendable } from './credits';

/** The percent from which the allowance reads amber. */
export const WARN_AT = 75;

/** The percent from which the allowance reads red. */
export const HIGH_AT = 90;

/** How a share of the allowance is colored: the usual ink, amber, or red. */
export type UsageTone = 'calm' | 'warn' | 'high';

/** The token each tone fills a ring or a bar with. */
export const TONE_COLOR: Readonly<Record<UsageTone, string>> = {
  calm: 'var(--color-fg)',
  warn: 'var(--color-warn)',
  high: 'var(--color-bad)',
};

/** Where an account without an allowance stands with its credits. */
export type CreditsState = 'left' | 'low' | 'out';

/** A day, in milliseconds. */
const DAY_MS = 24 * 60 * 60 * 1000;

/** The locale and time zone times are written in; either left out is the person's own. */
export interface TimeOptions {
  /** The locale, such as `en-GB`. */
  locale?: string;
  /** The IANA time zone, such as `Europe/Madrid`. */
  timeZone?: string;
}

/**
 * Keeps a percent whole and within 0 to 100.
 *
 * @param percent The percent as the control plane reported it.
 * @returns The percent to show.
 */
export function shownPercent(percent: number): number {
  return Math.min(100, Math.max(0, Math.round(percent)));
}

/**
 * The tone a share of the allowance reads in.
 *
 * @param percent How much is used, from 0 to 100.
 * @returns `calm` under {@link WARN_AT}, `warn` under {@link HIGH_AT}, and `high` from there.
 */
export function toneFor(percent: number): UsageTone {
  const shown = shownPercent(percent);
  return shown >= HIGH_AT ? 'high' : shown >= WARN_AT ? 'warn' : 'calm';
}

/**
 * Where an account stands with its credits, for one without an allowance.
 *
 * @param me The account.
 * @param health The control plane's health, whose rates say when credits are low.
 * @returns `out` under one credit, `low` where the sidebar offers more, `left` otherwise.
 */
export function creditsState(me: Me, health: Health | null): CreditsState {
  if (spendable(me) < 1) {
    return 'out';
  }
  return isLow(me, health) ? 'low' : 'left';
}

/** The tone each credits state fills the ring with. */
export const CREDITS_COLOR: Readonly<Record<CreditsState, string>> = {
  left: 'var(--color-muted)',
  low: 'var(--color-warn)',
  out: 'var(--color-bad)',
};

/** Where in its week the allowance is. */
export interface WeekPlace {
  /** The share of the week gone, from 0 to 1. */
  gone: number;
  /** The day of the week it is, counting from 1. */
  day: number;
  /** How many days the week has. */
  days: number;
}

/**
 * Works out where in its week the allowance is.
 *
 * @param week The week.
 * @param now The time now, in milliseconds since the epoch.
 * @returns The share gone, the day, and the days.
 */
export function weekPlace(week: UsageWeek, now: number): WeekPlace {
  const start = Date.parse(week.starts_at);
  const end = Date.parse(week.resets_at);
  const length = Math.max(1, end - start);
  const gone = Math.min(1, Math.max(0, (now - start) / length));
  const days = Math.max(1, Math.round(length / DAY_MS));
  const day = Math.min(days, Math.floor(Math.max(0, now - start) / DAY_MS) + 1);
  return { gone, day, days };
}

/**
 * The calendar day a time falls on in a time zone, as a count of days.
 *
 * @param at The time, in milliseconds since the epoch.
 * @param timeZone The time zone, or the person's own.
 * @returns Whole days since the epoch of that calendar day.
 */
function calendarDay(at: number, timeZone: string | undefined): number {
  const parts = new Intl.DateTimeFormat('en-US', { timeZone, year: 'numeric', month: 'numeric', day: 'numeric' }).formatToParts(at);
  const part = (type: Intl.DateTimeFormatPartTypes): number => Number(parts.find((each) => each.type === type)?.value ?? 0);
  return Math.round(Date.UTC(part('year'), part('month') - 1, part('day')) / DAY_MS);
}

/**
 * Names the day a time falls on, as near as it reads naturally from now.
 *
 * @param at The time.
 * @param now The time now.
 * @param options The locale and time zone.
 * @returns `today`, `tomorrow`, a weekday such as `Thursday` within the week, or a date such as
 *   `Dec 22` past it.
 */
function dayName(at: number, now: number, options: TimeOptions): string {
  const ahead = calendarDay(at, options.timeZone) - calendarDay(now, options.timeZone);
  if (ahead === 0) {
    return 'today';
  }
  if (ahead === 1) {
    return 'tomorrow';
  }
  const shape: Intl.DateTimeFormatOptions = ahead > 1 && ahead < 7 ? { weekday: 'long' } : { month: 'short', day: 'numeric' };
  return new Intl.DateTimeFormat(options.locale, { ...shape, timeZone: options.timeZone }).format(at);
}

/**
 * Writes when the allowance resets.
 *
 * @param resetsAt When, as an ISO 8601 timestamp.
 * @param now The time now, in milliseconds since the epoch.
 * @param options The locale and time zone; the person's own where left out.
 * @returns Text such as `Resets Thursday 22:00`, `Resets today 22:00`, or `Resets tomorrow 9:00 AM`.
 */
export function resetText(resetsAt: string, now: number, options: TimeOptions = {}): string {
  const at = Date.parse(resetsAt);
  if (Number.isNaN(at)) {
    return 'Resets soon';
  }
  const time = new Intl.DateTimeFormat(options.locale, { hour: 'numeric', minute: '2-digit', timeZone: options.timeZone }).format(at);
  return `Resets ${dayName(at, now, options)} ${time}`;
}

/**
 * Says in one sentence whether the allowance lasts the week at the pace it is used.
 *
 * The pace is the share used over the share of the week gone, counting at least a day gone. At
 * that pace the allowance either lasts to the reset, or runs out on a day this names.
 *
 * @param week The week.
 * @param extra The extra credits, which take over once the allowance is spent.
 * @param now The time now, in milliseconds since the epoch.
 * @param options The locale and time zone; the person's own where left out.
 * @returns The sentence.
 */
export function paceText(week: UsageWeek, extra: number, now: number, options: TimeOptions = {}): string {
  const percent = shownPercent(week.percent);
  if (percent >= 100) {
    return Math.floor(extra) > 0
      ? 'This week’s allowance is used up. Your extra credits cover you until it resets.'
      : 'This week’s allowance is used up. It comes back when it resets.';
  }
  if (percent === 0) {
    return 'You haven’t used this week’s allowance yet.';
  }
  const start = Date.parse(week.starts_at);
  const end = Date.parse(week.resets_at);
  const gone = Math.max(weekPlace(week, now).gone, Math.min(1, DAY_MS / Math.max(1, end - start)));
  if (percent / gone <= 100) {
    return 'At this pace, your allowance lasts until it resets.';
  }
  const runsOut = start + ((end - start) * gone * 100) / percent;
  const day = dayName(runsOut, now, options);
  const when = day === 'today' || day === 'tomorrow' ? day : `on ${day}`;
  return `At this pace, it runs out ${when}, before it resets.`;
}
