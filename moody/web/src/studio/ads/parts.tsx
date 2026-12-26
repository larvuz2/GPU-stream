/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The parts the Ads panel and the dashboard share: the budget's bar, a metric's tile, how old the
 * reading is and why one failed, a platform's mark with its name, and a status with its light.
 *
 * Color says two things alone: whether a change is good for its metric, and where a campaign or a
 * decision stands. Both are said in words or by an arrow as well. The budget's bar is neutral until
 * it is past the budget.
 * @module
 */
import { useState } from 'react';
import { ArrowDown, ArrowUp, TriangleAlert } from 'lucide-react';
import type { AdMetric, AdOutcome, AdsOverview, AdsPeriod, AdTotals, CampaignStatus } from '../../lib/adsDepartment';
import { cx } from '../../lib/cx';
import { useNow } from '../hooks';
import { describeError } from '../messages';
import { BrandTile } from '../BrandTile';
import {
  agoText,
  changeOf,
  isStale,
  METRIC_NAMES,
  metricText,
  momentText,
  moneyText,
  OUTCOME_NAMES,
  spanText,
  spentText,
  STATUS_NAMES,
  unreadText,
  unspentText,
  type Change,
} from './figures';
import { platformName } from './requests';
import type { Department } from './useDepartment';
import '../connections.css';
import '../dashboard.css';
import './ads.css';

/** How often the age of a reading follows the clock, in milliseconds. */
const MINUTE_MS = 60_000;

/** Props of {@link BudgetBar}. */
interface BudgetBarProps {
  /** The plan's period. */
  period: AdsPeriod;
  /** The overview it is of, which says what the amount spent leaves out. */
  overview: AdsOverview;
}

/**
 * Renders the period's budget: what was spent of it, as a bar and in words, its days, and the
 * accounts that amount leaves out. While there are any, the amount is said to be the one read, never
 * the one spent.
 *
 * @param props The component's props.
 * @returns The bar.
 */
export function BudgetBar({ period, overview }: BudgetBarProps) {
  const { share, spent, budget, currency } = period;
  const part = spentText(overview);
  const unread = unreadText(overview);
  const over = share !== null && share > 1;
  return (
    <div>
      <div className="flex items-baseline justify-between gap-3">
        <p className="min-w-0 text-sm text-muted tabular-nums">
          <span className="text-base font-semibold text-fg">{moneyText(spent ?? budget, currency, true)}</span>{' '}
          {spent === null ? 'to spend' : `${unread === null ? '' : 'read '}of ${moneyText(budget, currency, true)}`}
        </p>
        <p className={cx('flex-none text-xs tabular-nums', over ? 'text-bad' : 'text-muted')}>
          {part === null ? unspentText(overview) : over ? `${part}, over budget` : part}
        </p>
      </div>
      <div className="meter mt-2" aria-hidden="true">
        <div data-over={over} style={{ width: `${Math.min(1, Math.max(0, share ?? 0)) * 100}%` }} />
      </div>
      <p className="mt-1.5 text-xs text-faint tabular-nums">Budget for {spanText(period.since, period.until)}</p>
      <UnreadLine overview={overview} />
    </div>
  );
}

/** Props of {@link UnreadLine}. */
interface UnreadLineProps {
  /** The overview. */
  overview: AdsOverview;
}

/**
 * Renders the names of the connected accounts the figures leave out.
 *
 * @param props The component's props.
 * @returns The line, or nothing where every account was read.
 */
export function UnreadLine({ overview }: UnreadLineProps) {
  const unread = unreadText(overview);
  return unread === null ? null : <p className="mt-1 text-xs text-pretty break-words text-muted">{unread}</p>;
}

/** The ink of each tone a change reads in. */
const CHANGE_INK: Readonly<Record<Change['tone'], string>> = {
  good: 'text-ok',
  bad: 'text-bad',
  neutral: 'text-muted',
};

/** What a screen reader adds to a change that is good or bad for its metric. */
const CHANGE_WORDS: Readonly<Record<Change['tone'], string>> = {
  good: ', better than the span before',
  bad: ', worse than the span before',
  neutral: ' from the span before',
};

/** Props of {@link StatTile}. */
interface StatTileProps {
  /** The metric. */
  metric: AdMetric;
  /** The figures it is one of. */
  totals: AdTotals;
  /** The figures of the span before, or `null` where there are none. */
  previous: AdTotals | null;
  /** The currency of the metrics that are money. */
  currency: string;
  /** Whether it is the metric the plan is judged by. */
  first?: boolean;
  /** What the metric counts, or `null` where that needs no word. */
  note?: string | null;
}

/**
 * Renders a metric: its name, its value, and how it moved against the span before.
 *
 * @param props The component's props.
 * @returns The tile, a term and its descriptions in the list that holds it.
 */
export function StatTile({ metric, totals, previous, currency, first = false, note = null }: StatTileProps) {
  const value = totals[metric];
  const before = previous?.[metric] ?? null;
  const change = changeOf(metric, value, before);
  return (
    <div className="figure-tile">
      <dt className="truncate text-xs text-muted" title={METRIC_NAMES[metric]}>
        {METRIC_NAMES[metric]}
      </dt>
      <dd className="mt-1 truncate text-lg leading-6 font-semibold tracking-tight tabular-nums" title={metricText(metric, value, currency)}>
        {metricText(metric, value, currency, true)}
      </dd>
      {previous === null ? null : (
        <dd
          className={cx('mt-0.5 flex items-center gap-1 text-xs tabular-nums', change === null ? 'text-faint' : CHANGE_INK[change.tone])}
          title={change === null ? undefined : `${metricText(metric, before, currency)} in the span before`}
        >
          {change === null ? (
            'No earlier figure'
          ) : (
            <>
              {change.way === 'level' ? null : change.way === 'up' ? (
                <ArrowUp className="size-3 flex-none" aria-hidden="true" />
              ) : (
                <ArrowDown className="size-3 flex-none" aria-hidden="true" />
              )}
              {change.text}
              <span className="sr-only">{CHANGE_WORDS[change.tone]}</span>
            </>
          )}
        </dd>
      )}
      {note === null ? null : <dd className="mt-1 text-xs text-pretty break-words text-muted">{note}</dd>}
      {first ? <dd className="mt-1.5 text-xs text-soft">The plan is judged by this</dd> : null}
    </div>
  );
}

/** Props of {@link ReadTime}. */
interface ReadTimeProps {
  /** When the figures were read, or `null` before the first reading. */
  at: string | null;
}

/**
 * Renders how old the figures are, with the exact time on hover, and a quiet warning past a day.
 *
 * @param props The component's props.
 * @returns The words.
 */
export function ReadTime({ at }: ReadTimeProps) {
  const now = useNow(at !== null, MINUTE_MS);
  if (at === null) {
    return <span className="text-xs text-faint">Not read yet</span>;
  }
  const stale = isStale(at, now);
  return (
    <span className="inline-flex items-center gap-1.5 text-xs text-muted tabular-nums">
      {stale ? <TriangleAlert className="size-3.5 flex-none text-warn" aria-hidden="true" /> : null}
      <time dateTime={at} title={momentText(at)}>
        Read {agoText(at, now)}
      </time>
      {stale ? <span className="text-warn">May be out of date</span> : null}
    </span>
  );
}

/** Props of {@link ReadFailure}. */
interface ReadFailureProps {
  /** The read's failure and the way to read again, as the Ads and Growth departments have them. */
  department: Pick<Department, 'error' | 'reload'>;
}

/**
 * Renders why the last read of a dashboard's figures failed, in a line with "Try again".
 *
 * @param props The component's props.
 * @returns The line, or nothing where it went through.
 */
export function ReadFailure({ department }: ReadFailureProps) {
  const [trying, setTrying] = useState(false);
  if (department.error === null) {
    return null;
  }
  return (
    <p className="flex flex-wrap items-center gap-x-2 py-1 text-xs text-muted" role="status">
      <span className="min-w-0">{describeError(department.error)}</span>
      <button
        type="button"
        className="link"
        disabled={trying}
        onClick={() => {
          setTrying(true);
          void department.reload().then(() => {
            setTrying(false);
          });
        }}
      >
        Try again
      </button>
    </p>
  );
}

/** The light of each state of a campaign. */
const STATUS_DOTS: Readonly<Record<CampaignStatus, string>> = {
  active: 'dot-done',
  paused: 'dot-warn',
  ended: 'dot-idle',
  other: 'dot-idle',
};

/** The light of each end of a decision. */
const OUTCOME_DOTS: Readonly<Record<AdOutcome, string>> = {
  done: 'dot-done',
  declined: 'dot-warn',
  expired: 'dot-idle',
  failed: 'dot-bad',
};

/** Props of {@link StatusChip}. */
interface StatusChipProps {
  /** Where the campaign stands. */
  status: CampaignStatus;
}

/**
 * Renders where a campaign stands.
 *
 * @param props The component's props.
 * @returns The chip.
 */
export function StatusChip({ status }: StatusChipProps) {
  return (
    <span className="status-chip" data-quiet={status !== 'active'}>
      <span className={cx('dot', STATUS_DOTS[status])} aria-hidden="true" />
      {STATUS_NAMES[status]}
    </span>
  );
}

/** Props of {@link OutcomeChip}. */
interface OutcomeChipProps {
  /** What became of the decision. */
  outcome: AdOutcome;
}

/**
 * Renders what became of a decision.
 *
 * @param props The component's props.
 * @returns The chip.
 */
export function OutcomeChip({ outcome }: OutcomeChipProps) {
  return (
    <span className="status-chip" data-quiet={outcome === 'declined' || outcome === 'expired'}>
      <span className={cx('dot', OUTCOME_DOTS[outcome])} aria-hidden="true" />
      {OUTCOME_NAMES[outcome]}
    </span>
  );
}

/** Props of {@link PlatformMark}. */
interface PlatformMarkProps {
  /** The platform. */
  platform: string;
}

/**
 * Renders a platform's mark on its tile, as the connect dialog has it, named on hover and to a screen reader.
 *
 * @param props The component's props.
 * @returns The mark.
 */
export function PlatformMark({ platform }: PlatformMarkProps) {
  const name = platformName(platform);
  return (
    <span className="ads-mark" title={name}>
      <BrandTile mark={platform} name={name} />
      <span className="sr-only">{name}</span>
    </span>
  );
}
