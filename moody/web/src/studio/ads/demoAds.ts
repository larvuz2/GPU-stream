/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's ads: the plan, the figures, and the decisions of the film's ad accounts, by scene, and
 * what its agent answers to the requests the panel and the dashboard send.
 *
 * `ads` is the film with accounts and no plan. `ads-plan` is a month's plan with a reading two hours
 * old, eight campaigns on Meta Ads and Google Ads (one with a long name, one paused, one ended, one
 * too new to have results), and a dozen decisions, one declined, one failed, one not answered in
 * time. `ads-unread` is a plan with nothing read yet, `ads-partial` one with the Meta Ads account read
 * and the Google Ads one not, `ads-currencies` accounts in dollars and Mexican
 * pesos, `ads-stale` a reading three days old and past the budget with very large and very small
 * figures, `ads-quiet` a reading that found no campaign, `ads-before` a new month with only the month
 * before it read, `ads-kinds` campaigns that count different results, `ads-foreign` accounts that all
 * spend in another currency than the plan's, and `ads-down` the plan's scene where the
 * first read of the project's ads fails and the next goes through. The other scenes about ads start
 * with no account, and set a plan as any project does.
 *
 * The sums are made here from the campaigns as the control plane makes them from what it stored, and
 * a plan is refused in a sentence naming the field, as it refuses one. A request to pause, resume, or
 * change a budget asks on an approval card, and the answer shows in the campaigns and the decisions,
 * each with the texts the control plane would keep of it ({@link loggedOf}).
 * @module
 */
import {
  AD_OBJECTIVE_LIMIT,
  type AdCampaign,
  type AdOutcome,
  type AdTotals,
  type AdsDecision,
  type AdsDecisionPage,
  type AdsOverview,
  type AdsPlan,
  type AdsPlanFields,
  type AdsReading,
} from '../../lib/adsDepartment';
import { ApiError, type AdAccount, type AdPlatform } from '../../lib/api';
import { countOf } from '../../lib/format';
import { DAY, HOUR, SECOND, type EventBody, type Scheduled, type Script } from '../demoKit';
import { METRIC_NAMES } from './figures';
import { platformName } from './requests';

/** The film, whose ads the scenes are about. */
const FILM = 'demo-film';

/** The ad account the demo connects on each platform. */
export const AD_ACCOUNTS: Readonly<Record<AdPlatform, { external_id: string; name: string; currency: string }>> = {
  meta: { external_id: 'act_120208815530491', name: 'Short Film Club', currency: 'USD' },
  google: { external_id: '482-915-3076', name: 'Short Film Club · Search', currency: 'USD' },
};

/** Their identifiers on the platforms. */
const META = AD_ACCOUNTS.meta.external_id;
const GOOGLE = AD_ACCOUNTS.google.external_id;

/** The scenes that open with both accounts connected and a plan. */
const PLANNED: ReadonlySet<string> = new Set([
  'ads-plan',
  'ads-unread',
  'ads-partial',
  'ads-currencies',
  'ads-stale',
  'ads-quiet',
  'ads-down',
  'ads-before',
  'ads-kinds',
  'ads-foreign',
]);

/** What the scenes' plan is. */
const PLAN: AdsPlanFields = {
  objective: 'Fill the first screening of The Beacon: sell 150 tickets by the end of the month, mostly to families nearby.',
  budget: 1500,
  currency: 'USD',
  period: 'month',
  kpis: ['cost_per_result', 'results', 'spend', 'ctr'],
  notes: 'Nothing that gives away the ending. Pip on the picture wherever there is one.',
};

/**
 * A campaign as the platforms' figures make it.
 *
 * @param platform The platform.
 * @param campaign Its identifier there.
 * @param name Its name.
 * @param status Where it stands.
 * @param figures What it spent, brought, was clicked, and was shown, `null` for a figure not given.
 * @param currency Its currency.
 * @param result What one of its results is, in the platform's words, or `null` where it does not say.
 * @returns The campaign, its derived figures worked out.
 */
function campaignOf(
  platform: AdPlatform,
  campaign: string,
  name: string,
  status: AdCampaign['status'],
  [spend, results, clicks, impressions]: readonly [number, number | null, number, number],
  currency = 'USD',
  result: string | null = 'tickets',
): AdCampaign {
  return {
    platform,
    account: platform === 'meta' ? META : GOOGLE,
    campaign,
    name,
    status,
    spend,
    results,
    cost_per_result: ratio(spend, results),
    clicks,
    ctr: ratio(clicks, impressions),
    impressions,
    result_name: result,
    currency,
  };
}

/**
 * Divides one figure by another.
 *
 * @param part The one.
 * @param whole The other.
 * @returns The quotient, or `null` where either is missing or there is nothing to divide by.
 */
function ratio(part: number | null, whole: number | null): number | null {
  return part === null || whole === null || whole === 0 ? null : part / whole;
}

/** The campaigns of the plan's scene. */
const CAMPAIGNS: readonly AdCampaign[] = [
  campaignOf('meta', '120211870042180', 'Screening · Families within 25 km', 'active', [148.2, 17, 512, 21840]),
  campaignOf(
    'meta',
    '120211870042377',
    'Screening · Retargeting people who watched at least half of the teaser on Instagram or Facebook in the last 30 days',
    'active',
    [86.4, 11, 298, 9120],
  ),
  campaignOf('google', '21844093317', 'Search · Family cinema this weekend', 'active', [74.9, 6, 201, 4410]),
  campaignOf('meta', '120211870044015', 'Teaser · Video views, broad', 'paused', [52.1, 2, 131, 17600]),
  campaignOf('google', '21844093562', 'Search · Animated film tickets', 'active', [31.25, 2, 74, 1980]),
  campaignOf('meta', '120211870039961', 'Poster test · A and B', 'ended', [19.65, 0, 34, 4550]),
  campaignOf('google', '21844094108', 'Performance Max · Tickets', 'active', [0, null, 0, 0], 'USD', null),
  campaignOf('google', '21844090023', 'Search · The Beacon', 'paused', [0, 0, 0, 0]),
];

/** The campaigns of the scene in two currencies. */
const TWO_CURRENCIES: readonly AdCampaign[] = [
  ...CAMPAIGNS.slice(0, 2),
  campaignOf('google', '21844093317', 'Búsqueda · Cine en familia', 'active', [2480.5, 9, 388, 9020], 'MXN'),
  campaignOf('google', '21844093562', 'Búsqueda · Boletos de cine', 'paused', [612, 1, 90, 3110], 'MXN'),
];

/** The campaigns of the scene whose campaigns count different results. */
const KINDS: readonly AdCampaign[] = [
  ...CAMPAIGNS.slice(0, 3),
  campaignOf('meta', '120211870044015', 'Teaser · Video views, broad', 'active', [52.1, 1840, 131, 17600], 'USD', 'video_views'),
  campaignOf('google', '21844093562', 'Newsletter · Sign up for the premiere', 'active', [31.25, 26, 74, 1980], 'USD', 'leads'),
];

/** The campaigns of the scene with very large and very small figures. */
const EXTREMES: readonly AdCampaign[] = [
  campaignOf('meta', '1', 'Always on · Every market', 'active', [1284560.42, 98214, 48210553, 2904417220]),
  campaignOf('google', '2', 'Display · Remnant', 'active', [3.1, null, 962, 5120440]),
];

/** The figures of the span before in the plan's scene. */
const PREVIOUS: AdTotals = {
  spend: 436.8,
  results: 31,
  cost_per_result: 14.09,
  roas: null,
  clicks: 1310,
  ctr: 0.0184,
  cpc: 0.333,
  impressions: 71200,
  cpm: 6.13,
};

/** What a tool takes, as the demo's changes give it. */
type Argument = string | number | readonly Argument[] | { readonly [name: string]: Argument };

/** An argument whose name says money, by the words the control plane knows it by. */
const MONEY_NAME = /budget|bid|spend|cost|amount|price|cpa|cpc|cpm/i;

/**
 * Writes an argument as JSON the way the control plane's language does, a space after each comma and colon.
 *
 * @param value The argument.
 * @returns The JSON.
 */
function jsonText(value: Argument): string {
  if (typeof value !== 'object') {
    return JSON.stringify(value);
  }
  return isList(value)
    ? `[${value.map(jsonText).join(', ')}]`
    : `{${Object.entries(value).map(([name, item]) => `${JSON.stringify(name)}: ${jsonText(item)}`).join(', ')}}`;
}

/**
 * Whether an argument is a list.
 *
 * @param value The argument.
 * @returns Whether it is.
 */
function isList(value: Argument): value is readonly Argument[] {
  return Array.isArray(value);
}

/**
 * Writes what the log keeps of a change, in the control plane's format (`change_said` and
 * `Agent.ads_detail` in `moody/control/agent.py`): what its card said, and its plain line. Money is
 * looked for among the arguments themselves, where the demo's changes have all of theirs.
 *
 * @param platform The platform.
 * @param tool The tool.
 * @param reason Why.
 * @param given What the tool is given.
 * @param currency The account's currency.
 * @returns Both texts.
 */
function loggedOf(
  platform: AdPlatform,
  tool: string,
  reason: string,
  given: Readonly<Record<string, Argument>>,
  currency = 'USD',
): Pick<AdsDecision, 'detail' | 'change'> {
  const { name: account, external_id: id } = AD_ACCOUNTS[platform];
  const money: string[] = [];
  const lines = Object.entries(given).map(([name, value]) => {
    if (typeof value === 'number' && MONEY_NAME.test(name)) {
      const whole = (value / 1_000_000).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      const said = `${value} (${name.endsWith('micros') ? `${whole} ${currency}` : `${currency}, in the unit the tool takes`})`;
      money.push(`${name} ${said}`);
      return `${name}: ${said}`;
    }
    if (typeof value !== 'object') {
      return `${name}: ${value}`;
    }
    const [size, unit] = isList(value) ? [value.length, 'item'] : [Object.keys(value).length, 'field'];
    return `${name}: ${countOf(size, unit)}`;
  });
  return {
    change: `${tool} on ${account}. ${lines.join('; ')}`,
    detail: [
      `Changes ${platformName(platform)}, on the account ${account} (${id}, ${currency}), with ${tool}.`,
      `Reason: ${reason}`,
      ...(money.length === 0 ? [] : [`Money in it: ${money.join('; ')}.`]),
      `Arguments: ${jsonText(given)}`,
      `Any spend is billed by ${platform === 'meta' ? 'Meta' : 'Google'} to your own ad account; you are asked again for every change.`,
    ].join(' '),
  };
}

/** What each decision of the plan's scene was: how long ago, where, through what, why, what the tool was given, and how it ended. */
const DECIDED: readonly [
  ago: number,
  platform: AdPlatform,
  tool: string,
  summary: string,
  given: Readonly<Record<string, Argument>>,
  outcome: AdOutcome,
  error?: string,
][] = [
  [3 * HOUR, 'meta', 'update_campaign', 'Move 10 USD a day to the families campaign: it sells a ticket for 8.72 USD, the best of the four running.', { campaign_id: '120211870042180', daily_budget: 2500 }, 'done'],
  [3.2 * HOUR, 'meta', 'update_campaign', 'Pause the broad teaser views: 52 USD spent for two tickets, over twice the cost of any other.', { campaign_id: '120211870044015', status: 'PAUSED' }, 'done'],
  [DAY + 2 * HOUR, 'google', 'add_keywords', 'Add “cinema near me open now”, since the searches it matches already bring clicks under 0.30 USD.', { customer_id: GOOGLE, ad_group_id: '164203387215', keywords: [{ text: 'cinema near me open now', match_type: 'PHRASE' }] }, 'declined'],
  [DAY + 3 * HOUR, 'google', 'create_pmax_campaign', 'Try Performance Max with 5 USD a day, to find buyers the two searches miss.', { customer_id: GOOGLE, name: 'Performance Max · Tickets', budget_amount_micros: 5000000, status: 'PAUSED' }, 'done'],
  [2 * DAY, 'google', 'update_campaign', 'Raise the bid of the animated film search, which shows below the third result.', { customer_id: GOOGLE, campaign_id: '21844093562', target_cpa_micros: 15000000 }, 'failed', 'Target CPA cannot be set on a campaign that uses manual CPC bidding.'],
  [3 * DAY, 'meta', 'create_ad', 'Add a second picture to the families campaign, so one does not wear out.', { adset_id: '120211870042201', name: 'Pip in the doorway', creative_id: '120211870051744', status: 'PAUSED' }, 'done'],
  [4 * DAY, 'meta', 'update_adset', 'Narrow the families audience to 25 km: past that nobody bought.', { adset_id: '120211870042201', targeting: { geo_locations: { custom_locations: [{ name: 'The screening', radius: 25, distance_unit: 'kilometer' }] } } }, 'done'],
  [5 * DAY, 'google', 'add_negative_keywords', 'Leave out “beacon theatre new york”, which took a fifth of the clicks of the search.', { customer_id: GOOGLE, campaign_id: '21844090023', keywords: ['beacon theatre new york'] }, 'done'],
  [6 * DAY, 'google', 'pause_campaign', 'Pause the search for the film’s own name until people know it.', { customer_id: GOOGLE, campaign_id: '21844090023' }, 'done'],
  [8 * DAY, 'meta', 'create_campaign', 'Show the teaser again to those who watched half of it.', { account_id: META, name: 'Retargeting, teaser viewers', objective: 'OUTCOME_SALES', daily_budget: 800, status: 'PAUSED' }, 'expired'],
  [8.5 * DAY, 'meta', 'create_campaign', 'Show the teaser again to those who watched half of it, at the budget you asked for.', { account_id: META, name: 'Retargeting, teaser viewers', objective: 'OUTCOME_SALES', daily_budget: 600, status: 'PAUSED' }, 'done'],
  [11 * DAY, 'meta', 'create_campaign', 'Start with families within 40 km, where the screening is.', { account_id: META, name: 'Screening · Families', objective: 'OUTCOME_SALES', daily_budget: 1500, status: 'PAUSED' }, 'done'],
];

/** The demo's ads, as its control plane answers for them. */
export interface DemoAds {
  /** Whether the scene opens with both ad accounts connected and working. */
  connected: boolean;
  /** Reads a project's plan. */
  plan: (projectId: string) => AdsPlan | null;
  /** Keeps a project's plan, or refuses it as the control plane would. */
  save: (projectId: string, plan: AdsPlanFields) => AdsPlan;
  /** Reads a project's overview, given the ad accounts it has connected. */
  overview: (projectId: string, accounts: readonly AdAccount[]) => AdsOverview;
  /** Reads a page of a project's decisions. */
  decisions: (projectId: string, before: string | undefined, limit: number) => AdsDecisionPage;
  /** Answers a request of the panel's or the dashboard's, or `null` for any other message. */
  reply: (projectId: string, text: string, turn: string, start: number) => Script | null;
}

/** What is kept of a project's ads. */
interface Kept {
  plan: AdsPlan | null;
  readAt: number | null;
  /** The platforms whose account was read. */
  read: AdPlatform[];
  campaigns: AdCampaign[];
  decisions: AdsDecision[];
  /** The days read, or `null` where they are the period's so far. */
  days: AdsReading | null;
}

/**
 * The totals of campaigns in one currency.
 *
 * @param campaigns The campaigns.
 * @param currency The currency.
 * @returns The sums, and what is worked out from them.
 */
function totalsOf(campaigns: readonly AdCampaign[], currency: string): AdTotals {
  const counted = campaigns.filter((campaign) => campaign.currency === currency);
  const sum = (of: 'spend' | 'results' | 'clicks' | 'impressions'): number =>
    counted.reduce((whole, campaign) => whole + (campaign[of] ?? 0), 0);
  const [spend, results, clicks, impressions] = [sum('spend'), sum('results'), sum('clicks'), sum('impressions')];
  const cpm = ratio(spend, impressions);
  return {
    spend,
    results,
    cost_per_result: ratio(spend, results),
    roas: null,
    clicks,
    ctr: ratio(clicks, impressions),
    cpc: ratio(spend, clicks),
    impressions,
    cpm: cpm === null ? null : cpm * 1000,
  };
}

/**
 * Says what is wrong with a plan, as the control plane's routes do.
 *
 * @param plan The plan.
 * @returns The sentence, or `null` for a plan it takes.
 */
function refusal(plan: AdsPlanFields): string | null {
  if (plan.objective === '') {
    return 'objective: say what your ads are for.';
  }
  if (plan.objective.length > AD_OBJECTIVE_LIMIT) {
    return `objective: keep it to ${AD_OBJECTIVE_LIMIT.toLocaleString('en-US')} characters.`;
  }
  if (plan.budget <= 0 || plan.budget > 1_000_000_000) {
    return 'budget: give a number greater than 0 and at most 1,000,000,000.';
  }
  if (!/^[A-Z]{3}$/.test(plan.currency)) {
    return 'currency: give its three-letter code, such as USD.';
  }
  return plan.kpis.length === 0 ? `kpis: pick one to 4 different ones, the one that decides first, of ${Object.values(METRIC_NAMES).join(', ')}.` : null;
}

/**
 * The days of the period a moment falls in.
 *
 * @param period How long the budget lasts.
 * @param now The moment, in milliseconds.
 * @returns Its first and last day.
 */
function daysOf(period: AdsPlan['period'], now: number): { since: string; until: string } {
  const day = (date: Date): string => date.toISOString().slice(0, 10);
  const today = new Date(now);
  const [year, month, date] = [today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate()];
  if (period === 'month') {
    return { since: day(new Date(Date.UTC(year, month, 1))), until: day(new Date(Date.UTC(year, month + 1, 0))) };
  }
  const monday = date - ((today.getUTCDay() + 6) % 7);
  return { since: day(new Date(Date.UTC(year, month, monday))), until: day(new Date(Date.UTC(year, month, monday + 6))) };
}

/**
 * Starts the demo's ads for a scene.
 *
 * @param scene The scene, or `null` for the film.
 * @param opened When the demo opened, in milliseconds.
 * @returns The ads.
 */
export function demoAds(scene: string | null, opened: number): DemoAds {
  const planned = scene !== null && PLANNED.has(scene);
  const kept = new Map<string, Kept>();
  let down = scene === 'ads-down';
  let counter = 0;
  if (planned) {
    const read = scene !== 'ads-unread';
    const before = scene === 'ads-before' ? daysOf('month', Date.parse(daysOf('month', opened).since) - DAY) : null;
    const age = scene === 'ads-stale' ? 3 * DAY : 2 * HOUR;
    kept.set(FILM, {
      plan: { ...PLAN, created_at: new Date(opened - 12 * DAY).toISOString(), updated_at: new Date(opened - 12 * DAY).toISOString() },
      readAt: read ? (before === null ? opened - age : Date.parse(before.until) + 20 * HOUR) : null,
      read: read ? (scene === 'ads-partial' ? ['meta'] : ['meta', 'google']) : [],
      days: before,
      campaigns: [
        ...(scene === 'ads-currencies'
          ? TWO_CURRENCIES
          : scene === 'ads-foreign'
            ? TWO_CURRENCIES.slice(2)
            : scene === 'ads-kinds'
              ? KINDS
              : scene === 'ads-stale'
                ? EXTREMES
                : scene === 'ads-partial'
                  ? CAMPAIGNS.filter((campaign) => campaign.platform === 'meta')
                  : read && scene !== 'ads-quiet'
                    ? CAMPAIGNS
                    : []),
      ],
      decisions: (scene === 'ads-plan' || scene === 'ads-down' ? DECIDED : []).map(
        ([ago, platform, tool, summary, given, outcome, error], index) => ({
          id: `decision-${index}`,
          at: new Date(opened - ago).toISOString(),
          platform,
          account: platform === 'meta' ? META : GOOGLE,
          tool,
          summary,
          ...loggedOf(platform, tool, summary, given),
          decided_by: 'person',
          outcome,
          error: error ?? '',
          // The first campaigns were made before the specialist had the job
          agent: index < DECIDED.length - 3 ? 'ads' : '',
        }),
      ),
    });
  }

  /**
   * What is kept of a project's ads, starting it with nothing.
   *
   * @param projectId The project.
   * @returns It, which the caller may change.
   */
  function of(projectId: string): Kept {
    const found = kept.get(projectId) ?? { plan: null, readAt: null, read: [], campaigns: [], decisions: [], days: null };
    kept.set(projectId, found);
    return found;
  }

  return {
    connected: planned,
    plan: (projectId) => of(projectId).plan,
    save: (projectId, plan) => {
      const wrong = refusal(plan);
      if (wrong !== null) {
        throw new ApiError(400, wrong);
      }
      const project = of(projectId);
      const now = new Date().toISOString();
      project.plan = { ...plan, created_at: project.plan?.created_at ?? now, updated_at: now };
      return project.plan;
    },
    overview: (projectId, accounts) => {
      if (down) {
        down = false;
        throw new ApiError(502, 'The database did not answer. Try again in a moment.');
      }
      const { plan, readAt, read, campaigns, decisions, days } = of(projectId);
      const now = Date.now();
      const reading =
        readAt === null ? null : (days ?? { since: daysOf(plan?.period ?? 'month', now).since, until: new Date(readAt).toISOString().slice(0, 10) });
      const currencies = new Set([...campaigns.map((campaign) => campaign.currency), ...(plan === null ? [] : [plan.currency])]);
      const currency = plan?.currency ?? (currencies.size === 1 ? [...currencies][0] : undefined);
      const counted = campaigns.length === 0 || campaigns.some((campaign) => campaign.currency === currency);
      const totals = reading !== null && currency !== undefined && counted ? totalsOf(campaigns, currency) : null;
      const spent = days === null ? (totals?.spend ?? null) : null;
      const count = (status: AdCampaign['status']): number => campaigns.filter((campaign) => campaign.status === status).length;
      return {
        plan,
        read_at: readAt === null ? null : new Date(readAt).toISOString(),
        reading,
        period:
          plan === null
            ? null
            : { ...daysOf(plan.period, now), budget: plan.budget, currency: plan.currency, spent, share: ratio(spent, plan.budget) },
        totals,
        previous: totals !== null && (scene === 'ads-plan' || scene === 'ads-down' || scene === 'ads-currencies') ? PREVIOUS : null,
        campaigns: [...campaigns],
        counts: { active: count('active'), paused: count('paused'), ended: count('ended') },
        decisions: decisions.slice(0, 5),
        more_decisions: decisions.length > 5,
        mixed_currencies: reading !== null && currencies.size > 1,
        unread_accounts: accounts
          .filter(({ platform }) => !read.includes(platform))
          .map(({ platform, external_id, name }) => ({ platform, account: external_id, name })),
      };
    },
    decisions: (projectId, before, limit) => {
      const { decisions } = of(projectId);
      const last = before === undefined ? -1 : decisions.findIndex((decision) => decision.id === before);
      if (before !== undefined && last === -1) {
        throw new ApiError(400, 'before: give the id of a decision of this project.');
      }
      const older = decisions.slice(last + 1);
      return { decisions: older.slice(0, limit), more: older.length > limit };
    },
    reply: (projectId, text, turn, start) => {
      const project = of(projectId);
      const line = (seconds: number, from: number, event: EventBody): Scheduled => ({ at: from + seconds * SECOND, event });
      const say = (from: number, words: string): Scheduled[] => [
        line(1.2, from, { turn_id: turn, kind: 'text', data: { text: words } }),
        line(1.4, from, {
          turn_id: turn,
          kind: 'usage',
          data: { input_tokens: 8120, output_tokens: 240, cost_usd: 0.05, seconds: 1.4, agents: 0 },
        }),
        line(1.5, from, { turn_id: turn, kind: 'turn_end', data: {} }),
      ];
      if (text.startsWith('Read the latest ads figures')) {
        if (scene === 'ads-unread' || scene === 'ads-partial') {
          project.campaigns = [...CAMPAIGNS];
        }
        project.readAt = Date.now();
        project.read = ['meta', 'google'];
        project.days = null;
        return { events: say(start, 'The figures are read and on the dashboard. Nothing was changed on the ad platforms.') };
      }
      if (text.startsWith('Set up the ads plan')) {
        return { events: say(start, 'First, what are the ads for? One sentence in your own words is enough, such as “sell 150 tickets by the end of the month”.') };
      }
      if (text.startsWith('Review my ads')) {
        return {
          events: say(
            start,
            'The families campaign sells a ticket for 8.72 USD, and the retargeting for 7.85 USD, both under the 10.86 USD the month averages. I would move the 10 USD a day the paused teaser leaves to the retargeting. Shall I?',
          ),
        };
      }
      const asked = /^(Pause|Resume|Change the budget of) the campaign "[^"]*" \(campaign (\S+) on/.exec(text);
      const campaign = project.campaigns.find((one) => one.campaign === asked?.[2]);
      if (asked === null || campaign === undefined) {
        return null;
      }
      const pausing = asked[1] === 'Pause';
      const [, budget = null, amount = '', span] =
        (asked[1] === 'Change the budget of' ? / to ((\S+) [A-Z]{3} (a day|in total))/.exec(text) : null) ?? [];
      const platform = campaign.platform === 'google' ? 'google' : 'meta';
      const reason = 'You asked for it from the dashboard.';
      const money = Number(amount.replace(/[^\d.]/g, ''));
      const set: Record<string, Argument> =
        budget === null
          ? { status: pausing ? 'PAUSED' : platform === 'meta' ? 'ACTIVE' : 'ENABLED' }
          : platform === 'google'
            ? { budget_amount_micros: Math.round(money * 1_000_000) }
            : { [span === 'a day' ? 'daily_budget' : 'lifetime_budget']: Math.round(money * 100) };
      const logged = loggedOf(platform, 'update_campaign', reason, { campaign_id: campaign.campaign, ...set }, campaign.currency);
      const change = budget === null ? `Status: ${pausing ? 'Active to Paused' : 'Paused to Active'}` : `Budget: ${budget}`;
      return {
        events: [],
        pause: {
          turn,
          at: start + 1.5 * SECOND,
          approval: {
            approval_id: `${turn}-approval`,
            tool: 'ads',
            title: `${platformName(platform)}: update_campaign`,
            detail: logged.detail,
            always: false,
          },
          resume: (answer, answered) => {
            const done = answer !== 'deny';
            counter += 1;
            project.decisions = [
              {
                id: `decision-made-${counter}`,
                at: new Date(answered).toISOString(),
                platform: campaign.platform,
                account: campaign.account,
                tool: 'update_campaign',
                summary: reason,
                ...logged,
                decided_by: 'person',
                outcome: done ? 'done' : 'declined',
                error: '',
                agent: 'ads',
              },
              ...project.decisions,
            ];
            if (done && budget === null) {
              project.campaigns = project.campaigns.map((one) =>
                one.campaign === campaign.campaign ? { ...one, status: pausing ? 'paused' : 'active' } : one,
              );
            }
            return { events: say(answered, done ? `Done: ${campaign.name}. ${change}.` : 'Left as it is.') };
          },
        },
      };
    },
  };
}
