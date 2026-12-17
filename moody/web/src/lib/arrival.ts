/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How a visitor first arrived, remembered in this browser until the account it signs up as has
 * reported it (`POST /v1/me/source`, through the studio's `SourceQuestion.tsx`).
 *
 * The first page a visitor opens, whichever it is (the landing page, a content page, or the
 * studio), writes one record: the referring site's host, the `utm_source`, `utm_medium`,
 * `utm_campaign`, and `ref` of the address, the path landed on, and the time. The first record
 * wins and is never overwritten, so a later visit from elsewhere does not hide where the person
 * came from first. Once the control plane has taken it, the studio puts {@link REPORTED} in its
 * place, so this browser neither records nor reports another: the next page would otherwise write
 * a fresh record, which the studio would send on every visit for the control plane to leave out.
 *
 * It keeps no more than that: the referrer as a host alone, never its path or query, and nothing
 * at all where the referrer is the site itself; the landing path without its query; each value cut
 * to {@link VALUE_LIMIT} characters. Nothing leaves the browser before the person signs in, no
 * cookie is set, and storage that is refused (a private window, blocked site data) leaves the page
 * as it is with nothing remembered.
 * @module
 */
import { isRecord, isString, nullable, type Guard } from './narrow';

/** How a visitor first arrived, as the control plane takes it. */
export interface Arrival {
  /** The host of the site that linked here, or `null` for none or for this site itself. */
  referrer: string | null;
  /** The address's `utm_source`, or `null`. */
  utm_source: string | null;
  /** The address's `utm_medium`, or `null`. */
  utm_medium: string | null;
  /** The address's `utm_campaign`, or `null`. */
  utm_campaign: string | null;
  /** The address's `ref`, or `null`. */
  ref: string | null;
  /** The path landed on, without its query, or `null`. */
  landing: string | null;
  /** When, as an ISO 8601 timestamp, or `null`. */
  at: string | null;
}

/** The `localStorage` key the record is kept under. */
const STORAGE_KEY = 'moody.arrival';

/** What is kept in the record's place once the control plane has taken it. */
const REPORTED = JSON.stringify('reported');

/** The longest a kept value may be, in characters. */
const VALUE_LIMIT = 200;

/** The query parameters kept, each under its own name. */
const PARAMETERS = ['utm_source', 'utm_medium', 'utm_campaign', 'ref'] as const;

/**
 * Trims a value and cuts it to {@link VALUE_LIMIT} characters.
 *
 * @param value The value, or `null`.
 * @returns The value, or `null` where it is absent or blank.
 */
function kept(value: string | null): string | null {
  const trimmed = value?.trim() ?? '';
  return trimmed === '' ? null : trimmed.slice(0, VALUE_LIMIT);
}

/**
 * Reads the host of the site that linked to a page.
 *
 * @param referrer The page's `document.referrer`, empty where there is none.
 * @param own The host of the page itself.
 * @returns The referrer's host in lower case, or `null` where there is none, it is not a web
 *   address, or it is the page's own host.
 */
function referrerHost(referrer: string, own: string): string | null {
  try {
    const address = new URL(referrer);
    if (address.protocol !== 'https:' && address.protocol !== 'http:') {
      return null;
    }
    const host = address.hostname.toLowerCase();
    return host === own.toLowerCase() ? null : kept(host);
  } catch {
    return null;
  }
}

/**
 * Builds the record of an arrival.
 *
 * @param address The address of the page landed on.
 * @param referrer The page's `document.referrer`, empty where there is none.
 * @param now The moment of the arrival.
 * @returns The record.
 */
export function arrivalOf(address: URL, referrer: string, now: Date): Arrival {
  const query = address.searchParams;
  const [utm_source, utm_medium, utm_campaign, ref] = PARAMETERS.map((name) => kept(query.get(name)));
  return {
    referrer: referrerHost(referrer, address.hostname),
    utm_source: utm_source ?? null,
    utm_medium: utm_medium ?? null,
    utm_campaign: utm_campaign ?? null,
    ref: ref ?? null,
    landing: kept(address.pathname),
    at: now.toISOString(),
  };
}

/** Checks a value into an {@link Arrival}. */
export const isArrival: Guard<Arrival> = (value): value is Arrival =>
  isRecord(value) &&
  ['referrer', 'utm_source', 'utm_medium', 'utm_campaign', 'ref', 'landing', 'at'].every((name) =>
    nullable(isString)(value[name]),
  );

/**
 * Reads the remembered arrival.
 *
 * @returns The record, or `null` where none is kept, it was already reported, it is unreadable, or
 *   storage is refused.
 */
export function readArrival(): Arrival | null {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    const parsed: unknown = stored === null ? null : JSON.parse(stored);
    return isArrival(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

/** Remembers how this page was arrived at, where nothing is remembered or reported yet. */
export function rememberArrival(): void {
  try {
    if (window.localStorage.getItem(STORAGE_KEY) !== null) {
      return;
    }
    const arrival = arrivalOf(new URL(window.location.href), document.referrer, new Date());
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(arrival));
  } catch {
    // Storage refused: nothing is remembered, and the page is as it was.
  }
}

/** Replaces the remembered arrival with {@link REPORTED}, once the control plane has taken it. */
export function settleArrival(): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, REPORTED);
  } catch {
    // Storage refused: there was nothing to settle.
  }
}
