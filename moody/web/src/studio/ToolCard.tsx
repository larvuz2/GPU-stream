/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The agent's work in the conversation: a stretch of steps as one quiet line ({@link StretchRow}),
 * and a tool call as a quiet row that unfolds to what it came to, with the media it produced
 * below it ({@link ToolCard}); a picture a card of the same turn shows is left to the card, so it
 * is not shown twice, while the row stays. The agent's own work and a subagent's, inside its card, are drawn
 * the same, but for the size of the media: `compact` keeps a subagent's small, so its card stays
 * a card. A call whose turn presents a result of its own (a card, a preview, a page, files to take
 * away: `process` in `transcript.ts`) draws its pictures and videos as small thumbnails, since they
 * are steps of the work and the result is what is drawn large; every picture and video opens in the
 * studio's media viewer (`viewer/`).
 *
 * A line is set as the agent's reasoning is (`ThinkingNote.tsx`), at the size, color, and height of
 * that line and in its column, with no border or ground of its own: the agent's words and what it
 * shows are what the person reads, and its work is how it got there. While the agent works, the
 * stretch under way is one line that the next step replaces, never a stack of rows; once it has
 * moved on, the line says what the stretch did and unfolds to every step in order. The mark at a
 * line's start is small and muted: a spinner while a call runs, with a dim clock of how long it
 * has run, a check in a low tint once it is done, a warning in a muted amber where one failed,
 * with the word "failed" beside it so the color is not the only sign, and a stop square for one
 * the turn's end stopped. Where the control plane knows how long a call usually takes
 * (`expected_seconds`), its clock says that too ("17:16 of about 15 min"), on the live line and on
 * the call's own row while it runs, so a long job is never a bare clock; a call it cannot say that
 * of keeps the bare clock on the live line alone. A failed call is marked on its own row only: a stretch's folded line
 * says what the stretch did, with no warning or count of failures, and its row unfolded keeps it. A thought's mark is its lavender sparkle and its own words, with no
 * label. The tool's own name is left out of the row, where its monospace was the loudest thing on
 * the line, and kept in the unfolded detail of a single call, for whoever needs it.
 *
 * So the line under way never looks stopped, it says how long a thought or a call being written has
 * gone on once that is {@link QUIET_AFTER_MS}, how long the agent has been thinking since a finished
 * call where nothing newer showed, and the last line a running command put out under its title.
 * @module
 */
import { useState } from 'react';
import { Check, ChevronRight, CircleStop, LoaderCircle, Play, Sparkle, TriangleAlert, type LucideIcon } from 'lucide-react';
import { fileAddress, type Media } from '../lib/api';
import { cx } from '../lib/cx';
import { clock, spanText } from '../lib/format';
import { callOutcome, stretchLabel, type Call, type Step, type Stretch } from './calls';
import { SaveLink } from './FileLink';
import { useNow } from './hooks';
import { MadeWithButton } from './MadeWith';
import { MediaView } from './MediaView';
import { useVideoShape } from './videoShape';
import { VideoStill } from './VideoPlayer';
import { viewerItems, type ViewerItem } from './viewer/items';
import { ExpandButton, Viewable } from './viewer/Viewable';
import { StepPictures } from './PreviewCard';
import { noteHead, noteTail } from './present';
import { ThinkingNote } from './ThinkingNote';
import type { ToolState } from './transcript';

/** How long a step runs before the live line says how long it has run. */
export const QUIET_AFTER_MS = 8000;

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
 * Renders one tool call as a quiet row that unfolds to its outcome, with its media below, but for
 * the pictures a card of its turn shows (`onCard`), which the person meets on the card.
 *
 * @param props The component's props.
 * @returns The row.
 */
export function ToolCard({ call, compact = false }: ToolCardProps) {
  const { title, tool, state, onCard } = call;
  const media = call.media.filter((file) => !onCard.includes(fileAddress(file.url)));
  const set = viewerItems(media);
  const outcome = callOutcome(call);
  return (
    <div>
      <details className="tool-row">
        <summary>
          <StateMark state={state} />
          <span className="tool-title">{title}</span>
          {state === 'running' && call.expectedSeconds !== null ? (
            <Elapsed at={call.at} expected={call.expectedSeconds} />
          ) : null}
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
        <div
          className={cx(
            'mt-2',
            call.process ? 'flex flex-wrap gap-2' : 'grid gap-2',
            !call.process && media.length > 1 && 'grid-cols-2',
            compact && 'max-w-64',
          )}
        >
          {media.map((file, index) => (
            // A call's files never reorder, and two of them may share an address.
            <MediaTile key={`${index}:${file.url}`} media={file} single={media.length === 1} process={call.process} set={set} />
          ))}
        </div>
      )}
    </div>
  );
}

/** Props of {@link StretchRow}. */
interface StretchRowProps {
  /** The stretch. */
  stretch: Stretch;
  /** Whether it is the work under way: the newest entry of a running turn. */
  live: boolean;
  /** Whether its media are shown small, as in a subagent's card. */
  compact?: boolean;
  /** When the last thing showed, as an ISO 8601 timestamp, on the live stretch. */
  since?: string | undefined;
}

/**
 * Renders a stretch of the agent's work: its pictures of the work under way in a row, then one
 * line that unfolds to every step in order.
 *
 * While the stretch is live, the line is the newest step, which the next one replaces: a
 * thought's own words, or a call's title with its mark and how long it has run. Once the agent has
 * moved on, it says what the stretch did (`stretchLabel`), with no mark or count of a call that
 * failed (that call's own row has them), or, for a stretch of thoughts alone,
 * the last thought's start. A stretch of one step is that step's own row.
 *
 * @param props The component's props.
 * @returns The stretch.
 */
export function StretchRow({ stretch, live, compact = false, since }: StretchRowProps) {
  const { steps, pictures } = stretch;
  const newest = steps.at(-1);
  const label = stretchLabel(steps);
  const lastThought = steps.findLast((step) => step.type === 'thinking');
  return (
    <div className="grid grid-cols-1 gap-2">
      {pictures.length === 0 ? null : <StepPictures pictures={pictures} />}
      {newest === undefined ? null : steps.length === 1 && !live ? (
        <StepRow step={newest} compact={compact} />
      ) : (
        <details className="tool-row">
          <summary>
            {live ? (
              <LiveStep step={newest} since={since} />
            ) : label.text === '' && lastThought !== undefined ? (
              <>
                <Sparkle className="thinking-mark" aria-hidden="true" />
                <span className="tool-title">{noteHead(lastThought.text)}</span>
              </>
            ) : (
              <>
                <StateMark state={label.state} />
                <span className="tool-title">{label.text}</span>
                {label.stopped === 0 ? null : <span className="tool-count">· {label.stopped} stopped</span>}
              </>
            )}
            <ChevronRight className="tool-chevron" aria-hidden="true" />
          </summary>
          <ol className="tool-body grid grid-cols-1 gap-0.5" aria-label="Each step">
            {steps.map((step) => (
              <li key={step.key}>
                <StepRow step={step} compact={compact} />
              </li>
            ))}
          </ol>
        </details>
      )}
    </div>
  );
}

/** Props of {@link StepRow} and {@link LiveStep}. */
interface StepProps {
  /** The step. */
  step: Step;
  /** Whether its media are shown small. */
  compact?: boolean;
}

/**
 * Renders one step as its own row: a thought's note, or a call's row.
 *
 * @param props The component's props.
 * @returns The row.
 */
function StepRow({ step, compact = false }: StepProps) {
  return step.type === 'thinking' ? (
    <ThinkingNote text={step.text} streaming={step.streaming} />
  ) : (
    <ToolCard call={step} compact={compact} />
  );
}

/**
 * Renders the step under way, as the live line of a stretch says it: a thought's words (its
 * newest while it is written, else the whole thought, a few lines at most), or a call's mark,
 * title, and, while it runs, how long it has run, dimmer than its words.
 *
 * @param props The component's props.
 * @returns The line's contents, announced politely as they change.
 */
function LiveStep({ step, since }: StepProps & { since?: string | undefined }) {
  return step.type === 'thinking' ? (
    <>
      <Sparkle className="thinking-mark" aria-hidden="true" />
      <span className="live-thought">
        {step.writing ? `Writing \u00b7 ${step.text}` : step.streaming ? noteTail(step.text) : step.text}
      </span>
      <Waited since={step.at} />
    </>
  ) : (
    <>
      <StateMark state={step.state} />
      <span className="tool-title" aria-live="polite">
        {step.title}
        {step.state === 'running' && step.progress !== undefined ? (
          <span className="tool-progress">{step.progress}</span>
        ) : null}
      </span>
      {step.state === 'running' ? <Elapsed at={step.at} expected={step.expectedSeconds} /> : null}
      {step.state === 'failed' ? <span className="tool-failed">· failed</span> : null}
      {step.state !== 'running' && since !== undefined ? <Waited since={since} saying="Thinking" /> : null}
    </>
  );
}

/** Props of {@link Elapsed}. */
interface ElapsedProps {
  /** When the call started, as an ISO 8601 timestamp. */
  at: string;
  /** How long such a call usually takes, in seconds, or `null` where that is not known. */
  expected: number | null;
}

/**
 * Renders how long a running call has run, dimmer than its words, and how long it usually takes
 * where that is known.
 *
 * @param props The component's props.
 * @returns Text such as `4:07` or `17:16 of about 15 min`, or nothing for a start time that does not parse.
 */
function Elapsed({ at, expected }: ElapsedProps) {
  const now = useNow(true);
  const began = Date.parse(at);
  if (Number.isNaN(began)) {
    return null;
  }
  return (
    <span className="tool-elapsed">
      {clock(now - began)}
      {expected === null ? null : ` of about ${spanText(expected * 1000)}`}
    </span>
  );
}

/** Props of {@link Waited}. */
interface WaitedProps {
  /** When what is under way began, as an ISO 8601 timestamp. */
  since: string;
  /** What to say it has gone on as, before the clock, where the line does not say it already. */
  saying?: string;
}

/**
 * Renders how long what is under way has gone on, once that is {@link QUIET_AFTER_MS}, so a page
 * with nothing new on it still says the turn is at work.
 *
 * @param props The component's props.
 * @returns Text such as `1:20`, or nothing before then and for a start that does not parse.
 */
export function Waited({ since, saying }: WaitedProps) {
  const now = useNow(true);
  const waited = now - Date.parse(since);
  return waited >= QUIET_AFTER_MS ? (
    <span className="tool-elapsed">
      {saying === undefined ? '' : `\u00b7 ${saying} `}
      {clock(waited)}
    </span>
  ) : null;
}

/** Props of {@link MediaTile}. */
interface MediaTileProps {
  /** The file. */
  media: Media;
  /** Whether it is the only one, shown larger. */
  single: boolean;
  /** Whether it is a step of the work, drawn as a small thumbnail ({@link Call.process}). */
  process: boolean;
  /** The call's files as the viewer moves through them. */
  set: readonly ViewerItem[];
}

/**
 * Renders one file a tool produced.
 *
 * A picture is the button that opens it in the studio's media viewer, among the call's other
 * pictures and videos ({@link Viewable}). A step of the work (its turn presents a result of its own)
 * is a small thumbnail, a video's its still with a play mark, so what the agent presents stays the
 * largest thing on screen; otherwise a picture is drawn large and a video plays inline, in a box of
 * the clip's own shape that the icon under it follows (`videoShape.ts`), with a corner button that
 * opens it larger. A PDF's row opens it in the viewer ({@link MediaView}).
 * While it shows, each can be kept by a faint icon ({@link SaveLink}): at the end of a sound's or
 * a document's row, and under the corner of a picture or a video.
 *
 * @param props The component's props.
 * @returns The tile.
 */
function MediaTile({ media, single, process, set }: MediaTileProps) {
  const [gone, setGone] = useState(false);
  const shape = useVideoShape(media.url);
  const name = media.name ?? media.kind;
  const index = Math.max(
    0,
    set.findIndex((item) => item.url === media.url),
  );
  const fail = (): void => {
    setGone(true);
  };
  const frame = 'overflow-hidden rounded-xl border border-line';
  const width = single ? 'max-w-md' : undefined;
  if (media.kind === 'audio' || media.kind === 'file') {
    return (
      <div className={cx(frame, width)}>
        <MediaView
          media={media}
          className="w-full"
          aside={
            <>
              <MadeWithButton media={media} quiet />
              <SaveLink media={media} />
            </>
          }
        />
      </div>
    );
  }
  if (process) {
    return (
      <Viewable items={set} index={index} className={cx('process-shot group', frame)} title={name}>
        {media.kind === 'image' ? (
          <MediaView media={media} cover className="size-full" onFail={fail} />
        ) : (
          <>
            <VideoStill src={media.url} poster={media.thumb_url} className="size-full object-cover" onError={fail} />
            <span className="process-play" aria-hidden="true">
              <Play className="size-3.5" />
            </span>
          </>
        )}
      </Viewable>
    );
  }
  return (
    <div
      className={cx('min-w-0', width, media.kind === 'video' && 'video-fit')}
      style={media.kind === 'video' ? shape.style : undefined}
    >
      {media.kind === 'image' ? (
        <Viewable items={set} index={index} className={cx('block w-full', frame)}>
          <MediaView
            media={media}
            cover
            className="aspect-[3/2] w-full transition-transform duration-300 hover:scale-[1.02]"
            onFail={fail}
          />
        </Viewable>
      ) : (
        <div className={cx('group relative', frame)}>
          <MediaView media={media} className="video-shape" onFail={fail} onShape={shape.onShape} />
          <ExpandButton items={set} index={index} className="top-1.5 left-1.5" />
        </div>
      )}
      {gone ? null : (
        <div className="mt-2 flex justify-end">
          <MadeWithButton media={media} quiet />
          <SaveLink media={media} />
        </div>
      )}
    </div>
  );
}
