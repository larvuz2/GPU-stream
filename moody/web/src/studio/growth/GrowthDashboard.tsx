/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Growth dashboard: the channel over the whole window. The goal and its progress, the week against its
 * limits, the wall of posts, the lanes' shares of the next batch, the theories, the plan's form, and the
 * runs; and, on a press of a post, that post alone (`PostView.tsx`).
 *
 * It opens in the shared dashboard dialog (`../Dashboard.tsx`). Nothing here posts or spends: the buttons
 * hand requests to the chat (`requests.ts`), and the only writes are the plan's form, Pause, and Refresh.
 * @module
 */
import { useEffect, useId, useRef, useState, type ReactNode } from 'react';
import { RefreshCw, TrendingUp, X } from 'lucide-react';
import type { Asset } from '../../lib/api';
import type { GrowthOverview, GrowthRun, GrowthTheory } from '../../lib/growth';
import { brand } from '../../lib/catalog';
import { cx } from '../../lib/cx';
import { Dashboard } from '../Dashboard';
import { describeError } from '../messages';
import { ReadFailure, ReadTime } from '../ads/parts';
import { momentText } from '../ads/figures';
import { countText, METRIC_NAMES, pictureOf, wallOrder, wallTiles } from './figures';
import { GrowthPlanForm } from './GrowthPlanForm';
import { LanesBar } from './LanesBar';
import { ModeLine, Progress, Week } from './parts';
import { PostView } from './PostView';
import { nextBatchRequest, reviewRequest, setGoalRequest } from './requests';
import { TheoryRow } from './TheoryRow';
import { useWidth } from './useWidth';
import type { Growth } from './useGrowth';
import { Wall } from './Wall';
import './growth.css';

/** Where the dashboard opens: at its top, or at the plan's form. */
export type DashboardStart = 'top' | 'plan';

/** Props of {@link GrowthDashboard} and of what it holds. */
interface GrowthDashboardProps {
  /** Where it opens, or `null` while it is closed. */
  start: DashboardStart | null;
  /** Called as it closes, by Escape or its close button. */
  onClose: () => void;
  /** The project's growth, and its writes. */
  growth: Growth;
  /** The overview it shows. */
  overview: GrowthOverview;
  /** The library's entries, for the posts' pictures. */
  assets: readonly Asset[];
  /** The project's name. */
  projectName: string;
  /** Asks Moody for something in the chat, which closes it. */
  onAsk: (text: string) => void;
}

/**
 * Renders the dashboard, its content mounted only while it is open.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function GrowthDashboard(props: GrowthDashboardProps) {
  const titleId = useId();
  return (
    <Dashboard open={props.start !== null} titleId={titleId} onClose={props.onClose}>
      <Body {...props} titleId={titleId} />
    </Dashboard>
  );
}

/** Props of {@link Body}. */
interface BodyProps extends GrowthDashboardProps {
  /** The identifier the title takes. */
  titleId: string;
}

/**
 * Renders the dashboard's bar, then the channel or one of its posts.
 *
 * @param props The component's props.
 * @returns The content.
 */
function Body({ titleId, start, onClose, growth, overview, assets, projectName, onAsk }: BodyProps) {
  const [shown, setShown] = useState<string | null>(null);
  const returnTo = useRef<string | null>(null);
  const [wallRef, wallWidth] = useWidth();
  const { plan, posts } = overview;
  const order = wallOrder(posts);
  const at = order.findIndex((post) => post.id === shown);
  const post = order[at];
  const readAt = posts.reduce<string | null>(
    (latest, one) => (one.read_at !== null && (latest === null || one.read_at > latest) ? one.read_at : latest),
    null,
  );
  // The tile the person came from takes the focus again as the wall comes back.
  useEffect(() => {
    if (post === undefined && returnTo.current !== null && wallWidth > 0) {
      document.querySelector<HTMLElement>(`.board [data-post="${CSS.escape(returnTo.current)}"]`)?.focus();
      returnTo.current = null;
    }
  }, [post, wallWidth]);
  return (
    <>
      <header className="board-bar">
        <div className="flex min-w-0 items-center gap-2.5">
          <TrendingUp className="size-4 flex-none text-muted" aria-hidden="true" />
          <div className="flex min-w-0 items-baseline gap-2">
            <h2 id={titleId} tabIndex={-1} className="flex-none text-[0.9375rem] font-semibold tracking-tight outline-none">
              Growth
            </h2>
            <span className="min-w-0 truncate text-sm text-muted">{projectName}</span>
          </div>
        </div>
        <div className="board-standing">
          <ReadTime at={readAt} />
          <span>{plan?.mode === 'auto' && !plan.paused ? `${brand} posts on its own, within your limits` : `${brand} asks before each post`}</span>
        </div>
        <button type="button" className="icon-btn" aria-label="Close" title="Close" onClick={onClose}>
          <X aria-hidden="true" />
        </button>
      </header>
      <div className="board-scroll thin-scroll">
        <div className="board-page growth-page">
          <ReadFailure department={growth} />
          {post === undefined ? (
            <>
              <Head growth={growth} overview={overview} onAsk={onAsk} />
              <section aria-label="The wall" className="min-w-0">
                <div className="wall-head">
                  <h3 className="board-title">
                    Posts
                    {posts.length === 0 ? null : <span className="board-count">{posts.length}</span>}
                  </h3>
                  {posts.length === 0 ? null : (
                    <p>
                      Sized by how each did against your typical post, judged by{' '}
                      {METRIC_NAMES[plan?.metric ?? 'views'].toLowerCase()} about three days after posting.
                    </p>
                  )}
                </div>
                {posts.length > 0 && readAt === null ? (
                  <p className="mb-3 text-sm text-muted">
                    Not read yet. {brand} reads each post about 1, 6, and 24 hours after it goes out, then less often; or press
                    Refresh numbers.
                  </p>
                ) : null}
                <div ref={wallRef}>
                  {posts.length === 0 ? (
                    <div className="growth-empty">
                      <p>No posts yet. Each one {brand} puts out for you appears here as its picture, and grows or shrinks with how it did.</p>
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        onClick={() => {
                          onAsk(plan === null ? setGoalRequest() : nextBatchRequest(plan, overview.lanes, overview.week.posts));
                        }}
                      >
                        {plan === null ? `Set a goal with ${brand}` : 'Make the next batch'}
                      </button>
                    </div>
                  ) : wallWidth === 0 ? null : (
                    <Wall
                      tiles={wallTiles(posts, assets)}
                      width={wallWidth}
                      onOpen={(id) => {
                        returnTo.current = id;
                        setShown(id);
                      }}
                    />
                  )}
                </div>
              </section>
              {overview.lanes.length === 0 && overview.theories.length === 0 ? null : (
                <div className="growth-columns">
                  <section aria-labelledby={`${titleId}-lanes`} className="min-w-0">
                    <h3 id={`${titleId}-lanes`} className="board-title">
                      Lanes
                      <span className="board-count">share of the next batch</span>
                    </h3>
                    {overview.lanes.length === 0 ? (
                      <p className="text-sm text-muted">Name the kinds of video in the plan below.</p>
                    ) : (
                      <LanesBar lanes={overview.lanes} />
                    )}
                  </section>
                  <Theories titleId={`${titleId}-theories`} theories={overview.theories} />
                </div>
              )}
              <section aria-labelledby={`${titleId}-plan`}>
                <h3 id={`${titleId}-plan`} className="board-title">
                  Plan
                </h3>
                <PlanStart focus={start === 'plan'}>
                  <GrowthPlanForm
                    plan={plan}
                    connected={overview.connected}
                    autoOpen={overview.auto_open}
                    onSave={growth.savePlan}
                  />
                </PlanStart>
              </section>
              <Runs titleId={`${titleId}-runs`} runs={overview.runs} />
            </>
          ) : (
            <PostView
              post={post}
              picture={pictureOf(post, assets)}
              metric={plan?.metric ?? 'views'}
              theory={overview.theories.find((theory) => theory.id === post.theory_id)}
              before={order[at - 1]?.id}
              after={order[at + 1]?.id}
              onBack={() => {
                setShown(null);
              }}
              onShow={(id) => {
                returnTo.current = id;
                setShown(id);
              }}
              onAsk={onAsk}
            />
          )}
        </div>
      </div>
    </>
  );
}

/** Props of {@link PlanStart}. */
interface PlanStartProps {
  /** Whether to bring the form into view and focus its first field as it mounts. */
  focus: boolean;
  /** The form. */
  children: ReactNode;
}

/**
 * Holds the plan's form, and takes the person to it where the dashboard opened for it.
 *
 * @param props The component's props.
 * @returns The form's box.
 */
function PlanStart({ focus, children }: PlanStartProps) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!focus) {
      return;
    }
    // After the dialog has taken the focus to its title, and once the wall above has its height.
    const timer = window.setTimeout(() => {
      const field = ref.current?.querySelector('textarea');
      field?.focus({ preventScroll: true });
      ref.current?.closest('section')?.scrollIntoView({ block: 'start' });
    }, 50);
    return () => {
      window.clearTimeout(timer);
    };
  }, [focus]);
  return <div ref={ref}>{children}</div>;
}

/** Props of {@link Head}. */
interface HeadProps {
  /** The project's growth. */
  growth: Growth;
  /** The overview. */
  overview: GrowthOverview;
  /** Asks Moody for something in the chat. */
  onAsk: (text: string) => void;
}

/**
 * Renders the goal, its progress, the week, and what can be asked.
 *
 * @param props The component's props.
 * @returns The section.
 */
function Head({ growth, overview, onAsk }: HeadProps) {
  const { plan, lanes, week, posts } = overview;
  const [reading, setReading] = useState(false);
  const [error, setError] = useState<unknown>(null);
  return (
    <section aria-label="Goal" className="growth-head">
      <div className="min-w-0">
        <p className="text-xs text-muted">Goal</p>
        <p className="mt-1 max-w-[42rem] text-base leading-6 font-semibold sm:text-xl sm:leading-7 tracking-tight text-pretty break-words">
          {plan === null ? 'No goal set yet' : plan.objective}
        </p>
        {plan === null ? (
          <p className="mt-2 max-w-[36rem] text-sm text-muted">
            Say what you want of this channel and {brand} works toward it, with you in the chat or in the form below.
          </p>
        ) : (
          <div className="mt-5 max-w-[34rem]">
            <Progress overview={overview} plan={plan} />
          </div>
        )}
      </div>
      <div className="growth-side">
        {plan === null ? null : (
          <>
            <Week overview={overview} plan={plan} />
            <ModeLine plan={plan} growth={growth} />
          </>
        )}
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={() => {
              onAsk(plan === null ? setGoalRequest() : reviewRequest(plan));
            }}
          >
            {plan === null ? `Set a goal with ${brand}` : `Review with ${brand}`}
          </button>
          {plan === null ? null : (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => {
                onAsk(nextBatchRequest(plan, lanes, week.posts));
              }}
            >
              Make the next batch
            </button>
          )}
          {posts.length === 0 ? null : (
            <button
              type="button"
              className="btn btn-quiet btn-sm"
              disabled={reading}
              onClick={() => {
                setReading(true);
                setError(null);
                growth
                  .refresh()
                  .catch((failure: unknown) => {
                    setError(failure);
                  })
                  .finally(() => {
                    setReading(false);
                  });
              }}
            >
              <RefreshCw className={cx('size-3.5', reading && 'growth-spin')} aria-hidden="true" />
              {reading ? 'Reading' : 'Refresh numbers'}
            </button>
          )}
        </div>
        {error === null ? null : (
          <p role="alert" className="text-xs text-bad">
            {describeError(error)}
          </p>
        )}
      </div>
    </section>
  );
}

/** Props of {@link Theories}. */
interface TheoriesProps {
  /** The identifier its title takes. */
  titleId: string;
  /** The theories. */
  theories: readonly GrowthTheory[];
}

/**
 * Renders the theories, the ones still open and judged before the dropped ones.
 *
 * @param props The component's props.
 * @returns The section.
 */
function Theories({ titleId, theories }: TheoriesProps) {
  const ordered = [...theories].sort((a, b) => Number(a.status === 'dropped') - Number(b.status === 'dropped'));
  return (
    <section aria-labelledby={titleId} className="min-w-0">
      <h3 id={titleId} className="board-title">
        Why viewers left
        <span className="board-count">theories, judged so far</span>
      </h3>
      {ordered.length === 0 ? (
        <p className="text-sm text-muted">No theory yet. {brand} writes one when a post loses its viewers at a second it can look at.</p>
      ) : (
        <ul className="theories">
          {ordered.map((theory) => (
            <li key={theory.id}>
              <TheoryRow theory={theory} />
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** How each run ends, in words. */
const RUN_NAMES: Readonly<Record<GrowthRun['status'], string>> = { running: 'Running', done: 'Done', failed: 'Failed' };

/** The light of each. */
const RUN_DOTS: Readonly<Record<GrowthRun['status'], string>> = { running: 'dot-busy', done: 'dot-done', failed: 'dot-bad' };

/** Props of {@link Runs}. */
interface RunsProps {
  /** The identifier its title takes. */
  titleId: string;
  /** The runs, newest first. */
  runs: readonly GrowthRun[];
}

/**
 * Renders the turns Moody began by itself.
 *
 * @param props The component's props.
 * @returns The section, or nothing where there were none.
 */
function Runs({ titleId, runs }: RunsProps) {
  if (runs.length === 0) {
    return null;
  }
  return (
    <section aria-labelledby={titleId}>
      <h3 id={titleId} className="board-title">
        Runs
        <span className="board-count">turns {brand} began by itself</span>
      </h3>
      <ol className="runs">
        {runs.map((run) => (
          <li key={run.id}>
            <time dateTime={run.at} className="text-xs text-faint tabular-nums">
              {momentText(run.at)}
            </time>
            <p className="min-w-0 text-sm break-words text-soft">{run.summary === '' ? 'No summary' : run.summary}</p>
            <span className="text-xs text-muted tabular-nums">{countText(run.credits)} credits</span>
            <span className="status-chip">
              <span className={cx('dot', RUN_DOTS[run.status])} aria-hidden="true" />
              {RUN_NAMES[run.status]}
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}
