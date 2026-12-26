/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the Growth panel and dashboard ask of Moody, as the person would type it.
 *
 * Nothing on the page makes, posts, or spends: every button but the plan's form, Pause, and Refresh
 * sends one of these messages in the chat, where the agent carries it out and asks before each post
 * and each change. So each names what the agent needs to find the thing meant (a post's title, its
 * identifier, its network, and its lane), and words that a network or the agent wrote are quoted on
 * one line so they cannot close their own quotes.
 * @module
 */
import type { GrowthLane, GrowthPlan, GrowthPost } from '../../lib/growth';
import { quoted } from '../ads/requests';
import { dropText, METRIC_NAMES, networkName, partText, postName, ratioText } from './figures';

/**
 * Names a post so the agent finds the one meant.
 *
 * @param post The post.
 * @returns Its title, its identifier, its network, and its lane.
 */
function postText(post: GrowthPost): string {
  const lane = post.lane === '' ? '' : `, lane ${quoted(post.lane)}`;
  return `the post ${quoted(postName(post))} (post ${post.id} on ${networkName(post.network)}${lane})`;
}

/**
 * Writes how a post did, in the figures the network gave.
 *
 * @param post The post.
 * @returns A sentence that follows another, or the empty string where there is nothing to say.
 */
function howText(post: GrowthPost): string {
  const said = [
    post.ratio === null ? null : `${ratioText(post.ratio)} my typical post`,
    post.opening === null ? null : `${partText(post.opening)} still watching at 3 seconds`,
    post.drop === null ? null : dropText(post.drop),
  ].filter((part) => part !== null);
  return said.length === 0 ? '' : ` It did: ${said.join('; ')}.`;
}

/**
 * Asks for the plan to be settled.
 *
 * @returns The message.
 */
export function setGoalRequest(): string {
  return 'Set a growth goal for this channel with me. Ask me what I want of it, which figure to judge by and whether there is a target, which kinds of video to make, and how many a week for how many credits. Then show me the plan to approve before you save it.';
}

/**
 * Asks for the channel to be reviewed.
 *
 * @param plan The plan, or `null` where none is set.
 * @returns The message.
 */
export function reviewRequest(plan: GrowthPlan | null): string {
  const against =
    plan === null
      ? 'There is no growth plan yet, so ask me for the goal first.'
      : `Hold them against the goal ${quoted(plan.objective)}, judged by ${METRIC_NAMES[plan.metric].toLowerCase()}.`;
  return `Review my channel with me. Read the latest numbers. ${against} Tell me where viewers leave and why you think so, settle or write theories, and say what you would make next. Do not post anything without asking me.`;
}

/**
 * Asks for the next batch of videos.
 *
 * @param plan The plan.
 * @param lanes The lanes, whose shares say how to split it.
 * @param made How many posts are out this week.
 * @returns The message.
 */
export function nextBatchRequest(plan: GrowthPlan, lanes: readonly GrowthLane[], made: number): string {
  const left = Math.max(1, plan.posts_per_week - made);
  const split = lanes.map((lane) => `${quoted(lane.name)} ${partText(lane.share)}`).join(', ');
  const by = split === '' ? '' : ` Split them by the lanes' shares: ${split}.`;
  return `Make the next batch of ${left} ${left === 1 ? 'video' : 'videos'} for this channel.${by} Give each a lane, a first line, and the theory it tests, and show me each take and each post before anything goes out.`;
}

/**
 * Asks for a post's opening to be made again.
 *
 * @param post The post.
 * @returns The message.
 */
export function fixOpeningRequest(post: GrowthPost): string {
  return `Fix the opening of ${postText(post)}.${howText(post)} Look at those seconds of the video, say why you think viewers left, write it as a theory, and make a new opening that tests it. Ask me before it is posted.`;
}

/**
 * Asks for more videos like a post.
 *
 * @param post The post.
 * @returns The message.
 */
export function moreLikeRequest(post: GrowthPost): string {
  return `Make more videos like ${postText(post)}.${howText(post)} Say what you think made it work, keep that, and change the rest. Ask me before anything is posted.`;
}

/**
 * Asks for money behind a post, which the ads specialist takes on.
 *
 * @param post The post.
 * @returns The message.
 */
export function boostRequest(post: GrowthPost): string {
  const where = post.url === null ? '' : ` Its link: ${post.url}.`;
  return `Put money behind ${postText(post)}.${howText(post)}${where} Hand this to the ads specialist: propose a campaign that runs this post, with a budget and who it reaches, and ask me to approve it before anything is created or spent.`;
}
