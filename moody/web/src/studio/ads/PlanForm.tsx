/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The dashboard's form for the ads plan: the objective, the budget and its currency and period, the
 * metrics it is read by in order, and what to avoid or prefer.
 *
 * What the person changes is held apart from the plan as read, so the plan read again meanwhile (the
 * figures refreshed, the window come back to) never takes their words away, and a form nobody touched
 * follows it. The control plane decides what a plan may be: its sentence shows beside the button
 * that was pressed, naming the field. Only an amount that is not a number is caught here, since it
 * could not be sent.
 * @module
 */
import { useId, useState, type SyntheticEvent } from 'react';
import {
  AD_METRICS,
  AD_NOTES_LIMIT,
  AD_OBJECTIVE_LIMIT,
  isAdMetric,
  MAX_AD_KPIS,
  type AdMetric,
  type AdPeriodLength,
  type AdsPlan,
  type AdsPlanFields,
} from '../../lib/adsDepartment';
import { ApiError, type AdAccount } from '../../lib/api';
import { ErrorNotice } from '../Notice';
import { METRIC_NAMES, refusalText } from './figures';

/** The plan as the form holds it. */
interface Draft {
  /** The objective. */
  objective: string;
  /** The budget, as typed. */
  budget: string;
  /** The currency's code. */
  currency: string;
  /** How long the budget lasts. */
  period: AdPeriodLength;
  /** A metric for each place, or `null` for a place left empty. */
  kpis: (AdMetric | null)[];
  /** What to avoid or prefer. */
  notes: string;
}

/** The places of the plan's metrics, as the form names them. */
const PLACES = ['Judged by', 'Second', 'Third', 'Fourth'] as const;

/**
 * Fills the form from a plan, or for a first one.
 *
 * @param plan The plan, or `null` for none.
 * @param accounts The project's ad accounts, whose currency a first plan starts with.
 * @returns The form's fields.
 */
function draftOf(plan: AdsPlan | null, accounts: readonly AdAccount[]): Draft {
  return {
    objective: plan?.objective ?? '',
    budget: plan === null ? '' : String(plan.budget),
    currency: plan?.currency ?? accounts.find((account) => account.currency !== '')?.currency ?? '',
    period: plan?.period ?? 'month',
    kpis: Array.from({ length: MAX_AD_KPIS }, (_, place) => plan?.kpis[place] ?? null),
    notes: plan?.notes ?? '',
  };
}

/** Props of {@link PlanForm}. */
interface PlanFormProps {
  /** The plan, or `null` where none is set. */
  plan: AdsPlan | null;
  /** The project's ad accounts, whose currencies are suggested. */
  accounts: readonly AdAccount[];
  /** Saves the plan. Rejects with an `ApiError`, 400 naming the field refused. */
  onSave: (plan: AdsPlanFields) => Promise<void>;
}

/**
 * Renders the form.
 *
 * @param props The component's props.
 * @returns The form.
 */
export function PlanForm({ plan, accounts, onSave }: PlanFormProps) {
  const id = useId();
  const [changed, setChanged] = useState<Draft | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [noAmount, setNoAmount] = useState(false);
  const [saved, setSaved] = useState(false);
  const draft = changed ?? draftOf(plan, accounts);
  const currencies = [...new Set(accounts.map((account) => account.currency).filter((currency) => currency !== ''))];

  /**
   * Takes a change of the form.
   *
   * @param fields The fields that changed.
   */
  function change(fields: Partial<Draft>): void {
    setChanged({ ...draft, ...fields });
    setSaved(false);
    setNoAmount(false);
  }

  /** Saves the plan, keeping the form as written where it is refused. */
  async function save(): Promise<void> {
    const budget = Number(draft.budget);
    setError(null);
    if (draft.budget.trim() === '' || !Number.isFinite(budget)) {
      setNoAmount(true);
      return;
    }
    setBusy(true);
    try {
      await onSave({
        objective: draft.objective.trim(),
        budget,
        currency: draft.currency.trim().toUpperCase(),
        period: draft.period,
        kpis: draft.kpis.filter((metric) => metric !== null),
        notes: draft.notes.trim(),
      });
      setChanged(null);
      setSaved(true);
    } catch (failure) {
      setError(failure instanceof ApiError ? new ApiError(failure.status, refusalText(failure.message)) : failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      noValidate
      className="plan-form"
      onSubmit={(event: SyntheticEvent) => {
        event.preventDefault();
        void save();
      }}
    >
      <div>
        <label htmlFor={`${id}-objective`}>Objective</label>
        <textarea
          id={`${id}-objective`}
          className="field plan-area"
          rows={2}
          maxLength={AD_OBJECTIVE_LIMIT}
          placeholder="What the ads are for, in your own words"
          value={draft.objective}
          onChange={(event) => {
            change({ objective: event.target.value });
          }}
        />
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <div>
          <label htmlFor={`${id}-budget`}>Budget</label>
          <input
            id={`${id}-budget`}
            className="field field-sm tabular-nums"
            type="number"
            inputMode="decimal"
            min="0"
            step="any"
            value={draft.budget}
            aria-invalid={noAmount}
            aria-describedby={noAmount ? `${id}-amount` : undefined}
            onChange={(event) => {
              change({ budget: event.target.value });
            }}
          />
        </div>
        <div>
          <label htmlFor={`${id}-currency`}>Currency</label>
          <input
            id={`${id}-currency`}
            className="field field-sm uppercase"
            list={`${id}-currencies`}
            maxLength={3}
            autoComplete="off"
            spellCheck={false}
            placeholder="USD"
            value={draft.currency}
            onChange={(event) => {
              change({ currency: event.target.value });
            }}
          />
          <datalist id={`${id}-currencies`}>
            {currencies.map((currency) => (
              <option key={currency} value={currency} />
            ))}
          </datalist>
        </div>
        <div className="col-span-2 sm:col-span-1">
          <label htmlFor={`${id}-period`}>For each</label>
          <select
            id={`${id}-period`}
            className="field field-sm"
            value={draft.period}
            onChange={(event) => {
              change({ period: event.target.value === 'week' ? 'week' : 'month' });
            }}
          >
            <option value="month">Month</option>
            <option value="week">Week</option>
          </select>
        </div>
        {noAmount ? (
          <p id={`${id}-amount`} role="alert" className="col-span-full text-xs text-bad">
            Enter the budget as a number.
          </p>
        ) : null}
      </div>
      <fieldset>
        <legend>Figures to watch, in order</legend>
        <div className="grid grid-cols-1 gap-3 min-[400px]:grid-cols-2 lg:grid-cols-4">
          {PLACES.map((place, index) => (
            <div key={place}>
              <label htmlFor={`${id}-kpi-${index}`} className="ads-place">
                {place}
              </label>
              <select
                id={`${id}-kpi-${index}`}
                className="field field-sm"
                value={draft.kpis[index] ?? ''}
                onChange={(event) => {
                  const picked: unknown = event.target.value;
                  change({ kpis: draft.kpis.map((metric, at) => (at === index ? (isAdMetric(picked) ? picked : null) : metric)) });
                }}
              >
                <option value="">None</option>
                {AD_METRICS.filter((metric) => metric === draft.kpis[index] || !draft.kpis.includes(metric)).map((metric) => (
                  <option key={metric} value={metric}>
                    {METRIC_NAMES[metric]}
                  </option>
                ))}
              </select>
            </div>
          ))}
        </div>
      </fieldset>
      <div>
        <label htmlFor={`${id}-notes`}>Notes</label>
        <textarea
          id={`${id}-notes`}
          className="field plan-area"
          rows={3}
          maxLength={AD_NOTES_LIMIT}
          placeholder="What to avoid or prefer"
          value={draft.notes}
          onChange={(event) => {
            change({ notes: event.target.value });
          }}
        />
      </div>
      {error === null ? null : <ErrorNotice error={error} />}
      <div className="flex flex-wrap items-center gap-3">
        <button type="submit" className="btn btn-ghost btn-sm" disabled={busy || changed === null}>
          {busy ? <span className="spinner size-3" aria-hidden="true" /> : null}
          Save plan
        </button>
        <p role="status" className="text-xs text-muted">
          {saved ? 'Saved. This is what the ads are held to from now on.' : ''}
        </p>
      </div>
    </form>
  );
}
