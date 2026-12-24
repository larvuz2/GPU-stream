/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the studio words what the control plane reports: a failed request, and why an engine
 * ended.
 *
 * A failure is shown in the control plane's own words, since its sentence already says what
 * happened and the way on: a 402 whether a plan or a top-up, a 409 which limit or state stood in
 * the way, a 503 which feature this deployment has not switched on. A label in front of it would
 * misname most of them, as a 409 covers a duplicate and an expired connection as well as a limit.
 * Only the web framework's bare 404, a route this control plane does not serve yet, is put in the
 * studio's words.
 * @module
 */
import { ApiError, NOT_FOUND, PAYMENT_REQUIRED } from '../lib/api';
import { IDLE_SHUTDOWN_MINUTES } from '../lib/catalog';
import type { MemoryEventData } from '../lib/memory';

/** The status of a request the account lacks the credits for. */
export const OUT_OF_CREDITS = PAYMENT_REQUIRED;

/** The status of a feature the control plane has not been configured for. */
export const NOT_CONFIGURED = 503;

/**
 * The status of a checkout whose offer (the plan's version or the promotion the page showed) is no
 * longer the one on sale: the page reads the offers again and shows the new one.
 */
export const OFFER_CHANGED = 412;

/**
 * Words a failed request for the person looking at the studio.
 *
 * @param error What the request rejected with.
 * @returns A sentence to show beside what failed.
 */
export function describeError(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return 'Something went wrong. Try again in a moment.';
  }
  // The web framework's own answer to a route it does not serve, as opposed to a record it lacks.
  if (error.status === NOT_FOUND && error.message === 'Not Found') {
    return 'This server does not offer that yet.';
  }
  return error.message;
}

/**
 * Says why a change to the memory from the conversation failed, in plain words.
 *
 * @param failure What the request rejected with.
 * @param memory What the change was made from.
 * @returns The words.
 */
export function describeMemoryFailure(failure: unknown, memory: MemoryEventData): string {
  const skill = memory.action === 'skill_proposed' || memory.action === 'skill_saved';
  if (failure instanceof ApiError) {
    if (failure.status === 503) {
      return 'Memory is not set up on this server yet, so nothing can be kept.';
    }
    if (failure.status === 404 && !skill) {
      return 'That note is no longer in your memory.';
    }
    if (failure.status === 409) {
      return skill
        ? 'This skill cannot be saved: you have as many skills as you can keep, or one of Moody’s own skills has this name.'
        : 'Your memory is full. Forget a note in Settings, Memory, to make room.';
    }
  }
  return describeError(failure);
}

/**
 * The reasons an engine that reached its time limit ended with: the control plane's own, and the
 * exit status Modal's timeout gave (124), which it wrote as a crash before it named the limit.
 */
const TIME_LIMIT_REASONS: ReadonlySet<string> = new Set(['time limit', 'crashed (exit 124)']);

/** The reasons an engine ends that the studio can say better than the identifier does. */
const END_REASONS: Readonly<Record<string, string>> = {
  idle: `Shut down after ${IDLE_SHUTDOWN_MINUTES} idle minutes`,
  idle_timeout: `Shut down after ${IDLE_SHUTDOWN_MINUTES} idle minutes`,
  user: 'Stopped by you',
  stopped: 'Stopped by you',
  credits: 'Ran out of credits',
  out_of_credits: 'Ran out of credits',
  'start timed out': 'Took too long to start',
};

/**
 * Whether an engine ended by reaching its time limit, rather than failing.
 *
 * @param reason The session's `end_reason`.
 * @returns Whether it is one of the time limit's reasons.
 */
export function endedAtTimeLimit(reason: string | null): boolean {
  return reason !== null && TIME_LIMIT_REASONS.has(reason);
}

/**
 * Words why a session ended.
 *
 * The control plane's reason is an identifier or a short phrase; the ones known here read as a
 * sentence (a time limit, a start that failed, a crash, which says only that it stopped
 * unexpectedly), and any other is shown as it came, with its underscores as spaces.
 *
 * @param reason The session's `end_reason`.
 * @returns The reason as text, or `null` when none was recorded.
 */
export function describeEndReason(reason: string | null): string | null {
  if (reason === null || reason.trim() === '') {
    return null;
  }
  if (endedAtTimeLimit(reason)) {
    return 'Reached its time limit';
  }
  const known = Object.hasOwn(END_REASONS, reason) ? END_REASONS[reason] : undefined;
  if (known !== undefined) {
    return known;
  }
  if (reason.startsWith('start failed')) {
    return 'Could not start';
  }
  if (reason.startsWith('crashed')) {
    return 'Stopped unexpectedly';
  }
  const words = reason.replaceAll('_', ' ').trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}
