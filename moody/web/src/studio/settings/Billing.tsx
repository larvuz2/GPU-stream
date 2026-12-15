/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Billing tab of Settings: the balance, the plan, top-ups, and what credits pay for.
 *
 * Where the control plane reports the account's usage, the tab opens on it instead of on the
 * balance (`YourUsage.tsx`): the plan, the pace, the week's bar, and the extra credits, which are
 * the balance under the name they have beside a weekly allowance.
 *
 * Everything turns on the plan. An account without one sees the three plans as cards and a line
 * saying top-ups come with a plan. An account with one sees it as a single row (its price a month,
 * its credits a week, and when it renews or ends), a way to change it, a link to the page where the
 * payment method, the invoices, and canceling are, and the top-ups. A plan whose last payment was
 * refused says so plainly, with the way to fix it, and offers no top-up until it is.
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
import { ApiError, type ControlPlane, type Health, type Me } from '../../lib/api';
import { catalog, findPlan, gpuLabel, minutesOn } from '../../lib/catalog';
import { creditCount, dayText, minutesText, usd } from '../../lib/format';
import { canTopUp } from '../billing/credits';
import { useCountedCredits } from '../billing/countUp';
import { PackCards, PlanCards } from '../billing/PlanCards';
import { needsPlan, useCheckout } from '../billing/useCheckout';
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
  const [changing, setChanging] = useState(false);
  const counted = useCountedCredits();
  const refused = pay.error instanceof ApiError && pay.error.status === NOT_CONFIGURED;
  const paymentsOff = health?.billing === false || refused;
  const waiting = pay.busy !== null || paymentsOff;
  const account = me?.plan ?? null;
  const plan = account === null ? undefined : findPlan(account.id);
  const balance = counted ?? me?.credits ?? null;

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
        <YourUsage me={me} />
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
            <PlanCards
              heading="h5"
              busy={pay.busy}
              disabled={waiting}
              onChoose={(chosen) => {
                void pay.checkout({ plan: chosen.id });
              }}
            />
            <p className="mt-3 text-[0.8125rem] text-faint">Top-ups come with a plan.</p>
          </>
        ) : (
          <>
            <div className="glass flex flex-col gap-4 p-4 sm:flex-row sm:items-center">
              <div className="min-w-0 flex-1">
                <p className="text-base font-semibold">{plan?.name ?? account.id}</p>
                <p className="mt-0.5 text-sm text-muted tabular-nums">
                  {plan === undefined ? '—' : `${usd(plan.usd)} a month · ${creditCount(plan.week_credits)} credits a week`}
                </p>
                {account.renews_at === null ? null : (
                  <p className="mt-0.5 text-[0.8125rem] text-faint">
                    {account.ends ? 'Ends' : 'Renews'} {dayText(account.renews_at)}
                  </p>
                )}
              </div>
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
                <PlanCards
                  heading="h5"
                  busy={pay.busy}
                  disabled={waiting}
                  current={account.id}
                  verb={(other) =>
                    plan !== undefined && other.usd < plan.usd ? `Switch to ${other.name}` : `Upgrade to ${other.name}`
                  }
                  onChoose={(chosen) => {
                    void pay.change(chosen.id);
                  }}
                />
              </div>
            ) : null}
          </>
        )}
        {refused || pay.error === null || needsPlan(pay.error) ? null : (
          <div className="mt-4">
            <ErrorNotice error={pay.error} />
          </div>
        )}
      </Block>

      {account === null ? null : (
        <Block label="Top up">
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
        </Block>
      )}

      <Block label="What credits pay for">
        <ul className="space-y-1 text-sm text-muted">
          <li>
            {(me?.own_key ?? null) === null
              ? 'The agent’s work on each of your messages.'
              : 'The agent’s work runs on your own Claude key, billed by Anthropic.'}
          </li>
          <li>The images, videos, and sound it makes for you.</li>
          <li>Machines, by the hour while they run.</li>
        </ul>
        <MachineRates me={me} health={health} />
      </Block>
    </>
  );
}

/**
 * Writes how long a balance lasts, to the minute while that is short and in whole hours past ten.
 *
 * @param minutes Whole minutes.
 * @returns Text such as `45 min`, `3 hr 20 min`, or `214 hr`.
 */
function lastsText(minutes: number): string {
  return minutes >= 600 ? `${Math.floor(minutes / 60)} hr` : minutesText(minutes);
}

/** Props of {@link MachineRates}. */
interface MachineRatesProps {
  /** The account, or `null` until it has loaded. */
  me: Me | null;
  /** What the control plane can do, whose rates price the machines. */
  health: Health | null;
}

/**
 * Renders the machines on offer, what each costs an hour, and how long the balance lasts on it.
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
            <th scope="col">Your balance lasts</th>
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
                <td>{rate === undefined || me === null ? '—' : lastsText(minutesOn(me.credits, rate))}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
