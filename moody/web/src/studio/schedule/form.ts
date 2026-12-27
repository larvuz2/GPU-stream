/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the form of a scheduled task holds, the request it makes of it, and the sentence that says it
 * back, pure so that they are checked under Node (`form.test.ts`).
 *
 * A one-off's time is a moment: one of the quick ones ("In 1 hour", "Tonight" at 20:00, "Tomorrow
 * morning" at 09:00) or a date and time picked, read in the task's zone. A repeat is the rule, and
 * "Weekdays" is a weekly rule of Monday to Friday. A new task sends everything; a change sends only
 * what differs from the task as it was, so changing a title does not ask again for what was
 * approved. A rule that varies its minute keeps doing so through a change, which the form has no
 * control for, and no exact next run is said of it.
 * @module
 */
import { WEEK_DAYS, type Repeats, type Task, type TaskFields, type WeekDay } from '../../lib/api';
import { instantOf, isWeekdays, nextAfter, repeatWords, wallAt, whenWords, zoneWords, type Wall } from './when';

/** The longest instructions a task takes. */
export const MAX_INSTRUCTIONS = 4000;
/** The longest title a task takes. */
export const MAX_TITLE = 80;

/** The quick choices of when a one-off runs; `pick` takes the date and time given. */
export const WHENS = ['hour', 'tonight', 'morning', 'pick'] as const;
/** A choice of when. */
export type When = (typeof WHENS)[number];

/** The choices of how often. */
export const OFTEN = ['once', 'hourly', 'daily', 'weekdays', 'weekly', 'monthly'] as const;
/** A choice of how often. */
export type Often = (typeof OFTEN)[number];

/** What the form holds. */
export interface Form {
  /** The title, shown only for a task being changed. */
  title: string;
  /** What Moody should do. */
  instructions: string;
  /** How often. */
  often: Often;
  /** When, for a one-off. */
  when: When;
  /** The date picked, `YYYY-MM-DD`. */
  date: string;
  /** The time, `HH:MM`, picked or repeated at. */
  time: string;
  /** Hours between runs of an hourly task. */
  interval: number;
  /** The days of a weekly task. */
  days: WeekDay[];
  /** The day of a monthly task. */
  monthDay: number;
  /** How many minutes after its slot a repeat's run may start, or `null` for one that starts on it. */
  varyMinutes: number | null;
  /** The socials it may post to. */
  mayPost: string[];
  /** Whether it may make video unasked. */
  mayMakeVideo: boolean;
  /** The task's time zone. */
  zone: string;
}

/** @returns A wall date as a date field holds it. */
function dateField(wall: Wall): string {
  return `${String(wall.year)}-${String(wall.month).padStart(2, '0')}-${String(wall.day).padStart(2, '0')}`;
}

/** @returns A wall time as a time field holds it. */
function timeField(wall: Wall): string {
  return `${String(wall.hour).padStart(2, '0')}:${String(wall.minute).padStart(2, '0')}`;
}

/**
 * The form of a new task.
 *
 * @param zone The browser's time zone.
 * @param now The moment it is now.
 * @returns A one-off in an hour, with tomorrow at nine ready to pick.
 */
export function newForm(zone: string, now: number): Form {
  const today = wallAt(now, zone);
  const tomorrow = wallAt(instantOf({ ...today, day: today.day + 1, hour: 9, minute: 0 }, zone), zone);
  return {
    title: '',
    instructions: '',
    often: 'once',
    when: 'hour',
    date: dateField(tomorrow),
    time: '09:00',
    interval: 2,
    days: ['mon'],
    monthDay: 1,
    varyMinutes: null,
    mayPost: [],
    mayMakeVideo: false,
    zone,
  };
}

/**
 * The form of a task being changed.
 *
 * @param task The task.
 * @param now The moment it is now.
 * @returns What it holds.
 */
export function formOf(task: Task, now: number): Form {
  const form = newForm(task.timezone, now);
  const base: Form = {
    ...form,
    title: task.title,
    instructions: task.instructions,
    mayPost: task.may_post.map((social) => social.id),
    mayMakeVideo: task.may_make_video,
  };
  const { repeats } = task;
  if (repeats === null) {
    if (task.next_run_at === null) {
      return base;
    }
    const wall = wallAt(Date.parse(task.next_run_at), task.timezone);
    return { ...base, when: 'pick', date: dateField(wall), time: timeField(wall) };
  }
  const ruled: Form = { ...base, varyMinutes: repeats.vary_minutes ?? null };
  switch (repeats.every) {
    case 'hour':
      return { ...ruled, often: 'hourly', interval: repeats.interval };
    case 'day':
      return { ...ruled, often: 'daily', time: repeats.at };
    case 'week':
      return { ...ruled, often: isWeekdays(repeats.days) ? 'weekdays' : 'weekly', days: repeats.days, time: repeats.at };
    case 'month':
      return { ...ruled, often: 'monthly', monthDay: repeats.day, time: repeats.at };
  }
}

/**
 * The rule the form makes.
 *
 * @param form The form.
 * @returns The rule, or `null` for a one-off.
 */
export function repeatsOf(form: Form): Repeats | null {
  const vary = form.varyMinutes === null ? {} : { vary_minutes: form.varyMinutes };
  switch (form.often) {
    case 'once':
      return null;
    case 'hourly':
      return { every: 'hour', interval: form.interval, ...vary };
    case 'daily':
      return { every: 'day', at: form.time, ...vary };
    case 'weekdays':
      return { every: 'week', days: WEEK_DAYS.slice(0, 5), at: form.time, ...vary };
    case 'weekly':
      return { every: 'week', days: WEEK_DAYS.filter((day) => form.days.includes(day)), at: form.time, ...vary };
    case 'monthly':
      return { every: 'month', day: form.monthDay, at: form.time, ...vary };
  }
}

/**
 * The moment a one-off runs.
 *
 * @param form The form.
 * @param now The moment it is now.
 * @returns The moment in milliseconds, or `null` where the date or time is not filled in.
 */
export function runAt(form: Form, now: number): number | null {
  const today = wallAt(now, form.zone);
  switch (form.when) {
    case 'hour':
      return now + 3_600_000;
    case 'tonight':
      return instantOf({ ...today, hour: 20, minute: 0 }, form.zone);
    case 'morning':
      return instantOf({ ...today, day: today.day + 1, hour: 9, minute: 0 }, form.zone);
    case 'pick': {
      const date = /^(\d{4})-(\d{2})-(\d{2})$/.exec(form.date);
      const time = /^(\d{2}):(\d{2})$/.exec(form.time);
      if (date === null || time === null) {
        return null;
      }
      const wall = {
        year: Number(date[1]),
        month: Number(date[2]),
        day: Number(date[3]),
        hour: Number(time[1]),
        minute: Number(time[2]),
      };
      return instantOf(wall, form.zone);
    }
  }
}

/**
 * Why the form cannot be saved.
 *
 * @param form The form.
 * @param now The moment it is now.
 * @returns A sentence, or `null` where it can.
 */
export function blockedBy(form: Form, now: number): string | null {
  if (form.instructions.trim() === '') {
    return 'Say what Moody should do.';
  }
  if (form.often === 'once') {
    const at = runAt(form, now);
    if (at === null) {
      return 'Pick a date and a time.';
    }
    return at <= now ? 'That time has passed.' : null;
  }
  if (form.often === 'hourly') {
    return Number.isInteger(form.interval) && form.interval >= 1 && form.interval <= 24
      ? null
      : 'Repeat every 1 to 24 hours.';
  }
  if (!/^\d{2}:\d{2}$/.test(form.time)) {
    return 'Pick a time.';
  }
  if (form.often === 'weekly' && form.days.length === 0) {
    return 'Pick a day.';
  }
  if (form.often === 'monthly' && !(Number.isInteger(form.monthDay) && form.monthDay >= 1 && form.monthDay <= 31)) {
    return 'Pick a day of the month, 1 to 31.';
  }
  return null;
}

/**
 * The sentence that says the form back, such as "Runs every Monday at 09:00, São Paulo time. Next:
 * Mon 4 Jan at 09:00." A rule that varies its minute gets no "Next", since its moment is drawn by
 * the control plane.
 *
 * @param form The form.
 * @param now The moment it is now.
 * @returns The sentence, or `null` while the time is not filled in.
 */
export function sentence(form: Form, now: number): string | null {
  const repeats = repeatsOf(form);
  const zone = zoneWords(form.zone);
  if (repeats === null) {
    const at = runAt(form, now);
    return at === null || at <= now ? null : `Runs once, ${whenWords(at, now, form.zone)}, ${zone}.`;
  }
  if (blockedBy({ ...form, instructions: 'x' }, now) !== null) {
    return null;
  }
  const next = nextAfter(repeats, form.zone, now);
  if (next === null) {
    return `Runs ${repeatWords(repeats)}.`;
  }
  if (repeats.vary_minutes !== undefined) {
    return `Runs ${repeatWords(repeats)}, ${zone}.`;
  }
  return `Runs ${repeatWords(repeats)}, ${zone}. Next: ${whenWords(next, now, form.zone)}.`;
}

/** @returns Whether two lists hold the same entries, in any order. */
function sameSet(one: readonly string[], other: readonly string[]): boolean {
  return one.length === other.length && one.every((entry) => other.includes(entry));
}

/**
 * The request that makes a task from the form.
 *
 * @param form A form that {@link blockedBy} lets through.
 * @param now The moment it is now.
 * @returns The fields.
 */
export function createBody(form: Form, now: number): TaskFields {
  const repeats = repeatsOf(form);
  const at = repeats === null ? runAt(form, now) : null;
  return {
    instructions: form.instructions.trim(),
    ...(form.title.trim() === '' ? {} : { title: form.title.trim() }),
    ...(repeats === null ? { run_at: new Date(at ?? now).toISOString() } : { repeats }),
    timezone: form.zone,
    may_post: form.mayPost,
    may_make_video: form.mayMakeVideo,
  };
}

/**
 * The request that changes a task to what the form holds.
 *
 * @param task The task as it was.
 * @param form A form that {@link blockedBy} lets through.
 * @param now The moment it is now.
 * @returns Only the fields that differ.
 */
export function changeBody(task: Task, form: Form, now: number): TaskFields {
  const before = formOf(task, now);
  const repeats = repeatsOf(form);
  const timing = (one: Form): string =>
    JSON.stringify(one.often === 'once' ? [one.when, one.date, one.time] : repeatsOf(one));
  const retimed = timing(form) !== timing(before);
  const at = retimed && repeats === null ? runAt(form, now) : null;
  return {
    ...(form.title.trim() === task.title || form.title.trim() === '' ? {} : { title: form.title.trim() }),
    ...(form.instructions.trim() === task.instructions ? {} : { instructions: form.instructions.trim() }),
    ...(retimed
      ? repeats === null
        ? { repeats: null, run_at: new Date(at ?? now).toISOString(), timezone: form.zone }
        : { repeats, timezone: form.zone }
      : {}),
    ...(sameSet(form.mayPost, before.mayPost) ? {} : { may_post: form.mayPost }),
    ...(form.mayMakeVideo === task.may_make_video ? {} : { may_make_video: form.mayMakeVideo }),
  };
}
