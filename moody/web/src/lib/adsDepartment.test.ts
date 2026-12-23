/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what the page takes of a project’s ads (`adsDepartment.ts`), which run under Node with no
 * page. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/adsDepartment.test.ts --file /tmp/ads-department-test.mjs --platform node
 * node /tmp/ads-department-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { AD_METRICS, isAdsDecisionPage, isAdsOverview, isAdsPlan } from './adsDepartment';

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

const PLAN = { objective: 'Sell tickets', budget: 1500, currency: 'USD', period: 'month', kpis: ['cost_per_result', 'spend'], notes: '' };

const TOTALS = {
  spend: 412.5,
  results: 38,
  cost_per_result: 10.86,
  roas: null,
  clicks: 1250,
  ctr: 0.021,
  cpc: 0.33,
  impressions: 59500,
  cpm: 6.93,
};

const CAMPAIGN = {
  platform: 'meta',
  account: 'act_1',
  campaign: 'c1',
  name: 'Families',
  status: 'active',
  spend: 120,
  results: 12,
  cost_per_result: 10,
  clicks: 300,
  ctr: 0.02,
  impressions: 15000,
  currency: 'USD',
};

const DECISION = {
  id: 'd1',
  at: '2027-01-04T12:00:00Z',
  platform: 'meta',
  account: 'act_1',
  tool: 'update_campaign',
  summary: 'It costs twice the others.',
  detail: 'Pause Families',
  decided_by: 'person',
  outcome: 'done',
  error: null,
  agent: 'ads',
};

/** The overview the contract gives as its example. */
const OVERVIEW = {
  plan: PLAN,
  read_at: '2027-01-04T12:00:00Z',
  period: { since: '2027-01-01', until: '2027-01-31', budget: 1500, currency: 'USD', spent: 412.5, share: 0.275 },
  totals: TOTALS,
  previous: null,
  campaigns: [CAMPAIGN],
  counts: { active: 3, paused: 2, ended: 1 },
  decisions: [DECISION],
  mixed_currencies: false,
};

check('The contract’s example is taken', () => {
  same(isAdsOverview(OVERVIEW), true, 'overview');
  same(isAdsDecisionPage({ decisions: [DECISION], more: true }), true, 'decisions');
});

check('A project with no plan and no reading is taken', () => {
  const bare = { ...OVERVIEW, plan: null, read_at: null, period: null, totals: null, campaigns: [], decisions: [] };
  same(isAdsOverview(bare), true, 'bare');
  same(isAdsOverview({ ...OVERVIEW, period: { ...OVERVIEW.period, spent: null, share: null } }), true, 'plan with nothing read');
});

check('A figure the platform did not give is null, and one left out is refused', () => {
  same(isAdsOverview({ ...OVERVIEW, campaigns: [{ ...CAMPAIGN, results: null, cost_per_result: null }] }), true, 'null');
  same(isAdsOverview({ ...OVERVIEW, campaigns: [{ ...CAMPAIGN, results: undefined }] }), false, 'left out');
  same(isAdsOverview({ ...OVERVIEW, campaigns: [{ ...CAMPAIGN, spend: '120' }] }), false, 'a word for a number');
});

check('Totals carry every metric', () => {
  for (const metric of AD_METRICS) {
    same(isAdsOverview({ ...OVERVIEW, totals: { ...TOTALS, [metric]: undefined } }), false, metric);
  }
});

check('A value outside its set is refused, and a platform the page does not know is not', () => {
  same(isAdsOverview({ ...OVERVIEW, campaigns: [{ ...CAMPAIGN, status: 'running' }] }), false, 'status');
  same(isAdsDecisionPage({ decisions: [{ ...DECISION, outcome: 'ok' }], more: false }), false, 'outcome');
  same(isAdsDecisionPage({ decisions: [{ ...DECISION, decided_by: 'clock' }], more: false }), false, 'decider');
  same(isAdsDecisionPage({ decisions: [{ ...DECISION, at: 'yesterday' }], more: false }), false, 'moment');
  same(isAdsOverview({ ...OVERVIEW, campaigns: [{ ...CAMPAIGN, platform: 'tiktok' }] }), true, 'platform');
});

check('A plan is refused with a metric not known, more than four, or a period not known', () => {
  same(isAdsPlan(PLAN), true, 'plan');
  same(isAdsPlan({ ...PLAN, kpis: ['likes'] }), false, 'metric');
  same(isAdsPlan({ ...PLAN, kpis: AD_METRICS.slice(0, 5) }), false, 'five');
  same(isAdsPlan({ ...PLAN, period: 'day' }), false, 'period');
});

check('An error’s body is not an overview', () => {
  same([null, [], {}, { detail: 'No such project.' }].map(isAdsOverview), [false, false, false, false], 'bodies');
});

console.log(`${passed.length} checks passed:\n  ${passed.join('\n  ')}`);
