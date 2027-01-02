/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the Video and cinema view works out from the list of ways before it draws: the filter, the groups,
 * which addresses become links, and which of the page's views the address asks for.
 *
 * The view is kept in the address (`?view=video`, beside `?demo`), so a reload opens what was open and
 * the browser's Back goes where it came from.
 * @module
 */
import type { Approach } from './api';

/** The page's views: the studio's figures, the ways video and music are made, and what the agent is and does. */
export const VIEWS = ['figures', 'video', 'agent'] as const;

/** One view of the page. */
export type View = (typeof VIEWS)[number];

/** What each view is called in the switch. */
export const VIEW_NAMES: Record<View, string> = {
  figures: 'Studio figures',
  video: 'Video and cinema',
  agent: 'Agent',
};

/** The query parameter that names a view. */
const VIEW_PARAMETER = 'view';

/**
 * Reads the view an address asks for.
 *
 * @param search The address's query, with or without its `?`.
 * @returns The view, `figures` where none or an unknown one is named.
 */
export function viewOf(search: string): View {
  const named = new URLSearchParams(search).get(VIEW_PARAMETER);
  return VIEWS.find((view) => view === named) ?? 'figures';
}

/**
 * Writes the query that asks for a view, keeping what else the query holds.
 *
 * @param search The address's query now.
 * @param view The view.
 * @returns The query with its `?`, or empty where nothing is left to say.
 */
export function searchFor(search: string, view: View): string {
  const params = new URLSearchParams(search);
  if (view === 'figures') {
    params.delete(VIEW_PARAMETER);
  } else {
    params.set(VIEW_PARAMETER, view);
  }
  // A parameter with no value, such as `demo`, is written without the `=` a form would give it
  const query = params.toString().replace(/=(?=&|$)/g, '');
  return query === '' ? '' : `?${query}`;
}

/**
 * Whether an address may be made a link: only `https` ones are.
 *
 * @param url The address, if there is one.
 * @returns `true` for a well-formed `https` address.
 */
export function isSecure(url: string | undefined): url is string {
  return url !== undefined && URL.parse(url)?.protocol === 'https:';
}

/**
 * Folds text for matching: lowercase, without accents.
 *
 * @param text The text.
 * @returns It folded.
 */
function fold(text: string): string {
  return text.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase();
}

/**
 * Whether a way holds every word typed in the filter, anywhere the view can show it.
 *
 * @param approach The way.
 * @param query What was typed.
 * @returns `true` where each word is part of some field, or nothing was typed.
 */
export function holds(approach: Approach, query: string): boolean {
  const { source } = approach;
  const text = fold(
    [
      approach.name,
      approach.group,
      approach.what,
      approach.good_for,
      approach.skill,
      ...approach.asks,
      ...approach.steps,
      ...approach.tools,
      ...approach.commands,
      ...approach.models,
      source.creator,
      source.title ?? '',
      source.language ?? '',
    ].join('\n'),
  );
  return fold(query)
    .split(/\s+/)
    .every((word) => text.includes(word));
}

/** A group and its ways. */
export interface Group {
  /** The group's name. */
  name: string;
  /** Its ways, in the list's order. */
  approaches: Approach[];
}

/**
 * Sorts the ways a filter holds into their groups.
 *
 * @param groups The groups in order.
 * @param approaches The ways.
 * @param query What was typed in the filter.
 * @returns The groups that have a way to show, in order.
 */
export function grouped(groups: string[], approaches: Approach[], query: string): Group[] {
  const shown = approaches.filter((approach) => holds(approach, query));
  return groups
    .map((name) => ({ name, approaches: shown.filter((approach) => approach.group === name) }))
    .filter((group) => group.approaches.length > 0);
}

/**
 * Words the shortest and longest a model makes.
 *
 * @param seconds The two, or `null`.
 * @returns Text such as `4 to 30 s`, or a dash.
 */
export function secondsText(seconds: number[] | null): string {
  const [shortest, longest] = seconds ?? [];
  return shortest === undefined || longest === undefined ? '—' : `${String(shortest)} to ${String(longest)} s`;
}
