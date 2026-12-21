/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the connect dialog's reading of the socials of the person's other projects
 * (`socialOffers.ts`), which run under Node with no page. The package has no test runner, so the
 * file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/socialOffers.test.ts --file /tmp/social-offers-test.mjs --platform node
 * node /tmp/social-offers-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { SocialOffer } from '../lib/api';
import { copyable, offerLines, withoutAdded } from './socialOffers';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check; it throws where the behavior does not hold.
 */
function check(name: string, body: () => void): void {
  body();
  passed.push(name);
}

/**
 * Fails a check unless two values are written the same as JSON.
 *
 * @param actual What the code gave.
 * @param wanted What it should give.
 * @param message What failed.
 * @throws Error Where they differ.
 */
function same(actual: unknown, wanted: unknown, message: string): void {
  const [one, two] = [JSON.stringify(actual), JSON.stringify(wanted)];
  if (one !== two) {
    throw new Error(`${message}: ${one} is not ${two}`);
  }
}

/** A Discord channel picked on Discord's page, which named its server. */
const RENDERS: SocialOffer = {
  id: 'renders',
  network: 'discord',
  name: '#renders',
  via: 'oauth',
  server: 'Short Film Club',
  handle: null,
  way: 'copy',
};

/** A Discord channel whose webhook was pasted, so its server is not known. */
const DEVLOG: SocialOffer = { ...RENDERS, id: 'devlog', name: '#devlog', via: 'webhook', server: null };

/** An Instagram account, signed in to on another project's profile. */
const INSTAGRAM: SocialOffer = {
  id: 'instagram',
  network: 'instagram',
  name: 'Short Film Club',
  via: 'upload-post',
  server: null,
  handle: 'shortfilmclub',
  way: 'sign-in',
};

check('add all adds the discord channels and never an account that signs in again', () => {
  same(
    copyable([RENDERS, INSTAGRAM, DEVLOG]).map((offer) => offer.id),
    ['renders', 'devlog'],
    'the channels, in their order',
  );
});

check('an offer added leaves the list and the others keep their order', () => {
  same(
    withoutAdded([RENDERS, INSTAGRAM, DEVLOG], ['renders']).map((offer) => offer.id),
    ['instagram', 'devlog'],
    'the one added is gone',
  );
});

check('a channel is titled by its name with its server under it, and an account by its handle', () => {
  same(offerLines(RENDERS), { title: '#renders', detail: 'Short Film Club' }, 'a channel of a named server');
  same(offerLines(DEVLOG), { title: '#devlog', detail: null }, 'a pasted channel');
  same(offerLines(INSTAGRAM), { title: '@shortfilmclub', detail: null }, 'an account');
  same(offerLines({ ...RENDERS, name: 'Short Film Club' }), { title: 'Short Film Club', detail: null }, 'a channel named after its server says it once');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
