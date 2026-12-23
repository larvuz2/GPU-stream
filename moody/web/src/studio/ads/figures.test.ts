/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of how the ads figures read (`figures.ts`), which run under Node with no
 * page. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/ads/figures.test.ts --file /tmp/ads-figures-test.mjs --platform node
 * node /tmp/ads-figures-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { AD_METRICS, type AdCampaign, type AdsDecision, type AdsOverview } from '../../lib/adsDepartment';
import {
  agoText,
  changeOf,
  countText,
  coversPeriod,
  isStale,
  kindNote,
  kindsText,
  metricOrder,
  metricText,
  moneyText,
  pressColumn,
  rateText,
  readingText,
  refusalText,
  resultKinds,
  senseOf,
  shareText,
  sortCampaigns,
  spanText,
  spendShare,
  spentText,
  unreadText,
  unspentText,
  unsummedText,
  withOlder,
} from './figures';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check; it throws where the behavior does not hold.
 */
function check(name: string, body: () => void): void {
  body();
  passed.push(name);
}

/**
 * Fails a check unless two values are written the same as JSON.
 *
 * @param actual What the code gave.
 * @param wanted What it should give.
 * @param message What failed.
 * @throws Error Where they differ.
 */
function same(actual: unknown, wanted: unknown, message: string): void {
  const [one, two] = [JSON.stringify(actual), JSON.stringify(wanted)];
  if (one !== two) {
    throw new Error(`${message}: ${one} is not ${two}`);
  }
}

/**
 * Makes a campaign.
 *
 * @param name Its name.
 * @param spend What it spent.
 * @param fields What else sets it apart.
 * @returns The campaign.
 */
function campaign(name: string, spend: number | null, fields: Partial<AdCampaign> = {}): AdCampaign {
  return {
    platform: 'meta',
    account: 'act_1',
    campaign: name,
    name,
    status: 'active',
    spend,
    results: null,
    cost_per_result: null,
    clicks: null,
    ctr: null,
    impressions: null,
    result_name: null,
    currency: 'USD',
    ...fields,
  };
}

/**
 * Makes a decision.
 *
 * @param id Its identifier.
 * @returns The decision.
 */
function decision(id: string): AdsDecision {
  return {
    id,
    at: '2027-01-04T12:00:00Z',
    platform: 'meta',
    account: 'act_1',
    tool: 'update_campaign',
    summary: '',
    change: '',
    detail: '',
    decided_by: 'person',
    outcome: 'done',
    error: '',
    agent: '',
  };
}

const names = (list: readonly AdCampaign[]): string[] => list.map((one) => one.name);

check('A figure not given is a dash and never zero', () => {
  same(AD_METRICS.map((metric) => metricText(metric, null, 'USD')), AD_METRICS.map(() => '–'), 'none');
  same([moneyText(0, 'USD'), countText(0), rateText(0), shareText(0)], ['$0.00', '0', '0.00%', '0%'], 'zero');
});

check('Money is written in its own currency, large and small', () => {
  same([moneyText(412.5, 'USD'), moneyText(2480.5, 'MXN'), moneyText(1200, 'JPY')], ['$412.50', 'MX$2,480.50', '¥1,200'], 'currencies');
  same([moneyText(1500, 'USD', true), moneyText(412.5, 'USD', true)], ['$1,500', '$412.50'], 'short');
  same([moneyText(1284560.42, 'USD', true), moneyText(1284560.42, 'USD')], ['$1.3M', '$1,284,560.42'], 'large');
  same(moneyText(0.00321, 'USD'), '$0.0032', 'under a cent');
  same(moneyText(12, ''), '12.00', 'no currency');
});

check('Counts, rates, and returns are written in their own unit', () => {
  same([countText(1250), countText(12.5), countText(2904417220, true)], ['1,250', '12.5', '2.9B'], 'counts');
  same([metricText('ctr', 0.021, 'USD'), metricText('roas', 3.4, 'USD')], ['2.10%', '3.40×'], 'rate and return');
  same([shareText(0.275), shareText(0.004), shareText(1.2)], ['28%', '<1%', '120%'], 'shares');
});

check('Lower is better for the costs, higher for what ads bring, and spend is neither', () => {
  same(
    AD_METRICS.map(senseOf),
    ['neither', 'up', 'down', 'up', 'up', 'up', 'down', 'up', 'down'],
    'senses',
  );
  same(changeOf('cost_per_result', 8, 10), { way: 'down', tone: 'good', text: '−20%' }, 'cheaper');
  same(changeOf('cpc', 12, 10), { way: 'up', tone: 'bad', text: '+20%' }, 'dearer');
  same(changeOf('results', 12, 10), { way: 'up', tone: 'good', text: '+20%' }, 'more');
  same(changeOf('ctr', 0.019, 0.02), { way: 'down', tone: 'bad', text: '−5%' }, 'fewer clicks');
  same(changeOf('spend', 12, 10), { way: 'up', tone: 'neutral', text: '+20%' }, 'spend');
});

check('A change with nothing before is none, and one too small to write is level', () => {
  same([changeOf('results', 3, 0), changeOf('results', null, 3), changeOf('results', 3, null)], [null, null, null], 'none');
  same(changeOf('clicks', 100001, 100000), { way: 'level', tone: 'neutral', text: '0%' }, 'level');
});

check('The plan’s metrics come first, in its order, each metric once', () => {
  same(metricOrder(['ctr', 'spend']).slice(0, 3), ['ctr', 'spend', 'results'], 'first');
  same(metricOrder(['ctr', 'spend']).length, AD_METRICS.length, 'once');
});

check('Campaigns are ordered by figure, with one that has none last either way', () => {
  const list = [campaign('B', 5), campaign('None', null), campaign('A', 5), campaign('C', 9)];
  same(names(sortCampaigns(list, { by: 'spend', descending: true }, 'USD')), ['C', 'A', 'B', 'None'], 'down');
  same(names(sortCampaigns(list, { by: 'spend', descending: false }, 'USD')), ['A', 'B', 'C', 'None'], 'up');
  same(names(list), ['B', 'None', 'A', 'C'], 'the list given is left as it is');
});

check('Money in two currencies is never compared', () => {
  const list = [campaign('Pesos', 900, { currency: 'MXN' }), campaign('Dollars', 5), campaign('More pesos', 950, { currency: 'MXN' })];
  same(names(sortCampaigns(list, { by: 'spend', descending: true }, 'USD')), ['Dollars', 'More pesos', 'Pesos'], 'order');
  same([spendShare(list[1] ?? campaign('', null), list), shareText(spendShare(campaign('x', 925, { currency: 'MXN' }), list))], [1, '50%'], 'shares');
});

check('Campaigns are ordered by status, active first, and by name', () => {
  const list = [campaign('Z', 1, { status: 'ended' }), campaign('Ad 10', 1, { status: 'paused' }), campaign('ad 2', 1)];
  same(names(sortCampaigns(list, { by: 'status', descending: false }, 'USD')), ['ad 2', 'Ad 10', 'Z'], 'status');
  same(names(sortCampaigns(list, { by: 'name', descending: false }, 'USD')), ['ad 2', 'Ad 10', 'Z'], 'name');
});

check('A second press on a column turns it round, and a first starts from its greatest figure', () => {
  const first = pressColumn({ by: 'name', descending: false }, 'ctr');
  same([first, pressColumn(first, 'ctr'), pressColumn(first, 'name')], [
    { by: 'ctr', descending: true },
    { by: 'ctr', descending: false },
    { by: 'name', descending: false },
  ], 'presses');
});

check('A reading says how old it is, and is stale past a day', () => {
  const now = Date.parse('2027-01-04T12:00:00Z');
  same(
    ['2027-01-04T12:00:30Z', '2027-01-04T11:48:00Z', '2027-01-04T10:00:00Z', '2027-01-03T11:00:00Z', '2027-01-01T12:00:00Z'].map((at) => agoText(at, now)),
    ['just now', '12 min ago', '2 h ago', '1 day ago', '3 days ago'],
    'ages',
  );
  same([isStale('2027-01-03T12:00:00Z', now), isStale('2027-01-03T11:59:00Z', now)], [false, true], 'stale');
});

check('A period reads as its own days wherever the person is', () => {
  same(spanText('2027-01-01', '2027-01-31').replaceAll(/\s/g, ' '), 'Jan 1 – 31', 'month');
});

/**
 * Makes an overview of December's plan in dollars.
 *
 * @param fields What sets it apart.
 * @returns The overview.
 */
function overview(fields: Partial<AdsOverview> = {}): AdsOverview {
  return {
    plan: {
      objective: 'Sell',
      budget: 1500,
      currency: 'USD',
      period: 'month',
      kpis: ['results'],
      notes: '',
      created_at: '2026-12-01T00:00:00Z',
      updated_at: '2026-12-01T00:00:00Z',
    },
    read_at: '2026-12-23T00:00:00Z',
    reading: { since: '2026-12-01', until: '2026-12-23' },
    period: { since: '2026-12-01', until: '2026-12-31', budget: 1500, currency: 'USD', spent: null, share: null },
    totals: null,
    previous: null,
    campaigns: [],
    counts: { active: 0, paused: 0, ended: 0 },
    decisions: [],
    more_decisions: false,
    mixed_currencies: false,
    unread_accounts: [],
    ...fields,
  };
}

check('The days read are said, and that they are over where the period began after them', () => {
  const plain = (text: string | null): string | null => text?.replaceAll(/\s/g, ' ') ?? null;
  const before = overview({ reading: { since: '2026-11-01', until: '2026-11-30' } });
  same([overview(), before, overview({ reading: null })].map((one) => plain(readingText(one))), ['Dec 1 – 23', 'Nov 1 – 30, before this month', null], 'days');
  same([overview(), before, overview({ reading: null })].map(coversPeriod), [true, false, false], 'covers');
  same(
    [overview(), before, overview({ reading: null })].map(unspentText),
    ['No spend in USD', 'Spend not read for this month', 'No spend read yet'],
    'why nothing is spent',
  );
  const lately = overview({ reading: { since: '2026-12-10', until: '2026-12-23' } });
  same([plain(readingText(lately)), unspentText(lately)], ['Dec 10 – 23', 'Spend not read for this month'], 'part of the period');
});

check('Accounts not read are named, and the part spent is then of those read alone', () => {
  const unread_accounts = [
    { platform: 'meta', account: 'act_1', name: 'Shop' },
    { platform: 'google', account: '482-915-3076', name: '' },
  ];
  const period = { since: '2026-12-01', until: '2026-12-31', budget: 1500, currency: 'USD', spent: 412.5, share: 0.275 };
  same([unreadText(overview()), unreadText(overview({ unread_accounts }))], [null, 'Not read yet: Shop and 482-915-3076'], 'names');
  same(
    [overview(), overview({ period }), overview({ period, unread_accounts })].map(spentText),
    [null, '28% spent', '28% in accounts read'],
    'part',
  );
  same(unspentText(overview({ unread_accounts })), 'No spend in USD read yet', 'none read');
});

check('Figures read in another currency than the plan’s are said not to be added up, never to be missing', () => {
  const campaigns = [campaign('A', 5, { currency: 'MXN' })];
  same(unsummedText(overview({ campaigns })), 'Your ad accounts spend in MXN and your plan is in USD, so their figures are not added up.', 'plan');
  same(unsummedText(overview({ campaigns, plan: null })), 'Your ad accounts use different currencies, so their figures are not added up.', 'no plan');
  same(unsummedText(overview({ reading: null })), null, 'nothing read');
});

check('Results are named where every campaign counts the same, and never for a part of them', () => {
  const of = (name: string, results: number | null, result_name: string | null, currency = 'USD'): AdCampaign =>
    campaign(name, 1, { results, result_name, currency });
  const sale = of('A', 3, 'purchases');
  same(resultKinds([sale, of('B', 1, 'Purchases'), of('C', 0, 'leads'), of('D', null, null)], 'USD'), ['purchases'], 'same');
  same(resultKinds([sale, of('B', 9, 'leads', 'MXN')], 'USD'), ['purchases'], 'another currency is not in the sum');
  same(resultKinds([sale, of('B', 9, 'video_views')], 'USD'), ['purchases', 'video views'], 'different');
  same([resultKinds([sale, of('B', 9, null)], 'USD'), resultKinds([], 'USD')], [[], []], 'not known');
  same(
    [kindNote('results', ['leads']), kindNote('cost_per_result', ['leads']), kindNote('cost_per_result', ['leads', 'sales']), kindNote('spend', ['leads', 'sales'])],
    ['leads', null, 'Different kinds together', null],
    'notes',
  );
  same([kindsText(['leads']), kindsText(['leads', 'sales'])?.startsWith('Your campaigns count different results: leads and sales.')], [null, true], 'sentence');
});

check('A refusal names the field as the form does', () => {
  same(refusalText('budget: give a number greater than 0 and at most 1,000,000,000.'), 'Budget: give a number greater than 0 and at most 1,000,000,000.', 'field');
  same(refusalText('kpis: give one to 4.'), 'Figures to watch: give one to 4.', 'metrics');
  same([refusalText('Ads are not switched on.'), refusalText('Not yet: wait.')], ['Ads are not switched on.', 'Not yet: wait.'], 'other sentences');
});

check('Older decisions stay under newer ones, and go where a gap opened between them', () => {
  const ids = (list: readonly AdsDecision[]): string => list.map((one) => one.id).join('');
  const held = ['c', 'b', 'a'].map(decision);
  same(ids(withOlder(['d', 'c'].map(decision), held)), 'dcba', 'joined');
  same(ids(withOlder(['z', 'y'].map(decision), held)), 'zy', 'gap');
  same(ids(withOlder([], held)), '', 'none');
});

console.log(`${passed.length} checks passed:\n  ${passed.join('\n  ')}`);
