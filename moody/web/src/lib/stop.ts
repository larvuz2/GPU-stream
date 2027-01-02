/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the card under a stopped conversation says, read off the conversation and the account: which
 * stop it is, whether the person can go on now, and the words that go on.
 * @module
 */
import type { Me, PlanItem, StopLimit } from './api';
import { spendable } from '../studio/billing/credits';

/** The stops a card is shown for; Epic's license and a ChatGPT plan's limit keep their own lines. */
export const CARD_LIMITS = ['credits', 'video', 'plan', 'budget', 'steps', 'time'] as const;

/** One of {@link CARD_LIMITS}. */
export type CardLimit = (typeof CARD_LIMITS)[number];

/** An entry of the conversation, as far as finding the stop reads it. */
interface Entry {
  /** What it is. */
  type: string;
  /** What a stop stopped at. */
  limit?: StopLimit | null;
  /** What a stopped turn leaves, where the control plane told it; how far a tool call is, in words. */
  progress?: { left?: readonly string[] } | string | null;
}

/** What an entry a card stands for is. */
interface Standing {
  /** An error of the turn's. */
  type: 'error';
  /** What it stopped at. */
  limit: CardLimit;
}

/**
 * The stop the conversation still stands at: the last one a card is shown for that the person has
 * said nothing after.
 *
 * A step refused in the middle of a turn is not where the work stands once the agent said so, worked
 * on, and left no step undone: a card there would ask it to go on with work that is finished. What a
 * scheduled run did later says nothing of it, since that is another turn's.
 *
 * @param items The conversation.
 * @param plan The project's plan.
 * @returns The entry, or `null` where there is none.
 */
export function standingStop<Item extends Entry>(items: readonly Item[], plan: readonly PlanItem[]): (Item & Standing) | null {
  // Read from the end back: whether a step was seen, and whether the agent's words were seen before it
  let worked = false;
  let wentOn = false;
  for (let index = items.length - 1; index >= 0; index -= 1) {
    const item = items[index];
    if (item === undefined || item.type === 'user') {
      return null;
    }
    if (isStanding(item)) {
      const left = typeof item.progress === 'object' ? item.progress?.left : undefined;
      return wentOn && nextStep(left, plan) === '' ? null : item;
    }
    if (item.type === 'scheduled') {
      worked = false;
      wentOn = false;
    } else if (item.type === 'tool') {
      worked = true;
    } else if (item.type === 'agent') {
      wentOn ||= worked;
    }
  }
  return null;
}

/**
 * Whether an entry's stop is one a card is shown for.
 *
 * @param item The entry.
 * @returns `true` for one of {@link CARD_LIMITS}.
 */
function isStanding<Item extends Entry>(item: Item): item is Item & Standing {
  return item.type === 'error' && CARD_LIMITS.some((limit) => limit === item.limit);
}

/**
 * Whether what stopped the work is out of the way, so that one press can go on: the limits of one
 * turn always are, credits once there is something to spend, and a plan's step once cloud engines
 * and video are open to the account.
 *
 * @param limit What it stopped at.
 * @param me The account, or `null` while it loads.
 * @returns `true` where the work can go on.
 */
export function canGoOn(limit: CardLimit, me: Me | null): boolean {
  if (limit === 'credits') {
    return me !== null && spendable(me) >= 1;
  }
  if (limit === 'plan') {
    return me !== null && (me.engines_open ?? (me.plan ?? null) !== null);
  }
  return true;
}

/**
 * The step the work goes on from.
 *
 * @param left The titles of the steps the stop left, where the control plane told them.
 * @param plan The project's plan.
 * @returns The first step not done, or the empty string where no plan says.
 */
export function nextStep(left: readonly string[] | undefined, plan: readonly PlanItem[]): string {
  return left?.[0] ?? plan.find((step) => step.status !== 'done')?.title ?? '';
}

/**
 * What one press sends to go on: where the rest of the credits is held for a video, the word to make it.
 * It says which session it speaks of, since the agent knows the person's others too.
 *
 * @param limit What it stopped at.
 * @param step The step ({@link nextStep}).
 * @returns The message.
 */
export function goOnWords(limit: CardLimit, step: string): string {
  if (limit === 'video') {
    return 'Yes, show me it moving.';
  }
  return step === '' ? 'Continue this session from where you stopped.' : `Continue this session from where you stopped: ${step}`;
}
