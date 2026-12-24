/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A project's ads plan, the figures its agent last read from the ad platforms, and the record of
 * every change it tried there: their wire shapes and the guards that check them.
 *
 * The plan is what the person asked of their ads: an objective in their own words, a budget for each
 * week or month, and up to four metrics in order, the first of which is the one it is judged by. The
 * figures are one reading of single spans, so nothing here is a series over time: the totals of the
 * plan's currency, the same totals for the span before, and a row for each campaign in its own
 * currency. Every number a platform did not give is `null`, never zero, and every derived one (cost
 * per result, CTR) is the control plane's, computed from the sums it stored.
 *
 * The guards are strict: an answer with a field missing, of another type, or outside its set is
 * refused whole, since a figure shown under the wrong name is worse than none. A platform is the one
 * exception, any string, so a row on a platform this page does not know still shows, by its
 * identifier. Fields the contract does not name are ignored.
 * @module
 */
import { arrayOf, isBoolean, isNumber, isRecord, isString, nullable, type Guard } from './narrow';

/** The metrics of ads, by identifier, in the order the dashboard shows them. */
export const AD_METRICS = [
  'spend',
  'results',
  'cost_per_result',
  'roas',
  'clicks',
  'ctr',
  'cpc',
  'impressions',
  'cpm',
] as const;

/** One metric of ads. */
export type AdMetric = (typeof AD_METRICS)[number];

/** The most metrics a plan names. */
export const MAX_AD_KPIS = 4;

/** The longest objective a plan takes, in characters. */
export const AD_OBJECTIVE_LIMIT = 1000;

/** The longest notes a plan takes, in characters. */
export const AD_NOTES_LIMIT = 2000;

/** How long a plan's budget lasts before it starts again. */
const AD_PERIODS = ['week', 'month'] as const;

/** One length of a plan's budget. */
export type AdPeriodLength = (typeof AD_PERIODS)[number];

/** Where a campaign stands on its platform. */
const CAMPAIGN_STATUSES = ['active', 'paused', 'ended', 'other'] as const;

/** One state of a campaign; `other` is any the platform has beside the three. */
export type CampaignStatus = (typeof CAMPAIGN_STATUSES)[number];

/** Who decided a change. */
const AD_DECIDERS = ['person', 'moody'] as const;

/** One who decided a change. */
export type AdDecider = (typeof AD_DECIDERS)[number];

/** What became of a change. */
const AD_OUTCOMES = ['done', 'declined', 'expired', 'failed'] as const;

/** One end of a change. */
export type AdOutcome = (typeof AD_OUTCOMES)[number];

/** What the person asks of a project's ads, as the plan's form sends it. */
export interface AdsPlanFields {
  /** What the ads are for, in the person's own words. */
  objective: string;
  /** What may be spent in each period. */
  budget: number;
  /** The budget's currency, as an ISO 4217 code. */
  currency: string;
  /** How long the budget lasts. */
  period: AdPeriodLength;
  /** The metrics the plan is read by, in order; the first is the one it is judged by. */
  kpis: AdMetric[];
  /** What the person said to avoid or prefer, or the empty string. */
  notes: string;
}

/** A project's ads plan, as it is kept. */
export interface AdsPlan extends AdsPlanFields {
  /** When it was first set, as an ISO 8601 timestamp. */
  created_at: string;
  /** When it was last set, as an ISO 8601 timestamp. */
  updated_at: string;
}

/** The days the figures shown cover. */
export interface AdsReading {
  /** The first, as `YYYY-MM-DD`. */
  since: string;
  /** The last, as `YYYY-MM-DD`. */
  until: string;
}

/** The plan's current period, and what was spent in it. */
export interface AdsPeriod {
  /** Its first day, as `YYYY-MM-DD`. */
  since: string;
  /** Its last day, as `YYYY-MM-DD`. */
  until: string;
  /** What may be spent in it. */
  budget: number;
  /** The budget's currency. */
  currency: string;
  /** What was spent, or `null` where nothing read covers it in the budget's currency. */
  spent: number | null;
  /** The part of the budget spent, 1 for all of it, or `null` where what was spent is not known. */
  share: number | null;
}

/** One value for each metric, `null` where the platforms gave none. */
export type AdTotals = Record<AdMetric, number | null>;

/** A campaign as last read. */
export interface AdCampaign {
  /** The platform, by the catalog's identifier. */
  platform: string;
  /** The ad account's identifier on the platform. */
  account: string;
  /** The campaign's identifier on the platform. */
  campaign: string;
  /** Its name there. */
  name: string;
  /** Where it stands. */
  status: CampaignStatus;
  /** What it spent. */
  spend: number | null;
  /** The results it brought. */
  results: number | null;
  /** What each result cost. */
  cost_per_result: number | null;
  /** The clicks on it. */
  clicks: number | null;
  /** The clicks for each time it was shown, 1 for every time. */
  ctr: number | null;
  /** How often it was shown. */
  impressions: number | null;
  /** What one of its results is, in the platform's words, or `null` where it is not known. */
  result_name: string | null;
  /** The currency of its amounts, or the empty string where it is not known. */
  currency: string;
}

/** A change the agent tried on an ad platform, and what became of it. */
export interface AdsDecision {
  /** Its identifier. */
  id: string;
  /** When it was decided, as an ISO 8601 timestamp. */
  at: string;
  /** The platform. */
  platform: string;
  /** The ad account's identifier on the platform. */
  account: string;
  /** The platform tool the change goes through. */
  tool: string;
  /** Why, in the sentence the agent gave. */
  summary: string;
  /** What it does, in one line the control plane makes of the tool and its arguments, or the empty string where none was kept. */
  change: string;
  /** What the approval card showed. */
  detail: string;
  /** Who decided. */
  decided_by: AdDecider;
  /** What became of it. */
  outcome: AdOutcome;
  /** The platform's words where it failed, else the empty string. */
  error: string;
  /** The subagent that asked, or the empty string for the project's own agent. */
  agent: string;
}

/** A connected ad account that none of the figures shown are of. */
export interface UnreadAccount {
  /** The platform. */
  platform: string;
  /** The ad account's identifier on the platform. */
  account: string;
  /** Its name there, or the empty string where the platform gives none. */
  name: string;
}

/** How many campaigns stand where. */
export interface CampaignCounts {
  active: number;
  paused: number;
  ended: number;
}

/** A project's ads at a glance: the plan and the figures last read. */
export interface AdsOverview {
  /** The plan, or `null` where none is set. */
  plan: AdsPlan | null;
  /** When the oldest of the figures shown was read, as an ISO 8601 timestamp, or `null` before the first reading. */
  read_at: string | null;
  /** The days they cover, or `null` before the first reading. Where the period has no reading they are the newest read. */
  reading: AdsReading | null;
  /** The plan's period, or `null` without a plan. */
  period: AdsPeriod | null;
  /**
   * The figures, or `null` before a reading and where nothing read is in the currency they are summed
   * in. Of accounts read to have no campaign the sums are zero, since nothing ran there.
   */
  totals: AdTotals | null;
  /** The figures of the equal span before, or `null` where there are none. */
  previous: AdTotals | null;
  /** The campaigns read. */
  campaigns: AdCampaign[];
  /** How many stand where. */
  counts: CampaignCounts;
  /** The newest decisions, at most five, newest first. */
  decisions: AdsDecision[];
  /** Whether there are decisions older than those. */
  more_decisions: boolean;
  /** Whether the accounts differ in currency from one another or from the plan, so the totals cover the plan's alone. */
  mixed_currencies: boolean;
  /** The connected accounts the figures leave out, so that until it is empty they are of a part of what is spent. */
  unread_accounts: UnreadAccount[];
}

/** A page of a project's decisions, newest first. */
export interface AdsDecisionPage {
  /** The decisions. */
  decisions: AdsDecision[];
  /** Whether older ones follow. */
  more: boolean;
}

/**
 * Builds a guard for one of a fixed set of strings.
 *
 * @param values The strings.
 * @returns The guard.
 */
function among<T extends string>(values: readonly T[]): Guard<T> {
  return (value): value is T => values.some((one) => one === value);
}

/**
 * Checks a value into an {@link AdMetric}.
 *
 * @param value The value, such as a plan's metric or a form's choice.
 * @returns Whether it names one of {@link AD_METRICS}.
 */
export const isAdMetric: Guard<AdMetric> = among(AD_METRICS);

const isFigure = nullable(isNumber);

/**
 * Whether a value is a calendar day.
 *
 * @param value The value.
 * @returns Whether it is written `YYYY-MM-DD` and is a day there is.
 */
function isDay(value: unknown): value is string {
  return isString(value) && /^\d{4}-\d{2}-\d{2}$/.test(value) && !Number.isNaN(Date.parse(value));
}

/**
 * Whether a value is a moment.
 *
 * @param value The value.
 * @returns Whether it is a timestamp a date can be read from.
 */
function isMoment(value: unknown): value is string {
  return isString(value) && !Number.isNaN(Date.parse(value));
}

/** Checks a value into an {@link AdsPlan}. */
export const isAdsPlan: Guard<AdsPlan> = (value): value is AdsPlan =>
  isRecord(value) &&
  isString(value.objective) &&
  isNumber(value.budget) &&
  isString(value.currency) &&
  among(AD_PERIODS)(value.period) &&
  arrayOf(isAdMetric)(value.kpis) &&
  value.kpis.length <= MAX_AD_KPIS &&
  isString(value.notes) &&
  isMoment(value.created_at) &&
  isMoment(value.updated_at);

/** Checks a value into an {@link AdsReading}. */
const isAdsReading: Guard<AdsReading> = (value): value is AdsReading =>
  isRecord(value) && isDay(value.since) && isDay(value.until);

/** Checks a value into an {@link AdsPeriod}. */
const isAdsPeriod: Guard<AdsPeriod> = (value): value is AdsPeriod =>
  isRecord(value) &&
  isDay(value.since) &&
  isDay(value.until) &&
  isNumber(value.budget) &&
  isString(value.currency) &&
  isFigure(value.spent) &&
  isFigure(value.share);

/** Checks a value into {@link AdTotals}. */
const isAdTotals: Guard<AdTotals> = (value): value is AdTotals =>
  isRecord(value) && AD_METRICS.every((metric) => isFigure(value[metric]));

/** Checks a value into an {@link AdCampaign}. */
const isAdCampaign: Guard<AdCampaign> = (value): value is AdCampaign =>
  isRecord(value) &&
  isString(value.platform) &&
  isString(value.account) &&
  isString(value.campaign) &&
  isString(value.name) &&
  among(CAMPAIGN_STATUSES)(value.status) &&
  isFigure(value.spend) &&
  isFigure(value.results) &&
  isFigure(value.cost_per_result) &&
  isFigure(value.clicks) &&
  isFigure(value.ctr) &&
  isFigure(value.impressions) &&
  nullable(isString)(value.result_name) &&
  isString(value.currency);

/** Checks a value into {@link CampaignCounts}. */
const isCampaignCounts: Guard<CampaignCounts> = (value): value is CampaignCounts =>
  isRecord(value) && isNumber(value.active) && isNumber(value.paused) && isNumber(value.ended);

/** Checks a value into an {@link AdsDecision}. */
const isAdsDecision: Guard<AdsDecision> = (value): value is AdsDecision =>
  isRecord(value) &&
  isString(value.id) &&
  isMoment(value.at) &&
  isString(value.platform) &&
  isString(value.account) &&
  isString(value.tool) &&
  isString(value.summary) &&
  isString(value.change) &&
  isString(value.detail) &&
  among(AD_DECIDERS)(value.decided_by) &&
  among(AD_OUTCOMES)(value.outcome) &&
  isString(value.error) &&
  isString(value.agent);

/** Checks a value into an {@link UnreadAccount}. */
const isUnreadAccount: Guard<UnreadAccount> = (value): value is UnreadAccount =>
  isRecord(value) && isString(value.platform) && isString(value.account) && isString(value.name);

/** Checks a value into an {@link AdsOverview}. */
export const isAdsOverview: Guard<AdsOverview> = (value): value is AdsOverview =>
  isRecord(value) &&
  nullable(isAdsPlan)(value.plan) &&
  nullable(isMoment)(value.read_at) &&
  nullable(isAdsReading)(value.reading) &&
  nullable(isAdsPeriod)(value.period) &&
  nullable(isAdTotals)(value.totals) &&
  nullable(isAdTotals)(value.previous) &&
  arrayOf(isAdCampaign)(value.campaigns) &&
  isCampaignCounts(value.counts) &&
  arrayOf(isAdsDecision)(value.decisions) &&
  isBoolean(value.more_decisions) &&
  isBoolean(value.mixed_currencies) &&
  arrayOf(isUnreadAccount)(value.unread_accounts);

/** Checks a value into an {@link AdsDecisionPage}. */
export const isAdsDecisionPage: Guard<AdsDecisionPage> = (value): value is AdsDecisionPage =>
  isRecord(value) && arrayOf(isAdsDecision)(value.decisions) && isBoolean(value.more);
