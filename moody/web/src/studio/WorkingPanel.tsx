/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The subagents at work now, at the top of the right column, there only while one works.
 *
 * A subagent is worth a place beside the conversation while it works: the person sees who is on
 * which job and what each is doing at a glance, without scrolling to its card. Once none works the
 * panel is gone, since a list of agents that are idle tells the person nothing, and every card,
 * finished or not, stays in the conversation. Each row plays the pattern its card plays
 * (`loaderStyle` of its group and place, `loaderOffset` of its id), so the two read as one agent.
 * The rows are a live region, so a screen reader hears a subagent start and stop.
 * @module
 */
import { PixelLoader } from '../components/PixelLoader';
import { loaderOffset, loaderStyle } from '../lib/pixelLoader';
import type { WorkingSubagent } from './transcript';

/** Props of {@link WorkingBody}. */
interface WorkingBodyProps {
  /** The subagents at work, in the order they started. */
  working: readonly WorkingSubagent[];
}

/**
 * Renders the subagents at work: each on its loader, with its title and what it is doing now.
 *
 * @param props The component's props.
 * @returns The list.
 */
export function WorkingBody({ working }: WorkingBodyProps) {
  return (
    <ul className="grid grid-cols-1 gap-1.5" aria-live="polite">
      {working.map(({ agent, group, place }) => (
        <li key={agent.id} className="env-row">
          <span className="icon-tile h-8 w-10 rounded-lg">
            <PixelLoader style={loaderStyle(group, place)} offset={loaderOffset(agent.id)} />
          </span>
          <span className="min-w-0 flex-1">
            <span className="block truncate text-sm font-medium">{agent.title}</span>
            <span className="line-clamp-2 text-xs text-muted">{agent.detail || agent.task}</span>
          </span>
        </li>
      ))}
    </ul>
  );
}
