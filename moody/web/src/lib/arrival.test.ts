/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the arrival record (`arrival.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: the referrer is kept as a host alone and
 * dropped where it is the site itself or not a web address, the landing path loses its query, the
 * four kept parameters are read and nothing else is, blank values read as none, a long value is cut,
 * and a record survives the trip through storage while a malformed one does not. The package has no
 * test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/arrival.test.ts --file /tmp/arrival-test.mjs --platform node
 * node /tmp/arrival-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { arrivalOf, isArrival } from './arrival';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function expect(condition: boolean, message: string): asserts condition {
  if (!condition) {
    throw new Error(message);
  }
}

const NOW = new Date('2026-12-17T10:00:00Z');

const linked = arrivalOf(
  new URL('https://moody.tools/ai-video-maker/?utm_source=newsletter&utm_medium=email&utm_campaign=winter&ref=partner&gclid=abc'),
  'https://www.Example.org/some/path?secret=1',
  NOW,
);
expect(linked.referrer === 'www.example.org', 'the referrer is kept as its host alone, in lower case');
expect(linked.landing === '/ai-video-maker/', 'the landing path loses its query');
expect(
  linked.utm_source === 'newsletter' &&
    linked.utm_medium === 'email' &&
    linked.utm_campaign === 'winter' &&
    linked.ref === 'partner',
  'the four kept parameters are read',
);
expect(!JSON.stringify(linked).includes('gclid'), 'no other parameter is kept');
expect(!JSON.stringify(linked).includes('secret'), 'nothing of the referrer past its host is kept');
expect(linked.at !== null && Date.parse(linked.at) === NOW.getTime(), 'the time is the moment given');

const internal = arrivalOf(new URL('https://moody.tools/app/'), 'https://moody.tools/pricing/', NOW);
expect(internal.referrer === null, 'the site itself is not a referrer');

const direct = arrivalOf(new URL('https://moody.tools/?utm_source=%20%20&ref='), '', NOW);
expect(direct.referrer === null, 'no referrer reads as none');
expect(direct.utm_source === null && direct.ref === null, 'blank parameters read as none');

const odd = arrivalOf(new URL('https://moody.tools/'), 'android-app://com.example.reader/', NOW);
expect(odd.referrer === null, 'a referrer that is not a web address reads as none');

const long = arrivalOf(new URL(`https://moody.tools/?utm_campaign=${'x'.repeat(500)}`), '', NOW);
expect((long.utm_campaign?.length ?? 0) < 500, 'a long value is cut');

const trip: unknown = JSON.parse(JSON.stringify(linked));
expect(isArrival(trip), 'a record passes its guard after a trip through storage');
expect(!isArrival({ ...linked, referrer: 3 }), 'a record with a field of another type does not');
expect(!isArrival(null), 'nothing kept is no record');

console.log('arrival: all checks passed');
