/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the offers' wire guard and quote rules (`offers.ts`, `demoOffers.ts`) and the figures
 * the pricing cards write with (`format.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: every demo scene's answer, after a trip
 * through JSON, still passes the guard a real `GET /v1/offers` answer passes, and a malformed one
 * does not; an annual price is compared with the monthly-billing price, and a monthly introductory
 * price with the regular price that follows it; a promotion the caller is refused is neither charged
 * nor named in the order; a plan picked before sign-up survives the trip through the address; and the
 * countdown never reads zero early. The
 * package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/offers.test.ts --file /tmp/offers-test.mjs --platform node
 * node /tmp/offers-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { demoOffers } from './demoOffers';
import { centsUsd, countdownParts, perMonthText, unitText } from './format';
import { catalogOffers, isOffers, orderOf, planChoiceIn, priceOn, withoutPlanChoice, withPlanChoice, type Offers } from './offers';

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

/**
 * Sends offers through JSON, as the wire does, and reads them back as `unknown`.
 *
 * @param offers The offers.
 * @returns What a page would parse.
 */
function wire(offers: Offers): unknown {
  return JSON.parse(JSON.stringify(offers));
}

const SCENES = [null, '', 'no-promotion', 'promotion-ending', 'annual-perk', 'subscribed', 'offline'];
for (const scene of SCENES) {
  expect(isOffers(wire(demoOffers(scene))), `the ${String(scene)} scene passes the guard`);
}
expect(isOffers(wire(demoOffers('', { plan: 'lite', interval: 'year', version: 2 }))), 'a signed-in answer passes the guard');
expect(isOffers(wire(demoOffers('offer-changed', undefined, { stale: true }))), 'a stale answer passes the guard');
expect(
  isOffers(wire(catalogOffers([{ id: 'lite', name: 'Lite', blurb: 'b', usd: 16, credits: 1500 }], '2026-12-15T00:00:00Z'))),
  'the build-time offers pass the guard',
);

const broken = wire(demoOffers(''));
expect(typeof broken === 'object' && broken !== null, 'the wire answer is an object');
expect(!isOffers({ ...broken, terms_url: 42 }), 'an answer without its terms link is refused');
expect(!isOffers({ ...broken, default_interval: 'week' }), 'an answer with an unknown interval is refused');
expect(!isOffers({ ...broken, plans: [{ id: 'lite' }] }), 'an answer with a partial plan is refused');

const sale = demoOffers('');
expect(sale.banner !== null, 'the default scene runs a promotion');
expect(sale.default_interval === 'month', 'the toggle opens on monthly billing');
for (const plan of sale.plans) {
  const month = plan.prices.month;
  expect(month.compare_at?.kind === 'regular_price', `${plan.id}: an introductory price is compared with the regular price`);
  expect(month.compare_at.cents === month.list_cents, `${plan.id}: the regular price is the list price charged after it`);
  expect(month.display_per_month_cents === Math.round(month.list_cents * 0.8), `${plan.id}: the first months are 20% off`);
  expect(
    month.then?.after === 'months' && month.then.months === 3 && month.then.cents === month.list_cents,
    `${plan.id}: the regular price follows the first 3 months`,
  );
  expect(orderOf(plan, month).promotion === month.promotion?.id, `${plan.id}: the order names the promotion shown`);
  const year = plan.prices.year;
  if (year === null) {
    continue;
  }
  expect(year.compare_at?.kind === 'monthly_price', `${plan.id}: an annual price is compared with monthly billing`);
  expect(year.compare_at.cents === month.list_cents, `${plan.id}: the comparison is the monthly list price`);
  expect(year.list_cents === Math.round(12 * month.list_cents * 0.85), `${plan.id}: a year is 15% off twelve months`);
  expect(
    year.saving_percent === Math.floor((100 * (year.compare_at.cents - year.display_per_month_cents)) / year.compare_at.cents),
    `${plan.id}: the saving is worked out against the comparison, rounded down`,
  );
  expect(year.promotion === null && year.pay_now_cents === year.list_cents, `${plan.id}: the monthly promotion leaves annual billing alone`);
}

const returning = demoOffers('', { plan: 'plus', interval: 'month', version: 2 });
for (const plan of returning.plans) {
  const month = priceOn(plan, 'month');
  expect(month.promotion?.eligible !== true, `${plan.id}: a subscriber is not offered a new-subscriber promotion`);
  expect(month.pay_now_cents === month.list_cents && month.then === null, `${plan.id}: a refused promotion is not charged`);
  expect(orderOf(plan, month).promotion === null, `${plan.id}: the order names no refused promotion`);
  expect(plan.current === (plan.id === 'plus'), `${plan.id}: only the held plan is current`);
}

const quiet = demoOffers('no-promotion');
expect(quiet.banner === null, 'a scene without a promotion has no banner');
expect(
  quiet.plans.every((plan) => plan.prices.month.compare_at === null && plan.prices.month.saving_percent === 0),
  'a monthly price without a promotion has nothing struck',
);

const picked = withPlanChoice('/?x=1#signup', { plan: 'plus', interval: 'year' });
expect(picked === '/?x=1&plan=plus&interval=year#signup', 'a plan choice joins the query before the fragment');
const read = planChoiceIn(new URL(picked, 'https://moody.test').search);
expect(read?.plan === 'plus' && read.interval === 'year', 'a plan choice reads back from the address');
expect(planChoiceIn('?plan=plus')?.interval === 'month', 'a plan choice without an interval is monthly');
expect(planChoiceIn('?plan=plus&interval=week') === null, 'a plan choice with an unknown interval is ignored');
expect(withPlanChoice('/app/', null) === '/app/', 'no choice leaves the address alone');
expect(
  withoutPlanChoice(new URL('https://moody.test/app/?plan=plus&interval=month&x=1#a')).href === 'https://moody.test/app/?x=1#a',
  'the choice is taken back out of the address',
);

const parts = countdownParts(90_061_999);
expect(parts.days === 1 && parts.hours === 1 && parts.minutes === 1 && parts.seconds === 1, 'a span splits into days, hours, minutes, and seconds');
const last = countdownParts(999);
expect(last.days + last.hours + last.minutes + last.seconds === 0, 'a span under a second reads zero');
const early = countdownParts(1001);
expect(early.seconds === 1, 'a countdown rounds down, so it reads zero only once the span is over');
expect(countdownParts(-5000).seconds === 0, 'a span already over reads zero');

expect(centsUsd(1600) === '$16', 'whole dollars carry no cents');
expect(centsUsd(1250) === '$12.50', 'cents are written to two places');
expect(perMonthText(1250) === '$12.50/month', 'a monthly price reads per month');
expect(perMonthText(14_400, 'year') === '$144/year', 'an annual price reads per year');
expect(unitText(1, 'image') === '1 image' && unitText(600, 'second') === '600 seconds', 'a perk cap reads in its unit');

console.log('offers: all checks passed');
