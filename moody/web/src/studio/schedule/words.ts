/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the panel, the dialog, and the conversation all say about a scheduled task and its runs.
 * @module
 */
import type { RunStatus, TaskSocial } from '../../lib/api';
import { findSocialNetwork } from '../../lib/catalog';
import { postsAs } from '../useSocials';

/** How each outcome of a run reads. */
export const STATUS_WORDS: Readonly<Record<RunStatus, string>> = {
  running: 'Running',
  done: 'Done',
  needs_you: 'Needs you',
  failed: 'Did not finish',
  missed: 'Missed',
};

/** @returns A network's name, as the catalog has it. */
export function networkName(network: string): string {
  return findSocialNetwork(network)?.name ?? network;
}

/**
 * What is asked before a task is run now: one that may post publishes for real.
 *
 * @param may The socials it may post to.
 * @returns The question, or `null` for a task that posts nothing and runs straight away.
 */
export function postQuestion(may: { may_post: readonly TaskSocial[] }): string | null {
  const names = [...new Set(may.may_post.map((social) => networkName(social.network)))];
  if (names.length === 0) {
    return null;
  }
  const where = names.length === 1 ? names[0] : `${names.slice(0, -1).join(', ')} and ${names.at(-1) ?? ''}`;
  return `Post to ${where ?? ''} now?`;
}

/**
 * What a task may do without asking, in plain sentences.
 *
 * @param may The socials it may post to and whether it may make video.
 * @returns The sentences.
 */
export function mayWords(may: { may_post: readonly TaskSocial[]; may_make_video: boolean }): string[] {
  const sentences = may.may_post.map((social) => {
    const where = `${postsAs(social)} on ${networkName(social.network)}`;
    return social.needs_reconnect
      ? `${where} has to be connected again before it can post.`
      : `Posts to ${where} without asking.`;
  });
  if (may.may_make_video) {
    sentences.push('Makes video without showing you first.');
  }
  return sentences.length > 0 ? sentences : ['Posts nothing and makes no video on its own.'];
}
