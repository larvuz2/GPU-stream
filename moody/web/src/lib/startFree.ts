/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a new account starts with, as the line beside a prompt box or a sign-up form says it.
 *
 * It says what the free credits do not open as well as what they do, because the control plane
 * refuses video and cloud engines to an account that never paid (`Sessions.paid_needed`), and a
 * visitor about to describe a film should learn that before writing it rather than from the refusal.
 *
 * @module
 */
import { catalog } from './catalog';
import { creditCount } from './format';

/** The free credits, what they make, and what needs a plan, in two short sentences. */
export const START_FREE = `Start with ${creditCount(catalog.signup_credits)} free credits for your first pictures, no card needed. Video and engines come with a plan.`;
