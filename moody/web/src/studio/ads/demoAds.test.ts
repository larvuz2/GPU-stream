/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks that the demo's ads (`demoAds.ts`) are what the control plane would answer, which run under
 * Node with no page. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/ads/demoAds.test.ts --file /tmp/ads-demo-test.mjs --platform node
 * node /tmp/ads-demo-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { AD_METRICS, isAdsDecisionPage, isAdsOverview, type AdsOverview } from '../../lib/adsDepartment';
import type { AdAccount } from '../../lib/api';
import { AD_ACCOUNTS, demoAds } from './demoAds';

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

/** The film's ad accounts, as `demo.ts` connects them. */
const ACCOUNTS: readonly AdAccount[] = (['meta', 'google'] as const).map((platform) => ({
  id: `ad-${platform}`,
  platform,
  ...AD_ACCOUNTS[platform],
  via: 'pipeboard',
  needs_reconnect: false,
  connected_at: '2027-01-01T00:00:00Z',
}));

/**
 * The film's overview in a scene.
 *
 * @param scene The scene.
 * @returns The overview.
 */
function shown(scene: string): AdsOverview {
  return demoAds(scene, Date.now()).overview('demo-film', ACCOUNTS);
}

check('Every scene’s answers are ones the page takes from the control plane', () => {
  for (const scene of ['ads-plan', 'ads-unread', 'ads-partial', 'ads-currencies', 'ads-stale', 'ads-quiet', 'ads-before', 'ads-kinds', 'ads-foreign']) {
    same(isAdsOverview(shown(scene)), true, scene);
    same(isAdsDecisionPage(demoAds(scene, Date.now()).decisions('demo-film', undefined, 50)), true, `${scene} decisions`);
  }
});

check('Accounts read to have no campaign spent nothing, as the control plane answers a reading that holds none', () => {
  const { totals, period, campaigns, counts, unread_accounts } = shown('ads-quiet');
  const served = { spend: 0, results: 0, cost_per_result: null, roas: null, clicks: 0, ctr: null, cpc: null, impressions: 0, cpm: null };
  same(AD_METRICS.map((metric) => totals?.[metric]), AD_METRICS.map((metric) => served[metric]), 'totals');
  same([period?.spent, period?.share, campaigns, counts], [0, 0, [], { active: 0, paused: 0, ended: 0 }], 'the rest');
  same(unread_accounts, [], 'both were read');
});

check('A scene with one account read names the other', () => {
  same(shown('ads-partial').unread_accounts, [{ platform: 'google', account: '482-915-3076', name: 'Short Film Club · Search' }], 'partial');
  same([shown('ads-unread').unread_accounts.length, shown('ads-plan').unread_accounts.length], [2, 0], 'none and all');
});

check('A decision’s texts are in the format the control plane writes', () => {
  const [first, , words, micros] = demoAds('ads-plan', Date.now()).decisions('demo-film', undefined, 50).decisions;
  same(
    [first?.change, words?.change, micros?.change],
    [
      'update_campaign on Short Film Club. campaign_id: 120211870042180; daily_budget: 2500 (USD, in the unit the tool takes)',
      'add_keywords on Short Film Club · Search. customer_id: 482-915-3076; ad_group_id: 164203387215; keywords: 1 item',
      'create_pmax_campaign on Short Film Club · Search. customer_id: 482-915-3076; name: Performance Max · Tickets; budget_amount_micros: 5000000 (5.00 USD); status: PAUSED',
    ],
    'lines',
  );
  same(
    first?.detail,
    'Changes Meta Ads, on the account Short Film Club (act_120208815530491, USD), with update_campaign. Reason: Move 10 USD a day to the families campaign: it sells a ticket for 8.72 USD, the best of the four running. Money in it: daily_budget 2500 (USD, in the unit the tool takes). Arguments: {"campaign_id": "120211870042180", "daily_budget": 2500} Any spend is billed by Meta to your own ad account; you are asked again for every change.',
    'card',
  );
});

console.log(`${passed.length} checks passed:\n  ${passed.join('\n  ')}`);
