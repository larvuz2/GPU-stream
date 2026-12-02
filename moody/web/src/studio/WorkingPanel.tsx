/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The subagents at work now, in the right column, there only while one works.
 *
 * A subagent is worth a place beside the conversation while it works: the person sees which jobs
 * are under way and for how long at a glance, without scrolling to its card. Once none works the
 * panel is gone, since a list of agents that are idle tells the person nothing, and every card,
 * finished or not, stays in the conversation. A row is named by its job, as the agent that
 * started it named it (`subagentName`), and plays the pattern its card plays (`loaderStyle` of its
 * group and place, `loaderOffset` of its id), so the two read as one; with motion turned down the
 * loader holds its frame.
 *
 * A row's counter runs from when the subagent started, so it is right after a reload as well.
 * Its whole name, the kind of subagent it is, and what it is doing now are the row's `title`, which
 * keeps the row to one calm line.
 *
 * The rows are a live region, so a screen reader hears a subagent start and stop; the counter is
 * hidden from it, since a figure changing every second would be read every second.
 * @module
 */
import { PixelLoader } from '../components/PixelLoader';
import { spanText } from '../lib/format';
import { loaderOffset, loaderStyle } from '../lib/pixelLoader';
import { useNow } from './hooks';
import { subagentName } from './present';
import type { WorkingSubagent } from './transcript';

/** Props of {@link WorkingBody}. */
interface WorkingBodyProps {
  /** The subagents at work, in the order they started. */
  working: readonly WorkingSubagent[];
}

/**
 * Renders the subagents at work, one line each: its loader, its title, and how long it has worked.
 *
 * @param props The component's props.
 * @returns The list.
 */
export function WorkingBody({ working }: WorkingBodyProps) {
  const now = useNow(true);
  return (
    <ul className="grid grid-cols-1" aria-live="polite">
      {working.map(({ agent, group, place }) => (
        <li
          key={agent.id}
          className="flex items-center gap-2.5 py-1 text-[0.8125rem]"
          title={[subagentName(agent), agent.title, agent.detail].filter((part) => part !== '').join(' · ')}
        >
          <PixelLoader className="size-3.5 bg-transparent" style={loaderStyle(group, place)} offset={loaderOffset(agent.id)} />
          <span className="min-w-0 flex-1 truncate">
            {subagentName(agent)}
            <span className="sr-only">, working</span>
          </span>
          <span className="flex-none text-[0.75rem] text-faint tabular-nums" aria-hidden="true">
            {spanText(Math.max(0, now - Date.parse(agent.since)))}
          </span>
        </li>
      ))}
    </ul>
  );
}
