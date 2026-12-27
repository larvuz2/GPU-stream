/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the approval card of a scheduled task holds above its answers: the question, what the task
 * does, when it runs, what it may do without asking, and, folded, what each run is told
 * (`asked.ts`).
 * @module
 */
import { useId, useState } from 'react';
import { ChevronRight, Clock, Clapperboard, Send, ShieldCheck } from 'lucide-react';
import { SocialMark } from '../SocialMarks';
import type { AskedMark, AskedView } from './asked';
import { networkName } from './words';
import './schedule.css';

/** Props of {@link TaskAskedBody}. */
interface TaskAskedBodyProps {
  /** The card's words. */
  view: AskedView;
}

/**
 * Renders the card's words.
 *
 * @param props The component's props.
 * @returns The question and what is asked about.
 */
export function TaskAskedBody({ view }: TaskAskedBodyProps) {
  const [open, setOpen] = useState(false);
  const toldId = useId();
  return (
    <>
      <p className="sched-ask-question">{view.question}</p>
      {view.name === '' ? null : <p className="sched-ask-name">{view.name}</p>}
      {view.summary === '' ? null : <p className="sched-ask-summary">{view.summary}</p>}
      <ul className="sched-ask-lines">
        {view.lines.map((line) => (
          <li key={line.text}>
            <LineMark mark={line.mark} />
            <span>{line.text}</span>
          </li>
        ))}
      </ul>
      {view.instructions === '' ? null : (
        <>
          <button
            type="button"
            className="sched-ask-fold"
            aria-expanded={open}
            aria-controls={toldId}
            onClick={() => {
              setOpen(!open);
            }}
          >
            <ChevronRight aria-hidden="true" />
            {open ? 'Hide the full instructions' : 'See the full instructions'}
          </button>
          {open ? (
            // Long instructions scroll in place, so the answers stay in sight; the keyboard scrolls them too.
            <div id={toldId} className="sched-ask-told thin-scroll" tabIndex={0} role="group" aria-label="Full instructions">
              {view.instructions}
            </div>
          ) : null}
        </>
      )}
    </>
  );
}

/** Props of {@link LineMark}. */
interface LineMarkProps {
  /** What the line is about. */
  mark: AskedMark;
}

/**
 * Renders a line's mark.
 *
 * @param props The component's props.
 * @returns The mark, hidden from assistive technology.
 */
function LineMark({ mark }: LineMarkProps) {
  switch (mark) {
    case 'when':
      return <Clock aria-hidden="true" />;
    case 'video':
      return <Clapperboard aria-hidden="true" />;
    case 'may':
      return <Send aria-hidden="true" />;
    case 'nothing':
      return <ShieldCheck aria-hidden="true" />;
    default:
      return <SocialMark network={mark.network} name={networkName(mark.network)} />;
  }
}
