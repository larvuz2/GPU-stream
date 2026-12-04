/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The pricing section (`GET /v1/admin/pricing`): each priced item's margin and what it earned in
 * the period, the machine tiers at the live machines margin, and the plans with the credits the
 * period granted.
 *
 * A price is an item's cost plus its margin, so the margin is the one thing here the operator
 * changes, and the admin's only control that changes anything: a margin is typed and saved on
 * Enter or on leaving the field, never while typing, and Escape puts the saved one back. A field
 * says it is saving, then that it saved, until it is edited again; a save the control plane
 * refuses says why in plain words beneath the field and puts the old margin back. What the period
 * already charged stays as it was charged, which is why the earned margin can differ from the one
 * set. Credits are shown whole, rounded down, as everywhere a person reads them. On a phone the
 * margins table is a card per item (`admin.css`), so no figure hides behind a sideways scroll.
 * @module
 */
import { Check } from 'lucide-react';
import { useId, useRef, useState, type ReactNode } from 'react';
import { brand } from '../lib/catalog';
import { creditCount, price, usd } from '../lib/format';
import type { Pricing, PricingItem, PricingPlan, PricingTier } from './api';
import { earnedPercent, marginNumber, parseMargin } from './present';
import { Table, type Column } from './Table';

/** Props of {@link MarginField}. */
interface MarginFieldProps {
  /** The item the margin is of. */
  item: PricingItem;
  /** Saves a margin; rejects with what the control plane said. */
  onSave: (id: string, percent: number) => Promise<void>;
}

/** Where a margin's field stands: as saved, saving, just saved, or refused and why. */
type FieldState = { kind: 'idle' } | { kind: 'saving' } | { kind: 'saved' } | { kind: 'refused'; message: string };

/**
 * Renders one item's margin: its field, its default where it differs, and how its last save went.
 *
 * @param props The component's props.
 * @returns The field.
 */
function MarginField({ item, onSave }: MarginFieldProps) {
  const [draft, setDraft] = useState<string | null>(null);
  const [state, setState] = useState<FieldState>({ kind: 'idle' });
  const saving = useRef(false);
  const noteId = useId();

  /**
   * Saves a margin unless it is the one in force, and says how it went.
   *
   * @param percent The margin.
   */
  const save = (percent: number): void => {
    if (saving.current) {
      return;
    }
    if (percent === item.percent) {
      setDraft(null);
      return;
    }
    saving.current = true;
    setState({ kind: 'saving' });
    onSave(item.id, percent).then(
      () => {
        saving.current = false;
        setDraft(null);
        setState({ kind: 'saved' });
      },
      (error: unknown) => {
        saving.current = false;
        setDraft(null);
        setState({
          kind: 'refused',
          message: `Not saved: ${error instanceof Error ? error.message : 'the control plane did not answer.'} The margin is back at ${marginNumber(item.percent)}%.`,
        });
      },
    );
  };

  /** Saves what was typed, or puts the saved margin back where it is not a margin. */
  const commit = (): void => {
    if (draft === null || saving.current) {
      return;
    }
    const percent = parseMargin(draft);
    if (percent === null) {
      setDraft(null);
      setState({
        kind: 'refused',
        message: `Not saved: a margin is a number from 0 to 100, whole or with one decimal. It is back at ${marginNumber(item.percent)}%.`,
      });
      return;
    }
    save(percent);
  };

  const shown = draft ?? marginNumber(item.percent);
  const changed = item.percent !== item.default;
  return (
    <div className="admin-margin">
      <label className="admin-margin-field">
        <span className="sr-only">{`${item.name} margin, percent`}</span>
        <input
          type="text"
          inputMode="decimal"
          autoComplete="off"
          className="field admin-margin-input"
          value={shown}
          readOnly={state.kind === 'saving'}
          aria-busy={state.kind === 'saving'}
          aria-describedby={noteId}
          onChange={(event) => {
            setDraft(event.target.value);
            setState({ kind: 'idle' });
          }}
          onKeyDown={(event) => {
            if (event.key === 'Enter') {
              event.preventDefault();
              commit();
            } else if (event.key === 'Escape' && draft !== null) {
              event.preventDefault();
              setDraft(null);
            }
          }}
          onBlur={commit}
        />
        <span className="admin-margin-sign" aria-hidden="true">
          %
        </span>
      </label>
      <div id={noteId} className="admin-margin-note" aria-live="polite">
        {state.kind === 'saving' && <span>Saving…</span>}
        {state.kind === 'saved' && (
          <span className="admin-margin-saved">
            <Check className="size-3.5" aria-hidden="true" />
            Saved
          </span>
        )}
        {state.kind === 'refused' && <span className="admin-margin-refused">{state.message}</span>}
        {changed && state.kind !== 'saving' && (
          <span className="admin-margin-default">
            {`default ${marginNumber(item.default)}%`}
            <button
              type="button"
              className="admin-margin-reset"
              aria-label={`Reset ${item.name} to its default, ${marginNumber(item.default)}%`}
              onClick={() => {
                save(item.default);
              }}
            >
              Reset
            </button>
          </span>
        )}
      </div>
    </div>
  );
}

/**
 * Renders an amount with the credits it was as a line beneath.
 *
 * @param usd The amount, in US dollars.
 * @param credits The credits.
 * @returns The cell.
 */
function charged(usd: number, credits: number): ReactNode {
  return (
    <span className="admin-stack">
      <span>{price(usd)}</span>
      <span className="admin-sub">{`${creditCount(credits)}\u00a0credits`}</span>
    </span>
  );
}

/** Props of {@link PricingSection}. */
interface PricingSectionProps {
  /** The figures, or `null` until they are read. */
  pricing: Pricing | null;
  /** The period as a phrase, such as `in the last 7 days`. */
  phrase: string;
  /** Saves an item's margin; rejects with what the control plane said. */
  onSaveMargin: (id: string, percent: number) => Promise<void>;
}

/**
 * Renders a block's title and what it shows, or a dash until the figures are read.
 *
 * @param props The component's props.
 * @param props.title The block's title.
 * @param props.children What it shows.
 * @param props.ready Whether the figures are read.
 * @returns The block.
 */
function Block({ title, children, ready }: { title: string; children: ReactNode; ready: boolean }) {
  return (
    <div className="admin-pricing-block">
      <h3 className="admin-breakdown-title">{title}</h3>
      {ready ? children : <p className="admin-pricing-pending">—</p>}
    </div>
  );
}

/**
 * Renders the pricing section.
 *
 * @param props The component's props.
 * @returns The section.
 */
export function PricingSection({ pricing, phrase, onSaveMargin }: PricingSectionProps) {
  const items = pricing?.items ?? [];
  const cost = items.reduce((sum, item) => sum + item.cost_usd, 0);
  const revenue = items.reduce((sum, item) => sum + item.revenue_usd, 0);
  const credits = items.reduce((sum, item) => sum + item.credits, 0);
  const totals: Record<string, ReactNode> = {
    item: 'Total',
    cost: price(cost),
    charged: charged(revenue, credits),
    earned: price(revenue - cost),
    earned_percent: earnedPercent(revenue - cost, cost),
  };

  const itemColumns: Column<PricingItem>[] = [
    {
      id: 'item',
      label: 'Item',
      className: 'admin-item-cell',
      render: (item) => (
        <span className="admin-stack">
          <span className="font-semibold">{item.name}</span>
          <span className="admin-sub">{item.about}</span>
        </span>
      ),
    },
    { id: 'margin', label: 'Margin', render: (item) => <MarginField item={item} onSave={onSaveMargin} /> },
    { id: 'cost', label: 'Cost', numeric: true, render: (item) => price(item.cost_usd) },
    { id: 'charged', label: 'Charged', numeric: true, render: (item) => charged(item.revenue_usd, item.credits) },
    { id: 'earned', label: 'Earned', numeric: true, render: (item) => price(item.revenue_usd - item.cost_usd) },
    {
      id: 'earned_percent',
      label: 'Earned margin',
      numeric: true,
      render: (item) => earnedPercent(item.revenue_usd - item.cost_usd, item.cost_usd),
    },
  ];

  const tierColumns: Column<PricingTier>[] = [
    { id: 'name', label: 'Machine', render: (tier) => tier.name },
    { id: 'cost', label: 'Cost', numeric: true, render: (tier) => price(tier.cost_usd_hour) },
    { id: 'credits', label: 'Credits', numeric: true, render: (tier) => creditCount(tier.hour_credits) },
    { id: 'price', label: 'Price', numeric: true, render: (tier) => price(tier.usd_hour) },
  ];

  const planColumns: Column<PricingPlan>[] = [
    { id: 'name', label: 'Plan', render: (plan) => plan.name },
    { id: 'price', label: 'Price', numeric: true, render: (plan) => usd(plan.usd) },
    { id: 'credits', label: 'Credits', numeric: true, render: (plan) => creditCount(plan.credits) },
    { id: 'subscribers', label: 'Subscribers', numeric: true, render: (plan) => plan.subscribers.toLocaleString('en-US') },
  ];

  const granted = pricing?.granted ?? { plan: 0, purchase: 0, signup: 0 };
  const grants: { name: string; credits: number; total?: boolean }[] = [
    { name: 'Plans', credits: granted.plan },
    { name: 'Top-ups', credits: granted.purchase },
    { name: 'Sign-ups', credits: granted.signup },
    { name: 'Granted', credits: granted.plan + granted.purchase + granted.signup, total: true },
    { name: 'Spent', credits, total: true },
  ];

  return (
    <section className="admin-card admin-pricing" aria-labelledby="pricing-title">
      <div className="admin-pricing-head">
        <h2 id="pricing-title" className="admin-pricing-title">
          Pricing
        </h2>
        <p className="admin-note">
          {`A price is what an item costs ${brand} plus its margin. A change applies to what is charged from now on.`}
        </p>
      </div>

      <Block title={`Margins · ${phrase}`} ready={pricing !== null}>
        <div className="admin-pricing-margins">
          <Table
            label="Margins"
            columns={itemColumns}
            rows={items}
            rowKey={(item) => item.id}
            initialSort={{ column: 'item', direction: 'asc' }}
            empty="No priced items."
            footer={(column) => totals[column.id] ?? null}
          />
        </div>
      </Block>

      <div className="admin-pricing-grid">
        <Block title="Machines, an hour" ready={pricing !== null}>
          <Table
            label="Machines"
            columns={tierColumns}
            rows={pricing?.tiers ?? []}
            rowKey={(tier) => tier.id}
            initialSort={{ column: 'name', direction: 'asc' }}
            empty="No machines on offer."
          />
          <p className="admin-note admin-pricing-foot">The price follows the Machines margin.</p>
        </Block>

        <Block title="Plans, a month" ready={pricing !== null}>
          <Table
            label="Plans"
            columns={planColumns}
            rows={pricing?.plans ?? []}
            rowKey={(plan) => plan.id}
            initialSort={{ column: 'name', direction: 'asc' }}
            empty="No plans."
          />
          {(pricing?.packs.length ?? 0) > 0 && (
            <p className="admin-note admin-pricing-foot">
              {`Top-ups: ${(pricing?.packs ?? [])
                .map((pack) => `${creditCount(pack.credits)} credits for ${usd(pack.usd)}`)
                .join(' · ')}`}
            </p>
          )}
        </Block>

        <Block title={`Credits ${phrase}`} ready={pricing !== null}>
          <ul className="admin-counts admin-pricing-credits">
            {grants.map((row) => (
              <li key={row.name} data-total={row.total === true}>
                <span>{row.name}</span>
                <span>{creditCount(row.credits)}</span>
              </li>
            ))}
          </ul>
        </Block>
      </div>
    </section>
  );
}
