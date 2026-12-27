/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Billing tab of Settings: the balance, the plan, top-ups, and what credits pay for.
 *
 * Where the control plane reports the account's usage, the tab opens on it instead of on the
 * balance (`YourUsage.tsx`): the pace, the week's bar, and the extra credits, which are the balance
 * under the name they have beside a weekly allowance, with the top-ups under them, so the tab names
 * the extra credits and sells them in one place.
 *
 * Everything else turns on the plan. An account without one sees the offers, the same block as the
 * public pricing page and the credits dialog (`billing/PlanCards.tsx`: the promotion and its
 * countdown, the monthly and annual switch, and the plans), and a line saying top-ups come with a
 * plan. An account with one sees it as a single row (its interval and price, its credits a week,
 * when it renews or ends, and a change already scheduled), a way to change it through the same offers, which mark its plan and say whether a
 * switch starts now or at renewal, a link to the page where the payment method, the invoices, and
 * canceling are, its perks with their use against the fair-use caps, and the top-ups. A plan whose
 * last payment was refused says so plainly, with the way to fix it, and offers no top-up until it is.
 *
 * Paying, changing, and managing all happen on pages hosted elsewhere (`useCheckout.ts`), which
 * come back to the studio with the outcome in the address. A checkout refused with 409 (a plan
 * bought or ended in another tab) reads the account again, so the tab shows the plan it has. Machine prices are the control plane's
 * live rates, credits an hour by tier, and read as a dash until they arrive. Where the control plane
 * takes no payments (its health says so, or a checkout answers 503), the tab says that in plain
 * words and offers nothing to press.
 * @module
 */
import { useState } from 'react';
import { Coins, ExternalLink } from 'lucide-react';
import { ApiError, type AccountPerk, type AccountPlan, type ControlPlane, type Health, type Me } from '../../lib/api';
import { catalog, findPlan, gpuLabel } from '../../lib/catalog';
import { creditCount, dayText, perMonthText, unitText } from '../../lib/format';
import type { Offers } from '../../lib/offers';
import { canTopUp, machineTime } from '../billing/credits';
import { useCountedCredits } from '../billing/countUp';
import { PackCards, PlanOffers } from '../billing/PlanCards';
import { useStudioOffers } from '../billing/useStudioOffers';
import { needsPlan, offerChanged, useCheckout } from '../billing/useCheckout';
import { NOT_CONFIGURED } from '../messages';
import { ErrorNotice, Notice } from '../Notice';
import { Block, TabHeading } from './parts';
import { YourUsage } from './YourUsage';

/** Props of {@link BillingTab}. */
interface BillingTabProps {
  /** The account, or `null` until it has loaded. */
  me: Me | null;
  /** What the control plane can do, or `null` until it answers. */
  health: Health | null;
  /** The control plane, which opens the payment pages. */
  client: ControlPlane | null;
  /** Reads the account again, after a refusal shows it is out of date. */
  onStale: () => void;
}

/**
 * Renders the Billing tab.
 *
 * @param props The component's props.
 * @returns The tab's content.
 */
export function BillingTab({ me, health, client, onStale }: BillingTabProps) {
  const pay = useCheckout(client, me, onStale);
  const live = useStudioOffers(client);
  const [changing, setChanging] = useState(false);
  const counted = useCountedCredits();
  const refused = pay.error instanceof ApiError && pay.error.status === NOT_CONFIGURED;
  const paymentsOff = health?.billing === false || live.offers?.billing === false || refused;
  const waiting = pay.busy !== null || paymentsOff;
  const account = me?.plan ?? null;
  const balance = counted ?? me?.credits ?? null;
  const perks = me?.perks ?? [];
  const topUp =
    account === null ? null : (
      <>
        {canTopUp(me) ? null : (
          <p className="mb-3 text-[0.8125rem] text-faint">Top-ups open again once your payment goes through.</p>
        )}
        <PackCards
          busy={pay.busy}
          disabled={waiting || !canTopUp(me)}
          onBuy={(pack) => {
            void pay.checkout({ pack: pack.id });
          }}
        />
        {needsPlan(pay.error) ? (
          <div className="mt-4">
            <ErrorNotice error={pay.error} />
          </div>
        ) : null}
      </>
    );

  return (
    <>
      <TabHeading title="Billing">Your plan, your credits, and what they pay for.</TabHeading>
      {me?.usage === undefined ? (
        <Block label="Balance">
          <p className="flex items-baseline gap-2.5">
            <Coins className="size-5 self-center text-fg" aria-hidden="true" />
            <span className="display text-4xl tabular-nums">{balance === null ? '—' : creditCount(balance)}</span>
            <span className="text-sm text-muted">credits</span>
          </p>
        </Block>
      ) : (
        <YourUsage me={me} topUp={topUp} />
      )}

      <Block label="Plan">
        {paymentsOff ? (
          <div className="mb-4">
            <Notice tone="info" title="Payments are not switched on here yet." announce={refused}>
              Your balance is unchanged, and the plans below are what will be offered.
            </Notice>
          </div>
        ) : null}
        {me === null ? (
          <p className="text-sm text-muted">—</p>
        ) : account === null ? (
          <>
            <PlanOffers live={live} pay={pay} me={me} heading="h5" disabled={waiting} />
            <p className="mt-3 text-[0.8125rem] text-faint">Top-ups come with a plan.</p>
          </>
        ) : (
          <>
            <div className="glass flex flex-col gap-4 p-4 sm:flex-row sm:items-center">
              <PlanSummary account={account} offers={live.offers} />
              <div className="flex flex-none flex-wrap gap-2">
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  aria-expanded={changing}
                  disabled={waiting}
                  onClick={() => {
                    setChanging((open) => !open);
                  }}
                >
                  Change plan
                </button>
                <button
                  type="button"
                  className="btn btn-quiet btn-sm"
                  disabled={waiting}
                  onClick={() => {
                    void pay.manage();
                  }}
                >
                  {pay.busy === 'manage' ? 'Opening…' : 'Manage'}
                  <ExternalLink className="size-3.5" aria-hidden="true" />
                </button>
              </div>
            </div>
            {account.status === 'past_due' ? (
              <div className="mt-3">
                <Notice
                  tone="warn"
                  title="Your last payment didn’t go through."
                  action={
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm -my-1 flex-none"
                      disabled={waiting}
                      onClick={() => {
                        void pay.manage();
                      }}
                    >
                      Update payment
                    </button>
                  }
                >
                  Update your card to keep your plan.
                </Notice>
              </div>
            ) : null}
            {changing ? (
              <div className="mt-4">
                <PlanOffers live={live} pay={pay} me={me} heading="h5" disabled={waiting} />
              </div>
            ) : null}
          </>
        )}
        {refused || pay.error === null || needsPlan(pay.error) || offerChanged(pay.error) ? null : (
          <div className="mt-4">
            <ErrorNotice error={pay.error} />
          </div>
        )}
      </Block>

      {perks.length === 0 ? null : (
        <Block label="Perks">
          <ul className="grid gap-2">
            {perks.map((perk) => (
              <PerkUse key={perk.id} perk={perk} />
            ))}
          </ul>
        </Block>
      )}

      {topUp === null || me?.usage !== undefined ? null : <Block label="Top up">{topUp}</Block>}

      <Block label="What credits pay for">
        <ul className="space-y-1 text-sm text-muted">
          <li>
            {(me?.own_key ?? null) === null
              ? 'The agent’s work on each of your messages.'
              : 'The agent’s work runs on your own Claude key, billed by Anthropic.'}
          </li>
          <li>{mediaText(me)}</li>
          <li>Machines, by the hour while they run.</li>
        </ul>
        <MachineRates me={me} health={health} />
      </Block>
    </>
  );
}

/** Props of {@link PlanSummary}. */
interface PlanSummaryProps {
  /** The account's plan. */
  account: AccountPlan;
  /** The offers, whose plan names it and, where its version is the one on sale, prices it; `null` until they arrive. */
  offers: Offers | null;
}

/**
 * Renders the account's plan in a few lines: its name and interval, its price where the offers
 * know it, its credits a week, when it renews or ends, and a change already scheduled.
 *
 * The price is the offers' list price of the plan's interval, shown only where the account's
 * version is the one on sale, since an older version's price is the subscriber's own and the offers
 * do not state it; the credits a week are the account's version's, as the control plane reports
 * them, the same on either interval.
 *
 * @param props The component's props.
 * @returns The summary.
 */
function PlanSummary({ account, offers }: PlanSummaryProps) {
  const offered = offers?.plans.find((plan) => plan.id === account.id);
  const name = offered?.name ?? findPlan(account.id)?.name ?? account.id;
  const interval = account.interval ?? 'month';
  const price = offered === undefined ? null : interval === 'year' ? offered.prices.year : offered.prices.month;
  const sameVersion = offered !== undefined && (account.version === undefined || account.version === offered.version);
  const credits = account.credits_per_week ?? offered?.credits_per_week ?? findPlan(account.id)?.week_credits;
  const change = account.change ?? null;
  const changeName =
    change === null ? null : (offers?.plans.find((plan) => plan.id === change.plan)?.name ?? findPlan(change.plan)?.name ?? change.plan);
  const facts = [
    interval === 'year' ? 'Annual' : 'Monthly',
    price === null || !sameVersion ? null : perMonthText(price.list_cents, interval),
    credits === undefined ? null : `${creditCount(credits)} credits a week`,
  ].filter((fact) => fact !== null);
  return (
    <div className="min-w-0 flex-1">
      <p className="text-base font-semibold">{name}</p>
      <p className="mt-0.5 text-sm text-muted tabular-nums">{facts.join(' · ')}</p>
      {account.renews_at === null ? null : (
        <p className="mt-0.5 text-[0.8125rem] text-faint">
          {account.ends ? 'Ends' : 'Renews'} {dayText(account.renews_at)}
        </p>
      )}
      {change === null || changeName === null ? null : (
        <p className="mt-0.5 text-[0.8125rem] text-soft">
          Switches to {changeName} ({change.interval === 'year' ? 'annual' : 'monthly'}) on {dayText(change.at)}.
        </p>
      )}
    </div>
  );
}

/** Props of {@link PerkUse}. */
interface PerkUseProps {
  /** The perk, with the account's use. */
  perk: AccountPerk;
}

/**
 * Renders one perk the account has or may claim: its name, and its use against the fair-use caps
 * today and over the claim, or, unclaimed, that it starts with the first covered generation.
 *
 * @param props The component's props.
 * @returns The row.
 */
function PerkUse({ perk }: PerkUseProps) {
  return (
    <li className="glass p-3.5 text-sm">
      <p className="font-semibold">{perk.headline}</p>
      {perk.claimed ? (
        <>
          <p className="mt-1 text-muted tabular-nums">
            Today {creditCount(perk.used_today)} of {unitText(perk.day_cap, perk.unit)} · In total{' '}
            {creditCount(perk.used_period)} of {unitText(perk.period_cap, perk.unit)}
          </p>
          <p className="mt-0.5 text-[0.8125rem] text-faint">Runs until {dayText(perk.ends_at)}.</p>
        </>
      ) : (
        <p className="mt-1 text-muted">
          Starts with your first {perk.model_label} {perk.unit === 'image' ? 'image' : 'video'}, before{' '}
          {dayText(perk.ends_at)}. Fair use: {unitText(perk.day_cap, perk.unit)} a day,{' '}
          {unitText(perk.period_cap, perk.unit)} in total.
        </p>
      )}
    </li>
  );
}

/**
 * Writes what the credits pay for of images, video, and sound: an account held to its free credits
 * makes the free videos and no other.
 *
 * @param me The account, or `null` until it has loaded.
 * @returns The sentence.
 */
function mediaText(me: Me | null): string {
  const free = me?.free ?? null;
  if (free === null) {
    return 'The images, videos, and sound it makes for you.';
  }
  const clips = free.clips_left === 1 ? 'a few seconds of video' : `${free.clips_left} videos of a few seconds`;
  return free.clips_left > 0
    ? `The images and sound it makes for you, and ${clips}. More video needs a plan.`
    : 'The images and sound it makes for you. More video needs a plan.';
}

/** Props of {@link MachineRates}. */
interface MachineRatesProps {
  /** The account, or `null` until it has loaded. */
  me: Me | null;
  /** What the control plane can do, whose rates price the machines. */
  health: Health | null;
}

/**
 * Renders the machines on offer, what each costs an hour, and how long what the account can spend
 * lasts on it ({@link machineTime}).
 *
 * @param props The component's props.
 * @returns The table.
 */
function MachineRates({ me, health }: MachineRatesProps) {
  const tiers = catalog.tiers.filter((tier) => health?.tiers?.includes(tier.id) ?? true);
  return (
    <div className="mt-4 overflow-x-auto">
      <table className="settings-table">
        <thead>
          <tr>
            <th scope="col">Machine</th>
            <th scope="col">An hour</th>
            <th scope="col">Your credits last</th>
          </tr>
        </thead>
        <tbody>
          {tiers.map((tier) => {
            const rate = health?.rates?.[tier.id];
            return (
              <tr key={tier.id}>
                <th scope="row">
                  {tier.name}
                  <span className="block text-xs font-normal text-faint">{gpuLabel(tier)}</span>
                </th>
                <td>{rate === undefined ? '—' : `${creditCount(rate)} credits`}</td>
                <td>{rate === undefined || me === null ? '—' : machineTime(me, tier.id, rate)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
