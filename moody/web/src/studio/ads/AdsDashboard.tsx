/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The ads dashboard: everything known of a project's ads over the whole window, from the plan's
 * budget down to each campaign, what was decided, and the plan itself.
 *
 * It is a modal `<dialog>` opened with `showModal()`, as the media viewer is
 * (`viewer/MediaViewer.tsx`), so the studio under it stays mounted and inert (the transcript, the
 * draft, and a stream on the Screen go on), the focus stays inside it, Escape closes it, and the
 * focus goes back to what opened it. It is drawn from the document's body, since the right column
 * that holds the panel can be folded away or covered while it is open.
 *
 * Nothing here changes an ad platform. Each action hands its request to the chat (`requests.ts`), and
 * its bar, which stays in view with the age of the figures, says so once. The one thing it writes itself is the plan, which is
 * Moody's own record of what the person wants.
 * @module
 */
import { useEffect, useId, useRef } from 'react';
import { createPortal } from 'react-dom';
import { Megaphone, RefreshCw, X } from 'lucide-react';
import type { AdsOverview } from '../../lib/adsDepartment';
import type { AdAccount } from '../../lib/api';
import { brand } from '../../lib/catalog';
import { Notice } from '../Notice';
import { CampaignsTable } from './CampaignsTable';
import { DecisionLog } from './DecisionLog';
import { kindNote, kindsText, metricOrder, readingText, resultKinds, unsummedText } from './figures';
import { BudgetBar, ReadFailure, ReadTime, StatTile, UnreadLine } from './parts';
import { PlanForm } from './PlanForm';
import { refreshRequest, reviewRequest, setUpRequest } from './requests';
import type { Department } from './useDepartment';

/** Props of {@link AdsDashboard} and of what it holds. */
interface AdsDashboardProps {
  /** Whether it is open. */
  open: boolean;
  /** Called as it closes, by Escape or its close button. */
  onClose: () => void;
  /** The project's decisions, and the ways to read more and save the plan. */
  department: Department;
  /** The overview it shows. */
  overview: AdsOverview;
  /** The project's ad accounts. */
  accounts: readonly AdAccount[];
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
export function AdsDashboard(props: AdsDashboardProps) {
  const { open, onClose } = props;
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const dialog = ref.current;
    if (dialog === null) {
      return;
    }
    if (open && !dialog.open) {
      dialog.showModal();
      document.getElementById(titleId)?.focus();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open, titleId]);
  return createPortal(
    <dialog ref={ref} className="ads-dashboard" aria-labelledby={titleId} onClose={onClose}>
      {open ? <DashboardBody {...props} titleId={titleId} /> : null}
    </dialog>,
    document.body,
  );
}

/** Props of {@link DashboardBody}. */
interface DashboardBodyProps extends AdsDashboardProps {
  /** The identifier the title takes. */
  titleId: string;
}

/**
 * Renders the dashboard's bar and its sections.
 *
 * @param props The component's props.
 * @returns The content.
 */
function DashboardBody({ titleId, onClose, department, overview, accounts, projectName, onAsk }: DashboardBodyProps) {
  const { plan, period, reading, totals, previous } = overview;
  const figuresId = useId();
  const campaignsId = useId();
  const decisionsId = useId();
  const planId = useId();
  const connected = accounts.length > 0;
  // Figures are the plan's currency's; without a plan they are the one the campaigns share.
  const currency = plan?.currency ?? overview.campaigns[0]?.currency ?? '';
  const shown = totals === null ? [] : metricOrder(plan?.kpis ?? []).filter((metric) => totals[metric] !== null);
  const kinds = resultKinds(overview.campaigns, currency);
  const kindsLine = kindsText(kinds);
  return (
    <>
      <header className="ads-dashboard-bar">
        <div className="flex min-w-0 items-center gap-2.5">
          <Megaphone className="size-4 flex-none text-muted" aria-hidden="true" />
          <div className="flex min-w-0 items-baseline gap-2">
            <h2 id={titleId} tabIndex={-1} className="flex-none text-[0.9375rem] font-semibold tracking-tight outline-none">
              Ads
            </h2>
            <span className="min-w-0 truncate text-sm text-muted">{projectName}</span>
          </div>
        </div>
        <div className="ads-standing">
          <ReadTime at={overview.read_at} />
          <span>{brand} makes every change and asks you before each one</span>
        </div>
        <button type="button" className="icon-btn" aria-label="Close" title="Close" onClick={onClose}>
          <X aria-hidden="true" />
        </button>
      </header>
      <div className="ads-dashboard-scroll thin-scroll">
        <div className="ads-dashboard-page">
          <section aria-label="Overview" className="ads-head">
            <div className="min-w-0">
              <p className="text-xs text-muted">Objective</p>
              <p className="mt-1 max-w-[46rem] text-xl leading-7 font-semibold tracking-tight text-pretty break-words">
                {plan === null ? 'No plan yet' : plan.objective}
              </p>
              {plan === null ? (
                <p className="mt-2 max-w-[40rem] text-sm text-muted">
                  Set the objective, the budget, and what to judge it by, with {brand} in the chat or in the form at the end of
                  this page.
                </p>
              ) : null}
              {period === null ? null : (
                <div className="mt-5 max-w-[34rem]">
                  <BudgetBar period={period} overview={overview} />
                </div>
              )}
            </div>
            <div className="ads-actions">
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={plan !== null && !connected}
                  onClick={() => {
                    onAsk(plan === null ? setUpRequest(accounts) : reviewRequest(plan, accounts));
                  }}
                >
                  {plan === null ? 'Set up the plan' : `Review with ${brand}`}
                </button>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  disabled={!connected}
                  onClick={() => {
                    onAsk(refreshRequest(accounts));
                  }}
                >
                  <RefreshCw className="size-3.5" aria-hidden="true" />
                  Refresh figures
                </button>
              </div>
              {connected ? null : (
                <p className="max-w-[22rem] text-xs text-muted">
                  No ad account is connected. Connect one under Socials to read figures and change campaigns.
                </p>
              )}
            </div>
          </section>

          <ReadFailure department={department} />
          {overview.mixed_currencies && totals !== null ? (
            <Notice tone="info">
              Your accounts use more than one currency. The budget and the figures below count {currency} only; each campaign
              shows its own.
            </Notice>
          ) : null}

          <section aria-labelledby={figuresId}>
            <h3 id={figuresId} className="ads-title">
              Figures
              {reading === null ? null : (
                <span className="ads-title-count">
                  {readingText(overview)}
                  {totals === null || previous === null ? null : '. Changes are against as many days before.'}
                </span>
              )}
            </h3>
            {period === null && reading !== null ? (
              <div className="mb-3">
                <UnreadLine overview={overview} />
              </div>
            ) : null}
            {reading === null ? (
              <p className="text-sm text-muted">
                No figures yet. &ldquo;Refresh figures&rdquo; asks {brand} to read them from your ad accounts.
              </p>
            ) : totals === null ? (
              <p className="text-sm text-muted">{unsummedText(overview)} Each campaign below shows its own.</p>
            ) : shown.length === 0 ? (
              <p className="text-sm text-muted">The last reading had no totals. The ad platforms gave none for these accounts.</p>
            ) : (
              <>
                {kindsLine === null ? null : <p className="mb-3 max-w-[46rem] text-sm text-pretty text-muted">{kindsLine}</p>}
                <dl className="ads-tiles">
                  {shown.map((metric) => (
                    <StatTile
                      key={metric}
                      metric={metric}
                      totals={totals}
                      previous={previous}
                      currency={currency}
                      first={metric === plan?.kpis[0]}
                      note={kindNote(metric, kinds)}
                    />
                  ))}
                </dl>
              </>
            )}
          </section>

          <section aria-labelledby={campaignsId}>
            <h3 id={campaignsId} className="ads-title">
              Campaigns
              {overview.campaigns.length === 0 ? null : <span className="ads-title-count">{overview.campaigns.length}</span>}
            </h3>
            {overview.campaigns.length === 0 ? (
              <p className="text-sm text-muted">
                {overview.read_at === null
                  ? 'Campaigns show here once the figures are read.'
                  : overview.unread_accounts.length === 0
                    ? `No campaigns in these accounts yet. Ask ${brand} in the chat to plan the first one.`
                    : 'No campaigns in the accounts read.'}
              </p>
            ) : (
              <CampaignsTable
                campaigns={overview.campaigns}
                currency={currency}
                titledBy={campaignsId}
                canAsk={connected}
                onAsk={onAsk}
              />
            )}
          </section>

          <section aria-labelledby={decisionsId}>
            <h3 id={decisionsId} className="ads-title">
              Decisions
            </h3>
            <DecisionLog department={department} titledBy={decisionsId} />
          </section>

          <section aria-labelledby={planId}>
            <h3 id={planId} className="ads-title">
              Plan
            </h3>
            <PlanForm plan={plan} accounts={accounts} onSave={department.savePlan} />
          </section>
        </div>
      </div>
    </>
  );
}
