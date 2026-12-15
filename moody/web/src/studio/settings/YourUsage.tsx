/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The usage block at the top of Billing: the plan, a sentence on the pace, the week's bar, the
 * reset, and the extra credits.
 *
 * The bar carries a small marker at where in the week now is, captioned with the day ("Day 5 of
 * 7"), so the share used reads against the share of the week gone, which is what the sentence above
 * it says in words (`billing/usage.ts`). The extra credits are the account's balance, which count up
 * with the celebration after a payment; they are spent once the week's allowance is, and the way to
 * more is the studio's own (`billing/credits.ts`). An account without a plan has no allowance, so
 * the block says that and shows its credits alone; the plans to choose from are in the block below.
 * @module
 */
import { Coins } from 'lucide-react';
import type { Me } from '../../lib/api';
import { creditCount } from '../../lib/format';
import { useCreditsWay } from '../billing/credits';
import { useCountedCredits } from '../billing/countUp';
import { UsageBar } from '../billing/UsageMeter';
import { paceText, resetText, shownPercent, weekPlace } from '../billing/usage';
import { useNow } from '../hooks';

/** How often the block follows the clock, in milliseconds. */
const MINUTE_MS = 60 * 1000;

/** Props of {@link YourUsage}. */
interface YourUsageProps {
  /** The account, whose usage the control plane reported. */
  me: Me;
}

/**
 * Renders the usage block, or nothing for a control plane that reports no usage.
 *
 * @param props The component's props.
 * @returns The block.
 */
export function YourUsage({ me }: YourUsageProps) {
  const now = useNow(true, MINUTE_MS);
  const counted = useCountedCredits();
  const way = useCreditsWay();
  const usage = me.usage;
  if (usage === undefined) {
    return null;
  }
  const { plan, week } = usage;
  const credits = counted ?? me.credits;
  const pace =
    week === null
      ? me.plan?.status === 'past_due'
        ? 'Your weekly allowance comes back once your payment goes through.'
        : 'Without a plan, there’s no weekly allowance. You’re using your credits.'
      : paceText(week, credits, now);

  return (
    <section className="settings-block">
      <h4 className="mb-3 flex items-baseline gap-2">
        <span className="section-label">Your usage</span>
        {plan === null ? null : <span className="text-sm text-muted">{plan.name}</span>}
      </h4>
      <p className="text-base">{pace}</p>

      {week === null ? null : <WeekRow me={me} now={now} />}

      <div className="mt-5 border-t border-line pt-4">
        <div className="flex items-baseline justify-between gap-4">
          <p className="text-sm font-medium">{week === null ? 'Credits' : 'Extra credits'}</p>
          <p className="flex items-baseline gap-1.5">
            <Coins className="size-4 self-center text-fg" aria-hidden="true" />
            <span className="display text-2xl tabular-nums">{creditCount(credits)}</span>
          </p>
        </div>
        {week === null ? null : (
          <>
            <p className="mt-1 text-[0.8125rem] text-muted">Used once this week’s allowance is spent.</p>
            {way?.offer !== 'packs' ? null : (
              <button type="button" className="btn btn-ghost btn-sm mt-3" onClick={way.open}>
                {way.label}
              </button>
            )}
          </>
        )}
      </div>
    </section>
  );
}

/** Props of {@link WeekRow}. */
interface WeekRowProps {
  /** The account, whose usage has a week. */
  me: Me;
  /** The time now, in milliseconds since the epoch. */
  now: number;
}

/**
 * Renders the week's row: its name and reset, the bar with now marked on it, and the percent.
 *
 * @param props The component's props.
 * @returns The row, or nothing for an account without a week.
 */
function WeekRow({ me, now }: WeekRowProps) {
  const week = me.usage?.week ?? null;
  if (week === null) {
    return null;
  }
  const percent = shownPercent(week.percent);
  const place = weekPlace(week, now);
  const at = `${(place.gone * 100).toFixed(2)}%`;
  // The caption keeps inside the bar's ends: centered on the marker, or held at the end it is near.
  const shift = place.gone < 0.12 ? '0' : place.gone > 0.88 ? '-100%' : '-50%';
  return (
    <div className="mt-4 grid grid-cols-[minmax(0,1fr)_auto] items-start gap-x-6 gap-y-3 sm:grid-cols-[9.5rem_minmax(0,1fr)_auto]">
      <div className="min-w-0">
        <p className="text-sm font-medium">This week</p>
        <p className="mt-0.5 text-[0.8125rem] text-muted">{resetText(week.resets_at, now)}</p>
      </div>
      <p className="text-sm tabular-nums sm:order-last">{percent}% used</p>
      <div className="col-span-2 pt-1.5 pb-5 sm:col-span-1">
        <div className="relative">
          <UsageBar percent={percent} className="h-1.5" />
          <span className="absolute -top-1 h-3.5 w-0.5 -translate-x-1/2 rounded-full bg-fg" style={{ left: at }} aria-hidden="true" />
          <span
            className="absolute top-3.5 text-xs whitespace-nowrap text-muted tabular-nums"
            style={{ left: at, transform: `translateX(${shift})` }}
          >
            Day {place.day} of {place.days}
          </span>
        </div>
      </div>
    </div>
  );
}
