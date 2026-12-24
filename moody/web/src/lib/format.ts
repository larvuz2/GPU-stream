/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the pages write money, credits, tokens, durations, dates, a promotion, a catalog name inside
 * a sentence, a library tag, and a library entry's details.
 * @module
 */
import { isRecord } from './narrow';
import type { OfferPromotion, Offers } from './offers';

const dollars = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });
const wholeDollars = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });
const fineDollars = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  minimumFractionDigits: 2,
  maximumFractionDigits: 3,
});
const count = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 });
const compact = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 });
const windowSize = new Intl.NumberFormat('en-US', { maximumFractionDigits: 2 });
const percent = new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 0 });
const dateTime = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
const date = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
const monthDay = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' });

/**
 * Writes an amount of US dollars, without cents when there are none.
 *
 * @param amount The amount.
 * @returns Text such as `$1.80` or `$10`.
 */
export function usd(amount: number): string {
  return Number.isInteger(amount) ? wholeDollars.format(amount) : dollars.format(amount);
}

/**
 * Writes an amount given in US cents, the unit every price of the offers comes in, without cents
 * when there are none.
 *
 * @param cents The amount, in whole cents.
 * @returns Text such as `$100`, `$48.50`, or `$9.60`.
 */
export function centsUsd(cents: number): string {
  return cents % 100 === 0 ? wholeDollars.format(cents / 100) : dollars.format(cents / 100);
}

/** How a price's interval is written after it: "/month" or "/year". */
const PER_INTERVAL: Readonly<Record<'month' | 'year', string>> = { month: '/month', year: '/year' };

/**
 * Writes a price an interval, as it reads after "then" or under a card.
 *
 * @param cents The price, in whole cents.
 * @param interval Whether it is charged each month or each year; a month where left out.
 * @returns Text such as `$100/month` or `$600/year`.
 */
export function perMonthText(cents: number, interval: 'month' | 'year' = 'month'): string {
  return `${centsUsd(cents)}${PER_INTERVAL[interval]}`;
}

/** A span of time split as a countdown shows it. */
export interface CountdownParts {
  /** Whole days. */
  days: number;
  /** Hours after the days, 0 to 23. */
  hours: number;
  /** Minutes after the hours, 0 to 59. */
  minutes: number;
  /** Seconds after the minutes, 0 to 59. */
  seconds: number;
}

/**
 * Splits a span into the days, hours, minutes, and seconds a countdown shows, rounding down to the
 * second so it reads zero only once the span is over.
 *
 * @param milliseconds The span; a negative one reads as zero.
 * @returns The parts.
 */
export function countdownParts(milliseconds: number): CountdownParts {
  const total = Math.max(0, Math.floor(milliseconds / 1000));
  return {
    days: Math.floor(total / 86_400),
    hours: Math.floor((total % 86_400) / 3600),
    minutes: Math.floor((total % 3600) / 60),
    seconds: total % 60,
  };
}

const andList = new Intl.ListFormat('en-US', { style: 'long', type: 'conjunction' });

/**
 * Writes a list as a sentence names it, with the serial comma.
 *
 * @param items The items, in order.
 * @returns Text such as `Plus and Ultra` or `Lite, Plus, and Ultra`.
 */
export function listText(items: readonly string[]): string {
  return andList.format(items);
}

/**
 * Words how long a promotion's discount lasts, as one price carries it.
 *
 * @param promotion The promotion on a price.
 * @returns Text such as `the first 3 months of monthly billing`.
 */
function promotionSpan(promotion: OfferPromotion): string {
  return promotion.applies === 'first_year' || promotion.months === null
    ? 'the first year of annual billing'
    : `the first ${promotion.months === 1 ? 'month' : `${promotion.months} months`} of monthly billing`;
}

/**
 * Puts together the sentence under a promotion banner's headline from the promotion as the plans
 * carry it.
 *
 * A percent off is worded once for what it discounts and names the plans it is on; a promotion that
 * sets prices names each plan with its promotional price, which the promotion carries whether or
 * not the caller may have it, so an account it is refused to still reads what it offers.
 *
 * @param offers The offers.
 * @param id The promotion's id, the banner's `promotion`.
 * @returns The sentence, such as `Lite $20/month, Plus $100/month, and Ultra $200/month for the
 *   first 3 months of monthly billing, for new subscribers.`, and whether the caller's account is
 *   refused the promotion.
 */
export function promotionSentence(offers: Offers, id: string): { sentence: string; refused: boolean } {
  const carried = offers.plans.flatMap((plan) =>
    [plan.prices.month, plan.prices.year].flatMap((price) =>
      price?.promotion?.id === id ? [{ plan: plan.name, cents: price.promotion.prices?.[plan.id], promotion: price.promotion }] : [],
    ),
  );
  const percents = carried.flatMap(({ promotion }) =>
    promotion.percent_off === null ? [] : [`${promotion.percent_off}% off ${promotionSpan(promotion)}`],
  );
  const priced = carried.flatMap(({ plan, cents }) => (cents === undefined ? [] : [`${plan} ${perMonthText(cents)}`]));
  const pricedSpans = carried.flatMap(({ cents, promotion }) => (cents === undefined ? [] : [promotionSpan(promotion)]));
  const discounts = [
    ...new Set(percents),
    ...(priced.length === 0 ? [] : [`${listText([...new Set(priced)])} for ${listText([...new Set(pricedSpans)])}`]),
  ];
  const plans = [...new Set(carried.map((entry) => entry.plan))];
  const everyPlan = plans.length === offers.plans.length;
  const newOnly = carried.some((entry) => entry.promotion.new_subscribers_only);
  const refused = carried.some((entry) => entry.promotion.eligible === false);
  const opening = discounts.length === 0 ? 'A limited-time price' : listText(discounts);
  const parts = [
    opening.charAt(0).toUpperCase() + opening.slice(1),
    priced.length > 0 ? '' : everyPlan ? ' on every plan' : plans.length > 0 ? ` on ${listText(plans)}` : '',
    newOnly ? ', for new subscribers.' : '.',
  ];
  return { sentence: parts.join(''), refused };
}

/**
 * Writes a number of whole things with the thing's name, singular for one.
 *
 * @param amount How many, written with thousands separators.
 * @param one The name of one.
 * @param many The name of several; the name of one with an `s` where left out.
 * @returns Text such as `1 month`, `3 months`, or `1,900 images`.
 */
export function countOf(amount: number, one: string, many = `${one}s`): string {
  return `${count.format(amount)} ${amount === 1 ? one : many}`;
}

/**
 * Writes an amount in a perk's unit.
 *
 * @param amount How many.
 * @param unit The perk's unit (`OfferPerk.unit`).
 * @returns Text such as `200 images` or `600 seconds`.
 */
export function unitText(amount: number, unit: 'image' | 'second'): string {
  return countOf(amount, unit);
}

/**
 * Writes a catalog name, such as a format, as it reads inside a sentence: its first letter lowered
 * where its first word is an ordinary one, so "Concept art" is "concept art". A name that opens on a
 * proper name or is written in title case stays as written: "3D object", "Three.js game",
 * "Unreal Engine game", "Music Videos".
 *
 * @param name The name, as the catalog writes it.
 * @returns The name for the middle of a sentence.
 */
export function midSentence(name: string): string {
  return /^[A-Z][a-z]*( [a-z0-9]|$)/.test(name) ? name.charAt(0).toLowerCase() + name.slice(1) : name;
}

/**
 * Writes a library tag as the page shows it: one `@` and the name.
 *
 * The control plane stores a tag with its `@` (`@mara`, `normal_tag` in `moody/control/service.py`),
 * while the prose the agent writes, the tags a person types, and the landing page's own examples
 * name one with or without it, so every tag the page shows is written here and never by putting an
 * `@` in front of whatever was given, which doubled it on every stored tag.
 *
 * @param tag The tag, with its `@` or without.
 * @returns Text such as `@mara`.
 */
export function tagText(tag: string): string {
  return `@${tag.replace(/^@+/, '')}`;
}

/**
 * Writes a price that is compared with others, always to the cent so a column of them lines up.
 *
 * @param amount The amount in US dollars.
 * @returns Text such as `$3.00`.
 */
export function price(amount: number): string {
  return dollars.format(amount);
}

/**
 * Writes a number of credits as a whole number with thousands separators.
 *
 * A balance is kept to a thousandth of a credit so small charges are exact, but a page only ever
 * shows whole credits, and rounds down: a balance never reads as more than can be spent.
 *
 * @param credits The number of credits, which may be fractional.
 * @returns Text such as `2,750` (for `2750.9` too).
 */
export function creditCount(credits: number): string {
  return count.format(Math.floor(credits));
}

/**
 * Writes what something was charged, in whole credits.
 *
 * A charge is exact to a thousandth of a credit. Small print rounds it to the nearest credit, and
 * says a charge under one credit is that rather than nothing.
 *
 * @param credits The credits charged, which may be fractional.
 * @returns Text such as `52 credits`, `1 credit`, or `under 1 credit`.
 */
export function chargeText(credits: number): string {
  if (credits > 0 && credits < 1) {
    return 'under 1 credit';
  }
  const whole = Math.round(credits);
  return `${count.format(whole)} ${whole === 1 ? 'credit' : 'credits'}`;
}

/**
 * Writes a number of tokens as briefly as a line of small print allows.
 *
 * @param tokens The number of tokens.
 * @returns Text such as `940`, `6.1K`, or `1.2M`.
 */
export function tokenCount(tokens: number): string {
  return compact.format(tokens);
}

/**
 * Writes what a million tokens cost, to the cent, or to a tenth of one where the price is under a
 * dollar, since that is where models differ.
 *
 * @param amount The price in US dollars.
 * @returns Text such as `$15.00`, `$0.57`, or `$0.051`, and `Free` for nothing.
 */
export function tokenPrice(amount: number): string {
  if (amount === 0) {
    return 'Free';
  }
  return amount < 1 ? fineDollars.format(amount) : dollars.format(amount);
}

/**
 * Writes how many tokens a model reads at once, as its maker names it.
 *
 * A window is a round number of thousands (400,000 tokens is "400K") or a power of two that its
 * maker calls by the round number it is close to (262,144 tokens is "256K", 1,048,576 is "1M"),
 * so a size that is no whole number of thousands but a whole number of 1,024s is written in
 * those, and any other in thousands.
 *
 * @param tokens The window, in tokens.
 * @returns Text such as `256K`, `1M`, or `1.05M`.
 */
export function contextText(tokens: number): string {
  const binary = tokens % 1000 !== 0 && tokens % 1024 === 0;
  const thousand = binary ? 1024 : 1000;
  const millions = tokens / thousand / thousand;
  if (millions >= 1) {
    return `${windowSize.format(millions)}M`;
  }
  return `${windowSize.format(Math.round(tokens / thousand))}K`;
}

/** The units a size on disk is written in, each a thousand of the one before. */
const SIZE_UNITS = ['bytes', 'KB', 'MB', 'GB', 'TB'] as const;

/**
 * Writes a size on disk in the largest unit it reaches, as a file manager would.
 *
 * @param bytes The size in bytes.
 * @returns Text such as `2.4 GB` or `512 bytes`.
 */
export function sizeText(bytes: number): string {
  let value = bytes;
  let unit = 0;
  while (value >= 1000 && unit < SIZE_UNITS.length - 1) {
    value /= 1000;
    unit += 1;
  }
  return `${count.format(value)} ${SIZE_UNITS[unit] ?? 'bytes'}`;
}

/**
 * Writes a fraction as a whole percentage.
 *
 * @param fraction The fraction, `0.1` for ten percent.
 * @returns Text such as `10%`.
 */
export function percentage(fraction: number): string {
  return percent.format(fraction);
}

/**
 * Writes a span of minutes the way a person would say it.
 *
 * @param minutes Whole minutes.
 * @returns Text such as `45 min`, `1 hr`, or `2 hr 30 min`.
 */
export function minutesText(minutes: number): string {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (hours === 0) {
    return `${rest} min`;
  }
  return rest === 0 ? `${hours} hr` : `${hours} hr ${rest} min`;
}

/**
 * Writes an elapsed time as a running clock.
 *
 * @param milliseconds The elapsed time; a negative one reads as zero.
 * @returns Text such as `4:07` or `1:02:33`.
 */
export function clock(milliseconds: number): string {
  const seconds = Math.max(0, Math.floor(milliseconds / 1000));
  const pad = (value: number): string => String(value).padStart(2, '0');
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  return hours > 0 ? `${hours}:${pad(minutes)}:${pad(seconds % 60)}` : `${minutes}:${pad(seconds % 60)}`;
}

/**
 * Writes how long a clip lasts, as short as a mark on its picture has room for.
 *
 * @param seconds The length.
 * @returns Whole seconds under a minute, such as `6 s`, and a clock from there, such as `1:55`.
 */
export function clipLength(seconds: number): string {
  const whole = Math.max(1, Math.round(seconds));
  return whole < 60 ? `${whole} s` : clock(whole * 1000);
}

/**
 * Parses a timestamp of the control plane.
 *
 * @param iso An ISO 8601 timestamp, or `null`.
 * @returns Milliseconds since the epoch, or `null` for a missing or unreadable timestamp.
 */
export function timestamp(iso: string | null): number | null {
  if (iso === null) {
    return null;
  }
  const parsed = Date.parse(iso);
  return Number.isNaN(parsed) ? null : parsed;
}

/**
 * Writes a timestamp as a short date and time in the reader's time zone.
 *
 * @param iso An ISO 8601 timestamp, or `null`.
 * @returns Text such as `Nov 21, 2:05 PM`, or a dash for a missing or unreadable timestamp.
 */
export function shortDateTime(iso: string | null): string {
  const parsed = timestamp(iso);
  return parsed === null ? '—' : dateTime.format(parsed);
}

/**
 * Writes a timestamp as a date in the reader's time zone.
 *
 * @param iso An ISO 8601 timestamp, or `null`.
 * @returns Text such as `Nov 21, 2026`, or a dash for a missing or unreadable timestamp.
 */
export function shortDate(iso: string | null): string {
  const parsed = timestamp(iso);
  return parsed === null ? '—' : date.format(parsed);
}

/**
 * Writes how long something lasted, to the minute once it is past one.
 *
 * @param milliseconds The span; a negative one reads as zero.
 * @returns Text such as `40 sec`, `12 min`, or `1 hr 5 min`.
 */
export function spanText(milliseconds: number): string {
  const seconds = Math.max(0, Math.round(milliseconds / 1000));
  return seconds < 60 ? `${seconds} sec` : minutesText(Math.round(seconds / 60));
}

/**
 * Writes a day as a short month and its date, the way a renewal is announced.
 *
 * @param iso The time, as an ISO 8601 timestamp.
 * @returns Text such as `Jan 4`, or a dash for a time that does not parse.
 */
export function dayText(iso: string): string {
  const at = Date.parse(iso);
  return Number.isNaN(at) ? '—' : monthDay.format(at);
}
/**
 * Writes one of a library entry's details.
 *
 * @param value The value as recorded: a string, a number, a flag, or a list of them.
 * @returns Text for it.
 */
function detailText(value: unknown): string {
  if (typeof value === 'string') {
    return value;
  }
  if (typeof value === 'number' || typeof value === 'boolean') {
    return String(value);
  }
  if (Array.isArray(value) && value.every((item) => typeof item === 'string')) {
    return value.join(', ');
  }
  return JSON.stringify(value);
}

/**
 * The rows a library entry's details are shown as, each its key in words and its value as text.
 *
 * A value that is a record, or a list holding one, is a record the control plane or a tool keeps
 * for itself, such as the account's own voice (`voices.py`): written out it would be raw JSON, so
 * it is no row at all. Strings, numbers, flags, and lists of them are shown as they are.
 *
 * @param metadata The entry's metadata, or `null` for none.
 * @returns The rows, in the metadata's order.
 */
export function detailRows(metadata: Readonly<Record<string, unknown>> | null): [string, string][] {
  return Object.entries(metadata ?? {})
    .filter(([, value]) => !isRecord(value) && !(Array.isArray(value) && value.some(isRecord)))
    .map(([key, value]) => [key.replaceAll('_', ' '), detailText(value)]);
}
