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

const PLAN = { objective: 'Sell tickets', budget: 1500, currency: 'USD', period: 'month', kpis: ['cost_per_result', 'spend'], notes: '', created_at: '2027-01-01T08:00:00Z', updated_at: '2027-01-02T08:00:00Z' };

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
  result_name: 'purchases',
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
  error: '',
  agent: 'ads',
};

/** An overview with everything in it. */
const OVERVIEW = {
  plan: PLAN,
  read_at: '2027-01-04T12:00:00Z',
  reading: { since: '2027-01-01', until: '2027-01-04' },
  period: { since: '2027-01-01', until: '2027-01-31', budget: 1500, currency: 'USD', spent: 412.5, share: 0.275 },
  totals: TOTALS,
  previous: null,
  campaigns: [CAMPAIGN],
  counts: { active: 3, paused: 2, ended: 1 },
  decisions: [DECISION],
  more_decisions: true,
  mixed_currencies: false,
};

/** `GET /overview` with a reading, as the control plane's tests have it. */
const SERVED_READ = String.raw`{"plan":{"objective":"Sell the spring line","budget":1500,"currency":"USD","period":"month","kpis":["cost_per_result","spend"],"notes":"No discounts","created_at":"2026-12-23T03:18:33.079012Z","updated_at":"2026-12-23T03:18:33.078994Z"},"read_at":"2027-01-04T09:30:00.250000Z","reading":{"since":"2026-12-01","until":"2026-12-23"},"period":{"since":"2026-12-01","until":"2026-12-31","budget":1500,"currency":"USD","spent":412.5,"share":0.275},"totals":{"spend":412.5,"results":25,"clicks":315,"impressions":15000,"cost_per_result":16.5,"roas":4,"ctr":0.021,"cpc":1.3095,"cpm":27.5},"previous":null,"campaigns":[{"platform":"meta","account":"act_1234","campaign":"c1","name":"Spring","status":"active","spend":412.5,"results":25,"cost_per_result":16.5,"clicks":315,"ctr":0.021,"impressions":15000,"result_name":"purchases","currency":"USD"}],"counts":{"active":1,"paused":0,"ended":0},"decisions":[{"id":"3bf0b1b7-1c4c-4634-a41b-720a624b5169","platform":"meta","account":"act_1234","tool":"update_adset","summary":"This ad set costs twice what the others do for each sale.","detail":"Changes Meta Ads, on the account Mara Films (act_1234, EUR), with update_adset. Reason: This ad set costs twice what the others do for each sale. Arguments: {\"account_id\": \"act_1234\", \"status\": \"PAUSED\"} Any spend is billed by Meta to your own ad account; you are asked again for every change.","decided_by":"person","outcome":"done","error":"","agent":"","at":"2026-12-23T03:18:33.161902Z"}],"more_decisions":false,"mixed_currencies":false}`;

/** `GET /overview` with a plan and nothing read, as the control plane's tests have it. */
const SERVED_UNREAD = String.raw`{"plan":{"objective":"Sell the spring line","budget":1500,"currency":"USD","period":"month","kpis":["cost_per_result","spend"],"notes":"No discounts","created_at":"2026-12-23T03:18:33.079012Z","updated_at":"2026-12-23T03:18:33.078994Z"},"read_at":null,"reading":null,"period":{"since":"2026-12-01","until":"2026-12-31","budget":1500,"currency":"USD","spent":null,"share":null},"totals":null,"previous":null,"campaigns":[],"counts":{"active":0,"paused":0,"ended":0},"decisions":[],"more_decisions":false,"mixed_currencies":false}`;

check('The control plane’s own answers are taken', () => {
  const read: unknown = JSON.parse(SERVED_READ);
  same(isAdsOverview(read), true, 'read');
  same(isAdsOverview(JSON.parse(SERVED_UNREAD)), true, 'unread');
  same(isAdsDecisionPage({ decisions: isAdsOverview(read) ? read.decisions : null, more: false }), true, 'decisions');
});

check('A reading’s days, a campaign’s kind of result, and whether decisions follow must be said', () => {
  same(isAdsOverview({ ...OVERVIEW, reading: undefined }), false, 'reading left out');
  same(isAdsOverview({ ...OVERVIEW, reading: { since: '2027-01-01', until: 'today' } }), false, 'no day');
  same(isAdsOverview({ ...OVERVIEW, more_decisions: undefined }), false, 'more left out');
  same(isAdsOverview({ ...OVERVIEW, campaigns: [{ ...CAMPAIGN, result_name: null }] }), true, 'kind not known');
  same(isAdsOverview({ ...OVERVIEW, campaigns: [{ ...CAMPAIGN, result_name: undefined }] }), false, 'kind left out');
});

check('An overview and a page of decisions are taken', () => {
  same(isAdsOverview(OVERVIEW), true, 'overview');
  same(isAdsDecisionPage({ decisions: [DECISION], more: true }), true, 'decisions');
});

check('A project with no plan and no reading is taken', () => {
  const bare = { ...OVERVIEW, plan: null, read_at: null, reading: null, period: null, totals: null, campaigns: [], decisions: [] };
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
