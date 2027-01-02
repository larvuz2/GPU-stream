/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The two assertions the sound map's tests share.
 * @module
 */

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws {Error} Where the condition does not hold.
 */
export function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

/**
 * Fails unless two numbers are close.
 *
 * @param value What came out.
 * @param wanted What it should be.
 * @param within How far off it may be.
 * @param message What is compared.
 * @throws {Error} Where it is farther off.
 */
export function near(value: number, wanted: number, within: number, message: string): void {
  check(Math.abs(value - wanted) <= within, `${message}: ${value} is not ${wanted} within ${within}`);
}
