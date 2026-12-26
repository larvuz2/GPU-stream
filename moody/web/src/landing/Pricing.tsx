/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The pricing section of the landing page and of the pricing page (`site/SitePage.tsx`): the plans
 * as on sale now, three facts under them (the free start, top-ups on a plan, and an own Claude key),
 * and what credits pay for.
 *
 * The plans are the shared offers block (`components/offers/OfferPlans.tsx`), the one the studio's
 * Billing tab and credits dialog show. The build writes them into the page as the build's plans at
 * their monthly list prices ({@link catalogOffers} over `catalog.plans`, which the build's snapshot of
 * the offers sets), true at any moment and complete without JavaScript. Once the page is open the
 * live offers are read ({@link useOffers}: the control plane's public `GET /v1/offers`, signed in
 * where the visitor is, or the demo's offers on a `?demo` page), and the block becomes the full one:
 * the promotion banner with its countdown, the monthly and annual switch, each price with what it is
 * compared with, and the perks. Every figure is the offers'; this page works out none. Where the
 * live offers cannot be read the build's plans stay, with a line saying so.
 *
 * A signed-out visitor's button opens sign-up, where the free start begins and a plan is one step
 * on in Billing; a signed-in visitor's leads to Billing, where the same cards buy, and marks the
 * plan they are on. No machine or model is priced here beyond what the offers' examples say a
 * week's credits make: those prices are live on the server.
 * @module
 */
import { Bot, Gift, KeyRound, MonitorPlay, Plus, Sparkles, type LucideIcon } from 'lucide-react';
import { useMemo } from 'react';
import { OfferPlans } from '../components/offers/OfferPlans';
import type { OfferAction } from '../components/offers/OfferCard';
import { catalog, IDLE_SHUTDOWN_MINUTES } from '../lib/catalog';
import { apiUrl } from '../lib/env';
import { creditCount, usd } from '../lib/format';
import {
  catalogOffers,
  publicOffersSource,
  useOffers,
  withPlanChoice,
  type OfferPlan,
  type OfferPrice,
} from '../lib/offers';
import { accessToken, DASHBOARD_PATH } from '../lib/supabase';
import type { AuthState } from '../lib/useAuth';
import { SectionHeading } from './SectionHeading';
import { choiceFormat, CREATE_HASH } from './studio';

/** Where a signed-out visitor's plan button leads: the sign-up form, which only the landing page has (`Landing.tsx`). */
const SIGN_UP_HREF = '/#signup';

/** Where a signed-in visitor's plan button leads: the studio's Billing tab. */
const BILLING_PATH = `${DASHBOARD_PATH}?settings=billing`;

/** The plans the build writes into the page, before the live offers arrive. */
const BUILT_OFFERS = catalogOffers(catalog.plans, new Date(0).toISOString());

/** What every plan includes, the same on each card. */
const INCLUDED = [
  'A fresh allowance every week',
  'Top-ups carry over',
  'Top up any time',
  'Change or cancel any time',
] as const;

/** The top-ups, written as one phrase such as "1,000 for $10, 2,500 for $25, or 10,000 for $100". */
const TOP_UPS = choiceFormat.format(catalog.credit_packs.map((pack) => `${creditCount(pack.credits)} for ${usd(pack.usd)}`));

/** One short fact or one thing credits pay for: an icon, a title, and a sentence. */
interface Note {
  /** The icon beside it. */
  icon: LucideIcon;
  /** Its title. */
  title: string;
  /** The sentence under the title. */
  body: string;
}

/** The three facts under the plans. */
const FACTS: readonly Note[] = [
  {
    icon: Gift,
    title: 'Start free',
    body: `${creditCount(catalog.signup_credits)} credits for your first pictures. No card needed.`,
  },
  {
    icon: Plus,
    title: 'Top up any time',
    body: `On a plan, add extra credits whenever you like: ${TOP_UPS}. They’re used after the week’s allowance.`,
  },
  {
    icon: KeyRound,
    title: 'Bring your own Claude key',
    body: 'Add your Anthropic key in Settings and Anthropic bills you for Claude. Credits pay for the rest.',
  },
];

/** What a balance of credits pays for. */
const SPENDS: readonly Note[] = [
  {
    icon: Bot,
    title: 'The agent',
    body: 'Its planning, writing, and every step it takes on your project.',
  },
  {
    icon: Sparkles,
    title: 'What it generates',
    body: 'Images, video, and sound.',
  },
  {
    icon: MonitorPlay,
    title: 'Machines, by the hour',
    body: `The cloud machines engines run on, only while they run. After ${IDLE_SHUTDOWN_MINUTES} idle minutes they stop.`,
  },
];

/** Props of {@link Pricing}. */
interface PricingProps {
  /** Where the visitor's sign-in stands, which chooses where a plan's button leads. */
  auth: AuthState['status'];
}

/**
 * Says what a plan's button does on the pricing page.
 *
 * A signed-out visitor's button opens the sign-up with the plan and interval in the address, and
 * an account without a plan goes to the studio with them, which opens that plan's checkout offer
 * (`withPlanChoice`); an account with a plan changes it in Billing.
 *
 * @param plan The plan.
 * @param price Its price on the interval shown.
 * @param signedIn Whether the offers were read for a signed-in account (they carry `account`), which
 *   is what marks a plan current and says when a switch applies.
 * @param billing Whether payments are switched on.
 * @returns The button.
 */
function landingAction(plan: OfferPlan, price: OfferPrice, signedIn: boolean, billing: boolean): OfferAction {
  if (!billing) {
    return { label: 'Get started', href: CREATE_HASH, ariaLabel: `Get started with ${plan.name}` };
  }
  const choice = { plan: plan.id, interval: price.interval };
  if (!signedIn) {
    return { label: `Get ${plan.name}`, href: withPlanChoice(SIGN_UP_HREF, choice) };
  }
  if (price.current === true) {
    return { label: 'Manage in Billing', href: BILLING_PATH, ariaLabel: `${plan.name} is your plan: manage it in Billing` };
  }
  if (plan.current === true) {
    const other = price.interval === 'year' ? 'annual' : 'monthly';
    return { label: `Switch to ${other}`, href: BILLING_PATH, ariaLabel: `Switch ${plan.name} to ${other} billing in Billing` };
  }
  if (price.switch === 'now' || price.switch === 'period_end') {
    return { label: `Switch to ${plan.name}`, href: BILLING_PATH };
  }
  return { label: `Get ${plan.name}`, href: withPlanChoice(DASHBOARD_PATH, choice) };
}

/**
 * Renders the pricing section.
 *
 * @param props The component's props.
 * @returns The section.
 */
export function Pricing({ auth }: PricingProps) {
  const signedIn = auth === 'signed-in';
  // The live offers are read once the sign-in is known, so a signed-in visitor's are read once, with their token.
  const source = useMemo(
    () =>
      auth === 'loading'
        ? null
        : publicOffersSource(apiUrl, import.meta.env.DEV, () => (signedIn ? accessToken() : Promise.resolve(null))),
    [auth, signedIn],
  );
  const live = useOffers(source);
  const offers = live.offers ?? BUILT_OFFERS;
  return (
    <section id="pricing" className="section" aria-labelledby="pricing-title">
      <div className="shell">
        <SectionHeading
          id="pricing-title"
          eyebrow="Pricing"
          title="Start free. Pick a plan when you need more."
          lede={`Every account starts with ${creditCount(catalog.signup_credits)} free credits for its first pictures. Engines and video come with a plan, which gives you credits every week.`}
        />

        <div className="mt-12">
          <OfferPlans
            offers={offers}
            serverNow={live.serverNow}
            refresh={live.refresh}
            size="page"
            heading="h3"
            included={INCLUDED}
            actionFor={(plan, price) => landingAction(plan, price, offers.account !== undefined, offers.billing)}
          />
          {live.offers === null && live.error !== null ? (
            <p className="mt-4 text-center text-sm text-muted">
              Today’s offers could not be loaded, so these are the regular monthly prices.
            </p>
          ) : null}
        </div>

        <ul className="glass mt-5 grid divide-line max-md:divide-y md:grid-cols-3 md:divide-x">
          {FACTS.map((fact) => (
            <li key={fact.title} className="p-6">
              <NoteBody note={fact} />
            </li>
          ))}
        </ul>

        <h3 className="eyebrow mt-14">What credits pay for</h3>
        <ul className="mt-6 grid gap-x-8 gap-y-6 md:grid-cols-3">
          {SPENDS.map((spend) => (
            <li key={spend.title}>
              <NoteBody note={spend} />
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

/** Props of {@link NoteBody}. */
interface NoteBodyProps {
  /** The fact or spend it shows. */
  note: Note;
}

/**
 * Renders a short note: its icon, its title, and its sentence.
 *
 * @param props The component's props.
 * @returns The note's content.
 */
function NoteBody({ note: { icon: Icon, title, body } }: NoteBodyProps) {
  return (
    <div className="flex gap-4">
      <span className="icon-tile size-10">
        <Icon className="size-[1.125rem]" aria-hidden="true" />
      </span>
      <span>
        <span className="block font-semibold tracking-tight">{title}</span>
        <span className="lede mt-1 block text-sm">{body}</span>
      </span>
    </div>
  );
}
