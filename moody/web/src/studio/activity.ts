/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How an activity an event names is shown: the expression the pixel eyes play for it, and the
 * label written beside them.
 *
 * Both come from the activity's identifier, one of `catalog.json`'s `activities`: the eyes play
 * the expression of that name (`lib/moodyEyes.ts`) and the label is the catalog's. An identifier
 * the eyes do not know plays as thinking, as the brand's library plays it, and still reads as the
 * catalog labels it.
 *
 * What the agent is doing now is also said in a few words away from the conversation, under the
 * work on the Screen ({@link doingText}).
 * @module
 */
import { activityLabel } from '../lib/catalog';
import { expressionOf, type Expression } from '../lib/moodyEyes';
import { stepWords } from './toolWords';
import { agentActivity, workingSubagents, type TranscriptItem } from './transcript';

/** An activity as the page shows it. */
export interface ShownActivity {
  /** The expression the eyes play. */
  expression: Expression;
  /** What the page calls it, such as "Searching". */
  label: string;
}

/**
 * Reads how an activity is shown.
 *
 * @param activity The activity's identifier, as an event names it.
 * @returns Its expression and its label.
 */
export function showActivity(activity: string): ShownActivity {
  const expression = expressionOf(activity);
  return { expression, label: activityLabel(activity) ?? activityLabel(expression) ?? expression };
}

/**
 * Says what the agent is doing now, for a part of the page that shows it without the conversation.
 *
 * @param items The conversation, whose turn is running.
 * @returns A few words, such as the title of the tool that is running.
 */
export function doingText(items: readonly TranscriptItem[]): string {
  if (items.some((item) => item.type === 'approval' && item.outcome === null)) {
    return 'Waiting for your approval';
  }
  const doing = agentActivity(items);
  if (doing !== null) {
    const call = items.findLast((item) => item.type === 'tool' && item.state === 'running');
    return doing.detail === null || call?.type !== 'tool' ? showActivity(doing.activity).label : stepWords(call.tool, doing.detail);
  }
  const helpers = workingSubagents(items).length;
  if (helpers > 0) {
    return helpers === 1 ? 'A helper is at work' : `${String(helpers)} helpers are at work`;
  }
  return 'Writing to you';
}
