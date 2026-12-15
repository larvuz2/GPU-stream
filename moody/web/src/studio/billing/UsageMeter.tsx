/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The sidebar's usage ring and what it opens: a small ring whose arc is how much of the week's
 * allowance is used, a tooltip on hover or keyboard focus with the percent and the reset, and on a
 * press a popover with the week's row, the extra credits, and "See all", which opens Billing.
 *
 * The ring is a button named with what it shows ("This week: 36% used. Open plan usage"), so the
 * percent is never only a color (`usage.ts` sets the tones). An account without a plan has no
 * allowance: its ring is full, quiet while credits are left and in the low and out tones the
 * sidebar already uses, and the popover says how many credits are left with the way on beside
 * them. Until the account has loaded the ring is an empty track and the popover's rows are quiet
 * shapes without words, never a loader.
 *
 * In the sidebar the ring's container is not where they are placed from: the account's row is, so
 * the popover spans the row above it. Beside the rail, they open to the ring's right.
 *
 * The popover is a non-modal dialog: it takes the focus as it opens, keeps nothing from the rest of
 * the page, and closes on Escape (which gives the focus back to the ring, and which the drawer
 * then leaves alone), on a press outside, or once the focus leaves it. The tooltip shows for a
 * mouse and for keyboard focus, never for a tap, and Escape dismisses it too.
 * @module
 */
import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import { ArrowRight } from 'lucide-react';
import type { Health, Me } from '../../lib/api';
import { cx } from '../../lib/cx';
import { creditCount } from '../../lib/format';
import { useNow } from '../hooks';
import { PLACEHOLDER_TONE } from '../Placeholder';
import { isLow, useCreditsWay } from './credits';
import { useCountedCredits } from './countUp';
import { CREDITS_COLOR, TONE_COLOR, creditsState, resetText, shownPercent, toneFor } from './usage';

/** How often the reset's wording follows the clock, in milliseconds. */
const MINUTE_MS = 60 * 1000;

/** Props of {@link UsageRing}. */
interface UsageRingProps {
  /** The share of the ring filled, from 0 to 1, or `null` for an empty track. */
  fill: number | null;
  /** The fill's color, a theme token. */
  color: string;
  /** The ring's width and height, in pixels. */
  size?: number;
}

/**
 * Renders a ring: a quiet track, with an arc from the top, clockwise, for the share filled.
 *
 * @param props The component's props.
 * @returns The ring, as decoration; what it shows is said by whatever holds it.
 */
export function UsageRing({ fill, color, size = 20 }: UsageRingProps) {
  const stroke = 2.5;
  const radius = (size - stroke) / 2;
  const around = 2 * Math.PI * radius;
  const share = fill === null ? 0 : Math.min(1, Math.max(0, fill));
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true" className="block flex-none -rotate-90">
      <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="var(--color-line-strong)" strokeWidth={stroke} />
      {share > 0 ? (
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap={share < 1 ? 'round' : 'butt'}
          strokeDasharray={`${around * share} ${around}`}
        />
      ) : null}
    </svg>
  );
}

/** Props of {@link UsageBar}. */
interface UsageBarProps {
  /** How much is used, from 0 to 100. */
  percent: number;
  /** The bar's height and corners. */
  className?: string;
}

/**
 * Renders a thin bar of a share used, in the tone its percent reads in.
 *
 * @param props The component's props.
 * @returns The bar, as decoration; the percent is written beside it.
 */
export function UsageBar({ percent, className = 'h-1' }: UsageBarProps) {
  const shown = shownPercent(percent);
  return (
    <div className={cx('w-full overflow-hidden rounded-full bg-line-strong', className)} aria-hidden="true">
      <div className="h-full rounded-full" style={{ width: `${shown}%`, background: TONE_COLOR[toneFor(shown)] }} />
    </div>
  );
}

/** Props of {@link UsageButton}. */
interface UsageButtonProps {
  /** The account, or `null` while it loads. */
  me: Me | null;
  /** What the control plane can do, whose rates say when credits are low. */
  health: Health | null;
  /**
   * Whether the sidebar is a rail, where the tooltip and popover open to the ring's right; otherwise
   * they are placed from the nearest positioned container, the account's row.
   */
  compact: boolean;
  /** Opens Settings on Billing. */
  onSeeAll: () => void;
}

/**
 * Renders the ring, its tooltip, and its popover.
 *
 * @param props The component's props.
 * @returns The ring button and what it opens.
 */
export function UsageButton({ me, health, compact, onSeeAll }: UsageButtonProps) {
  const [open, setOpen] = useState(false);
  const [tip, setTip] = useState(false);
  const wrapper = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const panelId = useId();
  const titleId = useId();
  const tipId = useId();
  const now = useNow(true, MINUTE_MS);
  const counted = useCountedCredits();
  const way = useCreditsWay();

  useEffect(() => {
    if (!open) {
      return;
    }
    const onPointerDown = (event: PointerEvent): void => {
      if (event.target instanceof Node && wrapper.current?.contains(event.target) !== true) {
        setOpen(false);
      }
    };
    document.addEventListener('pointerdown', onPointerDown);
    panel.current?.focus();
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
    };
  }, [open]);

  const usage = me?.usage ?? null;
  const plan = usage?.plan ?? null;
  const week = usage?.week ?? null;
  const credits = counted ?? me?.credits ?? 0;
  const state = me === null ? null : creditsState(me, health);
  const percent = week === null ? null : shownPercent(week.percent);
  const reset = week === null ? null : resetText(week.resets_at, now);
  const creditsLeft = `${creditCount(credits)} credits left`;

  let fill: number | null = null;
  let color = TONE_COLOR.calm;
  let name = 'Plan usage';
  let tipLines: string[] = [];
  if (percent !== null && reset !== null) {
    fill = percent / 100;
    color = TONE_COLOR[toneFor(percent)];
    name = `This week: ${percent}% used. Open plan usage`;
    tipLines = [`${percent}% used this week`, reset];
  } else if (state !== null) {
    fill = 1;
    color = CREDITS_COLOR[state];
    name = `${state === 'out' ? 'Out of credits' : creditsLeft}. Open usage`;
    tipLines = state === 'out' ? ['Out of credits'] : state === 'low' ? [creditsLeft, 'Low on credits'] : [creditsLeft];
  }
  const showWay = way !== null && me !== null && (week === null || isLow(me, health));

  /**
   * Closes the popover, or the tooltip, on Escape, and keeps the key from closing the drawer too.
   *
   * @param event The key press inside the ring or its popover.
   */
  function onKey(event: KeyboardEvent<HTMLDivElement>): void {
    if (event.key !== 'Escape' || (!open && !tip)) {
      return;
    }
    event.preventDefault();
    event.stopPropagation();
    if (open) {
      setOpen(false);
      button.current?.focus();
    }
    setTip(false);
  }

  // Beside the rail, both open to the ring's right; in the sidebar they open above the account's
  // row, which holds them (`Sidebar.tsx`), so the popover spans the row however narrow it is.
  const tipSide = compact ? 'left-full bottom-0 ml-2' : 'bottom-full right-2 mb-1';
  const popSide = compact ? 'usage-pop-beside left-full bottom-0 ml-2' : 'inset-x-2 bottom-full mb-1';
  return (
    <div
      ref={wrapper}
      className={cx('flex-none', compact && 'relative')}
      onKeyDown={onKey}
      onBlur={(event) => {
        const next = event.relatedTarget;
        if (!(next instanceof Node) || wrapper.current?.contains(next) !== true) {
          setOpen(false);
        }
      }}
    >
      <button
        ref={button}
        type="button"
        className="usage-ring"
        aria-label={name}
        aria-describedby={tip && !open && tipLines.length > 1 ? tipId : undefined}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
        onClick={() => {
          setTip(false);
          setOpen(!open);
        }}
        onPointerEnter={(event) => {
          if (event.pointerType === 'mouse') {
            setTip(true);
          }
        }}
        onPointerLeave={() => {
          setTip(false);
        }}
        onFocus={(event) => {
          if (event.currentTarget.matches(':focus-visible')) {
            setTip(true);
          }
        }}
        onBlur={() => {
          setTip(false);
        }}
      >
        <UsageRing fill={fill} color={color} />
      </button>
      {tip && !open && tipLines.length > 0 ? (
        <div role="tooltip" className={cx('usage-tip', tipSide)}>
          <span className="block font-medium text-fg">{tipLines[0]}</span>
          {tipLines.length > 1 ? (
            <span id={tipId} className="block text-muted">
              {tipLines[1]}
            </span>
          ) : null}
        </div>
      ) : null}
      {open ? (
        <div
          ref={panel}
          id={panelId}
          role="dialog"
          aria-labelledby={titleId}
          aria-busy={me === null}
          tabIndex={-1}
          className={cx('menu usage-pop', popSide)}
        >
          <div className="flex items-baseline justify-between gap-3">
            <h2 id={titleId} className="min-w-0 truncate text-[0.8125rem] text-muted">
              {plan === null ? (me === null ? 'Plan usage' : 'Your credits') : `Plan usage · ${plan.name}`}
            </h2>
            <button
              type="button"
              className="usage-see-all"
              onClick={() => {
                setOpen(false);
                onSeeAll();
              }}
            >
              See all
              <ArrowRight className="size-3.5" aria-hidden="true" />
            </button>
          </div>
          {me === null ? (
            <div className="mt-3 grid gap-2" aria-hidden="true">
              <div className={cx(PLACEHOLDER_TONE, 'h-3.5 w-24 rounded')} />
              <div className={cx(PLACEHOLDER_TONE, 'h-3 w-36 rounded')} />
              <div className={cx(PLACEHOLDER_TONE, 'h-1 w-full rounded-full')} />
            </div>
          ) : (
            <>
              {week === null || percent === null ? null : (
                <div className="mt-3">
                  <div className="flex items-baseline justify-between gap-3 text-sm">
                    <span className="font-medium">This week</span>
                    <span className="tabular-nums">{percent}% used</span>
                  </div>
                  <p className="mt-0.5 mb-2 text-xs text-muted">{reset}</p>
                  <UsageBar percent={percent} />
                </div>
              )}
              {week === null ? (
                <div className="mt-3 flex items-baseline justify-between gap-3 text-sm">
                  <span className="font-medium">{state === 'out' ? 'Out of credits' : 'Credits left'}</span>
                  <span className="tabular-nums">{creditCount(credits)}</span>
                </div>
              ) : Math.floor(credits) > 0 ? (
                <div className="mt-3 flex items-baseline justify-between gap-3 border-t border-line pt-3 text-sm">
                  <span className="font-medium">Extra credits</span>
                  <span className="tabular-nums">{creditCount(credits)}</span>
                </div>
              ) : null}
              {week === null ? (
                <p className="mt-0.5 text-xs text-muted">
                  {me.plan?.status === 'past_due'
                    ? 'Your weekly allowance comes back once your payment goes through.'
                    : 'Without a plan, there’s no weekly allowance.'}
                </p>
              ) : null}
              {showWay ? (
                <button
                  type="button"
                  className="low-balance-action mt-3 text-sm"
                  onClick={() => {
                    setOpen(false);
                    way.open();
                  }}
                >
                  {way.label}
                </button>
              ) : null}
            </>
          )}
        </div>
      ) : null}
    </div>
  );
}
