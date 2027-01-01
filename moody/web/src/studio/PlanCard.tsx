/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The agent's plan in the conversation: one card per turn that wrote one, a row per step, a mark
 * and the step's words.
 *
 * A turn's plan is one entry however often the turn rewrote it (`transcript.ts`), so a step ticking
 * off changes its mark here rather than adding a line, and the card keeps its place and its size.
 * Each state has a shape of its own and a name for assistive technology, so color is never the
 * only sign: a filled check for a step done, its words dimmer; a dashed ring for one not started;
 * the alert mark in a muted amber for one blocked. The step the agent is on is in full ink, and
 * while its turn runs its mark is a Moody pixel loader in lavender, the color of the intelligence
 * at work (Pixel Snake, running round its square as the ring it stands for); between two of its
 * readings it is still, a ring with a dot. Once the turn has ended, however it ended, no step is
 * under way: the step it was on is drawn as one not started ({@link planStepShown}). A step
 * finishing is announced politely. The conversation folds the card behind the answer's progress line
 * (`turnFold.ts`), so it shows once that is opened.
 *
 * Only the conversation's newest turn shows its plan as the card ({@link PlanCard}). An earlier
 * turn's plan is history: it folds to one quiet line set as the other folded lines are
 * (`ToolCard.tsx`), a check or a ring, "Plan", and how many steps were done, which unfolds to the
 * same rows ({@link PlanLine}).
 * @module
 */
import { useState } from 'react';
import { Check, ChevronRight, Circle, CircleAlert, CircleCheck, CircleDashed, CircleDot, type LucideIcon } from 'lucide-react';
import { PixelLoader } from '../components/PixelLoader';
import type { PlanItem, PlanStatus } from '../lib/api';
import { cx } from '../lib/cx';
import { planProgress, planStepShown } from './present';

/** How a step in each state is drawn and named, with no step under way. */
const STEP: Readonly<Record<PlanStatus, { label: string; Icon: LucideIcon }>> = {
  done: { label: 'Done', Icon: CircleCheck },
  active: { label: 'Next', Icon: CircleDot },
  pending: { label: 'To do', Icon: CircleDashed },
  blocked: { label: 'Blocked', Icon: CircleAlert },
};

/** Props of {@link PlanSteps}. */
interface PlanStepsProps {
  /** The plan, with at least one step. */
  items: PlanItem[];
  /** Whether its turn is running, which is what makes the active step under way. */
  running: boolean;
  /** Whether its turn has ended, after which no step is under way or next. */
  ended: boolean;
}

/**
 * Renders the plan's steps, a mark and the words of each.
 *
 * @param props The component's props.
 * @returns The list.
 */
function PlanSteps({ items, running, ended }: PlanStepsProps) {
  return (
    <ol className="grid grid-cols-1 gap-1.5">
      {items.map((item) => {
        const shown = planStepShown(item.status, running, ended);
        const status = shown === 'underway' ? 'active' : shown;
        const { label, Icon } = STEP[status];
        return (
          <li key={item.id} className="plan-step" data-status={status}>
            {shown === 'underway' ? (
              <span className="plan-mark plan-loader" role="img" aria-label="In progress">
                <PixelLoader style="pixel-snake" />
              </span>
            ) : (
              <Icon className="plan-mark" strokeWidth={2} role="img" aria-label={label} />
            )}
            <span className="min-w-0 flex-1">{item.title}</span>
          </li>
        );
      })}
    </ol>
  );
}

/**
 * The words that announce the steps finished between two versions of a plan.
 *
 * @param before The plan as it stood.
 * @param after The plan as it stands.
 * @returns A sentence such as `Done: Write the script`, or `''` where none finished.
 */
function finishedNews(before: readonly PlanItem[], after: readonly PlanItem[]): string {
  const finished = after.filter(
    (item) => item.status === 'done' && before.find((earlier) => earlier.id === item.id)?.status !== 'done',
  );
  return finished.length === 0 ? '' : `Done: ${finished.map((item) => item.title).join(', ')}`;
}

/** Props of {@link PlanCard}. */
interface PlanCardProps {
  /** The plan as the turn last wrote it, with at least one step. */
  items: PlanItem[];
  /** Whether its turn is running. */
  running: boolean;
  /** Whether its turn has ended. */
  ended: boolean;
}

/**
 * Renders the newest turn's plan as a card, and announces each step it finishes.
 *
 * @param props The component's props.
 * @returns The card.
 */
export function PlanCard({ items, running, ended }: PlanCardProps) {
  const [seen, setSeen] = useState(items);
  const [news, setNews] = useState('');
  if (seen !== items) {
    setSeen(items);
    const finished = finishedNews(seen, items);
    if (finished !== '') {
      setNews(finished);
    }
  }
  return (
    <section className="plan-card" aria-label="Plan">
      <PlanSteps items={items} running={running} ended={ended} />
      <p className="sr-only" aria-live="polite">
        {news}
      </p>
    </section>
  );
}

/** Props of {@link PlanLine}. */
interface PlanLineProps {
  /** The plan as its turn left it, with at least one step. */
  items: PlanItem[];
}

/**
 * Renders an earlier turn's plan as one quiet line that unfolds to its steps.
 *
 * @param props The component's props.
 * @returns The line.
 */
export function PlanLine({ items }: PlanLineProps) {
  const done = items.every((item) => item.status === 'done');
  const Mark = done ? Check : Circle;
  return (
    <details className="tool-row">
      <summary>
        <Mark
          className={cx('tool-mark', !done && 'text-faint')}
          strokeWidth={2.25}
          role="img"
          aria-label={done ? 'All done' : 'Not all done'}
        />
        <span className="tool-title">Plan</span>
        <span className="tool-count">· {planProgress(items)}</span>
        <ChevronRight className="tool-chevron" aria-hidden="true" />
      </summary>
      <div className="tool-body">
        <PlanSteps items={items} running={false} ended />
      </div>
    </details>
  );
}
