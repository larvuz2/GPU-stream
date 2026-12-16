/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the promotion rules the admin page shows before a write (`strategy.ts`), which run under
 * Node with no page.
 *
 * They hold what the promotion dialog works out for a promotion that sets a price on each plan: the
 * bounds of each price, the saving each card will show, the public card's line and the cost floor
 * from the set price rather than a percent, the whole promotion's rules, and the words a promotion
 * is listed with, for a percent, for prices, and for a promotion from a control plane that predates
 * prices. They also hold that a version's credits a week are weighed against a price a month over
 * the month they come to, in the cost floor and in the most a price may give. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/admin/strategy.test.ts --file /tmp/strategy-test.mjs --platform node
 * node /tmp/strategy-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { AdminPlan, NewPromotion } from './api';
import { monthCredits } from '../lib/catalog';
import {
  belowCost,
  CREDITS_PER_DOLLAR_MOST,
  fixedPriceProblem,
  mostWeekCredits,
  promotionCard,
  promotionProblem,
  promotionTerms,
  savingPercent,
  versionProblem,
} from './strategy';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function expect(condition: boolean, message: string): asserts condition {
  if (!condition) {
    throw new Error(message);
  }
}

const NOW = Date.parse('2026-12-15T12:00:00Z');

/**
 * Makes a plan on sale with one version in effect.
 *
 * @param id Its id.
 * @param name Its name.
 * @param monthly Its monthly price, in cents.
 * @param weekCredits Its credits a week.
 * @returns The plan.
 */
function plan(id: string, name: string, monthly: number, weekCredits: number): AdminPlan {
  return {
    id,
    name,
    blurb: '',
    featured: false,
    sort: 0,
    on_sale: true,
    current_version: 1,
    versions: [
      {
        version: 1,
        monthly_cents: monthly,
        annual_cents: Math.round(monthly * 12 * 0.85),
        week_credits: weekCredits,
        effective_at: new Date(NOW - 86_400_000).toISOString(),
        stripe: { month: null, year: null },
        subscribers: 0,
      },
    ],
    subscribers: { month: 0, year: 0 },
  };
}

const PLANS = [plan('lite', 'Lite', 3_000, 462), plan('plus', 'Plus', 14_000, 2_423), plan('ultra', 'Ultra', 30_000, 5_077)];
const [LITE, PLUS] = PLANS;
expect(LITE !== undefined && PLUS !== undefined, 'the fixture has its plans');

expect(fixedPriceProblem('Lite', 2_000, 3_000) === null, 'a price under the list price is taken');
expect(fixedPriceProblem('Lite', 3_000, 3_000)?.includes('under its list price') === true, 'a price at the list price is refused');
expect(fixedPriceProblem('Lite', 99, 3_000)?.includes('at least $1') === true, 'a price under a dollar is refused');
expect(fixedPriceProblem('Lite', 2_000.5, 3_000) !== null, 'a price in part of a cent is refused');
expect(fixedPriceProblem('Lite', 299, 3_000)?.includes('at most 90% off') === true, 'a price more than 90% off is refused');
expect(fixedPriceProblem('Lite', 300, 3_000) === null, 'a price exactly 90% off is taken');

expect(savingPercent(2_000, 3_000) === 33, 'Lite at $20 against $30 saves 33%');
expect(savingPercent(10_000, 14_000) === 28, 'Plus at $100 against $140 saves 28%, rounded down as the control plane rounds');
expect(savingPercent(20_000, 30_000) === 33, 'Ultra at $200 against $300 saves 33%');

expect(
  promotionCard(LITE, 'month', { cents: 2_000 }, 3, NOW) ===
    'Lite monthly: $30 crossed out (the regular price), $20/month for 3 months, then $30/month.',
  'the card preview of a set price crosses out the list price beside the set price',
);
expect(
  promotionCard(LITE, 'month', { percent: 20 }, 3, NOW) ===
    'Lite monthly: $30 crossed out (the regular price), $24/month for 3 months, then $30/month.',
  'the card preview of a percent off takes it off the list price',
);
const below = belowCost('Plus', { monthly_cents: 14_000, annual_cents: null, week_credits: 2_423 }, 0.01, { cents: 10_000 });
expect(below.length === 1 && below[0]?.label === 'Plus monthly at $100', 'a set price under the cost floor is named with its price');
expect(
  belowCost('Plus', { monthly_cents: 14_000, annual_cents: null, week_credits: 2_423 }, 0.009, { cents: 10_000 }).length === 0,
  'a set price above the cost floor is not listed',
);
// $100 buys 2,423 credits a week: under a cent a credit over the month they come to, above it over a week's.
expect(
  belowCost('Plus', { monthly_cents: 10_000, annual_cents: null, week_credits: 2_423 }, 0.0095).length === 0 &&
    belowCost('Plus', { monthly_cents: 10_000, annual_cents: null, week_credits: 2_423 }, 0.0096).length === 1,
  'the cost floor weighs a price a month against the credits a week come to over a month',
);

const twice = (monthlyCents: number): number => (CREDITS_PER_DOLLAR_MOST * monthlyCents) / 100 / 0.01;
for (const monthly of [2_000, 10_000, 20_000]) {
  const most = mostWeekCredits(monthly, 0.01);
  expect(
    monthCredits({ week_credits: most }) <= twice(monthly) && monthCredits({ week_credits: most + 1 }) > twice(monthly),
    `the most credits a week at ${String(monthly)} cents is the most whose month stays within twice what the price buys`,
  );
  expect(versionProblem({ monthly_cents: monthly, annual_cents: null, week_credits: most }, 0.01) === null, 'the most a week is taken');
  expect(versionProblem({ monthly_cents: monthly, annual_cents: null, week_credits: most + 1 }, 0.01) !== null, 'one more a week is refused');
}

const fixed: NewPromotion = {
  name: 'Spring prices',
  headline: 'Spring prices',
  prices: { lite: 2_000, plus: 10_000, ultra: 20_000 },
  intervals: ['month'],
  months: 3,
  plan_ids: ['lite', 'plus', 'ultra'],
  new_subscribers_only: true,
  max_redemptions: null,
  starts_at: new Date(NOW).toISOString(),
  ends_at: new Date(NOW + 14 * 86_400_000).toISOString(),
};
expect(promotionProblem(fixed, PLANS, [], NOW) === null, 'a promotion that sets prices under every list price is taken');
expect(promotionProblem({ ...fixed, percent_off: 20 }, PLANS, [], NOW) !== null, 'a promotion with both a percent and prices is refused');
expect(promotionProblem({ ...fixed, intervals: ['month', 'year'] }, PLANS, [], NOW) !== null, 'a promotion that sets prices on annual billing is refused');
expect(promotionProblem({ ...fixed, plan_ids: null }, PLANS, [], NOW) !== null, 'a promotion that sets prices names its plans');
expect(promotionProblem({ ...fixed, plan_ids: ['lite', 'plus'] }, PLANS, [], NOW) !== null, 'a promotion that sets prices covers exactly the plans it prices');
expect(
  promotionProblem({ ...fixed, prices: { ...fixed.prices, plus: 14_000 } }, PLANS, [], NOW)?.message.startsWith('Plus’s price') === true,
  'a set price at the list price is refused, naming its plan',
);

expect(
  promotionTerms(fixed, PLANS) === 'Lite $20, Plus $100, Ultra $200 a month for the first 3 months of monthly billing, new subscribers only',
  'a promotion that sets prices is described by its prices, in the plans’ order',
);
expect(
  promotionTerms({ percent_off: 20, prices: null, intervals: ['month'], months: 3, new_subscribers_only: false }, PLANS) ===
    '20% off the first 3 months of monthly billing',
  'a percent-off promotion is described by its percent',
);
expect(
  promotionTerms({ percent_off: 15, intervals: ['year'], months: null, new_subscribers_only: true }, PLANS) ===
    '15% off the first year of annual billing, new subscribers only',
  'a promotion from a control plane that predates prices is described by its percent',
);

console.log('strategy: all checks passed');
