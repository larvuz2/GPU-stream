/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a new account starts with, as the line beside a prompt box or a sign-up form says it.
 *
 * It says what the free credits do not open as well as what they do, because the control plane
 * holds an account that never paid to what the catalog's `free` names (`free.py`), and a visitor
 * about to describe a film should learn that before writing it rather than from the refusal.
 *
 * @module
 */
import { FREE_MAKES, FREE_START } from '../site/content/free';
import { catalog, findPlan } from './catalog';
import { creditCount } from './format';
import type { PlanChoice } from './offers';

/** The free credits, what they make, and what needs a plan, in two short sentences. */
export const START_FREE = `Start with ${creditCount(catalog.signup_credits)} free credits, no card needed. ${FREE_START}`;

/** The same in a shorter line, for the sign-up form: on the smallest phones each row it takes pushes the form's button down. */
export const SIGN_UP_FREE = `${creditCount(catalog.signup_credits)} free credits, no card: ${FREE_MAKES}. ${catalog.free.clips <= 0 ? 'Video' : 'More video'} needs a plan.`;

/**
 * What the sign-up form says under its title.
 *
 * A visitor who pressed a plan's button reads that the choice was kept and that payment follows,
 * not the free start's line. It names no price: a promotion can change what the plan costs, and the
 * studio shows the price on sale with the checkout.
 *
 * @param choice The plan the visitor picked, or `null`.
 * @returns The line; {@link SIGN_UP_FREE} without a choice, or for a plan the build does not know.
 */
export function signUpLine(choice: PlanChoice | null): string {
  const plan = choice === null ? undefined : findPlan(choice.plan);
  return choice === null || plan === undefined
    ? SIGN_UP_FREE
    : `You picked ${plan.name}, billed ${choice.interval === 'year' ? 'yearly' : 'monthly'}. Create your account first, then pay in the studio.`;
}
