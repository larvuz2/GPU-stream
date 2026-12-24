/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The Ads panel of the right column, and the dashboard it opens.
 *
 * It shows where ads are for the person and the project has an ad account or a plan: the budget of
 * the plan's period, the plan's metrics as up to four tiles, how many campaigns run and are paused,
 * when the figures were read, and which connected accounts they leave out. A project with accounts
 * and no plan has one line and the way to set one up; one with a plan and nothing read yet, the way
 * to have the figures read. The shapes that stand in while it loads and a failed read appear only
 * where there is an ad account, since until the overview is read nothing says a project without one
 * has a plan.
 *
 * What it asks of Moody goes to the chat (`requests.ts`, `useAsking.ts`), and the dashboard closes as
 * it does, so the person sees the answer and the approval card.
 * @module
 */
import { useState } from 'react';
import type { AdsOverview } from '../../lib/adsDepartment';
import { brand } from '../../lib/catalog';
import { countOf } from '../../lib/format';
import { Panel } from '../Panel';
import { PLACEHOLDER_TONE } from '../Placeholder';
import type { Ads } from '../useAds';
import { AdsDashboard } from './AdsDashboard';
import { coversPeriod, kindNote, readingText, resultKinds, spentText, unsummedText } from './figures';
import { BudgetBar, ReadFailure, ReadTime, StatTile } from './parts';
import { refreshRequest, setUpRequest } from './requests';
import type { Department } from './useDepartment';
import './ads.css';

/** Props of {@link AdsPanel}. */
interface AdsPanelProps {
  /** The project's plan, figures, and decisions. */
  department: Department;
  /** The project's ad accounts. */
  ads: Ads;
  /** Whether ads are for the person. */
  on: boolean;
  /** The project's name, which the dashboard is titled with. */
  projectName: string;
  /** Whether the panel is unfolded. */
  open: boolean;
  /** Folds or unfolds it. */
  onToggle: () => void;
  /** Asks Moody for something in the chat. */
  onAsk: (text: string) => void;
}

/**
 * Renders the panel, and the dashboard while it is open.
 *
 * @param props The component's props.
 * @returns The panel, or nothing where the project has no ads to show.
 */
export function AdsPanel({ department, ads, on, projectName, open, onToggle, onAsk }: AdsPanelProps) {
  const [dashboard, setDashboard] = useState(false);
  const { overview } = department;
  const accounts = ads.list;
  if (!on || department.missing || (accounts.length === 0 && (overview?.plan ?? null) === null)) {
    return null;
  }
  const spent = overview === null ? null : spentText(overview);

  /**
   * Asks Moody for something, closing the dashboard so the chat is in view.
   *
   * @param text The request.
   */
  function ask(text: string): void {
    setDashboard(false);
    onAsk(text);
  }

  return (
    <>
      <Panel title="Ads" open={open} onToggle={onToggle} badge={open || spent === null ? undefined : spent}>
        <div aria-busy={overview === null && department.error === null}>
          {overview === null ? (
            department.error === null ? (
              <Loading />
            ) : null
          ) : (
            <Summary
              overview={overview}
              onSetUp={() => {
                ask(setUpRequest(accounts));
              }}
              onRead={
                accounts.length === 0
                  ? null
                  : () => {
                      ask(refreshRequest(accounts));
                    }
              }
              onOpen={() => {
                setDashboard(true);
                void department.reload();
              }}
            />
          )}
          <ReadFailure department={department} />
        </div>
      </Panel>
      {overview === null ? null : (
        <AdsDashboard
          open={dashboard}
          onClose={() => {
            setDashboard(false);
          }}
          department={department}
          overview={overview}
          accounts={accounts}
          projectName={projectName}
          onAsk={ask}
        />
      )}
    </>
  );
}

/** Renders the quiet shapes of the panel while it loads: a line, the bar, and four tiles. */
function Loading() {
  return (
    <div aria-hidden="true">
      <div className={`h-5 w-2/3 rounded-md ${PLACEHOLDER_TONE}`} />
      <div className={`mt-2 h-1.5 w-full rounded-full ${PLACEHOLDER_TONE}`} />
      <div className="mt-5 grid grid-cols-2 gap-2">
        {['one', 'two', 'three', 'four'].map((tile) => (
          <div key={tile} className={`h-20 rounded-lg ${PLACEHOLDER_TONE}`} />
        ))}
      </div>
    </div>
  );
}

/** Props of {@link Summary}. */
interface SummaryProps {
  /** The overview. */
  overview: AdsOverview;
  /** Asks Moody to set the plan up. */
  onSetUp: () => void;
  /** Asks Moody to read the figures, or `null` where no account is left to read. */
  onRead: (() => void) | null;
  /** Opens the dashboard. */
  onOpen: () => void;
}

/**
 * Renders the panel's body from an overview.
 *
 * @param props The component's props.
 * @returns The body.
 */
function Summary({ overview, onSetUp, onRead, onOpen }: SummaryProps) {
  const { plan, period, reading, totals, previous, counts } = overview;
  const openButton = (
    <button type="button" className="btn btn-ghost btn-sm" aria-haspopup="dialog" onClick={onOpen}>
      Open dashboard
    </button>
  );
  if (plan === null) {
    return (
      <>
        <p className="text-sm text-muted">Tell {brand} what your ads are for and what to spend, and it works to that.</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <button type="button" className="btn btn-primary btn-sm" onClick={onSetUp}>
            Set up the plan
          </button>
          {reading === null && overview.decisions.length === 0 ? null : openButton}
        </div>
      </>
    );
  }
  const kinds = resultKinds(overview.campaigns, plan.currency);
  return (
    <>
      {period === null ? null : <BudgetBar period={period} overview={overview} />}
      {reading === null ? (
        <p className="mt-4 text-sm text-muted">
          {onRead === null
            ? 'No ad account is connected. Connect one under Socials to see figures here.'
            : `No figures yet. ${brand} reads them from your ad accounts when you ask.`}
        </p>
      ) : (
        <>
          {totals === null ? (
            <p className="mt-4 text-sm text-muted">{unsummedText(overview)} The dashboard shows each campaign.</p>
          ) : (
            <>
              <p className="mt-4 text-xs text-muted tabular-nums">Figures for {readingText(overview)}</p>
              <dl className="mt-2 grid grid-cols-2 gap-2">
                {plan.kpis.map((metric) => (
                  <StatTile
                    key={metric}
                    metric={metric}
                    totals={totals}
                    previous={previous}
                    currency={plan.currency}
                    note={kindNote(metric, kinds)}
                  />
                ))}
              </dl>
            </>
          )}
          <p className="mt-4 text-sm text-soft tabular-nums">
            {overview.campaigns.length === 0 ? (
              overview.unread_accounts.length === 0 ? 'No campaigns yet' : 'No campaigns in the accounts read'
            ) : (
              <>
                {countOf(counts.active, 'active campaign')} <span className="text-faint">·</span> {counts.paused} paused
              </>
            )}
          </p>
          {overview.mixed_currencies && totals !== null ? (
            <p className="mt-1 text-xs text-muted">Amounts count your {plan.currency} accounts only.</p>
          ) : null}
        </>
      )}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-x-3 gap-y-2">
        <ReadTime at={overview.read_at} />
        <div className="flex flex-wrap gap-2">
          {(!coversPeriod(overview) || overview.unread_accounts.length > 0) && onRead !== null ? (
            <button type="button" className="btn btn-primary btn-sm" onClick={onRead}>
              Read the figures
            </button>
          ) : null}
          {openButton}
        </div>
      </div>
    </>
  );
}
