/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Links into the studio that start a project:
 * `/app/?discipline=<id>&format=<text>&prompt=<text>&style=<id>`.
 *
 * The landing page links here with what a visitor picked and typed. A signed-in visitor gets a new
 * conversation with it (`Studio.tsx`): of the kind picked, where the link names one, with the
 * prompt waiting in the message box for them to send. A visitor who is not signed in yet sees the
 * prompt sent at once, in the studio, with the first reply written to it before they sign in
 * (`GuestStudio.tsx`). That reply is theirs to claim once signed in (`guest`): the draft then
 * carries its identifier and secret, or, where no reply was written, says that the prompt is to be
 * sent as the project's first message.
 *
 * A sign-in can leave the page (Google, an email link), so the draft is kept in this browser for
 * the length of a sign-in and picked up when the studio opens. It is the visitor's own text, held
 * only on their device, and it is dropped once used or once it is an hour old. The sign-in's
 * return address carries the reply's key as well (`?guest=<id>.<secret>`, or `?guest=send` with
 * the prompt), so an email link opened on another device still finds it.
 *
 * A style chosen in the style library (`styles/catalog.ts`) travels beside the prompt as `style`,
 * through the same address, the same kept draft, and the same return address, whichever way the
 * sign-in goes, so the project is made in it. A link may carry a style and no prompt: the guest
 * studio then asks what the video is about before anything is sent. Only text shaped like a
 * style's identifier is kept (`styles/id.ts`).
 * @module
 */
import { readPreference, writePreference } from './hooks';
import type { GuestReplyKey } from '../lib/api';
import { guestKeyFromText, guestKeyText } from '../lib/guest';
import { isNumber, isRecord, isString, type Guard } from '../lib/narrow';
import { DASHBOARD_PATH } from '../lib/supabase';
import { isStyleId } from '../styles/id';

/** What a visitor who wrote before signing in carries on with: the reply to claim, or none, to send the prompt. */
export type GuestStart = GuestReplyKey | typeof SEND_FIRST;

/** The `guest` of a draft whose prompt was written no reply, and is sent as the first message. */
export const SEND_FIRST = 'send';

/** What a link into the studio starts a new conversation with. */
export interface ProjectDraft {
  /** The discipline's identifier. */
  discipline?: string;
  /** The format, one of the discipline's. */
  format?: string;
  /** The first message, put in the message box. */
  prompt?: string;
  /** The identifier of the style chosen in the style library. */
  style?: string;
  /** Where it was written before a sign-in: the reply it was written, or that none was. */
  guest?: GuestStart;
}

/** The query parameters a link into the studio carries. */
const PARAMETERS = ['discipline', 'format', 'prompt', 'style'] as const;

/** The query parameter that carries a draft's {@link GuestStart}. */
const GUEST_PARAMETER = 'guest';

/** The longest prompt a link may carry, which is more than any address bar holds. */
const PROMPT_LIMIT = 20_000;

/** The preference the draft is kept under during a sign-in. */
const STASH = 'draft';

/** How long a kept draft stays usable. */
const STASH_MS = 60 * 60_000;

/** A draft kept during a sign-in, with when it was kept. */
interface StashedDraft {
  /** The discipline's identifier. */
  discipline?: string;
  /** The format. */
  format?: string;
  /** The first message. */
  prompt?: string;
  /** The style's identifier. */
  style?: string;
  /** The reply's key as `guestKeyText` writes it, or {@link SEND_FIRST}. */
  guest?: string;
  /** When it was kept, in milliseconds since the epoch. */
  at: number;
}

/** Checks a stored value into a {@link StashedDraft}. */
const isStashedDraft: Guard<StashedDraft> = (value): value is StashedDraft =>
  isRecord(value) &&
  isNumber(value.at) &&
  (value.discipline === undefined || isString(value.discipline)) &&
  (value.format === undefined || isString(value.format)) &&
  (value.prompt === undefined || isString(value.prompt)) &&
  (value.style === undefined || isString(value.style)) &&
  (value.guest === undefined || isString(value.guest));

/**
 * Reads a {@link GuestStart} as an address or the kept draft writes it.
 *
 * @param text `<id>.<secret>` or {@link SEND_FIRST}.
 * @returns The start, or `undefined` for anything else.
 */
function guestStartFrom(text: string | null | undefined): GuestStart | undefined {
  if (text === null || text === undefined) {
    return undefined;
  }
  return text === SEND_FIRST ? SEND_FIRST : (guestKeyFromText(text) ?? undefined);
}

/**
 * Writes a {@link GuestStart} as an address or the kept draft carries it.
 *
 * @param start The start.
 * @returns Its text.
 */
function guestStartText(start: GuestStart): string {
  return start === SEND_FIRST ? SEND_FIRST : guestKeyText(start);
}

/**
 * Reads the draft a link carries.
 *
 * @param parameters The page's query parameters.
 * @returns The draft, or `null` when the link carries none of its parameters.
 */
export function draftFromAddress(parameters: URLSearchParams): ProjectDraft | null {
  const draft: ProjectDraft = {};
  for (const name of PARAMETERS) {
    const value = parameters.get(name)?.trim();
    if (value !== undefined && value !== '' && (name !== 'style' || isStyleId(value))) {
      draft[name] = name === 'prompt' ? value.slice(0, PROMPT_LIMIT) : value;
    }
  }
  const guest = guestStartFrom(parameters.get(GUEST_PARAMETER));
  if (guest !== undefined) {
    draft.guest = guest;
  }
  return Object.keys(draft).length === 0 ? null : draft;
}

/**
 * The address a sign-in returns to with a draft written before it, for a provider or an email
 * link, which may be opened on another device than the one that kept the draft.
 *
 * @param draft The draft. Its reply's key is carried where it has one; else its prompt and kind,
 *   to be sent as the first message. Its style is carried either way.
 * @returns The studio's absolute address.
 */
export function returnAddress(draft: ProjectDraft): string {
  const address = new URL(DASHBOARD_PATH, window.location.origin);
  const guest = draft.guest ?? SEND_FIRST;
  address.searchParams.set(GUEST_PARAMETER, guestStartText(guest));
  if (guest === SEND_FIRST) {
    for (const name of PARAMETERS) {
      const value = draft[name];
      if (value !== undefined && value !== '') {
        address.searchParams.set(name, value);
      }
    }
  } else if (draft.style !== undefined && draft.style !== '') {
    address.searchParams.set('style', draft.style);
  }
  return address.href;
}

/**
 * Keeps a draft in this browser while its visitor signs in.
 *
 * @param draft The draft.
 */
export function keepDraft(draft: ProjectDraft): void {
  const { guest, ...rest } = draft;
  writePreference(STASH, { ...rest, ...(guest === undefined ? {} : { guest: guestStartText(guest) }), at: Date.now() });
}

/**
 * Takes the draft kept during a sign-in, once.
 *
 * @returns The draft, or `null` when none was kept or it is too old.
 */
export function takeKeptDraft(): ProjectDraft | null {
  const kept = readPreference(STASH, isStashedDraft);
  writePreference(STASH, undefined);
  if (kept === undefined || Date.now() - kept.at > STASH_MS) {
    return null;
  }
  const guest = guestStartFrom(kept.guest);
  return {
    discipline: kept.discipline,
    format: kept.format,
    prompt: kept.prompt,
    ...(kept.style !== undefined && isStyleId(kept.style) ? { style: kept.style } : {}),
    ...(guest === undefined ? {} : { guest }),
  };
}

/** Drops a link's draft from the address, so a reload does not start it again. */
export function clearDraftFromAddress(): void {
  const address = new URL(window.location.href);
  const names = [...PARAMETERS, GUEST_PARAMETER];
  if (names.some((name) => address.searchParams.has(name))) {
    for (const name of names) {
      address.searchParams.delete(name);
    }
    window.history.replaceState(null, '', address);
  }
}
