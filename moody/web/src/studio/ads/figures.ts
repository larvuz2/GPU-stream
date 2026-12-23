/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the Ads panel and the dashboard read and write figures: the words and the good direction of
 * each metric, money, counts, and percentages, the change against the span before, the order of the
 * campaigns, how old a reading is, and the decisions held as more of them are read.
 *
 * A figure that is `null` is written as a dash, never as zero: the platform gave none. Whether a
 * change is good depends on the metric ({@link senseOf}): a cost for each result, click, or thousand
 * impressions is better lower, what the ads bring back is better higher, and spend is neither, since
 * whether spending more is good is the plan's to say.
 * @module
 */
import { AD_METRICS, type AdCampaign, type AdMetric, type AdOutcome, type AdsDecision, type CampaignStatus } from '../../lib/adsDepartment';

/** What stands where a platform gave no figure. */
export const NO_FIGURE = '–';

/** How long a reading is taken as current, in milliseconds. */
const FRESH_MS = 24 * 60 * 60 * 1000;

/** The words of each metric, as a tile and a table's column name it. */
export const METRIC_NAMES: Readonly<Record<AdMetric, string>> = {
  spend: 'Spend',
  results: 'Results',
  cost_per_result: 'Cost per result',
  roas: 'Return on ad spend',
  clicks: 'Clicks',
  ctr: 'Click-through rate',
  cpc: 'Cost per click',
  impressions: 'Impressions',
  cpm: 'Cost per 1,000 views',
};

/** The words of each state of a campaign. */
export const STATUS_NAMES: Readonly<Record<CampaignStatus, string>> = {
  active: 'Active',
  paused: 'Paused',
  ended: 'Ended',
  other: 'Other',
};

/** The words of each end of a change. */
export const OUTCOME_NAMES: Readonly<Record<AdOutcome, string>> = {
  done: 'Done',
  declined: 'Declined',
  expired: 'Expired',
  failed: 'Failed',
};

/** The metrics written as money. */
const MONEY: ReadonlySet<AdMetric> = new Set(['spend', 'cost_per_result', 'cpc', 'cpm']);

/** The metrics better the lower they are. */
const LOWER_IS_BETTER: ReadonlySet<AdMetric> = new Set(['cost_per_result', 'cpc', 'cpm']);

/**
 * Which way a metric is better.
 *
 * @param metric The metric.
 * @returns `up`, `down`, or `neither` for spend.
 */
export function senseOf(metric: AdMetric): 'up' | 'down' | 'neither' {
  return metric === 'spend' ? 'neither' : LOWER_IS_BETTER.has(metric) ? 'down' : 'up';
}

/**
 * Writes an amount of money.
 *
 * An amount under a cent keeps two significant digits, so a cheap click is not written as free.
 *
 * @param value The amount, or `null` for none.
 * @param currency Its ISO 4217 code; an amount in none, or in what is not a code, is written as a number alone.
 * @param short Whether to write it for a small space: whole amounts without cents, and 100,000 and over as 100K.
 * @returns Text such as `$412.50`, `$1,500`, or `$1.2M`.
 */
export function moneyText(value: number | null, currency: string, short = false): string {
  if (value === null) {
    return NO_FIGURE;
  }
  const size = Math.abs(value);
  const options: Intl.NumberFormatOptions = /^[A-Za-z]{3}$/.test(currency)
    ? { style: 'currency', currency: currency.toUpperCase() }
    : { minimumFractionDigits: 2, maximumFractionDigits: 2 };
  if (size > 0 && size < 0.01) {
    options.minimumFractionDigits = 0;
    options.maximumSignificantDigits = 2;
  } else if (short && size >= 100_000) {
    options.notation = 'compact';
    options.minimumFractionDigits = 0;
    options.maximumFractionDigits = 1;
  } else if (short) {
    options.trailingZeroDisplay = 'stripIfInteger';
  }
  return new Intl.NumberFormat('en-US', options).format(value);
}

/**
 * Writes a count, with one decimal where the platform counts in parts, as Google Ads does conversions.
 *
 * @param value The count, or `null` for none.
 * @param short Whether to shorten 100,000 and over, as 100K.
 * @returns Text such as `1,250`, `12.5`, or `4.2M`.
 */
export function countText(value: number | null, short = false): string {
  if (value === null) {
    return NO_FIGURE;
  }
  return new Intl.NumberFormat('en-US', {
    maximumFractionDigits: 1,
    ...(short && Math.abs(value) >= 100_000 ? { notation: 'compact' } : {}),
  }).format(value);
}

/**
 * Writes a rate as a percentage with two decimals, as a click-through rate is read.
 *
 * @param value The rate, 1 for all, or `null` for none.
 * @returns Text such as `2.10%`.
 */
export function rateText(value: number | null): string {
  return value === null
    ? NO_FIGURE
    : new Intl.NumberFormat('en-US', { style: 'percent', minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(value);
}

/**
 * Writes a part of a whole as a whole percentage.
 *
 * @param value The part, 1 for all, or `null` for none.
 * @returns Text such as `28%`, or `<1%` for a sliver.
 */
export function shareText(value: number | null): string {
  if (value === null) {
    return NO_FIGURE;
  }
  return value > 0 && value < 0.01 ? '<1%' : `${new Intl.NumberFormat('en-US').format(Math.round(value * 100))}%`;
}

/**
 * Writes a metric's value in its own unit.
 *
 * @param metric The metric.
 * @param value The value, or `null` for none.
 * @param currency The currency of the metrics that are money.
 * @param short Whether to write it for a small space.
 * @returns The value.
 */
export function metricText(metric: AdMetric, value: number | null, currency: string, short = false): string {
  if (MONEY.has(metric)) {
    return moneyText(value, currency, short);
  }
  if (metric === 'ctr') {
    return rateText(value);
  }
  if (metric === 'roas') {
    return value === null
      ? NO_FIGURE
      : `${new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(value)}×`;
  }
  return countText(value, short);
}

/** How a metric moved against the span before. */
export interface Change {
  /** Which way it moved, as it is written. */
  way: 'up' | 'down' | 'level';
  /** Whether that is good for the metric. */
  tone: 'good' | 'bad' | 'neutral';
  /** The move as a signed percentage, such as `+12%`. */
  text: string;
}

/**
 * How a metric moved against the span before.
 *
 * @param metric The metric.
 * @param now Its value.
 * @param before Its value in the span before.
 * @returns The change, or `null` where either is missing or there was nothing before to compare with.
 */
export function changeOf(metric: AdMetric, now: number | null, before: number | null): Change | null {
  if (now === null || before === null || before === 0) {
    return null;
  }
  const moved = (now - before) / Math.abs(before);
  const digits = Math.abs(moved) < 0.1 ? 1 : 0;
  // By what is written, so a move too small to write is not an arrow beside 0%.
  const written = Number((moved * 100).toFixed(digits));
  const way = written > 0 ? 'up' : written < 0 ? 'down' : 'level';
  const sense = senseOf(metric);
  return {
    way,
    tone: way === 'level' || sense === 'neither' ? 'neutral' : way === sense ? 'good' : 'bad',
    text: `${written > 0 ? '+' : written < 0 ? '−' : ''}${new Intl.NumberFormat('en-US', { maximumFractionDigits: digits }).format(Math.abs(written))}%`,
  };
}

/**
 * The metrics in the order the dashboard shows them: the plan's first, as it orders them, then the rest.
 *
 * @param kpis The plan's metrics.
 * @returns Every metric once.
 */
export function metricOrder(kpis: readonly AdMetric[]): AdMetric[] {
  return [...new Set([...kpis, ...AD_METRICS])];
}

/** A column the campaigns can be ordered by. */
export type CampaignColumn = 'name' | 'status' | 'spend' | 'results' | 'cost_per_result' | 'ctr';

/** The order of the campaigns. */
export interface CampaignOrder {
  /** The column. */
  by: CampaignColumn;
  /** Whether the greatest, or the last in the alphabet, comes first. */
  descending: boolean;
}

/** Where each state stands in the order by status. */
const STATUS_ORDER: Readonly<Record<CampaignStatus, number>> = { active: 0, paused: 1, ended: 2, other: 3 };

/**
 * The order a press on a column's heading gives: the other way round for the column in use, and for
 * another column its figures from the greatest, or its words from the first.
 *
 * @param order The order now.
 * @param by The column pressed.
 * @returns The order after.
 */
export function pressColumn(order: CampaignOrder, by: CampaignColumn): CampaignOrder {
  return { by, descending: order.by === by ? !order.descending : by !== 'name' && by !== 'status' };
}

/**
 * Orders the campaigns. One without a figure stands last whichever way the column is ordered, and
 * campaigns level on it stand by name. Amounts are compared within a currency alone: by money, the
 * campaigns in the plan's currency stand first, then those of each other one together.
 *
 * @param campaigns The campaigns.
 * @param order The order.
 * @param currency The plan's currency.
 * @returns A new list.
 */
export function sortCampaigns(campaigns: readonly AdCampaign[], order: CampaignOrder, currency: string): AdCampaign[] {
  const { by, descending } = order;
  const byName = (one: AdCampaign, other: AdCampaign): number =>
    one.name.localeCompare(other.name, 'en', { numeric: true, sensitivity: 'base' });
  const turned = descending ? -1 : 1;
  return [...campaigns].sort((one, other) => {
    if (by === 'name') {
      return turned * byName(one, other);
    }
    if (by === 'status') {
      return turned * (STATUS_ORDER[one.status] - STATUS_ORDER[other.status]) || byName(one, other);
    }
    const [first, second] = [one[by], other[by]];
    if (first === null || second === null) {
      return Number(first === null) - Number(second === null) || byName(one, other);
    }
    if (MONEY.has(by) && one.currency !== other.currency) {
      return one.currency === currency ? -1 : other.currency === currency ? 1 : one.currency.localeCompare(other.currency);
    }
    return turned * (first - second) || byName(one, other);
  });
}

/**
 * The part of what was spent in a campaign's currency that the campaign spent.
 *
 * @param campaign The campaign.
 * @param campaigns Every campaign.
 * @returns The part, 1 for all of it, or `null` where nothing was spent or it gave no figure.
 */
export function spendShare(campaign: AdCampaign, campaigns: readonly AdCampaign[]): number | null {
  const whole = campaigns.reduce((sum, one) => sum + (one.currency === campaign.currency ? (one.spend ?? 0) : 0), 0);
  return campaign.spend === null || whole <= 0 ? null : campaign.spend / whole;
}

/**
 * Writes how long ago something was.
 *
 * @param at The moment, as an ISO 8601 timestamp.
 * @param now The time now, in milliseconds.
 * @returns Text such as `just now`, `12 min ago`, `2 h ago`, or `3 days ago`.
 */
export function agoText(at: string, now: number): string {
  const minutes = Math.floor((now - Date.parse(at)) / 60_000);
  if (minutes < 1) {
    return 'just now';
  }
  if (minutes < 60) {
    return `${minutes} min ago`;
  }
  const hours = Math.floor(minutes / 60);
  if (hours < 24) {
    return `${hours} h ago`;
  }
  const days = Math.floor(hours / 24);
  return days === 1 ? '1 day ago' : `${new Intl.NumberFormat('en-US').format(days)} days ago`;
}

/**
 * Whether a reading is old enough that its figures may have moved on.
 *
 * @param at When it was made, as an ISO 8601 timestamp.
 * @param now The time now, in milliseconds.
 * @returns Whether it is more than a day old.
 */
export function isStale(at: string, now: number): boolean {
  return now - Date.parse(at) > FRESH_MS;
}

/**
 * Writes a moment in full, in the person's own time.
 *
 * @param at The moment, as an ISO 8601 timestamp.
 * @returns Text such as `Jan 4, 2027, 12:00 PM`.
 */
export function momentText(at: string): string {
  return new Intl.DateTimeFormat('en-US', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(at));
}

/**
 * Writes a span of days.
 *
 * @param since Its first day, as `YYYY-MM-DD`.
 * @param until Its last day, as `YYYY-MM-DD`.
 * @returns Text such as `Jan 1 – 31`.
 */
export function spanText(since: string, until: string): string {
  // A day has no time zone, so it is read and written in one.
  return new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }).formatRange(
    new Date(since),
    new Date(until),
  );
}

/**
 * The decisions to show once the newest are read again, with the older ones the person had already
 * asked for. Where more were made since than the newest hold, the older ones would follow a gap, so
 * they go and are there to ask for again.
 *
 * @param newest The newest decisions, newest first.
 * @param held The decisions shown until now, newest first.
 * @returns The decisions, newest first, each once.
 */
export function withOlder(newest: readonly AdsDecision[], held: readonly AdsDecision[]): AdsDecision[] {
  const last = newest.at(-1);
  const joins = last === undefined ? -1 : held.findIndex((decision) => decision.id === last.id);
  return joins === -1 ? [...newest] : [...newest, ...held.slice(joins + 1)];
}
