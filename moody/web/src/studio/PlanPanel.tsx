/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Plan panel's body: the agent's steps for the project, one row each, a mark and the step.
 *
 * The agent writes the plan (`plan` events) and leaves the step it is on `active` when its turn
 * ends, as where the work stands. So a step is drawn as under way, the mark turning, only while a
 * turn runs; with none running the same step is the next one, a still mark in full ink among the
 * quieter pending ones, and nothing on the panel moves. Each state has its own shape (a check, a
 * ring with a dot, an empty ring, a ring with an exclamation mark) and its name for assistive
 * technology, so color is never the only sign. How many steps are done is the panel's summary in
 * its header.
 *
 * A plan is shown only while it is the plan of the work at hand: one written during the project's
 * newest turn (`currentPlan` in `Workspace.tsx`). A turn that does not write the plan leaves the
 * one before it behind, so a plan the agent stopped following does not stay on the screen for
 * good, and it comes back when the agent writes it again. The agent clears a finished plan by
 * writing an empty one.
 * @module
 */
import { Check, Circle, CircleAlert, CircleDot, LoaderCircle, type LucideIcon } from 'lucide-react';
import type { PlanItem, PlanStatus } from '../lib/api';
import { cx } from '../lib/cx';

/** How a step in each state is drawn and named, with no turn running. */
const STEP: Readonly<Record<PlanStatus, { label: string; icon: LucideIcon; mark: string; text: string }>> = {
  done: { label: 'Done', icon: Check, mark: 'text-faint', text: 'text-faint' },
  active: { label: 'Next', icon: CircleDot, mark: 'text-fg', text: 'text-fg' },
  pending: { label: 'To do', icon: Circle, mark: 'text-faint', text: 'text-muted' },
  blocked: { label: 'Blocked', icon: CircleAlert, mark: 'text-warn', text: 'text-muted' },
};

/** Props of {@link PlanBody}. */
interface PlanBodyProps {
  /** The plan, with at least one step. */
  items: PlanItem[];
  /** Whether a turn of the agent is running, which is what makes the active step under way. */
  running: boolean;
}

/**
 * Renders the plan's steps.
 *
 * @param props The component's props.
 * @returns The list.
 */
export function PlanBody({ items, running }: PlanBodyProps) {
  return (
    <ol className="grid grid-cols-1">
      {items.map((item) => {
        const step = STEP[item.status];
        const underWay = running && item.status === 'active';
        const Icon = underWay ? LoaderCircle : step.icon;
        return (
          <li key={item.id} className="flex items-start gap-2.5 py-1 text-[0.8125rem]">
            <Icon
              className={cx('mt-[0.1875rem] size-3.5 flex-none', step.mark, underWay && 'animate-spin')}
              role="img"
              aria-label={underWay ? 'In progress' : step.label}
            />
            <span className={cx('min-w-0 flex-1', step.text)}>{item.title}</span>
          </li>
        );
      })}
    </ol>
  );
}
