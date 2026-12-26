/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Growth panel of the right column, and the dashboard it opens.
 *
 * With a plan it shows the goal, progress on its metric, the week against its limits, the newest posts
 * sized as on the wall, the mode with Pause, and the way into the dashboard. Without one it says what
 * Growth is and leads to setting a goal, or, where no social is connected, to connecting one. A control
 * plane without the routes shows no panel.
 *
 * What it asks of Moody goes to the chat (`requests.ts`, `useAsking.ts`), and the dashboard closes as
 * it does, so the person sees the answer and the cards.
 * @module
 */
import { useState } from 'react';
import type { Asset } from '../../lib/api';
import type { GrowthOverview } from '../../lib/growth';
import { brand } from '../../lib/catalog';
import { Panel } from '../Panel';
import { PLACEHOLDER_TONE } from '../Placeholder';
import { ReadFailure } from '../ads/parts';
import { postName, ratioText, tileSpan, wallTiles } from './figures';
import { GrowthDashboard, type DashboardStart } from './GrowthDashboard';
import { ModeLine, Progress, Week } from './parts';
import type { Growth } from './useGrowth';
import './growth.css';

/** How many of the newest posts the panel shows. */
const STRIP = 5;

/** Props of {@link GrowthPanel}. */
interface GrowthPanelProps {
  /** The project's growth. */
  growth: Growth;
  /** The library's entries, for the posts' pictures. */
  assets: readonly Asset[];
  /** The project's name, which the dashboard is titled with. */
  projectName: string;
  /** Whether the panel is unfolded. */
  open: boolean;
  /** Folds or unfolds it. */
  onToggle: () => void;
  /** Asks Moody for something in the chat. */
  onAsk: (text: string) => void;
  /** Opens the Socials connect dialog. */
  onConnect: () => void;
}

/**
 * Renders the panel, and the dashboard while it is open.
 *
 * @param props The component's props.
 * @returns The panel, or nothing where the server has no Growth.
 */
export function GrowthPanel({ growth, assets, projectName, open, onToggle, onAsk, onConnect }: GrowthPanelProps) {
  const [start, setStart] = useState<DashboardStart | null>(null);
  const { overview } = growth;
  if (growth.missing) {
    return null;
  }
  const plan = overview?.plan ?? null;
  const badge = overview === null || plan === null ? undefined : `${overview.week.posts}/${plan.posts_per_week}`;

  /**
   * Opens the dashboard, reading the channel afresh.
   *
   * @param where Where it opens.
   */
  function show(where: DashboardStart): void {
    setStart(where);
    void growth.reload();
  }

  return (
    <>
      <Panel title="Growth" open={open} onToggle={onToggle} badge={open ? undefined : badge}>
        <div aria-busy={overview === null && growth.error === null}>
          {overview === null ? (
            growth.error === null ? (
              <div aria-hidden="true">
                <div className={`h-5 w-2/3 rounded-md ${PLACEHOLDER_TONE}`} />
                <div className={`mt-2 h-1.5 w-full rounded-full ${PLACEHOLDER_TONE}`} />
              </div>
            ) : null
          ) : (
            <Summary
              growth={growth}
              overview={overview}
              assets={assets}
              onOpen={show}
              onConnect={onConnect}
            />
          )}
          <ReadFailure department={growth} />
        </div>
      </Panel>
      {overview === null ? null : (
        <GrowthDashboard
          start={start}
          onClose={() => {
            setStart(null);
          }}
          growth={growth}
          overview={overview}
          assets={assets}
          projectName={projectName}
          onAsk={(text) => {
            setStart(null);
            onAsk(text);
          }}
        />
      )}
    </>
  );
}

/** Props of {@link Summary}. */
interface SummaryProps {
  /** The project's growth. */
  growth: Growth;
  /** The overview. */
  overview: GrowthOverview;
  /** The library's entries. */
  assets: readonly Asset[];
  /** Opens the dashboard. */
  onOpen: (start: DashboardStart) => void;
  /** Opens the Socials connect dialog. */
  onConnect: () => void;
}

/**
 * Renders the panel's body.
 *
 * @param props The component's props.
 * @returns The body.
 */
function Summary({ growth, overview, assets, onOpen, onConnect }: SummaryProps) {
  const { plan, posts, connected } = overview;
  const openButton = (
    <button
      type="button"
      className="btn btn-ghost btn-sm"
      aria-haspopup="dialog"
      onClick={() => {
        onOpen('top');
      }}
    >
      Open dashboard
    </button>
  );
  const connectButton = (
    <button type="button" className="btn btn-primary btn-sm" aria-haspopup="dialog" onClick={onConnect}>
      Connect a social
    </button>
  );
  if (plan === null) {
    return (
      <>
        <p className="text-sm text-muted">
          {connected.length === 0
            ? `Connect a social and ${brand} can post there, read how each video held its viewers, and make more of what works.`
            : `Say what you want of your channel and ${brand} works toward it, learning from each post.`}
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          {connected.length === 0 ? (
            connectButton
          ) : (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              aria-haspopup="dialog"
              onClick={() => {
                onOpen('plan');
              }}
            >
              Set a goal
            </button>
          )}
          {posts.length === 0 ? null : openButton}
        </div>
      </>
    );
  }
  const newest = [...posts].sort((a, b) => Date.parse(b.posted_at) - Date.parse(a.posted_at)).slice(0, STRIP);
  // Newest first, not the wall's order, so the strip reads as what just happened.
  const byId = new Map(wallTiles(newest, assets).map((tile) => [tile.id, tile]));
  return (
    <>
      <p className="line-clamp-2 text-sm font-medium text-fg">{plan.objective}</p>
      <div className="mt-3">
        <Progress overview={overview} plan={plan} small />
      </div>
      {posts.length === 0 ? (
        <p className="mt-3 text-sm text-muted">No posts yet.</p>
      ) : (
        <ul className="growth-strip" aria-label="Newest posts">
          {newest.map((post) => {
            const tile = byId.get(post.id);
            const span = tileSpan(post.ratio);
            return (
              <li key={post.id} style={{ flexGrow: span, flexBasis: 0 }} title={postName(post)}>
                {tile?.poster === null || tile === undefined ? <span className="wall-blank" /> : <img src={tile.poster} alt="" />}
                <span>{post.ratio === null ? 'New' : ratioText(post.ratio)}</span>
                <span className="sr-only">{postName(post)}</span>
              </li>
            );
          })}
        </ul>
      )}
      <div className="mt-4">
        <Week overview={overview} plan={plan} />
      </div>
      {connected.length === 0 ? <p className="mt-3 text-xs text-warn">No social is connected, so nothing can be posted or read.</p> : null}
      <div className="mt-3">
        <ModeLine plan={plan} growth={growth} />
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {connected.length === 0 ? connectButton : null}
        {openButton}
      </div>
    </>
  );
}
