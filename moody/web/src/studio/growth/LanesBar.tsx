/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The lanes: one bar of how the next batch is split between them, and a row for each with its share and
 * what it was before, what it does against the typical post, and how many posts it has.
 *
 * It is pure of its props; `progress` moves the shares from what each lane was given before to what it
 * is given now.
 * @module
 */
import { ArrowDown, ArrowUp } from 'lucide-react';
import type { GrowthLane } from '../../lib/growth';
import { laneShare, laneText, partText } from './figures';
import './growth.css';

/** Props of {@link LanesBar}. */
export interface LanesBarProps {
  /** The lanes, in the plan's order, which their shades follow. */
  lanes: readonly GrowthLane[];
  /** 0 for the shares before, 1 (as where omitted) for the shares now. */
  progress?: number;
}

/**
 * Renders the bar and its rows.
 *
 * @param props The component's props.
 * @returns The lanes.
 */
export function LanesBar({ lanes, progress }: LanesBarProps) {
  const at = progress ?? 1;
  return (
    <div className="lanes" data-driven={progress !== undefined}>
      <div className="lanes-bar" aria-hidden="true">
        {lanes.map((lane, index) => (
          <span key={lane.name} data-shade={index} style={{ flexGrow: laneShare(lane, at) }} />
        ))}
      </div>
      <ul className="lanes-rows" aria-label="Share of the next batch by lane">
        {lanes.map((lane, index) => {
          const share = laneShare(lane, at);
          const moved = lane.share_before === null ? 0 : Math.round(lane.share * 100) - Math.round(lane.share_before * 100);
          return (
            <li key={lane.name}>
              <span className="lanes-swatch" data-shade={index} aria-hidden="true" />
              <span className="lanes-name">
                {lane.name}
                {lane.note === '' ? null : <span className="lanes-note">{lane.note}</span>}
              </span>
              <span className="lanes-share">
                <span className="text-base font-semibold text-fg">{partText(share)}</span>
                {moved === 0 || lane.share_before === null ? null : (
                  <span className={moved > 0 ? 'lanes-moved text-ok' : 'lanes-moved'}>
                    {moved > 0 ? (
                      <ArrowUp className="size-3" aria-hidden="true" />
                    ) : (
                      <ArrowDown className="size-3" aria-hidden="true" />
                    )}
                    from {partText(lane.share_before)}
                  </span>
                )}
              </span>
              <span className="lanes-ratio">
                <span className={lane.enough && lane.ratio !== null ? 'text-soft' : 'text-faint'}>{laneText(lane)}</span>
                <span className="text-faint">
                  {lane.posts} {lane.posts === 1 ? 'post' : 'posts'}
                </span>
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
