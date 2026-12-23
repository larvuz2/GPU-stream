/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what connecting an ad platform comes to (`adConnect.ts`), which run under Node with no
 * page. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/adConnect.test.ts --file /tmp/ad-connect-test.mjs --platform node
 * node /tmp/ad-connect-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { AdAccount } from '../lib/api';
import { adName, adWaysFor, arrivedWith, freshOf, settledOf, whenBack, type Presence } from './adConnect';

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

/** A Meta ad account the project can reach. */
const CLUB: AdAccount = {
  id: 'club',
  platform: 'meta',
  external_id: 'act_1',
  name: 'Short Film Club',
  currency: 'USD',
  via: 'pipeboard',
  needs_reconnect: false,
  connected_at: '2026-12-01T00:00:00Z',
};

/** A Google Ads account that needs signing in again. */
const SEARCH: AdAccount = { ...CLUB, id: 'search', platform: 'google', external_id: '7', name: ' ', needs_reconnect: true };

/** A stand-in for a page that a check puts in front of the person and takes away. */
class Page implements Presence {
  /** Whether it is in front. */
  front = true;
  /** Who is told of a change. */
  private readonly told = new Set<() => void>();

  /** Whether the page is in front. */
  present = (): boolean => this.front;

  /**
   * Tells of each change.
   *
   * @param changed Who to tell.
   * @returns Stops telling.
   */
  watch = (changed: () => void): (() => void) => {
    this.told.add(changed);
    return () => {
      this.told.delete(changed);
    };
  };

  /**
   * Puts the page in front, or takes it away, telling twice as a browser does of visibility and focus.
   *
   * @param front Whether it is in front now.
   */
  move(front: boolean): void {
    this.front = front;
    for (const tell of [...this.told]) {
      tell();
    }
    for (const tell of [...this.told]) {
      tell();
    }
  }
}

check('a platform is offered only once both the deployment and the account say so', () => {
  const health = { ads: { meta: ['pipeboard'], google: ['pipeboard'] } } as const;
  same(adWaysFor(health, { ads_open: true }), health.ads, 'both say so');
  same(adWaysFor(health, { ads_open: false }), {}, 'ads are the team’s, and the person is not on it');
  same(adWaysFor(health, null), {}, 'the account is not read yet');
  same(adWaysFor(health, {}), {}, 'the account does not say');
  same(adWaysFor(null, { ads_open: true }), {}, 'the health is not read yet');
  same(adWaysFor({ ads: {} }, { ads_open: true }), {}, 'the deployment has no way');
});

check('an account is just connected where it is new or reachable again, and only on its platform', () => {
  const settled = settledOf([CLUB, SEARCH], 'google');
  same(settled, [], 'one that needs a reconnect is not settled');
  const now = [CLUB, { ...SEARCH, needs_reconnect: false }];
  same(freshOf(now, 'google', settled).map((one) => one.id), ['search'], 'reconnected');
  same(freshOf(now, 'meta', settledOf([CLUB], 'meta')), [], 'nothing new on the other platform');
  same(freshOf([CLUB, SEARCH], 'google', []), [], 'one still lapsed is not connected');
});

check('a sync that found nothing new keeps the sign-in to check again, and says so rather than failing', () => {
  const signIn = { platform: 'meta', settled: ['club'], blocked: null } as const;
  same(arrivedWith('meta', [], signIn), { platform: 'meta', phase: 'nothing', signIn }, 'nothing new');
  same(arrivedWith('meta', [CLUB], signIn), { platform: 'meta', phase: 'connected', first: CLUB, fresh: [CLUB] }, 'connected');
});

check('an account with no name goes by its id', () => {
  same([adName(CLUB), adName(SEARCH)], ['Short Film Club', '7'], 'names');
});

check('coming back is told once, and only after the page was left', () => {
  const page = new Page();
  let times = 0;
  whenBack(page, () => {
    times += 1;
  });
  page.move(true);
  same(times, 0, 'never left');
  page.move(false);
  same(times, 0, 'away');
  page.move(true);
  same(times, 1, 'back');
  page.move(false);
  page.move(true);
  same(times, 1, 'back again');
});

check('a page already left counts as left, and one no longer waited on is not told', () => {
  const page = new Page();
  page.front = false;
  let times = 0;
  whenBack(page, () => {
    times += 1;
  });
  const stop = whenBack(page, () => {
    times += 10;
  });
  stop();
  page.move(true);
  same(times, 1, 'told once, and not by the one stopped');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
