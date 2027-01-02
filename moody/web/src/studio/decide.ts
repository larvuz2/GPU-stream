/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * When a question or card that recommends an answer goes ahead on it: the rule, as pure
 * functions of times, which `Countdown.tsx` runs and draws.
 *
 * The control plane gives a question (`ask`) with a recommendation, or a card (`ui`) whose
 * untouched state is a valid answer, `decide_seconds`: how long the person has before the page
 * answers for them. The rule:
 *
 * - The time counts from the event's time, so every page that shows it counts to the same moment
 *   and a reload does not start it again: the deadline is the event's time plus `decide_seconds`.
 * - A page never answers sooner than {@link LATE_SECONDS} after it first showed the question. One
 *   opened after the deadline (or just before it) counts down a fresh ten seconds, rather than
 *   answering at once for someone who has only just looked.
 * - A look never counts down ({@link picksLook}): no card with a style or a look picker goes ahead
 *   by itself, even where an earlier event carries `decide_seconds`.
 * - Only a simple question counts down: a question, or a card with one thing to choose besides
 *   free text. A card with more to set waits for the person.
 * - Only the newest question or card of a turn that has ended counts down, and only while nothing
 *   answered it and nothing the person sent is on its way.
 * - Anything the person does with it (a pointer down, a key, focus moving inside it), pressing
 *   Wait, or typing in the composer stops it for good, for that question; it then waits for them,
 *   saying so. The stop is kept in this browser, so a reload or another tab does not start it again.
 *   Only the page acts on the count (the control plane sends nothing by itself), so a page on
 *   another device that was open already still counts.
 * - At zero the page reads the log afresh and answers only if the question is still open: what it
 *   sends is exactly what pressing the recommended answer, or the untouched card's button, sends.
 *   Two pages open on the same session both reach zero at once; the fresh read keeps a page from
 *   answering a question another page answered seconds before.
 * - The time left is said to assistive technology twice, as the count starts and again at
 *   {@link SAY_AGAIN_SECONDS}, never every second, and each saying stays only
 *   {@link SPOKEN_SECONDS}: a sentence left standing would be a second, stale count on the page
 *   beside the one on screen.
 * @module
 */

/** The least time, in seconds, a page counts down after it first shows the question. */
export const LATE_SECONDS = 10;

/** The time left, in seconds, at which it is said again to assistive technology. */
export const SAY_AGAIN_SECONDS = 10;

/** How long, in seconds, a sentence said to assistive technology stays before it is cleared. */
export const SPOKEN_SECONDS = 3;

/** What stands in the count's place once the person stopped it. */
export const WAITING_TEXT = 'Waiting for you';

/** The components a look is picked on. */
const LOOK_TYPES: ReadonlySet<string> = new Set(['look_picker', 'style_picker']);

/**
 * Whether a card asks a look, which is the person's to pick however long they take.
 *
 * @param types The types of the card's components.
 * @returns `true` where one of them is a look or style picker.
 */
export function picksLook(types: readonly string[]): boolean {
  return types.some((type) => LOOK_TYPES.has(type));
}

/** The window a question counts down over: when it ends, and how long it is. */
export interface DecideWindow {
  /** When the page answers, in milliseconds since the epoch. */
  deadline: number;
  /** How long the whole window is, in milliseconds, which the clock's shade sweeps once. */
  span: number;
}

/**
 * Works out when the page answers a question for the person.
 *
 * @param at When the question was asked, as an ISO 8601 timestamp.
 * @param seconds Its `decide_seconds`.
 * @param shown When this page first showed it, in milliseconds since the epoch.
 * @returns The deadline, the event's time plus its seconds, or {@link LATE_SECONDS} after it was
 *   shown where that is later; and the window the shade sweeps, which for a late page is those
 *   ten seconds alone. An unreadable event time counts from when it was shown.
 */
export function decideWindow(at: string, seconds: number, shown: number): DecideWindow {
  const asked = Date.parse(at);
  const due = (Number.isNaN(asked) ? shown : asked) + seconds * 1000;
  const earliest = shown + LATE_SECONDS * 1000;
  return due >= earliest ? { deadline: due, span: seconds * 1000 } : { deadline: earliest, span: LATE_SECONDS * 1000 };
}

/**
 * Counts the whole seconds left, rounded up, so the count reads 1 until the very end.
 *
 * @param deadline When the page answers, in milliseconds since the epoch.
 * @param now The time now, in the same terms.
 * @returns The seconds left, never below 0.
 */
export function secondsLeft(deadline: number, now: number): number {
  return Math.max(0, Math.ceil((deadline - now) / 1000));
}

/**
 * Says exactly what will be used, and the time left.
 *
 * @param what The answer that will be sent, in the person's words.
 * @param left The seconds left.
 * @returns Text such as `Using “Cut to black” in 42 s`.
 */
export function countdownText(what: string, left: number): string {
  return `Using “${what}” in ${left} s`;
}

/**
 * What assistive technology is told: the time as the count starts, and then once more at
 * {@link SAY_AGAIN_SECONDS}, so a polite live region changes twice rather than every second. Each
 * sentence stands for {@link SPOKEN_SECONDS} and the region is then emptied, which says nothing,
 * so the page never holds a count other than the one on screen.
 *
 * @param what The answer that will be sent.
 * @param left The seconds left now.
 * @param first The seconds left when the count started on this page.
 * @returns The sentence the live region holds, or the empty string between sayings.
 */
export function spokenText(what: string, left: number, first: number): string {
  const said = left <= SAY_AGAIN_SECONDS && first > SAY_AGAIN_SECONDS ? SAY_AGAIN_SECONDS : first;
  return said - left < SPOKEN_SECONDS ? countdownText(what, said) : '';
}
