/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The pricing strategy section (`GET /v1/admin/offers`): what the public page offers now, and the
 * switches to change it.
 *
 * It opens on the public answer as it stands (the control plane's own `GET /v1/offers`, computed
 * server-side): each plan's card on each interval with the price crossed out, the promotion, and
 * what follows it, and the banner. Below are the plans with their current version and any
 * scheduled one, the promotions (scheduled, running, and ended, with the period's redemptions and
 * discounts), the perks (with what each cost Moody and the credits it waived in the period), the
 * showcase models and the toggle the page starts on, the period's report, and the Stripe sync.
 *
 * Every change goes through a dialog or a confirmation and through {@link OfferWrite}: the control
 * plane checks it and answers with a sentence where it refuses, which the dialog shows as it is,
 * and the section reads the strategy again after every write, whether it went through or not, so
 * what is listed is always the control plane's. A refused password closes the page as every
 * other read's does. The section reads on its own, beside the rest of the page, so a control plane
 * deployed before these routes leaves the rest of the page working and says so here alone.
 *
 * Times are shown in the operator's zone, their UTC value on hover; money in dollars from the
 * answer's cents, and credits whole, as everywhere on the page.
 * @module
 */
import { ArrowDown, ArrowUp, Plus, RefreshCw, X } from 'lucide-react';
import { useCallback, useEffect, useState, type ReactNode } from 'react';
import { brand } from '../lib/catalog';
import { cx } from '../lib/cx';
import { creditCount, price, shortDateTime } from '../lib/format';
import {
  AdminError,
  type AdminClient,
  type AdminOffers,
  type AdminPerk,
  type AdminPlan,
  type AdminPromotion,
  type BillingInterval,
  type OfferState,
  type OfferWrite,
  type Period,
  type PreviewPlan,
  type PreviewPrice,
  type StripeSyncObject,
} from './api';
import { ConfirmDialog, Moment } from './OfferFields';
import { PerkDialog, type PerkDialogMode } from './PerkDialog';
import { PlanVersionDialog, type PlanDialogMode } from './PlanVersionDialog';
import { PromotionDialog, type PromotionDialogMode } from './PromotionDialog';
import {
  cents,
  endOf,
  lengthText,
  monthsFreeText,
  MOST_SHOWCASE,
  perCredit,
  perCreditText,
  perkSentence,
  promotionTerms,
  scheduledVersions,
  unitText,
  utcText,
  versionAt,
} from './strategy';
import { Table, type Column } from './Table';
import { useNow } from './useNow';

/** How each state of a window is shown. */
const STATE_LOOKS: Record<OfferState, { dot: string; label: string; order: number }> = {
  running: { dot: 'dot-live', label: 'Running', order: 0 },
  scheduled: { dot: 'dot-busy', label: 'Scheduled', order: 1 },
  ended: { dot: 'dot-idle', label: 'Ended', order: 2 },
};

/** The operator's time zone, as the browser names it. */
const ZONE = new Intl.DateTimeFormat().resolvedOptions().timeZone;

/** What a confirmation asks. */
interface ConfirmAsk {
  /** Its title. */
  title: string;
  /** What it says. */
  body: ReactNode;
  /** The button that takes the switch. */
  action: string;
  /** Takes it. */
  run: () => Promise<unknown>;
}

/** Props of {@link OffersSection}. */
interface OffersSectionProps {
  /** Reads and writes the admin routes. */
  client: AdminClient;
  /** The period the report covers. */
  period: Period;
  /** The period as a phrase, such as `in the last 7 days`. */
  phrase: string;
  /** Changes whenever the page is read again, which reads the section again too. */
  readKey: string;
  /** Closes the page for a refused password. */
  onPasswordRefused: (error: AdminError) => void;
}

/**
 * Whether a refusal is the password's, which closes the page.
 *
 * @param error What a request rejected with.
 * @returns `true` for a 401 or a 429.
 */
function isPasswordRefusal(error: unknown): error is AdminError {
  return error instanceof AdminError && (error.status === 401 || error.status === 429);
}

/**
 * Renders a part of the section: its title, its actions, and what it shows.
 *
 * @param props The component's props.
 * @param props.title The part's title.
 * @param props.actions Its buttons, if any.
 * @param props.children What it shows.
 * @returns The part.
 */
function Part({ title, actions, children }: { title: string; actions?: ReactNode; children: ReactNode }) {
  return (
    <div className="admin-pricing-block">
      <div className="admin-part-head">
        <h3 className="admin-breakdown-title">{title}</h3>
        {actions}
      </div>
      {children}
    </div>
  );
}

/**
 * Renders where a window stands, with when it starts or ends.
 *
 * @param props The component's props.
 * @param props.offer The promotion or perk.
 * @returns The status.
 */
function StateCell({ offer }: { offer: { state: OfferState; starts_at: string; ends_at: string; ended_at: string | null } }) {
  const look = STATE_LOOKS[offer.state];
  const now = useNow();
  const when =
    offer.state === 'running'
      ? `ends in ${lengthText(endOf(offer) - now)}`
      : offer.state === 'scheduled'
        ? `starts in ${lengthText(Date.parse(offer.starts_at) - now)}`
        : offer.ended_at !== null && Date.parse(offer.ended_at) < Date.parse(offer.ends_at)
          ? 'ended early'
          : null;
  return (
    <span className="admin-stack">
      <span className="admin-status">
        <span className={`dot ${look.dot}`} aria-hidden="true" />
        {look.label}
      </span>
      {when !== null && <span className="admin-sub">{when}</span>}
    </span>
  );
}

/**
 * Renders a window: its start and its end, and an early end where there was one.
 *
 * @param props The component's props.
 * @param props.offer The promotion or perk.
 * @returns The window.
 */
function WindowCell({ offer }: { offer: { starts_at: string; ends_at: string; ended_at: string | null } }) {
  const early = offer.ended_at !== null && Date.parse(offer.ended_at) < Date.parse(offer.ends_at);
  return (
    <span className="admin-stack">
      <span>
        <Moment at={offer.starts_at} /> → {early && offer.ended_at !== null ? <Moment at={offer.ended_at} /> : <Moment at={offer.ends_at} />}
      </span>
      <span className="admin-sub">
        {early ? (
          <>
            set to end <Moment at={offer.ends_at} />
          </>
        ) : (
          lengthText(Date.parse(offer.ends_at) - Date.parse(offer.starts_at))
        )}
      </span>
    </span>
  );
}

/**
 * Names the plans an offer covers.
 *
 * @param ids The plans' ids, or `null` for every plan on sale.
 * @param plans Every plan.
 * @returns Text such as `Plus, Ultra`.
 */
function planNames(ids: string[] | null, plans: AdminPlan[]): string {
  return ids === null ? 'Every plan on sale' : ids.map((id) => plans.find((plan) => plan.id === id)?.name ?? id).join(', ');
}

/**
 * Renders one card of the public page as it stands: the crossed-out price, the price shown large,
 * and the lines beneath it, where a promotion that sets prices is named by the saving the card shows.
 *
 * @param props The component's props.
 * @param props.quote The price on one interval, or `null` where the interval is not sold.
 * @returns The card's text.
 */
function CardCell({ quote }: { quote: PreviewPrice | null }) {
  if (quote === null) {
    return <span className="admin-sub">Not sold</span>;
  }
  const yearly = quote.interval === 'year';
  const notes: string[] = [];
  if (yearly) {
    notes.push(`${cents(quote.pay_now_cents)} now`);
    if (quote.months_free !== null && quote.months_free > 0) {
      notes.push(monthsFreeText(quote.months_free));
    }
  }
  if (quote.promotion !== null) {
    const span = yearly ? 'the first year' : `${String(quote.promotion.months ?? 0)} months`;
    notes.push(`${quote.promotion.headline}: ${String(quote.promotion.percent_off ?? quote.saving_percent)}% off ${span}, until ${shortDateTime(quote.promotion.ends_at)}`);
  }
  if (quote.then !== null) {
    notes.push(`then ${cents(quote.then.cents)}/${quote.then.interval}`);
  }
  const crossed = quote.compare_at;
  return (
    <span className="admin-stack">
      <span className="admin-card-price">
        {crossed !== null && (
          <s
            className="admin-crossed"
            aria-label={`${crossed.kind === 'monthly_price' ? 'Monthly billing price' : 'Regular price'}, ${cents(crossed.cents)}`}
          >
            {cents(crossed.cents)}
          </s>
        )}
        <strong>{cents(quote.display_per_month_cents)}</strong>
        <span className="admin-sub">{yearly ? '/mo, billed annually' : '/mo'}</span>
        {quote.saving_percent > 0 && <span className="admin-saving">{`−${String(quote.saving_percent)}%`}</span>}
      </span>
      {notes.length > 0 && <span className="admin-sub">{notes.join(' · ')}</span>}
    </span>
  );
}

/**
 * Renders a small action in a table's cell.
 *
 * @param props The component's props.
 * @param props.label What it says.
 * @param props.onClick What it does.
 * @param props.danger Whether it takes something away.
 * @returns The button.
 */
function RowAction({ label, onClick, danger = false }: { label: string; onClick: () => void; danger?: boolean }) {
  return (
    <button type="button" className={cx('admin-row-action', danger && 'admin-row-action-danger')} onClick={onClick}>
      {label}
    </button>
  );
}

/**
 * Renders the pricing strategy section.
 *
 * @param props The component's props.
 * @returns The section.
 */
export function OffersSection({ client, period, phrase, readKey, onPasswordRefused }: OffersSectionProps) {
  const [offers, setOffers] = useState<AdminOffers | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [reads, setReads] = useState(0);
  const [planDialog, setPlanDialog] = useState<PlanDialogMode | null>(null);
  const [promotionDialog, setPromotionDialog] = useState<PromotionDialogMode | null>(null);
  const [perkDialog, setPerkDialog] = useState<PerkDialogMode | null>(null);
  const [confirm, setConfirm] = useState<ConfirmAsk | null>(null);

  useEffect(() => {
    let current = true;
    client.offers(period).then(
      (read) => {
        if (current) {
          setOffers(read);
          setProblem(null);
        }
      },
      (error: unknown) => {
        if (!current) {
          return;
        }
        if (isPasswordRefusal(error)) {
          onPasswordRefused(error);
        } else {
          setProblem(error instanceof Error ? error.message : 'The pricing strategy could not be read.');
        }
      },
    );
    return () => {
      current = false;
    };
  }, [client, period, readKey, reads, onPasswordRefused]);

  const write = useCallback<OfferWrite>(
    async <T,>(action: (each: AdminClient) => Promise<T>): Promise<T> => {
      try {
        return await action(client);
      } catch (error) {
        if (isPasswordRefusal(error)) {
          onPasswordRefused(error);
        }
        throw error;
      } finally {
        setReads((count) => count + 1);
      }
    },
    [client, onPasswordRefused],
  );

  const head = (
    <div className="admin-strategy-head">
      <div className="admin-pricing-head">
        <h2 id="strategy-title" className="admin-pricing-title">
          Pricing strategy
        </h2>
        <p className="admin-note">
          {`What the public page offers now, and the switches to test it. The control plane checks every change and says why where it refuses. ${ZONE === 'UTC' ? 'Times are in UTC.' : `Times are in ${ZONE}; hover one for UTC.`}`}
        </p>
      </div>
      {offers !== null && (
        <div className="admin-strategy-actions">
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => {
              setPlanDialog({ kind: 'create' });
            }}
          >
            <Plus className="size-4" aria-hidden="true" />
            New plan
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => {
              setPromotionDialog({ kind: 'create' });
            }}
          >
            <Plus className="size-4" aria-hidden="true" />
            New promotion
          </button>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => {
              setPerkDialog({ kind: 'create' });
            }}
          >
            <Plus className="size-4" aria-hidden="true" />
            New perk
          </button>
        </div>
      )}
    </div>
  );

  return (
    <section className="admin-card admin-pricing admin-strategy" aria-labelledby="strategy-title">
      {head}
      {problem !== null && (
        <p className="admin-problem" role="alert">
          {problem}
        </p>
      )}
      {offers !== null && !offers.migrated && (
        <p className="admin-problem" role="alert">
          The pricing migration is not applied on this database, so the plans below are the catalog’s and every change is
          refused until it is.
        </p>
      )}
      {offers === null ? (
        problem === null && <p className="admin-pricing-pending">Reading the pricing strategy…</p>
      ) : (
        <Strategy
          offers={offers}
          phrase={phrase}
          write={write}
          onPlan={setPlanDialog}
          onPromotion={setPromotionDialog}
          onPerk={setPerkDialog}
          onConfirm={setConfirm}
        />
      )}
      {offers !== null && (
        <>
          <PlanVersionDialog
            mode={planDialog}
            offers={offers}
            write={write}
            onClose={() => {
              setPlanDialog(null);
            }}
          />
          <PromotionDialog
            mode={promotionDialog}
            offers={offers}
            write={write}
            onClose={() => {
              setPromotionDialog(null);
            }}
          />
          <PerkDialog
            mode={perkDialog}
            offers={offers}
            write={write}
            onClose={() => {
              setPerkDialog(null);
            }}
          />
        </>
      )}
      <ConfirmDialog
        ask={confirm}
        onClose={() => {
          setConfirm(null);
        }}
      />
    </section>
  );
}

/** Props of {@link Strategy}. */
interface StrategyProps {
  /** The strategy as last read. */
  offers: AdminOffers;
  /** The period as a phrase. */
  phrase: string;
  /** Sends a write. */
  write: OfferWrite;
  /** Opens the plan dialog. */
  onPlan: (mode: PlanDialogMode) => void;
  /** Opens the promotion dialog. */
  onPromotion: (mode: PromotionDialogMode) => void;
  /** Opens the perk dialog. */
  onPerk: (mode: PerkDialogMode) => void;
  /** Asks before a switch. */
  onConfirm: (ask: ConfirmAsk) => void;
}

/**
 * Renders the strategy once it is read: the public page, the plans, the promotions, the perks,
 * and the settings, report, and sync.
 *
 * @param props The component's props.
 * @returns The parts.
 */
function Strategy({ offers, phrase, write, onPlan, onPromotion, onPerk, onConfirm }: StrategyProps) {
  const now = Date.parse(offers.now);
  const floor = offers.cost_floor_usd_per_credit;
  const preview = offers.preview;

  const previewColumns: Column<PreviewPlan>[] = [
    {
      id: 'plan',
      label: 'Plan',
      render: (plan) => (
        <span className="admin-stack">
          <span className="font-semibold">{plan.name}</span>
          <span className="admin-sub">{`v${String(plan.version)} · ${creditCount(plan.credits_per_month)} credits/mo`}</span>
        </span>
      ),
    },
    { id: 'month', label: 'Monthly card', render: (plan) => <CardCell quote={plan.prices.month} /> },
    { id: 'year', label: 'Annual card', render: (plan) => <CardCell quote={plan.prices.year} /> },
    {
      id: 'examples',
      label: 'About, a month',
      render: (plan) =>
        plan.examples.length === 0 ? (
          <span className="admin-sub">No showcase</span>
        ) : (
          <span className="admin-stack">
            {plan.examples.map((example) => (
              <span key={example.model} className="admin-sub">
                {`${creditCount(example.about)} ${example.unit === 'image' ? 'images' : 's of video'} · ${example.label}`}
              </span>
            ))}
          </span>
        ),
    },
    {
      id: 'perks',
      label: 'Perks',
      render: (plan) =>
        plan.perks.length === 0 ? (
          <span className="admin-sub">—</span>
        ) : (
          <span className="admin-stack">
            {plan.perks.map((id) => (
              <span key={id} className="admin-sub">
                {preview.perks.find((perk) => perk.id === id)?.headline ?? id}
              </span>
            ))}
          </span>
        ),
    },
  ];

  /**
   * Asks before taking a plan off sale or putting it back.
   *
   * @param plan The plan.
   */
  const askSale = (plan: AdminPlan): void => {
    const subscribers = plan.subscribers.month + plan.subscribers.year;
    onConfirm(
      plan.on_sale
        ? {
            title: `Retire ${plan.name}?`,
            body: (
              <p>
                {`New subscribers can no longer pick it, and the page stops showing it. Its ${String(subscribers)} ${subscribers === 1 ? 'subscriber keeps' : 'subscribers keep'} it at their version’s price and credits until they change plan. It can be put on sale again.`}
              </p>
            ),
            action: 'Retire',
            run: () => write((each) => each.updatePlan(plan.id, { on_sale: false })),
          }
        : {
            title: `Put ${plan.name} on sale?`,
            body: <p>{`The page offers it again from now, at its current version, v${String(plan.current_version)}.`}</p>,
            action: 'Put on sale',
            run: () => write((each) => each.updatePlan(plan.id, { on_sale: true })),
          },
    );
  };

  const planColumns: Column<AdminPlan>[] = [
    {
      id: 'plan',
      label: 'Plan',
      sort: (plan) => plan.sort,
      className: 'admin-item-cell',
      render: (plan) => (
        <span className="admin-stack">
          <span className="admin-name-line">
            <span className="font-semibold">{plan.name}</span>
            {plan.featured && <span className="admin-tag">Featured</span>}
            {!plan.on_sale && <span className="admin-tag admin-tag-off">Off sale</span>}
          </span>
          <span className="admin-sub">{`${plan.id} · place ${String(plan.sort)}`}</span>
        </span>
      ),
    },
    {
      id: 'version',
      label: 'Version',
      render: (plan) => {
        const current = versionAt(plan, now);
        const next = scheduledVersions(plan, now)[0];
        return (
          <span className="admin-stack">
            <span>
              {`v${String(plan.current_version)}`}
              {current !== undefined && (
                <span className="admin-sub">
                  {' since '}
                  <Moment at={current.effective_at} />
                </span>
              )}
            </span>
            {next !== undefined && (
              <span className="admin-sub admin-scheduled">
                {`v${String(next.version)} at ${cents(next.monthly_cents)} from `}
                <Moment at={next.effective_at} />
              </span>
            )}
          </span>
        );
      },
    },
    {
      id: 'monthly',
      label: 'Monthly',
      numeric: true,
      render: (plan) => {
        const current = versionAt(plan, now);
        return current === undefined ? '—' : cents(current.monthly_cents);
      },
    },
    {
      id: 'annual',
      label: 'Annual',
      numeric: true,
      render: (plan) => {
        const current = versionAt(plan, now);
        if (current === undefined || current.annual_cents === null) {
          return <span className="admin-sub">Not sold</span>;
        }
        const perMonth = Math.round(current.annual_cents / 12);
        return (
          <span className="admin-stack">
            <span>{cents(current.annual_cents)}</span>
            <span className="admin-sub">{`${cents(perMonth)}/mo · ${monthsFreeText(Math.floor((12 * current.monthly_cents - current.annual_cents) / current.monthly_cents))}`}</span>
          </span>
        );
      },
    },
    {
      id: 'credits',
      label: 'Credits/mo',
      numeric: true,
      render: (plan) => {
        const current = versionAt(plan, now);
        return current === undefined ? '—' : creditCount(current.credits);
      },
    },
    {
      id: 'per_credit',
      label: 'A credit sells for',
      numeric: true,
      render: (plan) => {
        const current = versionAt(plan, now);
        if (current === undefined) {
          return '—';
        }
        const monthly = perCredit(current.monthly_cents, current.credits);
        const annual = current.annual_cents === null ? null : perCredit(current.annual_cents / 12, current.credits);
        return (
          <span className="admin-stack">
            <span data-below={monthly < floor}>{`${perCreditText(monthly)} mo`}</span>
            {annual !== null && <span className="admin-sub" data-below={annual < floor}>{`${perCreditText(annual)} yr`}</span>}
          </span>
        );
      },
    },
    {
      id: 'subscribers',
      label: 'Subscribers',
      numeric: true,
      sort: (plan) => plan.subscribers.month + plan.subscribers.year,
      render: (plan) => (
        <span className="admin-stack">
          <span>{(plan.subscribers.month + plan.subscribers.year).toLocaleString('en-US')}</span>
          <span className="admin-sub">{`${String(plan.subscribers.month)} mo · ${String(plan.subscribers.year)} yr`}</span>
        </span>
      ),
    },
    {
      id: 'actions',
      label: 'Change',
      render: (plan) => {
        const current = versionAt(plan, now);
        return (
          <span className="admin-row-actions">
            <RowAction
              label="New version"
              onClick={() => {
                onPlan({ kind: 'version', plan });
              }}
            />
            {current?.annual_cents === null && (
              <RowAction
                label="Add annual"
                onClick={() => {
                  onPlan({ kind: 'annual', plan, version: current });
                }}
              />
            )}
            <RowAction
              label="Details"
              onClick={() => {
                onPlan({ kind: 'details', plan });
              }}
            />
            <RowAction
              label={plan.on_sale ? 'Retire' : 'Put on sale'}
              danger={plan.on_sale}
              onClick={() => {
                askSale(plan);
              }}
            />
          </span>
        );
      },
    },
  ];

  /**
   * Renders a plan's versions, newest first, with a delete for one not yet in effect.
   *
   * @param plan The plan.
   * @returns The versions.
   */
  const versionsOf = (plan: AdminPlan): ReactNode => (
    <div className="admin-versions">
      <table className="admin-table" aria-label={`${plan.name} versions`}>
        <thead>
          <tr>
            <th scope="col">Version</th>
            <th scope="col">Takes over</th>
            <th scope="col" className="num">
              Monthly
            </th>
            <th scope="col" className="num">
              Annual
            </th>
            <th scope="col" className="num">
              Credits/mo
            </th>
            <th scope="col" className="num">
              Subscribers
            </th>
            <th scope="col">Stripe Prices</th>
            <th scope="col">
              <span className="sr-only">Change</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {[...plan.versions]
            .sort((a, b) => b.version - a.version)
            .map((version) => {
              const pending = Date.parse(version.effective_at) > now;
              return (
                <tr key={version.version}>
                  <td>
                    {`v${String(version.version)}`}
                    {version.version === plan.current_version && <span className="admin-tag">Current</span>}
                    {pending && <span className="admin-tag">Scheduled</span>}
                  </td>
                  <td>
                    <Moment at={version.effective_at} />
                  </td>
                  <td className="num">{cents(version.monthly_cents)}</td>
                  <td className="num">{version.annual_cents === null ? '—' : cents(version.annual_cents)}</td>
                  <td className="num">{creditCount(version.credits)}</td>
                  <td className="num">{version.subscribers.toLocaleString('en-US')}</td>
                  <td className="admin-sub">
                    {[version.stripe.month, version.stripe.year].every((id) => id === null)
                      ? 'Made at first checkout or sync'
                      : [version.stripe.month, version.stripe.year].filter((id) => id !== null).join(' · ')}
                  </td>
                  <td>
                    {pending && (
                      <RowAction
                        label="Delete"
                        danger
                        onClick={() => {
                          onConfirm({
                            title: `Delete ${plan.name} v${String(version.version)}?`,
                            body: (
                              <p>
                                {`It would have taken over at ${utcText(version.effective_at)}. Nobody is on it yet; ${plan.name} stays on v${String(plan.current_version)}.`}
                              </p>
                            ),
                            action: 'Delete version',
                            run: () => write((each) => each.deleteVersion(plan.id, version.version)),
                          });
                        }}
                      />
                    )}
                  </td>
                </tr>
              );
            })}
        </tbody>
      </table>
    </div>
  );

  const promotionColumns: Column<AdminPromotion>[] = [
    {
      id: 'promotion',
      label: 'Promotion',
      className: 'admin-item-cell',
      sort: (promotion) => promotion.name,
      render: (promotion) => (
        <span className="admin-stack">
          <span className="font-semibold">{promotion.name}</span>
          <span className="admin-sub">{`“${promotion.headline}”`}</span>
        </span>
      ),
    },
    {
      id: 'state',
      label: 'State',
      sort: (promotion) => STATE_LOOKS[promotion.state].order * 1e13 + Date.parse(promotion.starts_at),
      render: (promotion) => <StateCell offer={promotion} />,
    },
    {
      id: 'offer',
      label: 'Offer',
      render: (promotion) => (
        <span className="admin-stack">
          <span>{promotionTerms(promotion, offers.plans)}</span>
          <span className="admin-sub">
            {`${planNames(promotion.plan_ids, offers.plans)}${promotion.max_redemptions === null ? '' : ` · at most ${creditCount(promotion.max_redemptions)}`}${promotion.accepted_below_cost ? ' · below cost, accepted' : ''}`}
          </span>
        </span>
      ),
    },
    { id: 'window', label: 'Window', render: (promotion) => <WindowCell offer={promotion} /> },
    {
      id: 'redemptions',
      label: 'Redemptions',
      numeric: true,
      sort: (promotion) => promotion.redemptions,
      render: (promotion) => promotion.redemptions.toLocaleString('en-US'),
    },
    {
      id: 'discount',
      label: 'Discount given',
      numeric: true,
      sort: (promotion) => promotion.discount_cents,
      render: (promotion) => cents(promotion.discount_cents),
    },
    {
      id: 'actions',
      label: 'Change',
      render: (promotion) =>
        promotion.state === 'ended' ? null : (
          <span className="admin-row-actions">
            <RowAction
              label="Edit"
              onClick={() => {
                onPromotion({ kind: 'edit', promotion });
              }}
            />
            <RowAction
              label={promotion.state === 'running' ? 'End now' : 'Cancel'}
              danger
              onClick={() => {
                onConfirm({
                  title: `${promotion.state === 'running' ? 'End' : 'Cancel'} “${promotion.name}” now?`,
                  body: (
                    <p>
                      {promotion.state === 'running'
                        ? 'Checkout stops attaching its discount now, and the cards and banner drop it. Subscriptions already started with it keep their discount; a checkout opened before now completes at its price. It cannot be started again.'
                        : 'It will not start. It cannot be scheduled again; make another to run it later.'}
                    </p>
                  ),
                  action: promotion.state === 'running' ? 'End now' : 'Cancel it',
                  run: () => write((each) => each.endPromotion(promotion.id)),
                });
              }}
            />
          </span>
        ),
    },
  ];

  const perkColumns: Column<AdminPerk>[] = [
    {
      id: 'perk',
      label: 'Perk',
      className: 'admin-item-cell',
      sort: (perk) => perk.name,
      render: (perk) => (
        <span className="admin-stack">
          <span className="font-semibold">{perk.headline}</span>
          <span className="admin-sub">{perk.name}</span>
        </span>
      ),
    },
    {
      id: 'state',
      label: 'Claims',
      sort: (perk) => STATE_LOOKS[perk.state].order * 1e13 + Date.parse(perk.starts_at),
      render: (perk) => <StateCell offer={perk} />,
    },
    {
      id: 'terms',
      label: 'Fair use',
      render: (perk) => (
        <span className="admin-stack">
          <span>{perkSentence({ label: perk.model_label, unit: perk.unit, days: perk.days, day_cap: perk.day_cap, period_cap: perk.period_cap })}</span>
          <span className="admin-sub">{`${planNames(perk.plan_ids, offers.plans)}${perk.new_subscribers_only ? ' · new subscribers only' : ''}`}</span>
        </span>
      ),
    },
    { id: 'window', label: 'Claim window', render: (perk) => <WindowCell offer={perk} /> },
    {
      id: 'use',
      label: 'Use',
      numeric: true,
      sort: (perk) => perk.units,
      render: (perk) => (
        <span className="admin-stack">
          <span>{`${creditCount(perk.units)} ${unitText(perk.unit, perk.units)}`}</span>
          <span className="admin-sub">{`${perk.uses.toLocaleString('en-US')} uses · ${String(perk.claims)} accounts · ${String(perk.capped_accounts)} at a cap`}</span>
        </span>
      ),
    },
    {
      id: 'cost',
      label: `Cost to ${brand}`,
      numeric: true,
      sort: (perk) => perk.cost_usd,
      render: (perk) => price(perk.cost_usd),
    },
    {
      id: 'waived',
      label: 'Credits waived',
      numeric: true,
      sort: (perk) => perk.credits_waived,
      render: (perk) => creditCount(perk.credits_waived),
    },
    {
      id: 'actions',
      label: 'Change',
      render: (perk) =>
        perk.state === 'ended' ? null : (
          <span className="admin-row-actions">
            <RowAction
              label="Edit"
              onClick={() => {
                onPerk({ kind: 'edit', perk });
              }}
            />
            <RowAction
              label="Switch off"
              danger
              onClick={() => {
                onConfirm({
                  title: `Switch off “${perk.headline}”?`,
                  body: (
                    <p>
                      No account can claim it from now, and the page stops offering it. Accounts that claimed it keep it for
                      their days, up to its caps, as the page promised them.
                    </p>
                  ),
                  action: 'Switch off',
                  run: () => write((each) => each.endPerk(perk.id)),
                });
              }}
            />
          </span>
        ),
    },
  ];

  const redemptions = offers.promotions.reduce((sum, promotion) => sum + promotion.redemptions, 0);
  const discounts = offers.promotions.reduce((sum, promotion) => sum + promotion.discount_cents, 0);
  const report: { name: string; value: string; total?: boolean }[] = [
    { name: 'Promotion redemptions', value: redemptions.toLocaleString('en-US') },
    { name: 'Discounts given', value: cents(discounts) },
    { name: 'Free perk uses', value: offers.perks.reduce((sum, perk) => sum + perk.uses, 0).toLocaleString('en-US') },
    { name: `Perk cost to ${brand}`, value: price(offers.perks.reduce((sum, perk) => sum + perk.cost_usd, 0)) },
    { name: 'Credits waived by perks', value: creditCount(offers.perks.reduce((sum, perk) => sum + perk.credits_waived, 0)) },
    { name: 'Accounts at a perk cap', value: offers.perks.reduce((sum, perk) => sum + perk.capped_accounts, 0).toLocaleString('en-US') },
    { name: 'Annual credits granted', value: creditCount(offers.annual.granted_credits) },
    { name: 'Annual credits pending', value: creditCount(offers.annual.pending_credits), total: true },
  ];

  const banner = preview.banner;
  return (
    <>
      <Part title="On the public page now">
        <p className="admin-note admin-part-note">
          {banner === null
            ? 'No banner: no promotion runs.'
            : `Banner: “${banner.headline}”, up to ${String(banner.up_to_percent)}% off, ends ${shortDateTime(banner.ends_at)} (${utcText(banner.ends_at)}).`}
          {` Toggle opens on ${preview.default_interval === 'year' ? 'annual' : 'monthly'}; save up to ${String(preview.max_saving_percent.year)}% annual, ${String(preview.max_saving_percent.month)}% monthly.`}
          {!preview.billing && ' Payments are switched off: the page lists the plans with no checkout.'}
        </p>
        <Table
          label="The public page's cards"
          columns={previewColumns}
          rows={preview.plans}
          rowKey={(plan) => plan.id}
          initialSort={{ column: 'plan', direction: 'asc' }}
          empty="No plan is on sale, so the page offers none."
        />
      </Part>

      <Part title="Plans">
        <Table
          label="Plans"
          columns={planColumns}
          rows={offers.plans}
          rowKey={(plan) => plan.id}
          initialSort={{ column: 'plan', direction: 'asc' }}
          empty="No plans."
          detail={versionsOf}
        />
        <p className="admin-note admin-pricing-foot">
          {`A version never changes once it is in effect; subscribers stay on theirs. The cost floor is ${perCreditText(floor)} a credit; a price under it is marked.`}
        </p>
      </Part>

      <Part title={`Promotions · redemptions ${phrase}`}>
        <Table
          label="Promotions"
          columns={promotionColumns}
          rows={offers.promotions}
          rowKey={(promotion) => promotion.id}
          initialSort={{ column: 'state', direction: 'asc' }}
          empty="No promotions yet."
        />
      </Part>

      <Part title={`Perks · use ${phrase}`}>
        <Table
          label="Perks"
          columns={perkColumns}
          rows={offers.perks}
          rowKey={(perk) => perk.id}
          initialSort={{ column: 'state', direction: 'asc' }}
          empty="No perks yet."
        />
      </Part>

      <div className="admin-pricing-grid">
        <Part title="Showcase">
          <ShowcaseEditor key={`${offers.settings.showcase.join()}:${offers.settings.default_interval}`} offers={offers} write={write} />
        </Part>
        <Part title={`Report ${phrase}`}>
          <ul className="admin-counts admin-pricing-credits">
            {report.map((row) => (
              <li key={row.name} data-total={row.total === true}>
                <span>{row.name}</span>
                <span>{row.value}</span>
              </li>
            ))}
          </ul>
          <p className="admin-note admin-pricing-foot">
            Pending annual credits are the monthly grants still to come on paid annual years.
          </p>
        </Part>
        <Part title="Stripe">
          <StripeSync write={write} />
        </Part>
      </div>
    </>
  );
}

/** Props of {@link ShowcaseEditor}. */
interface ShowcaseEditorProps {
  /** The strategy as last read. */
  offers: AdminOffers;
  /** Sends a write. */
  write: OfferWrite;
}

/**
 * Renders the showcase: the models whose "about N" lines the plans show, in order, and the
 * interval the page's toggle opens on, saved together.
 *
 * @param props The component's props.
 * @returns The editor.
 */
function ShowcaseEditor({ offers, write }: ShowcaseEditorProps) {
  const [showcase, setShowcase] = useState(offers.settings.showcase);
  const [interval, setOpensOn] = useState<BillingInterval>(offers.settings.default_interval);
  const [note, setNote] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const changed = showcase.join() !== offers.settings.showcase.join() || interval !== offers.settings.default_interval;
  const left = offers.models.filter((model) => !showcase.includes(model.id));
  const nameOf = (id: string): string => offers.models.find((model) => model.id === id)?.name ?? id;

  /**
   * Moves a model one place.
   *
   * @param index Its place.
   * @param step `-1` up, `1` down.
   */
  const move = (index: number, step: number): void => {
    const next = [...showcase];
    const [moved] = next.splice(index, 1);
    if (moved !== undefined) {
      next.splice(index + step, 0, moved);
      setShowcase(next);
    }
  };

  return (
    <div className="admin-showcase">
      {showcase.length === 0 ? (
        <p className="admin-note">No models: the plans show no “about N” lines.</p>
      ) : (
        <ol className="admin-showcase-list">
          {showcase.map((id, index) => (
            <li key={id}>
              <span className="admin-showcase-name">{nameOf(id)}</span>
              <button
                type="button"
                className="admin-icon-button"
                aria-label={`Move ${nameOf(id)} up`}
                disabled={index === 0}
                onClick={() => {
                  move(index, -1);
                }}
              >
                <ArrowUp className="size-3.5" aria-hidden="true" />
              </button>
              <button
                type="button"
                className="admin-icon-button"
                aria-label={`Move ${nameOf(id)} down`}
                disabled={index === showcase.length - 1}
                onClick={() => {
                  move(index, 1);
                }}
              >
                <ArrowDown className="size-3.5" aria-hidden="true" />
              </button>
              <button
                type="button"
                className="admin-icon-button"
                aria-label={`Remove ${nameOf(id)}`}
                onClick={() => {
                  setShowcase(showcase.filter((each) => each !== id));
                }}
              >
                <X className="size-3.5" aria-hidden="true" />
              </button>
            </li>
          ))}
        </ol>
      )}
      <label className="admin-form-row">
        <span className="sr-only">Add a model</span>
        <select
          className="field admin-form-input"
          value=""
          disabled={showcase.length >= MOST_SHOWCASE || left.length === 0}
          onChange={(event) => {
            if (event.target.value !== '') {
              setShowcase([...showcase, event.target.value]);
            }
          }}
        >
          <option value="">{showcase.length >= MOST_SHOWCASE ? `At most ${String(MOST_SHOWCASE)} models` : 'Add a model…'}</option>
          {left.map((model) => (
            <option key={model.id} value={model.id}>
              {`${model.name} (${model.category})`}
            </option>
          ))}
        </select>
      </label>
      <div className="admin-form-row">
        <span className="admin-form-label">Toggle opens on</span>
        <div className="segmented" role="group" aria-label="Toggle opens on">
          {(['month', 'year'] as const).map((each) => (
            <button
              key={each}
              type="button"
              className="segment"
              aria-pressed={interval === each}
              onClick={() => {
                setOpensOn(each);
              }}
            >
              {each === 'year' ? 'Annual' : 'Monthly'}
            </button>
          ))}
        </div>
      </div>
      <div className="admin-form-row">
        <button
          type="button"
          className="btn btn-primary btn-sm"
          aria-disabled={!changed || busy}
          onClick={() => {
            if (!changed || busy) {
              return;
            }
            setBusy(true);
            setNote(null);
            write((each) => each.saveOfferSettings({ showcase, default_interval: interval })).then(
              () => {
                setBusy(false);
                setNote('Saved.');
              },
              (error: unknown) => {
                setBusy(false);
                setNote(error instanceof Error ? error.message : 'The control plane did not answer.');
              },
            );
          }}
        >
          {busy ? 'Saving…' : 'Save'}
        </button>
        <span className="admin-note" aria-live="polite">
          {note}
        </span>
      </div>
    </div>
  );
}

/**
 * Renders the Stripe sync: the button, and what the last sync made or found, object by object.
 *
 * @param props The component's props.
 * @param props.write Sends a write.
 * @returns The sync.
 */
function StripeSync({ write }: { write: OfferWrite }) {
  const [result, setResult] = useState<{ objects: StripeSyncObject[]; at: string } | null>(null);
  const [refused, setRefused] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const failed = result?.objects.filter((object) => !object.ok).length ?? 0;
  return (
    <div className="admin-sync">
      <p className="admin-note">
        Makes or finds each plan’s Product, each current version’s Prices, each running promotion’s coupons, and the
        portal configuration. Checkout makes any it lacks on its own; this checks them all at once.
      </p>
      <div className="admin-form-row">
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          aria-disabled={busy}
          onClick={() => {
            if (busy) {
              return;
            }
            setBusy(true);
            setRefused(null);
            write((each) => each.syncStripe()).then(
              (objects) => {
                setBusy(false);
                setResult({ objects, at: new Date().toISOString() });
              },
              (error: unknown) => {
                setBusy(false);
                setRefused(error instanceof Error ? error.message : 'The control plane did not answer.');
              },
            );
          }}
        >
          <RefreshCw className={cx('size-4', busy && 'animate-spin')} aria-hidden="true" />
          {busy ? 'Syncing…' : 'Sync to Stripe'}
        </button>
        {result !== null && (
          <span className="admin-note" aria-live="polite">
            {`${String(result.objects.length - failed)} in place${failed > 0 ? `, ${String(failed)} failed` : ''} · ${shortDateTime(result.at)}`}
          </span>
        )}
      </div>
      {refused !== null && (
        <p className="admin-form-refused" role="alert">
          {refused}
        </p>
      )}
      {result !== null && (
        <ul className="admin-sync-list">
          {result.objects.map((object) => (
            <li key={`${object.kind}:${object.key}`} data-ok={object.ok}>
              <span className="admin-sync-kind">{object.kind}</span>
              <span className="admin-sync-key" title={object.id ?? undefined}>
                {object.key}
              </span>
              <span className="admin-sync-state">{object.ok ? 'OK' : (object.error ?? 'Failed')}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
