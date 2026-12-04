/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the studio words what the control plane reports: a failed request, and why an engine
 * ended.
 *
 * The statuses with a meaning of their own are introduced as what they are (404 a route this
 * control plane does not serve yet, 409 a limit, 503 a feature not configured), the last two
 * followed by the control plane's own explanation of which limit or feature. A 402, out of
 * credits, is the control plane's own sentence alone, since it says whether a plan or a top-up is
 * the way on; anything else is shown in its words alone too.
 * @module
 */
import { ApiError, NOT_FOUND, PAYMENT_REQUIRED } from '../lib/api';
import { IDLE_SHUTDOWN_MINUTES } from '../lib/catalog';

/** The status of a request the account lacks the credits for. */
export const OUT_OF_CREDITS = PAYMENT_REQUIRED;

/** The status of an account the control plane does not serve: one outside its invite list. */
export const NOT_SERVED = 403;

/** The status of a request that ran into a limit, or a plan that is not in the state it needs. */
const LIMIT_REACHED = 409;

/** The status of a feature the control plane has not been configured for. */
export const NOT_CONFIGURED = 503;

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
  switch (error.status) {
    case OUT_OF_CREDITS:
      // The control plane's sentence names the way forward for this account (a plan, or a top-up).
      return error.message;
    case NOT_FOUND:
      // The web framework's own answer to a route it does not serve, as opposed to a record it lacks.
      return error.message === 'Not Found' ? 'This server does not offer that yet.' : error.message;
    case LIMIT_REACHED:
      return `You have reached a limit: ${error.message}`;
    case NOT_CONFIGURED:
      return `Not switched on yet: ${error.message}`;
    default:
      return error.message;
  }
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
