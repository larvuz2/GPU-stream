/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks that the demo's channel holds to the contract's rules (`demoGrowth.ts`), and passes the guard the page reads it through. Run under Node with no page; the package has no test runner, so the file runs
 * as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/growth/demoGrowth.test.ts --file /tmp/growth-demo-test.mjs --platform node
 * node /tmp/growth-demo-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { ApiError } from '../../lib/api';
import { isGrowthOverview } from '../../lib/growth';
import { demoGrowth, dropOf, laneShares, verdictOf } from './demoGrowth';

/**
 * Throws unless two values are written the same.
 *
 * @param got The value.
 * @param want What it should be.
 * @param what What is checked.
 * @throws Error Where they differ.
 */
function same(got: unknown, want: unknown, what: string): void {
  if (JSON.stringify(got) !== JSON.stringify(want)) {
    throw new Error(`${what}: got ${JSON.stringify(got)}, wanted ${JSON.stringify(want)}`);
  }
}

/** Fails where the demo has no plan. */
function planless(): never {
  throw new Error('the demo has a plan');
}

const opened = Date.parse('2027-01-07T12:00:00Z');
const desk = demoGrowth('growth', opened);
const overview = desk.overview('demo-film', ['tiktok', 'instagram']);
same(isGrowthOverview(overview), true, 'the overview passes the guard');
same(overview.posts.length, 20, 'twenty posts');

same(dropOf([[1, 1], [2, 0.8], [3, 0.4], [4, 0.36], [5, 0.3]]).drop, { second: 3, lost: 0.5 }, 'a slow opening loses them at the third second');
same(dropOf([[1, 1], [2, 0.42], [3, 0.4], [4, 0.36], [5, 0.27], [6, 0.1]]), { opening: 0.4, drop: { second: 5, lost: 0.25 } }, 'the drop is from the third second on and not the last');
for (const post of overview.posts) {
  same({ opening: post.opening, drop: post.drop }, dropOf(post.curve), `${post.id}: opening and drop come of the curve`);
  same(post.ratio === null || post.judged, true, `${post.id}: only a judged post has a ratio`);
  if (post.network === 'instagram') {
    same([post.curve.length, post.metrics.profile_visits], [0, null], `${post.id}: what Instagram does not give is null`);
  }
}
for (const network of ['tiktok', 'instagram']) {
  const ratios = overview.posts.flatMap((post) => (post.network === network && post.ratio !== null ? [post.ratio] : [])).sort((a, b) => a - b);
  const middle = ((ratios[(ratios.length - 1) >> 1] ?? 0) + (ratios[ratios.length >> 1] ?? 0)) / 2;
  same([ratios.length >= 4, Math.abs(middle - 1) < 0.02], [true, true], `${network}: the typical judged post is 1`);
}

const shares = laneShares([[8, 8, 8, 8, 8, 8], [0.1, 0.1, 0.1, 0.1, 0.1, 0.1], [0.1, 0.1, 0.1, 0.1, 0.1, 0.1]]);
same([Math.round(shares.reduce((a, b) => a + b, 0) * 1000), shares[1], shares[2]], [1000, 0.1, 0.1], 'no lane under the floor');
same(laneShares([[], []]), [0.5, 0.5], 'lanes with nothing judged split it');
same(overview.lanes.map((lane) => lane.enough), [true, true, true], 'each lane has 3 judged posts');
same(Math.round(overview.lanes.reduce((sum, lane) => sum + lane.share, 0) * 1000), 1000, 'the shares are the whole batch');

same(verdictOf([2, 2], [1, 1, 1]).status, 'testing', 'fewer than 3 with it is testing');
same(verdictOf([1.2, 1.2, 1.2], [1, 1, 1]).status, 'held', '1.15 or more held');
same(verdictOf([0.8, 0.8, 0.8], [1, 1, 1]).status, 'failed', '1/1.15 or less failed');
same(verdictOf([1, 1, 1], [1, 1, 1]).status, 'unclear', 'between is unclear');
same(overview.theories.map((theory) => theory.status), ['held', 'failed', 'unclear', 'testing', 'dropped'], 'a theory in each status');

same(overview.progress.value, overview.posts.filter((post) => Date.parse(post.posted_at) >= opened - 28 * 86_400_000).reduce((sum, post) => sum + (post.metrics.views ?? 0), 0), 'progress sums the 28 days');

same(demoGrowth('growth-new', opened).overview('demo-film', ['tiktok']).plan, null, 'a new channel has no plan');
same(demoGrowth('growth-empty', opened).overview('demo-film', []).posts, [], 'a plan with no posts');
same(demoGrowth('growth-unread', opened).overview('demo-film', []).posts.every((post) => post.read_at === null && post.ratio === null), true, 'unread posts have no numbers');
const closed = demoGrowth('growth-closed', opened);
const plan = closed.overview('demo-film', []).plan;
if (plan !== null) {
  let status = 0;
  try {
    closed.save('demo-film', { ...plan, mode: 'auto' });
  } catch (failure) {
    status = failure instanceof ApiError ? failure.status : 0;
  }
  same(status, 403, 'auto is refused where it is not open');
}
desk.pause('demo-film', true);
same(desk.overview('demo-film', []).plan?.paused, true, 'pause holds the plan');
const { objective, metric, target, networks, lanes, posts_per_week, credits_per_week, notes } = desk.overview('demo-film', []).plan ?? planless();

desk.save('demo-film', { objective, metric, target, networks, lanes, posts_per_week, credits_per_week, notes });
same(desk.overview('demo-film', []).plan?.paused, true, 'saving the form leaves a pause standing');
console.log('growth demo: ok');
