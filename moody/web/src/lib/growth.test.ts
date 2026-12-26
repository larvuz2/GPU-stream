/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the guard of Growth's wire shapes (`growth.ts`): a figure not given is `null`, never missing or a word. Run under Node with no page; the package has no test runner, so the file runs
 * as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/growth.test.ts --file /tmp/growth-lib-test.mjs --platform node
 * node /tmp/growth-lib-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { isGrowthOverview, isGrowthPost } from './growth';

/**
 * Throws unless a check holds.
 *
 * @param holds The check.
 * @param what What is checked.
 * @throws Error Where it does not hold.
 */
function check(holds: boolean, what: string): void {
  if (!holds) {
    throw new Error(what);
  }
}

const empty = {
  auto_open: false,
  connected: [],
  plan: null,
  week: { since: '2027-01-04', until: '2027-01-10', posts: 0, credits: 0 },
  progress: { since: '2026-12-13', until: '2027-01-09', posts: 0, read: 0, value: null, typical: null, typical_before: null },
  posts: [],
  lanes: [],
  theories: [],
  runs: [],
};
check(isGrowthOverview(empty), 'an empty channel is an overview');
check(!isGrowthOverview({ ...empty, connected: 'tiktok' }), 'connected is a list');
check(!isGrowthOverview({ ...empty, plan: {} }), 'a plan has its fields');

const post = {
  id: 'p', network: 'tiktok', url: null, posted_at: '2027-01-05T10:00:00Z', title: '', caption: '', asset_id: null, tag: null,
  seconds: null, lane: '', hook: '', theory_id: null, status: 'live', read_at: null, judged: false, ratio: null,
  metrics: { views: null, likes: null, comments: null, shares: null, saves: null, profile_visits: null, followers: null, watched_seconds: null, finished: null, skipped: null },
  curve: [[1, 0.92], [2, 0.81]], opening: null, drop: null, sources: [],
};
check(isGrowthPost(post), 'a post as the contract writes it');
check(!isGrowthPost({ ...post, metrics: { ...post.metrics, saves: undefined } }), 'a figure left out is not null');
check(!isGrowthPost({ ...post, curve: [[1]] }), 'a point is a second and a share');
check(!isGrowthPost({ ...post, status: 'gone' }), 'an unknown status is refused');
check(isGrowthOverview({ ...empty, posts: [post] }), 'an overview with a post');
console.log('growth wire: ok');
