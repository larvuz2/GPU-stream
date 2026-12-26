/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what the Growth buttons ask in the chat (`requests.ts`). Run under Node with no page; the package has no test runner, so the file runs
 * as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/studio/growth/requests.test.ts --file /tmp/growth-requests-test.mjs --platform node
 * node /tmp/growth-requests-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { demoGrowth } from './demoGrowth';
import { boostRequest, fixOpeningRequest, moreLikeRequest, nextBatchRequest, reviewRequest, setGoalRequest } from './requests';

/**
 * Throws unless a message holds some words.
 *
 * @param message The message.
 * @param words The words.
 * @throws Error Where it does not.
 */
function says(message: string, words: string): void {
  if (!message.includes(words)) {
    throw new Error(`expected ${JSON.stringify(words)} in ${JSON.stringify(message)}`);
  }
}

const desk = demoGrowth('growth', Date.now());
const { plan, posts, lanes } = desk.overview('demo-film', ['tiktok', 'instagram']);
const post = posts.find((one) => one.drop !== null);
if (plan === null || post === undefined) {
  throw new Error('the demo has a plan and a post with a curve');
}
for (const message of [fixOpeningRequest(post), moreLikeRequest(post), boostRequest(post)]) {
  says(message, `post ${post.id} on TikTok`);
  says(message, 'left at 0:');
}
says(boostRequest(post), 'ads specialist');
says(fixOpeningRequest({ ...post, title: 'A "quoted"\ntitle' }), '"A \'quoted\' title"');
says(nextBatchRequest(plan, lanes, 4), 'batch of 3 videos');
says(nextBatchRequest(plan, lanes, 40), 'batch of 1 video ');
says(reviewRequest(plan), 'judged by views');
says(reviewRequest(null), 'ask me for the goal first');

// The demo's agent answers every request the page sends.
for (const message of [setGoalRequest(), reviewRequest(plan), nextBatchRequest(plan, lanes, 0), fixOpeningRequest(post), moreLikeRequest(post), boostRequest(post)]) {
  if (desk.reply('demo-film', message, 'turn', 0) === null) {
    throw new Error(`no answer to ${message}`);
  }
}
console.log('growth requests: ok');
