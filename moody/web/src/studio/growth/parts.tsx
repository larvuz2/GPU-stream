/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The parts the Growth panel and the dashboard share: progress on the plan's metric, the week against its
 * limits, and Pause.
 * @module
 */
import { useState } from 'react';
import { Pause, Play } from 'lucide-react';
import type { GrowthOverview, GrowthPlan } from '../../lib/growth';
import { cx } from '../../lib/cx';
import { describeError } from '../messages';
import { countText, METRIC_NAMES, modeText } from './figures';
import type { Growth } from './useGrowth';
import './growth.css';

/** Props of {@link Meter}. */
interface MeterProps {
  /** What is used of it. */
  value: number;
  /** All of it. */
  of: number;
  /** Whether going past it is a fault. */
  limit?: boolean;
}

/**
 * Renders a meter, red past a limit.
 *
 * @param props The component's props.
 * @returns The bar.
 */
export function Meter({ value, of, limit = false }: MeterProps) {
  return (
    <div className="meter" aria-hidden="true">
      <div data-over={limit && value > of} style={{ width: `${of > 0 ? Math.min(1, Math.max(0, value / of)) * 100 : 0}%` }} />
    </div>
  );
}

/** Props of {@link Progress}. */
interface ProgressProps {
  /** The overview. */
  overview: GrowthOverview;
  /** The plan. */
  plan: GrowthPlan;
  /** Whether to leave out the typical post. */
  small?: boolean;
}

/**
 * Renders the plan's metric over the last 28 days, the target where there is one, and the typical post
 * against that of the 28 days before.
 *
 * @param props The component's props.
 * @returns The figures.
 */
export function Progress({ overview, plan, small = false }: ProgressProps) {
  const { value, typical, typical_before: before } = overview.progress;
  const metric = METRIC_NAMES[plan.metric].toLowerCase();
  return (
    <div>
      <p className="flex flex-wrap items-baseline gap-x-2 tabular-nums">
        {value === null ? (
          <span className="text-base font-semibold">No {metric} read yet</span>
        ) : (
          <>
            <span className={cx('font-semibold tracking-tight', small ? 'text-lg' : 'text-4xl')}>{countText(value)}</span>
            <span className="text-sm text-muted">
              {plan.target === null ? `${metric} in 28 days` : `of ${countText(plan.target)} ${metric} in 28 days`}
            </span>
          </>
        )}
      </p>
      {plan.target === null || value === null ? null : (
        <div className="mt-2">
          <Meter value={value} of={plan.target} />
        </div>
      )}
      {small || typical === null ? null : (
        <p className="mt-2 text-sm text-muted tabular-nums">
          A typical post now gets <span className="text-fg">{countText(typical)}</span> {metric}
          {before === null ? '' : `, against ${countText(before)} in the 28 days before`}.
        </p>
      )}
    </div>
  );
}

/** Props of {@link Week}. */
interface WeekProps {
  /** The overview. */
  overview: GrowthOverview;
  /** The plan. */
  plan: GrowthPlan;
}

/**
 * Renders the week's posts and credits against their limits.
 *
 * @param props The component's props.
 * @returns The meters.
 */
export function Week({ overview, plan }: WeekProps) {
  const { posts, credits } = overview.week;
  return (
    <dl className="growth-week">
      <div>
        <dt>Posts this week</dt>
        <dd>
          <span className="text-fg">{countText(posts)}</span> of {countText(plan.posts_per_week)}
        </dd>
        <Meter value={posts} of={plan.posts_per_week} limit />
      </div>
      <div>
        <dt>Credits this week</dt>
        <dd>
          <span className="text-fg">{countText(credits)}</span> of {countText(plan.credits_per_week)}
        </dd>
        <Meter value={credits} of={plan.credits_per_week} limit />
      </div>
    </dl>
  );
}

/** Props of {@link ModeLine}. */
interface ModeLineProps {
  /** The plan. */
  plan: GrowthPlan;
  /** The way to hold or release it. */
  growth: Pick<Growth, 'pause'>;
}

/**
 * Renders the mode with its light, and Pause or Resume.
 *
 * @param props The component's props.
 * @returns The line.
 */
export function ModeLine({ plan, growth }: ModeLineProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="status-chip">
          <span className={cx('dot', plan.paused ? 'dot-idle' : plan.mode === 'auto' ? 'dot-busy' : 'dot-done')} aria-hidden="true" />
          {modeText(plan)}
        </span>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          disabled={busy}
          onClick={() => {
            setBusy(true);
            setError(null);
            growth
              .pause(!plan.paused)
              .catch((failure: unknown) => {
                setError(failure);
              })
              .finally(() => {
                setBusy(false);
              });
          }}
        >
          {plan.paused ? <Play className="size-3.5" aria-hidden="true" /> : <Pause className="size-3.5" aria-hidden="true" />}
          {plan.paused ? 'Resume' : 'Pause'}
        </button>
      </div>
      {error === null ? null : (
        <p role="alert" className="mt-1 text-xs text-bad">
          {describeError(error)}
        </p>
      )}
    </div>
  );
}
