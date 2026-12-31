/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The words and the clock arithmetic of scheduled tasks, pure so that they are checked under Node
 * (`when.test.ts`).
 *
 * A time is said as the person looking at it keeps time: "due now", "in 5 minutes", "in 2 hours",
 * then "today at 18:00", "tomorrow at 09:00", and "Mon 4 Jan at 09:00". A task's `at` is a wall
 * clock time in the task's own time zone, so what is said of the task's rule ("every Monday at
 * 09:00") is in that zone, named by its city, while a moment is said in the viewer's zone. A wall
 * clock time a change of clocks skips becomes the next one there is, and one it repeats is the
 * first, as the control plane runs them. Every clock is written in 24 hours and every word in
 * English, whatever the browser's locale.
 * @module
 */
import type { Repeats, WeekDay } from '../../lib/api';

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;
/** How far off a moment is still said as a count of hours. */
const HOURS_SAID = 6 * HOUR;

const DAY_NAMES: Readonly<Record<WeekDay, string>> = {
  mon: 'Monday',
  tue: 'Tuesday',
  wed: 'Wednesday',
  thu: 'Thursday',
  fri: 'Friday',
  sat: 'Saturday',
  sun: 'Sunday',
};
/** The days in the order `Date.getUTCDay` numbers them. */
const BY_NUMBER: readonly WeekDay[] = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
/** Cities whose zone identifier drops the marks their name is written with. */
const CITIES: Readonly<Record<string, string>> = {
  Sao_Paulo: 'São Paulo',
  Bogota: 'Bogotá',
  Zurich: 'Zürich',
  Montreal: 'Montréal',
};

/** A date and a time as a clock on a wall shows them. */
export interface Wall {
  year: number;
  /** 1 to 12. */
  month: number;
  day: number;
  hour: number;
  minute: number;
}

/**
 * The browser's time zone.
 *
 * @returns Its IANA name.
 */
export function ownZone(): string {
  return new Intl.DateTimeFormat().resolvedOptions().timeZone;
}

/** One formatter a zone, since building one costs more than reading it. */
const readers = new Map<string, Intl.DateTimeFormat>();

/**
 * What a zone's clocks show at a moment.
 *
 * @param at The moment, in milliseconds.
 * @param zone An IANA time zone.
 * @returns The date and time there.
 */
export function wallAt(at: number, zone: string): Wall {
  let reader = readers.get(zone);
  if (reader === undefined) {
    reader = new Intl.DateTimeFormat('en-US', {
      timeZone: zone,
      hourCycle: 'h23',
      year: 'numeric',
      month: 'numeric',
      day: 'numeric',
      hour: 'numeric',
      minute: 'numeric',
    });
    readers.set(zone, reader);
  }
  const parts = new Map(reader.formatToParts(at).map((part) => [part.type, Number(part.value)]));
  return {
    year: parts.get('year') ?? 0,
    month: parts.get('month') ?? 1,
    day: parts.get('day') ?? 1,
    hour: parts.get('hour') ?? 0,
    minute: parts.get('minute') ?? 0,
  };
}

/**
 * A wall clock time read as if it were in UTC, which orders wall times and counts the days between.
 *
 * @param wall The wall time.
 * @returns Milliseconds.
 */
function flat(wall: Wall): number {
  return Date.UTC(wall.year, wall.month - 1, wall.day, wall.hour, wall.minute);
}

/**
 * The moment a zone's clocks show a date and time.
 *
 * @param wall The date and time there; a day or hour past its month or day rolls over.
 * @param zone An IANA time zone.
 * @returns The first moment they show it, or, for a time they skip, the moment as long after the
 *   change as the time is after the start of what was skipped, in milliseconds.
 */
export function instantOf(wall: Wall, zone: string): number {
  const wanted = flat(wall);
  // The offsets a day before and a day after bracket any change of clocks near the wanted time.
  const offsets = [wanted - DAY, wanted + DAY].map((probe) => flat(wallAt(probe, zone)) - probe);
  const moments = offsets.map((offset) => wanted - offset);
  const shown = moments.filter((moment) => flat(wallAt(moment, zone)) === wanted);
  return shown.length > 0 ? Math.min(...shown) : Math.max(...moments);
}

/** @returns A number written with at least two digits. */
function two(value: number): string {
  return String(value).padStart(2, '0');
}

/**
 * A wall time's clock.
 *
 * @param wall The wall time.
 * @returns `HH:MM`.
 */
export function clock(wall: Wall): string {
  return `${two(wall.hour)}:${two(wall.minute)}`;
}

/** @returns The day of the week a wall time falls on. */
export function weekDay(wall: Wall): WeekDay {
  return BY_NUMBER[new Date(flat(wall)).getUTCDay()] ?? 'mon';
}

/** @returns How many days after `from`'s date `to`'s date is. */
function daysBetween(from: Wall, to: Wall): number {
  return Math.round((flat({ ...to, hour: 0, minute: 0 }) - flat({ ...from, hour: 0, minute: 0 })) / DAY);
}

/**
 * A date said in full, such as "Mon 4 Jan", with the year where it is most of a year off or more.
 *
 * @param wall The date.
 * @param now The date it is now, in the same zone.
 * @returns The words.
 */
function dateWords(wall: Wall, now: Wall): string {
  const words = `${DAY_NAMES[weekDay(wall)].slice(0, 3)} ${String(wall.day)} ${(MONTHS[wall.month - 1] ?? '').slice(0, 3)}`;
  return Math.abs(daysBetween(now, wall)) > 300 ? `${words} ${String(wall.year)}` : words;
}

/**
 * The day of a moment as it is grouped under: "Today", "Yesterday", "Tomorrow", else its date.
 *
 * @param at The moment, in milliseconds.
 * @param now The moment it is now.
 * @param zone The viewer's time zone.
 * @returns The words.
 */
export function dayWords(at: number, now: number, zone: string): string {
  const wall = wallAt(at, zone);
  const today = wallAt(now, zone);
  const days = daysBetween(today, wall);
  if (days === 0) {
    return 'Today';
  }
  if (days === -1 || days === 1) {
    return days === 1 ? 'Tomorrow' : 'Yesterday';
  }
  return dateWords(wall, today);
}

/**
 * A moment by its day and clock, however near it is, such as a run in a history or in a series'
 * list: "today 09:00", "yesterday 09:00", "Mon 4 Jan 09:00", and in a sentence "today at 09:00".
 *
 * @param at The moment, in milliseconds.
 * @param now The moment it is now.
 * @param zone The viewer's time zone.
 * @param sentence Whether to say "at" before the clock, as a sentence does.
 * @returns The words.
 */
export function datedWords(at: number, now: number, zone: string, sentence = false): string {
  const day = dayWords(at, now, zone);
  const said = day === 'Today' || day === 'Yesterday' ? day.toLowerCase() : day;
  return `${said}${sentence ? ' at' : ''} ${clock(wallAt(at, zone))}`;
}

/**
 * When a moment is, from now.
 *
 * @param at The moment, in milliseconds.
 * @param now The moment it is now.
 * @param zone The viewer's time zone.
 * @param brief Whether to leave out "at", as a narrow row does.
 * @returns "due now" for one that has come within the last day; "in 5 minutes"; "in 2 hours"; "today
 *   at 18:00"; "tomorrow at 09:00"; "yesterday at 09:00"; else "Mon 4 Jan at 09:00".
 */
export function whenWords(at: number, now: number, zone: string, brief = false): string {
  const ahead = at - now;
  if (ahead <= 30_000 && ahead > -HOUR) {
    return 'due now';
  }
  if (ahead > 0 && ahead < HOUR) {
    const minutes = Math.min(59, Math.max(1, Math.round(ahead / MINUTE)));
    return `in ${String(minutes)} ${minutes === 1 ? 'minute' : 'minutes'}`;
  }
  if (ahead > 0 && ahead <= HOURS_SAID) {
    const hours = Math.round(ahead / HOUR);
    return `in ${String(hours)} ${hours === 1 ? 'hour' : 'hours'}`;
  }
  const wall = wallAt(at, zone);
  const day = dayWords(at, now, zone);
  const said = day === 'Today' || day === 'Tomorrow' || day === 'Yesterday' ? day.toLowerCase() : day;
  return `${said}${brief ? '' : ' at'} ${clock(wall)}`;
}

/**
 * How far off the next run is, as short as a panel's header takes: "in 5m", "in 2h", "tomorrow",
 * "Mon", "4 Jan".
 *
 * @param at The moment, in milliseconds.
 * @param now The moment it is now.
 * @param zone The viewer's time zone.
 * @returns The words.
 */
export function soonWords(at: number, now: number, zone: string): string {
  const ahead = at - now;
  if (ahead <= 30_000) {
    return 'now';
  }
  if (ahead < HOUR) {
    return `in ${String(Math.min(59, Math.max(1, Math.round(ahead / MINUTE))))}m`;
  }
  if (ahead < DAY) {
    return `in ${String(Math.round(ahead / HOUR))}h`;
  }
  const wall = wallAt(at, zone);
  const days = daysBetween(wallAt(now, zone), wall);
  if (days <= 1) {
    return 'tomorrow';
  }
  return days < 7 ? DAY_NAMES[weekDay(wall)].slice(0, 3) : `${String(wall.day)} ${(MONTHS[wall.month - 1] ?? '').slice(0, 3)}`;
}

/**
 * A zone by its city, as "São Paulo time".
 *
 * @param zone An IANA time zone.
 * @returns The words; "UTC" for UTC.
 */
export function zoneWords(zone: string): string {
  const city = zone.slice(zone.lastIndexOf('/') + 1);
  if (city === 'UTC' || zone.startsWith('Etc/')) {
    return city;
  }
  return `${CITIES[city] ?? city.replaceAll('_', ' ')} time`;
}

/**
 * A moment in full in a task's zone, with the viewer's own clock where theirs differs, such as
 * "Monday 4 January at 09:00, São Paulo time (13:00 your time)".
 *
 * @param at The moment, in milliseconds.
 * @param now The moment it is now.
 * @param zone The task's time zone.
 * @param viewer The viewer's time zone.
 * @returns The words.
 */
export function fullWords(at: number, now: number, zone: string, viewer: string): string {
  const wall = wallAt(at, zone);
  const year = wall.year === wallAt(now, zone).year ? '' : ` ${String(wall.year)}`;
  const said = `${DAY_NAMES[weekDay(wall)]} ${String(wall.day)} ${MONTHS[wall.month - 1] ?? ''}${year} at ${clock(wall)}, ${zoneWords(zone)}`;
  const theirs = wallAt(at, viewer);
  if (flat(theirs) === flat(wall)) {
    return said;
  }
  const otherDay = daysBetween(wall, theirs);
  const day = otherDay === 0 ? '' : `${DAY_NAMES[weekDay(theirs)].slice(0, 3)} `;
  return `${said} (${day}${clock(theirs)} your time)`;
}

/** @returns A list in words, with the serial comma. */
function listed(words: readonly string[]): string {
  if (words.length < 3) {
    return words.join(' and ');
  }
  return `${words.slice(0, -1).join(', ')}, and ${words.at(-1) ?? ''}`;
}

/** @returns A day of a month as it is said, such as "1st". */
function ordinal(day: number): string {
  const teen = day % 100 >= 11 && day % 100 <= 13;
  const suffix = teen ? 'th' : (['th', 'st', 'nd', 'rd'][day % 10] ?? 'th');
  return `${String(day)}${suffix}`;
}

/**
 * Whether a weekly rule is the weekdays.
 *
 * @param days Its days.
 * @returns `true` for Monday to Friday exactly.
 */
export function isWeekdays(days: readonly WeekDay[]): boolean {
  return days.length === 5 && !days.includes('sat') && !days.includes('sun');
}

/**
 * A rule's slots in words.
 *
 * @param repeats The rule.
 * @returns The words.
 */
function slotWords(repeats: Repeats): string {
  switch (repeats.every) {
    case 'hour':
      return repeats.interval === 1 ? 'every hour' : `every ${String(repeats.interval)} hours`;
    case 'day':
      return `every day at ${repeats.at}`;
    case 'week': {
      if (isWeekdays(repeats.days)) {
        return `every weekday at ${repeats.at}`;
      }
      return `every ${listed(repeats.days.map((day) => DAY_NAMES[day]))} at ${repeats.at}`;
    }
    case 'month':
      return `on the ${ordinal(repeats.day)} of every month at ${repeats.at}`;
  }
}

/**
 * A rule in words, such as "every Monday and Thursday at 09:00", with how far its runs stray from
 * their slots where they do: "every hour, at a different minute each time", "every day at 09:00, up
 * to 30 minutes later".
 *
 * @param repeats The rule.
 * @returns The words, after "Runs".
 */
export function repeatWords(repeats: Repeats): string {
  const slots = slotWords(repeats);
  const vary = repeats.vary_minutes;
  if (vary === undefined) {
    return slots;
  }
  return repeats.every === 'hour'
    ? `${slots}, at a different minute each time`
    : `${slots}, up to ${String(vary)} ${vary === 1 ? 'minute' : 'minutes'} later`;
}

/**
 * The next moment a rule runs after now, for a rule with a wall clock time.
 *
 * @param repeats The rule; an hourly one has no time the page can know, so it gives `null`.
 * @param zone The rule's time zone.
 * @param now The moment it is now.
 * @returns The moment in milliseconds, or `null`. For a rule that varies its minute it is the slot.
 */
export function nextAfter(repeats: Repeats, zone: string, now: number): number | null {
  if (repeats.every === 'hour') {
    return null;
  }
  const [hour = 0, minute = 0] = repeats.at.split(':').map(Number);
  const today = wallAt(now, zone);
  for (let ahead = 0; ahead <= 62; ahead += 1) {
    const date = new Date(Date.UTC(today.year, today.month - 1, today.day + ahead));
    const wall = { year: date.getUTCFullYear(), month: date.getUTCMonth() + 1, day: date.getUTCDate(), hour, minute };
    const last = new Date(Date.UTC(wall.year, wall.month, 0)).getUTCDate();
    const runs =
      repeats.every === 'day' ||
      (repeats.every === 'week' && repeats.days.includes(weekDay(wall))) ||
      (repeats.every === 'month' && wall.day === Math.min(repeats.day, last));
    const at = instantOf(wall, zone);
    if (runs && at > now) {
      return at;
    }
  }
  return null;
}
