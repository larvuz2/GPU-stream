/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The agent's tool calls in the conversation: a quiet row per call, or per run of calls of one
 * kind (`calls.ts`), that unfolds to what the calls came to, with the media a call produced below
 * its row. The agent's own calls and a subagent's, inside its card, are drawn the same, but for
 * the size of the media: `compact` keeps a subagent's small, so its card stays a card.
 *
 * A row is set as the agent's reasoning is (`ThinkingNote.tsx`), at the size, color, and height of
 * that line and in its column, with no border or ground of its own: the agent's words and what it
 * shows are what the person reads, and its calls are how it got there. The mark at its start is
 * small and muted: a spinner while a call runs, a check in a low tint once it is done, a warning
 * in a muted amber where one failed, with the word "failed" beside it so the color is not the only
 * sign, and a stop square for one the turn's end stopped. The tool's own name is left out of the
 * row, where its monospace was the loudest thing on the line, and kept in the unfolded detail of a
 * single call, for whoever needs it.
 * @module
 */
import { Check, ChevronRight, CircleStop, LoaderCircle, TriangleAlert, type LucideIcon } from 'lucide-react';
import type { Media } from '../lib/api';
import { cx } from '../lib/cx';
import { callName, callOutcome, runLabel, runStatus, type Call } from './calls';
import { MediaView } from './MediaView';
import type { ToolState } from './transcript';

/** How each state of a tool call is drawn and said. */
const TOOL_STATES: Readonly<Record<ToolState, { label: string; Icon: LucideIcon }>> = {
  running: { label: 'Running', Icon: LoaderCircle },
  ok: { label: 'Done', Icon: Check },
  failed: { label: 'Failed', Icon: TriangleAlert },
  stopped: { label: 'Stopped', Icon: CircleStop },
};

/** Props of {@link StateMark}. */
interface StateMarkProps {
  /** Where the call, or the run, stands. */
  state: ToolState;
}

/**
 * Renders the small mark that says where a call or a run stands, named for assistive technology.
 *
 * @param props The component's props.
 * @returns The mark.
 */
function StateMark({ state }: StateMarkProps) {
  const { label, Icon } = TOOL_STATES[state];
  return (
    <Icon
      className={cx('tool-mark', state === 'running' && 'animate-spin')}
      data-state={state}
      strokeWidth={2.25}
      role="img"
      aria-label={label}
    />
  );
}

/** Props of {@link ToolCard}. */
interface ToolCardProps {
  /** The call. */
  call: Call;
  /** Whether its media are shown small. */
  compact?: boolean;
}

/**
 * Renders one tool call as a quiet row that unfolds to its outcome, with its media below.
 *
 * @param props The component's props.
 * @returns The row.
 */
export function ToolCard({ call, compact = false }: ToolCardProps) {
  const { title, tool, state, media } = call;
  const outcome = callOutcome(call);
  return (
    <div>
      <details className="tool-row">
        <summary>
          <StateMark state={state} />
          <span className="tool-title">{title}</span>
          {state === 'failed' ? <span className="tool-failed">· failed</span> : null}
          <ChevronRight className="tool-chevron" aria-hidden="true" />
        </summary>
        <div className="tool-body">
          <p>
            {TOOL_STATES[state].label}
            {tool === '' ? null : <span className="mono"> · {tool}</span>}
          </p>
          {outcome === null ? null : <p className="tool-outcome">{outcome}</p>}
        </div>
      </details>
      {media.length === 0 ? null : (
        <div className={cx('mt-2 grid gap-2', media.length > 1 && 'grid-cols-2', compact && 'max-w-64')}>
          {media.map((file, index) => (
            // A call's files never reorder, and two of them may share an address.
            <MediaTile key={`${index}:${file.url}`} media={file} single={media.length === 1} />
          ))}
        </div>
      )}
    </div>
  );
}

/** Props of {@link CallRunRow}. */
interface CallRunRowProps {
  /** The run's calls, in order: two or more of one kind, none with media. */
  calls: Call[];
}

/**
 * Renders a run of calls of one kind as one quiet row: what they did, how many there were, and
 * how many failed, unfolding to every call with its mark, its name (`callName`), and what it came
 * to.
 *
 * @param props The component's props.
 * @returns The row.
 */
export function CallRunRow({ calls }: CallRunRowProps) {
  const label = runLabel(calls);
  const status = runStatus(calls);
  return (
    <details className="tool-row">
      <summary>
        <StateMark state={status.state} />
        <span className="tool-title">{label.text}</span>
        <span className="tool-count">{label.count}</span>
        {status.failed === 0 ? null : <span className="tool-failed">· {status.failed} failed</span>}
        {status.stopped === 0 ? null : <span className="tool-count">· {status.stopped} stopped</span>}
        <ChevronRight className="tool-chevron" aria-hidden="true" />
      </summary>
      <ol className="tool-body tool-list" aria-label={`${label.text}, each call`}>
        {calls.map((call) => {
          const outcome = callOutcome(call);
          return (
            <li key={call.key} data-state={call.state}>
              <StateMark state={call.state} />
              <span className="min-w-0">
                <span className="tool-list-title">{callName(call)}</span>
                {outcome === null ? null : <span className="tool-outcome"> · {outcome}</span>}
              </span>
            </li>
          );
        })}
      </ol>
    </details>
  );
}

/** Props of {@link MediaTile}. */
interface MediaTileProps {
  /** The file. */
  media: Media;
  /** Whether it is the only one, shown larger. */
  single: boolean;
}

/**
 * Renders one file a tool produced: an image opens full size in a new tab, a video plays inline.
 *
 * @param props The component's props.
 * @returns The tile.
 */
function MediaTile({ media, single }: MediaTileProps) {
  const frame = cx('overflow-hidden rounded-xl border border-line', single ? 'max-w-md' : '');
  if (media.kind === 'image') {
    return (
      <a href={media.url} target="_blank" rel="noopener noreferrer" className={cx('block', frame)}>
        <MediaView
          media={media}
          cover
          className="aspect-[3/2] w-full transition-transform duration-300 hover:scale-[1.02]"
        />
      </a>
    );
  }
  return (
    <div className={frame}>
      <MediaView media={media} className={media.kind === 'video' ? 'aspect-video w-full' : 'w-full'} />
    </div>
  );
}
