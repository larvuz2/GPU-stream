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
 * through JSON, still passes the guard a real `GET /v1/offers` answer passes, and a malformed one,
 * or one that states a plan's credits a month in place of a week, does not; an annual price is compared with the monthly-billing price, and a monthly introductory
 * price with the regular price that follows it; a promotion that sets a price on each plan charges
 * that price and shows each card's own saving, and a control plane that predates such prices still
 * passes the guard; the banner's sentence names a percent or each plan's price; a promotion the
 * caller is refused is neither charged nor named in the order; a scene that does not ask for an
 * offer, as the public demo's do not, shows the catalog's prices alone; a plan picked before sign-up survives
 * the trip through the address and is named by the sign-up form; and the countdown never reads zero early. The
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
import { catalog } from './catalog';
import { demoOffers } from './demoOffers';
import { centsUsd, countdownParts, perMonthText, promotionSentence, unitText } from './format';
import { arrayOf, isRecord } from './narrow';
import { catalogOffers, isOffers, orderOf, planChoiceIn, priceOn, withoutPlanChoice, withPlanChoice, type Offers } from './offers';
import { SIGN_UP_FREE, signUpLine } from './startFree';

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
 * Reads a plan's monthly price in the catalog.
 *
 * @param id The plan's id.
 * @returns The price in cents, or `undefined` for no such plan.
 */
function catalogCents(id: string): number | undefined {
  const plan = catalog.plans.find((entry) => entry.id === id);
  return plan === undefined ? undefined : Math.round(plan.usd * 100);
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

const SCENES = [null, '', 'launch-offer', 'fixed-price', 'no-promotion', 'promotion-ending', 'annual-perk', 'subscribed', 'offline'];
for (const scene of SCENES) {
  expect(isOffers(wire(demoOffers(scene))), `the ${String(scene)} scene passes the guard`);
}
expect(isOffers(wire(demoOffers('launch-offer', { plan: 'lite', interval: 'year', version: 2 }))), 'a signed-in answer passes the guard');
expect(isOffers(wire(demoOffers('offer-changed', undefined, { stale: true }))), 'a stale answer passes the guard');
expect(
  isOffers(wire(catalogOffers([{ id: 'lite', name: 'Lite', blurb: 'b', usd: 16, week_credits: 346 }], '2026-12-15T00:00:00Z'))),
  'the build-time offers pass the guard',
);

const broken = wire(demoOffers('launch-offer'));
expect(typeof broken === 'object' && broken !== null, 'the wire answer is an object');
expect(!isOffers({ ...broken, terms_url: 42 }), 'an answer without its terms link is refused');
expect(!isOffers({ ...broken, default_interval: 'week' }), 'an answer with an unknown interval is refused');
expect(!isOffers({ ...broken, plans: [{ id: 'lite' }] }), 'an answer with a partial plan is refused');
const weekly = wire(demoOffers('launch-offer'));
expect(
  isOffers(weekly) &&
    !isOffers({
      ...weekly,
      plans: weekly.plans.map(({ credits_per_week: credits, ...plan }) => ({ ...plan, credits_per_month: credits })),
    }),
  'a plan that states its credits a month in place of a week is refused',
);

/**
 * Rewrites every promotion a wire answer's prices carry.
 *
 * @param answer The answer, as parsed.
 * @param change Makes a promotion's new fields from its old ones.
 * @returns The answer with each promotion changed.
 */
function withPromotions(answer: unknown, change: (promotion: Record<string, unknown>) => Record<string, unknown>): unknown {
  const copy: unknown = JSON.parse(JSON.stringify(answer));
  const plans = isRecord(copy) && arrayOf(isRecord)(copy.plans) ? copy.plans : [];
  for (const plan of plans) {
    for (const price of isRecord(plan.prices) ? Object.values(plan.prices) : []) {
      if (isRecord(price) && isRecord(price.promotion)) {
        price.promotion = change({ ...price.promotion });
      }
    }
  }
  return copy;
}

const beforeFixedPrices = withPromotions(wire(demoOffers('launch-offer')), (promotion) =>
  Object.fromEntries(Object.entries(promotion).filter(([key]) => key !== 'prices')),
);
expect(isOffers(beforeFixedPrices), 'a percent-off promotion from a control plane that predates fixed prices passes the guard');
expect(isOffers(wire(demoOffers('fixed-price'))), 'a promotion that sets prices passes the guard');
expect(
  !isOffers(withPromotions(wire(demoOffers('fixed-price')), (promotion) => ({ ...promotion, percent_off: 20 }))),
  'a promotion with both a percent and prices is refused',
);
expect(
  !isOffers(withPromotions(wire(demoOffers('launch-offer')), (promotion) => ({ ...promotion, percent_off: null }))),
  'a promotion with neither a percent nor prices is refused',
);
expect(
  !isOffers(withPromotions(wire(demoOffers('fixed-price')), (promotion) => ({ ...promotion, prices: { lite: '20' } }))),
  'a promotion whose price is not a number is refused',
);

const sale = demoOffers('launch-offer');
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

const FIXED_CENTS: Readonly<Record<string, number>> = { lite: 2_000, plus: 10_000, ultra: 20_000 };
const FIXED_SAVINGS: Readonly<Record<string, number>> = { lite: 33, plus: 28, ultra: 33 };
const fixedSale = demoOffers('fixed-price');
for (const plan of fixedSale.plans) {
  const month = plan.prices.month;
  const fixed = FIXED_CENTS[plan.id];
  expect(fixed !== undefined && month.display_per_month_cents === fixed, `${plan.id}: a set price is the price shown`);
  expect(month.pay_now_cents === fixed && month.then?.cents === month.list_cents, `${plan.id}: the set price is charged, then the list price`);
  expect(month.compare_at?.kind === 'regular_price' && month.compare_at.cents === month.list_cents, `${plan.id}: a set price is compared with the list price`);
  expect(month.saving_percent === FIXED_SAVINGS[plan.id], `${plan.id}: the card shows its own saving, rounded down`);
  expect(month.promotion?.percent_off === null && month.promotion.prices?.[plan.id] === fixed, `${plan.id}: the promotion carries its prices, not a percent`);
  expect(plan.prices.year?.promotion === null, `${plan.id}: a promotion that sets prices leaves annual billing alone`);
}
expect(fixedSale.banner?.up_to_percent === 33, 'the banner names the largest saving of the set prices');
expect(
  promotionSentence(fixedSale, fixedSale.banner.promotion).sentence ===
    'Lite $20/month, Plus $100/month, and Ultra $200/month for the first 3 months of monthly billing, for new subscribers.',
  'the banner names each plan’s set price',
);
expect(
  promotionSentence(sale, sale.banner.promotion).sentence === '20% off the first 3 months of monthly billing on every plan, for new subscribers.',
  'the banner names a percent off once, for every plan',
);
const fixedReturning = demoOffers('fixed-price', { plan: 'plus', interval: 'month', version: 2 });
expect(
  fixedReturning.plans.every((plan) => plan.prices.month.pay_now_cents === plan.prices.month.list_cents),
  'a set price the caller is refused is not charged',
);
const refusedSentence = fixedReturning.banner === null ? null : promotionSentence(fixedReturning, fixedReturning.banner.promotion);
expect(
  refusedSentence?.refused === true && refusedSentence.sentence.startsWith('Lite $20/month'),
  'an account refused a set price still reads what it offers, and is told it is refused',
);

const returning = demoOffers('launch-offer', { plan: 'plus', interval: 'month', version: 2 });
for (const plan of returning.plans) {
  const month = priceOn(plan, 'month');
  expect(month.promotion?.eligible !== true, `${plan.id}: a subscriber is not offered a new-subscriber promotion`);
  expect(month.pay_now_cents === month.list_cents && month.then === null, `${plan.id}: a refused promotion is not charged`);
  expect(orderOf(plan, month).promotion === null, `${plan.id}: the order names no refused promotion`);
  expect(plan.current === (plan.id === 'plus'), `${plan.id}: only the held plan is current`);
}

for (const scene of [null, 'no-plan', 'movie']) {
  const plain = demoOffers(scene);
  expect(plain.banner === null && plain.perks.length === 0, `the public ${String(scene)} scene offers no promotion or perk`);
  expect(
    plain.plans.every((plan) => plan.prices.year === null && plan.prices.month.list_cents === catalogCents(plan.id)),
    `the public ${String(scene)} scene shows the catalog's prices`,
  );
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
expect(signUpLine(planChoiceIn('?plan=plus&interval=year')).startsWith('You picked Plus, billed yearly.'), 'the sign-up form names the plan picked');
expect(signUpLine(planChoiceIn('?plan=gone')) === SIGN_UP_FREE, 'a plan the build does not know leaves the free line');
expect(signUpLine(null) === SIGN_UP_FREE, 'no choice leaves the free line');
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
