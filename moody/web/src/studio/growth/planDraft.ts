/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The growth plan as its form holds it: filled from a plan, made back into what is sent, and said in a
 * sentence where it turns `auto` on.
 * @module
 */
import type { GrowthMetric, GrowthMode, GrowthPlan, GrowthPlanFields, LaneFields } from '../../lib/growth';
import { brand } from '../../lib/catalog';
import { listText } from '../../lib/format';
import { countText, networkName } from './figures';

/** The plan as the form holds it. */
export interface PlanDraft {
  objective: string;
  metric: GrowthMetric;
  /** The target as typed, empty for none. */
  target: string;
  networks: string[];
  lanes: LaneFields[];
  /** As typed. */
  posts: string;
  /** As typed. */
  credits: string;
  /** The mode the person picked, or `null` while it is as the plan has it. */
  mode: GrowthMode | null;
  notes: string;
}

/**
 * Fills the form from a plan, or for a first one.
 *
 * @param plan The plan, or `null` for none.
 * @param connected The networks with a connected account, which a first plan posts to.
 * @returns The form's fields.
 */
export function draftOf(plan: GrowthPlan | null, connected: readonly string[]): PlanDraft {
  return {
    objective: plan?.objective ?? '',
    metric: plan?.metric ?? 'views',
    target: plan?.target === null || plan?.target === undefined ? '' : String(plan.target),
    networks: [...(plan?.networks ?? connected)],
    lanes: plan === null ? [{ name: '', note: '' }] : plan.lanes.map((lane) => ({ ...lane })),
    posts: String(plan?.posts_per_week ?? 7),
    credits: String(plan?.credits_per_week ?? 1000),
    mode: null,
    notes: plan?.notes ?? '',
  };
}

/**
 * Makes the plan to send of the form's fields: trimmed and the lanes left unnamed dropped. The mode goes
 * only where the person changed it, and whether the plan is held never does: the control plane keeps both
 * as they are, so a Pause pressed while the form is open stands.
 *
 * @param draft The fields.
 * @returns The plan, or the name of a field that is not a number.
 */
export function fieldsOf(draft: PlanDraft): GrowthPlanFields | { notNumber: 'target' | 'posts' | 'credits' } {
  const numbers = { target: draft.target, posts: draft.posts, credits: draft.credits };
  const read = (name: keyof typeof numbers): number | null => {
    const typed = numbers[name].replaceAll(',', '').trim();
    return typed === '' || !Number.isFinite(Number(typed)) ? null : Number(typed);
  };
  const target = read('target');
  const posts = read('posts');
  const credits = read('credits');
  if (target === null && draft.target.trim() !== '') {
    return { notNumber: 'target' };
  }
  if (posts === null) {
    return { notNumber: 'posts' };
  }
  if (credits === null) {
    return { notNumber: 'credits' };
  }
  return {
    objective: draft.objective.trim(),
    metric: draft.metric,
    target,
    networks: draft.networks,
    lanes: draft.lanes
      .map((lane) => ({ name: lane.name.trim(), note: lane.note.trim() }))
      .filter((lane) => lane.name !== ''),
    posts_per_week: posts,
    credits_per_week: credits,
    ...(draft.mode === null ? {} : { mode: draft.mode }),
    notes: draft.notes.trim(),
  };
}

/**
 * Says in one sentence what `auto` will do.
 *
 * @param draft The fields.
 * @returns The sentence.
 */
export function autoSentence(draft: Pick<PlanDraft, 'networks' | 'posts' | 'credits'>): string {
  const where = draft.networks.length === 0 ? 'the networks you pick' : listText(draft.networks.map(networkName));
  const posts = Number(draft.posts) || 0;
  const credits = Number(draft.credits) || 0;
  return `${brand} will post publicly in your name on ${where}, up to ${countText(posts)} ${posts === 1 ? 'time' : 'times'} a week, and spend up to ${countText(credits)} credits a week.`;
}
