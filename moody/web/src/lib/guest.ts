/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The control plane's two routes for a signed-out visitor's first prompt, which take no sign-in.
 *
 * `POST /v1/guest/replies` takes the prompt, the kind it was written in, the style chosen for it
 * where one was (`style`), and a Turnstile token (`lib/turnstile.ts`), and answers with the reply
 * as it is written: lines of JSON, the first
 * naming the reply's identifier and secret, then pieces of text to append, then `done` or
 * `failed`. A line `{"sketch": {...}}` carries the reply's sketch (`sketch.ts`), which may still
 * come after `done`, so the stream is read to its end while `done` is told at once; a finished one
 * is kept with the reply, and the reading returns it.
 * The server writes the whole reply whether or not the page stays to read it, so a
 * visitor who leaves for Google's sign-in comes back to all of it. `GET /v1/guest/replies/{id}`,
 * with the secret in a header, reads what has been written so far, which is how a stream that was
 * cut off catches up. The identifier and the secret are the only way to the reply: they stay in
 * this browser, ride the sign-in's return address (`?guest=<id>.<secret>`), and are spent by the
 * project that claims the reply (`NewProject.guest`). A reply lasts an hour.
 *
 * Whether to ask at all is the control plane's health to say (`guest`): a deployment that writes
 * no first replies, or a prompt longer than it takes, goes straight to the sign-in. Any refusal of
 * the first route (a check not passed, a cap reached, a deployment that does not write first
 * replies) means the same to the page: the visitor signs in first, and the prompt is their first
 * message after that.
 *
 * The studio reaches these through a {@link GuestService}, which the demo answers from a script of
 * its own (`studio/demoGuest.ts`).
 * @module
 */
import { ApiError, createControlPlane, NETWORK_ERROR, NOT_FOUND, type GuestOffer, type GuestReplyKey } from './api';
import { withoutCitations } from './citations';
import { isBoolean, isRecord, isString } from './narrow';
import { readSketch, type Sketch } from './sketch';
import { siteKeyFor, turnstileToken } from './turnstile';

/** The header the reply's secret is sent in. */
const SECRET_HEADER = 'X-Moody-Guest';

/** How long a read of the reply so far may take. */
const READ_TIMEOUT_MS = 15_000;

/** What the visitor asked for a first reply to. */
export interface GuestPrompt {
  /** Their words. */
  prompt: string;
  /** The discipline they wrote it in, or the empty string for none. */
  discipline: string;
  /** The format, or the empty string for none. */
  format: string;
  /** The identifier of the style they chose in the style library, where they chose one. */
  style?: string;
  /** The Turnstile token, used once. */
  captcha: string;
}

/** The reply as written so far. */
export interface GuestReply {
  /** Its text, Markdown, as long as it has been written. */
  reply: string;
  /** Whether it is whole. */
  done: boolean;
  /** Whether it will not be finished. */
  failed: boolean;
  /** The finished sketch kept with it, where one is. */
  sketch?: Sketch;
}

/** What the stream of a reply delivers as it arrives. */
export interface GuestStreamHandlers {
  /**
   * Called once, with what reads and claims the reply, before any of its text.
   *
   * @param key The reply's identifier and secret.
   */
  onStart: (key: GuestReplyKey) => void;
  /**
   * Called with the whole reply so far each time it grows.
   *
   * @param reply The text so far.
   */
  onWords: (reply: string) => void;
  /**
   * Called with each state of the reply's sketch (`sketch.ts`).
   *
   * @param sketch The sketch as it now stands.
   */
  onSketch: (sketch: Sketch) => void;
  /**
   * Called as soon as the reply is said to be whole or failed, which the stream may outlast.
   *
   * @param end How the reply ended.
   */
  onWritten: (end: 'done' | 'failed') => void;
}

/** How a streamed reply ended: whole, failed, or cut off before either was said. */
export type GuestStreamEnd = 'done' | 'failed' | 'lost';

/**
 * Writes the reply's key as the return address carries it.
 *
 * @param key The reply's identifier and secret.
 * @returns `<id>.<secret>`.
 */
export function guestKeyText(key: GuestReplyKey): string {
  return `${key.id}.${key.secret}`;
}

/**
 * Reads a reply's key from the return address.
 *
 * @param text `<id>.<secret>`; neither half holds a dot.
 * @returns The key, or `null` for anything else.
 */
export function guestKeyFromText(text: string): GuestReplyKey | null {
  const [id, secret, ...rest] = text.split('.');
  return id === undefined || secret === undefined || id === '' || secret === '' || rest.length > 0
    ? null
    : { id, secret };
}

/**
 * Reads a refusal's words from its body.
 *
 * @param payload The parsed body, or `null`.
 * @param status The status, for a body that says nothing.
 * @returns The words.
 */
function refusalOf(payload: unknown, status: number): string {
  if (isRecord(payload) && isString(payload.detail)) {
    return payload.detail;
  }
  return `The request failed with status ${status}.`;
}

/**
 * Checks one line of the stream.
 *
 * @param value The parsed line.
 * @returns The line, or `null` for one this page does not know, which is skipped.
 */
function streamLine(
  value: unknown,
):
  | { type: 'start'; key: GuestReplyKey }
  | { type: 'text'; delta: string }
  | { type: 'sketch'; sketch: Sketch }
  | { type: 'done' | 'failed' }
  | null {
  if (!isRecord(value)) {
    return null;
  }
  if (value.sketch !== undefined) {
    const sketch = readSketch(value.sketch, 'visitor');
    return sketch === null ? null : { type: 'sketch', sketch };
  }
  if (value.type === 'start' && isString(value.id) && isString(value.secret)) {
    return { type: 'start', key: { id: value.id, secret: value.secret } };
  }
  if (value.type === 'text' && isString(value.delta)) {
    return { type: 'text', delta: value.delta };
  }
  return value.type === 'done' || value.type === 'failed' ? { type: value.type } : null;
}

/**
 * Asks for a first reply and follows it as it is written.
 *
 * @param baseUrl The control plane's base URL.
 * @param asked The prompt, its kind, and the check's token.
 * @param handlers What takes the key and the text as they arrive.
 * @returns How the stream ended.
 * @throws ApiError Where the control plane refused to write a reply, or could not be reached
 *   before it started one: the visitor signs in first.
 */
export async function streamGuestReply(
  baseUrl: string,
  asked: GuestPrompt,
  handlers: GuestStreamHandlers,
): Promise<GuestStreamEnd> {
  let response: Response;
  try {
    response = await fetch(`${baseUrl}/v1/guest/replies`, {
      method: 'POST',
      headers: { Accept: 'application/x-ndjson', 'Content-Type': 'application/json' },
      body: JSON.stringify(asked),
    });
  } catch {
    throw new ApiError(NETWORK_ERROR, 'Could not reach Moody.');
  }
  if (!response.ok || response.body === null) {
    const payload: unknown = await response.json().catch(() => null);
    throw new ApiError(response.status, refusalOf(payload, response.status));
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffered = '';
  let reply = '';
  let started = false;
  // How the reply ended; the stream is read on to its end, since its sketch may follow.
  let ended: 'done' | 'failed' | null = null;
  try {
    for (;;) {
      const { value, done } = await reader.read();
      if (done) {
        return ended ?? 'lost';
      }
      buffered += value;
      const lines = buffered.split('\n');
      buffered = lines.pop() ?? '';
      for (const raw of lines) {
        if (raw.trim() === '') {
          continue;
        }
        let parsed: unknown;
        try {
          parsed = JSON.parse(raw);
        } catch {
          continue;
        }
        const line = streamLine(parsed);
        if (line === null) {
          continue;
        }
        if (line.type === 'start') {
          started = true;
          handlers.onStart(line.key);
        } else if (line.type === 'text') {
          reply += line.delta;
          handlers.onWords(withoutCitations(reply));
        } else if (line.type === 'sketch') {
          handlers.onSketch(line.sketch);
        } else {
          ended = line.type;
          handlers.onWritten(ended);
        }
      }
    }
  } catch {
    if (!started) {
      throw new ApiError(NETWORK_ERROR, 'Could not reach Moody.');
    }
    return ended ?? 'lost';
  } finally {
    reader.releaseLock();
  }
}

/**
 * Reads the reply as written so far.
 *
 * @param baseUrl The control plane's base URL.
 * @param key The reply's identifier and secret.
 * @returns The reply, or `null` where it is no longer there: expired, claimed, or never this key's.
 * @throws ApiError Where the control plane could not be reached or answered with anything else.
 */
export async function readGuestReply(baseUrl: string, key: GuestReplyKey): Promise<GuestReply | null> {
  let response: Response;
  try {
    response = await fetch(`${baseUrl}/v1/guest/replies/${encodeURIComponent(key.id)}`, {
      headers: { Accept: 'application/json', [SECRET_HEADER]: key.secret },
      cache: 'no-store',
      signal: AbortSignal.timeout(READ_TIMEOUT_MS),
    });
  } catch {
    throw new ApiError(NETWORK_ERROR, 'Could not reach Moody.');
  }
  if (response.status === NOT_FOUND) {
    return null;
  }
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, refusalOf(payload, response.status));
  }
  if (!isRecord(payload) || !isString(payload.reply) || !isBoolean(payload.done) || !isBoolean(payload.failed)) {
    throw new ApiError(response.status, 'The reply could not be read.');
  }
  const sketch = readSketch(payload.sketch, 'visitor');
  return {
    reply: withoutCitations(payload.reply),
    done: payload.done,
    failed: payload.failed,
    ...(sketch === null ? {} : { sketch }),
  };
}

/** What the studio asks of the control plane for a signed-out visitor. */
export interface GuestService {
  /**
   * Reads what the deployment offers a signed-out visitor.
   *
   * @returns The offer, or `null` where the control plane does not say or could not be reached.
   */
  offer: () => Promise<GuestOffer | null>;
  /**
   * Runs the bot check.
   *
   * @param offer What the deployment offers, which may name the check's site key.
   * @returns The check's token, or `null` where it could not be had.
   */
  token: (offer: GuestOffer) => Promise<string | null>;
  /** Asks for a first reply and follows it ({@link streamGuestReply}). */
  stream: (asked: GuestPrompt, handlers: GuestStreamHandlers) => Promise<GuestStreamEnd>;
  /** Reads the reply as written so far ({@link readGuestReply}). */
  read: (key: GuestReplyKey) => Promise<GuestReply | null>;
}

/**
 * The guest routes of a control plane.
 *
 * @param baseUrl The control plane's base URL.
 * @returns The service.
 */
export function createGuestService(baseUrl: string): GuestService {
  return {
    offer: async () => {
      try {
        // The health check is the one route of the signed client that sends no token.
        return (await createControlPlane(baseUrl, () => Promise.resolve(null)).health()).guest;
      } catch {
        return null;
      }
    },
    token: async (offer) => {
      const sitekey = siteKeyFor(offer.turnstile_site_key);
      return sitekey === null ? null : turnstileToken(sitekey);
    },
    stream: (asked, handlers) => streamGuestReply(baseUrl, asked, handlers),
    read: (key) => readGuestReply(baseUrl, key),
  };
}

