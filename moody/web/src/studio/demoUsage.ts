/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's weekly allowance, which every scene's account reports as the control plane does
 * (`Me.usage`), and the `usage` scene that sets how much of it is used.
 *
 * An account whose plan is paid up has its plan's allowance for the week, the catalog's
 * `week_credits`; one without, or whose payment was refused, has none, and its credits alone. The
 * extra credits are the balance as it stands. The week started four days and some hours before
 * the page opened and resets seven days after it started.
 *
 * `?demo=usage&usage=<state>` picks the scene's state, on Plus: `36` (the default), `83`, and `91`
 * percent of the week used, `100` with the allowance spent and extra credits left, `none` for an
 * account without a plan, which has its credits alone, `out` for one without a plan whose credits
 * are spent, and `loading` for an account that never finishes loading, which shows what stands in
 * for the usage until it does. Every other scene has used a little of its week. The name and the
 * numbers are invented.
 * @module
 */
import type { AccountPlan, AccountUsage } from '../lib/api';
import { findPlan } from '../lib/catalog';

/** The scene this module plays. */
export const USAGE_SCENE = 'usage';

/** The address parameter that picks the scene's state. */
const STATE_PARAMETER = 'usage';

/** The name the scene's account goes by. */
export const USAGE_NAME = 'Juno Hale';

/** A day, in milliseconds. */
const DAY_MS = 24 * 60 * 60 * 1000;

/** The share of the week used in every scene but `usage`, in percent. */
const USUAL_PERCENT = 18;

/** The `usage` scene's states without a plan. */
const PLANLESS: ReadonlySet<string> = new Set(['none', 'out']);

/** The money the `usage` scene starts with: its balance and its plan. */
export interface UsageStart {
  /** The balance, which is the extra credits. */
  credits: number;
  /** The plan, or `null`. */
  plan: AccountPlan | null;
}

/**
 * Reads the `usage` scene's state from the page's address.
 *
 * @returns The state's name, `36` where the address names none.
 */
export function usageState(): string {
  return new URLSearchParams(window.location.search).get(STATE_PARAMETER) ?? '36';
}

/**
 * The money a state of the `usage` scene starts with.
 *
 * @param state The state's name.
 * @param opened When the page opened, in milliseconds since the epoch.
 * @returns The balance and the plan.
 */
export function usageStart(state: string, opened: number): UsageStart {
  if (PLANLESS.has(state)) {
    return { credits: state === 'out' ? 0 : 640.5, plan: null };
  }
  return {
    credits: state === '100' ? 5069 : 1240.25,
    plan: { id: 'plus', status: 'active', renews_at: new Date(opened + 18 * DAY_MS).toISOString(), ends: false },
  };
}

/**
 * How much of the week a scene has used.
 *
 * @param scene The demo's scene.
 * @returns The percent used.
 */
export function weekPercent(scene: string | null): number {
  if (scene !== USAGE_SCENE) {
    return USUAL_PERCENT;
  }
  const state = usageState();
  return state === '100' ? 100 : Math.min(100, Math.max(0, Number.parseInt(state, 10) || 36));
}

/**
 * Whether the `usage` scene's account never finishes loading.
 *
 * @param scene The demo's scene.
 * @returns `true` in its `loading` state.
 */
export function usageLoading(scene: string | null): boolean {
  return scene === USAGE_SCENE && usageState() === 'loading';
}

/**
 * The usage an account reports, as the control plane works it out.
 *
 * @param plan The account's plan, or `null`.
 * @param credits The balance, which is the extra credits.
 * @param percent How much of the week is used.
 * @param opened When the page opened, in milliseconds since the epoch.
 * @returns The usage: the plan and its week where the plan is paid up, and the extra credits.
 */
export function demoUsage(plan: AccountPlan | null, credits: number, percent: number, opened: number): AccountUsage {
  const offered = plan === null ? undefined : findPlan(plan.id);
  const paid = plan !== null && (plan.status === 'active' || plan.status === 'trialing');
  if (!paid || offered === undefined || offered.week_credits <= 0) {
    return { plan: null, week: null, extra: { credits } };
  }
  const starts = opened - 4 * DAY_MS - 5 * 60 * 60 * 1000;
  const used = (offered.week_credits * percent) / 100;
  return {
    plan: { id: offered.id, name: offered.name },
    week: {
      used,
      limit: offered.week_credits,
      percent: Math.floor(percent),
      starts_at: new Date(starts).toISOString(),
      resets_at: new Date(starts + 7 * DAY_MS).toISOString(),
    },
    extra: { credits },
  };
}
