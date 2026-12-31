/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of public pages: their address, their wire guards, and what the viewer remembers of who
 * may open each (`pageShare.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen, and a person would be told something untrue
 * by: the address names the link and nothing else reads as one; the owner's answer is public with
 * both halves or private with neither; a public page is read without a sign-in, a 404 being a link
 * that ended and any other refusal not; a 404 on the owner's route means nothing is offered, where
 * any other failure leaves the page unknown; an answer for one page never lands on another, and a
 * read that was under way as the page changed is dropped; and a change that failed leaves what was
 * true.
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { ApiError, createControlPlane, readSharedPage, TOO_MANY_REQUESTS, type PageShare } from '../lib/api';
import { publicPageAddress, publicPageShare } from '../page/pageLink';
import { changePageSharing, pageShareState, readPageSharing, type PageShareCalls, type PageSharing } from './pageShare';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

/**
 * The status a promise failed with.
 *
 * @param call The promise.
 * @returns The status, or `null` where it did not fail.
 */
async function refused(call: Promise<unknown>): Promise<number | null> {
  try {
    await call;
    return null;
  } catch (failure) {
    return failure instanceof ApiError ? failure.status : -1;
  }
}

/** The requests sent, and what the next one is answered with. */
const sent: { url: string; method: string; signed: boolean }[] = [];
let answer: { status: number; body: unknown } = { status: 200, body: null };
globalThis.fetch = (input, init) => {
  sent.push({
    url: input instanceof Request ? input.url : String(input),
    method: init?.method ?? 'GET',
    signed: new Headers(init?.headers).has('Authorization'),
  });
  const body = answer.status === 204 ? null : JSON.stringify(answer.body);
  return Promise.resolve(new Response(body, { status: answer.status }));
};
Object.defineProperty(globalThis, 'window', { value: { location: { origin: 'https://site.test' } } });

const SHARE = 'abcDEF123_-abcDEF12345';
const address = publicPageAddress(SHARE);
check(address === `https://site.test/page/${SHARE}`, 'the address names the link');
check(publicPageShare(new URL(address).pathname) === SHARE, 'the link is read back');
check(publicPageShare(`/page/${SHARE}/`) === SHARE, 'a last slash is no part of it');
for (const path of ['/page/', '/page/index.html', `/play/${SHARE}`, `/page/${SHARE}/more`, '/page/a%2F..%2Fb']) {
  check(publicPageShare(path) === null, `${path} names no link`);
}

const client = createControlPlane('https://api.test', () => Promise.resolve('token'));
const url = `https://site.test/page/${SHARE}`;
answer = { status: 200, body: { share: null, url: null } };
check((await client.readPageShare('p 1', 'shot/tally')).share === null, 'a private page reads');
check(sent.at(-1)?.url === 'https://api.test/v1/projects/p%201/pages/shot%2Ftally/share', 'the name is escaped in the path');
answer = { status: 200, body: { share: SHARE, url } };
check((await client.readPageShare('p', 'tally')).share === SHARE, 'a public page reads');
check((await client.sharePage('p', 'tally')).share === SHARE && sent.at(-1)?.method === 'POST', 'making it public answers the link');
for (const body of [{}, { share: SHARE, url: null }, { share: null, url }, { share: '../x', url }, { share: SHARE, url: 'javascript:1' }]) {
  answer = { status: 200, body };
  check((await refused(client.readPageShare('p', 'tally'))) === 502, `an answer of another shape is refused: ${JSON.stringify(body)}`);
}
answer = { status: 200, body: { share: null, url: null } };
check((await refused(client.sharePage('p', 'tally'))) === 502, 'a link made is never private');
answer = { status: 204, body: null };
check((await refused(client.stopSharingPage('p', 'tally'))) === null && sent.at(-1)?.method === 'DELETE', 'the link is ended');

const page = { title: 'Shot tally', url: 'https://storage.test/page.html', media: [{ name: 'a', kind: 'image', url: 'https://storage.test/a.png' }] };
answer = { status: 200, body: page };
check((await readSharedPage('https://api.test', SHARE))?.title === 'Shot tally', 'a public page is read');
check(sent.at(-1)?.url === `https://api.test/v1/page/${SHARE}` && sent.at(-1)?.signed === false, 'with no sign-in');
const before = sent.length;
check((await readSharedPage('https://api.test', 'no')) === null && sent.length === before, 'a malformed link asks nothing');
answer = { status: 404, body: { detail: 'This page is no longer shared.' } };
check((await readSharedPage('https://api.test', SHARE)) === null, 'a 404 is a link that ended');
answer = { status: 429, body: { detail: 'Slow down.' } };
check((await refused(readSharedPage('https://api.test', SHARE))) === TOO_MANY_REQUESTS, 'a 429 is not a dead link');
answer = { status: 200, body: { ...page, url: 'data:text/html,x' } };
check((await refused(readSharedPage('https://api.test', SHARE))) === 502, 'a page at another kind of address is refused');

/** A call held until the test answers it. */
interface Held {
  name: string;
  give: (share: string | null) => void;
  fail: (status: number) => void;
}

/** Calls whose every answer the test gives when it chooses. */
function heldCalls(): { calls: PageShareCalls; reads: Held[]; changes: Held[] } {
  const reads: Held[] = [];
  const changes: Held[] = [];
  const hold = (list: Held[], name: string): Promise<PageShare> =>
    new Promise((resolve, reject) => {
      list.push({
        name,
        give: (share) => {
          resolve({ share, url: share === null ? null : url });
        },
        fail: (status) => {
          reject(new ApiError(status, 'no'));
        },
      });
    });
  return {
    calls: {
      read: (name) => hold(reads, name),
      share: (name) => hold(changes, name),
      stop: async (name) => {
        await hold(changes, name);
      },
    },
    reads,
    changes,
  };
}

/** Whether a sharing is known and names a link, or none. */
function is(sharing: PageSharing, share: string | null): boolean {
  return sharing.kind === 'known' && sharing.share === share;
}

{
  const { calls, reads } = heldCalls();
  check(pageShareState(calls, 'a').sharing.kind === 'unknown', 'nothing is said before an answer');
  const first = readPageSharing(calls, 'a');
  const second = readPageSharing(calls, 'b');
  void readPageSharing(calls, 'a');
  check(reads.length === 2, 'a read asked for while one is under way waits on it');
  reads[1]?.give(SHARE);
  reads[0]?.give(null);
  await Promise.all([first, second]);
  check(is(pageShareState(calls, 'a').sharing, null) && is(pageShareState(calls, 'b').sharing, SHARE), 'each answer lands on its own page');

  const failed = readPageSharing(calls, 'a');
  reads[2]?.fail(503);
  await failed;
  check(is(pageShareState(calls, 'a').sharing, null) && pageShareState(calls, 'a').failed, 'a failed read keeps what was known');

  const unknown = readPageSharing(calls, 'c');
  reads[3]?.fail(0);
  await unknown;
  check(pageShareState(calls, 'c').sharing.kind === 'unknown' && pageShareState(calls, 'c').failed, 'and leaves an unread page unknown');

  const gone = readPageSharing(calls, 'c');
  reads[4]?.fail(404);
  await gone;
  check(pageShareState(calls, 'c').sharing.kind === 'unoffered' && !pageShareState(calls, 'c').failed, 'a 404 offers nothing');
}

{
  const { calls, reads, changes } = heldCalls();
  const stale = readPageSharing(calls, 'a');
  const made = changePageSharing(calls, 'a', true);
  check(pageShareState(calls, 'a').changing, 'a change under way is said');
  check(!(await changePageSharing(calls, 'a', false)) && changes.length === 1, 'a second change waits its turn');
  changes[0]?.give(SHARE);
  check(await made, 'the change is made');
  reads[0]?.give(null);
  await stale;
  check(is(pageShareState(calls, 'a').sharing, SHARE), 'a read from before the change is dropped');

  const ended = changePageSharing(calls, 'a', false);
  changes[1]?.fail(0);
  check((await refused(ended)) === 0, 'a failed change says so');
  check(is(pageShareState(calls, 'a').sharing, SHARE) && !pageShareState(calls, 'a').changing, 'and leaves what was true');
  check(reads.length === 2, 'then the page is read again, since the change may have reached the server');
  reads[1]?.give(null);
  await readPageSharing(calls, 'a');
}
console.log('public pages hold');
