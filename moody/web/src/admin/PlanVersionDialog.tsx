/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The plan dialog of the pricing strategy: a new plan, a new version of a plan, an annual price for
 * a version that has none, or a plan's details.
 *
 * A plan's money is append-only: a price or credits change is a new version (`POST
 * /v1/admin/plans/{id}/versions`), effective now or at a time within 90 days, and subscribers stay
 * on the version they bought. An annual price may be added once to a version that has none (`PUT
 * .../annual`). The dialog says so, shows each bound under its field (the monthly price's range,
 * the annual price under twelve monthly ones, credits a week whose month is at most twice what the
 * monthly price buys), what the annual card will show against the monthly price, what a credit
 * sells for against the cost floor (over the month the weekly credits come to, `strategy.ts`), and, for a new monthly price, how it moves the price a later promotion crosses out.
 * The control plane's refusal is shown as it is; a refusal for the cost floor is accepted with the
 * box beneath and sent again.
 * @module
 */
import { useId, useState, type SubmitEvent } from 'react';
import { Dialog } from '../components/Dialog';
import { creditCount } from '../lib/format';
import { isBelowCost, type AdminOffers, type AdminPlan, type AdminPlanVersion, type OfferWrite } from './api';
import { BelowCostBox, Field, MomentField, Refused, RuleLine } from './OfferFields';
import {
  belowCost,
  cents,
  detailsProblem,
  dollarsField,
  effectiveProblem,
  localText,
  MOST_DAYS,
  monthsFreeText,
  mostWeekCredits,
  MONTHLY_CENTS,
  parseDollars,
  parseNumber,
  perCredit,
  perCreditText,
  planProblem,
  versionAt,
  versionProblem,
} from './strategy';
import { useNow } from './useNow';

/** What the plan dialog does. */
export type PlanDialogMode =
  | { kind: 'create' }
  | { kind: 'version'; plan: AdminPlan }
  | { kind: 'annual'; plan: AdminPlan; version: AdminPlanVersion }
  | { kind: 'details'; plan: AdminPlan };

/** Props of {@link PlanVersionDialog}. */
interface PlanVersionDialogProps {
  /** What it does, or `null` while it is closed. */
  mode: PlanDialogMode | null;
  /** The strategy as last read. */
  offers: AdminOffers;
  /** Sends a write. */
  write: OfferWrite;
  /** Closes the dialog. */
  onClose: () => void;
}

/**
 * Renders the plan dialog.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function PlanVersionDialog({ mode, offers, write, onClose }: PlanVersionDialogProps) {
  const titleId = useId();
  return (
    <Dialog open={mode !== null} onClose={onClose} labelledBy={titleId} wide required>
      {mode !== null &&
        (mode.kind === 'details' ? (
          <DetailsForm plan={mode.plan} titleId={titleId} offers={offers} write={write} onClose={onClose} />
        ) : (
          <MoneyForm mode={mode} titleId={titleId} offers={offers} write={write} onClose={onClose} />
        ))}
    </Dialog>
  );
}

/** Props of the dialog's forms. */
interface FormProps {
  /** The `id` the dialog is titled by. */
  titleId: string;
  /** The strategy as last read. */
  offers: AdminOffers;
  /** Sends a write. */
  write: OfferWrite;
  /** Closes the dialog. */
  onClose: () => void;
}

/**
 * Words what was typed as money that is not money, or `null` where all of it reads.
 *
 * @param typed The fields as typed.
 * @param typed.monthly The monthly price.
 * @param typed.annual The annual price, which may be empty.
 * @param typed.credits Credits a week.
 * @returns The sentence, or `null`.
 */
function unreadable(typed: { monthly: string; annual: string; credits: string }): string | null {
  if (parseDollars(typed.monthly) === null) {
    return 'Type the monthly price in dollars, such as 100 or 49.99.';
  }
  if (typed.annual.trim() !== '' && parseDollars(typed.annual) === null) {
    return 'Type the annual price in dollars, or leave it empty for no annual billing.';
  }
  if (parseNumber(typed.credits) === null) {
    return 'Type the credits a week as a whole number.';
  }
  return null;
}

/**
 * Renders the form of a new plan, a new version, or an annual price.
 *
 * @param props The component's props.
 * @param props.mode What the form makes.
 * @returns The form.
 */
function MoneyForm({ mode, titleId, offers, write, onClose }: FormProps & { mode: Exclude<PlanDialogMode, { kind: 'details' }> }) {
  const now = useNow();
  const plan = mode.kind === 'create' ? null : mode.plan;
  const base: AdminPlanVersion | undefined =
    mode.kind === 'annual' ? mode.version : plan === null ? undefined : versionAt(plan, now);
  const [id, setId] = useState('');
  const [name, setName] = useState('');
  const [blurb, setBlurb] = useState('');
  const [featured, setFeatured] = useState(false);
  const [sort, setSort] = useState(String(Math.max(0, ...offers.plans.map((each) => each.sort)) + 10));
  const [monthly, setMonthly] = useState(base === undefined ? '' : dollarsField(base.monthly_cents));
  const [annual, setAnnual] = useState(base === undefined || base.annual_cents === null ? '' : dollarsField(base.annual_cents));
  const [credits, setCredits] = useState(base === undefined ? '' : String(base.week_credits));
  const [scheduled, setScheduled] = useState(false);
  const [effective, setEffective] = useState<number | null>(now + 7 * 86_400_000);
  const [accepted, setAccepted] = useState(false);
  const [belowRefused, setBelowRefused] = useState<string | null>(null);
  const [refused, setRefused] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const typed = { monthly, annual, credits };
  const monthlyCents = parseDollars(monthly);
  const annualCents = annual.trim() === '' ? null : parseDollars(annual);
  const creditCountTyped = parseNumber(credits);
  const money =
    monthlyCents === null || creditCountTyped === null || (annual.trim() !== '' && annualCents === null)
      ? null
      : { monthly_cents: monthlyCents, annual_cents: annualCents, week_credits: creditCountTyped };
  const label = plan === null ? name.trim() || 'The plan' : `${plan.name} v${String(mode.kind === 'annual' ? mode.version.version : Math.max(...plan.versions.map((each) => each.version)) + 1)}`;
  const lines = money === null ? [] : belowCost(label, money, offers.cost_floor_usd_per_credit);
  const problem =
    (mode.kind === 'create' ? planProblem({ id, name, blurb, sort: parseNumber(sort) ?? -1 }, offers.plans)?.message : null) ??
    (mode.kind === 'annual' && annual.trim() === '' ? 'Type the annual price.' : null) ??
    (money === null ? unreadable(typed) : versionProblem(money, offers.credit_usd)?.message) ??
    (mode.kind === 'version' && scheduled
      ? effective === null
        ? 'Type when it takes over.'
        : effectiveProblem(effective, now)?.message
      : null) ??
    null;

  /**
   * Sends the form, with the cost floor accepted where the box is ticked.
   *
   * @param event The form's submission.
   */
  const submit = (event: SubmitEvent<HTMLFormElement>): void => {
    event.preventDefault();
    if (busy) {
      return;
    }
    if (money === null) {
      setRefused(unreadable(typed));
      return;
    }
    const accept = accepted ? { accept_below_cost: true } : {};
    setBusy(true);
    setRefused(null);
    const sent =
      mode.kind === 'create'
        ? write((client) =>
            client.createPlan({ id, name: name.trim(), blurb: blurb.trim(), featured, sort: parseNumber(sort) ?? -1, ...money, ...accept }),
          )
        : mode.kind === 'version'
          ? write((client) =>
              client.createVersion(mode.plan.id, {
                ...money,
                ...(scheduled && effective !== null ? { effective_at: new Date(effective).toISOString() } : {}),
                ...accept,
              }),
            )
          : write((client) =>
              client.setAnnual(mode.plan.id, mode.version.version, { annual_cents: money.annual_cents ?? 0, ...accept }),
            );
    sent.then(onClose, (error: unknown) => {
      setBusy(false);
      if (isBelowCost(error)) {
        setBelowRefused(error.message);
      } else {
        setRefused(error instanceof Error ? error.message : 'The control plane did not answer.');
      }
    });
  };

  const title =
    mode.kind === 'create'
      ? 'New plan'
      : mode.kind === 'version'
        ? `New version of ${mode.plan.name}`
        : `Annual price for ${mode.plan.name} v${String(mode.version.version)}`;
  const most = monthlyCents === null ? null : mostWeekCredits(monthlyCents, offers.credit_usd);
  const perMonth = monthlyCents !== null && annualCents !== null ? Math.round(annualCents / 12) : null;
  const moneyLocked = mode.kind === 'annual';
  const submitLabel = mode.kind === 'create' ? 'Create plan' : mode.kind === 'version' ? (scheduled ? 'Schedule version' : 'Publish version') : 'Add annual price';

  return (
    <form className="admin-form" onSubmit={submit} noValidate>
      <h2 id={titleId} className="admin-grant-title">
        {title}
      </h2>
      <div className="admin-form-text">
        {mode.kind === 'annual' ? (
          <p>
            {`Adds annual billing to v${String(mode.version.version)}, once: its monthly price and credits stay as they are. An annual subscriber gets the version's credits a week, as a monthly one does. The annual price cannot change afterwards; a different one is a new version.`}
          </p>
        ) : (
          <>
            <p>
              A price or credits change is a new version. Existing subscribers keep the version they bought, at its price
              and credits, until they change plan; new subscribers get the new one from the moment it takes over.
            </p>
            <p>
              The monthly price is what monthly billing costs, and also what the public page crosses out against the
              annual price per month (“$100 crossed out, $50/month billed annually”), so it must be a price people
              really pay.
            </p>
          </>
        )}
      </div>

      <div className="admin-form-grid">
        {mode.kind === 'create' && (
          <>
            <Field label="Id" hint="A lowercase letter, then 1 to 23 lowercase letters, digits, or dashes. Never changes.">
              {(fieldId, hintId) => (
                <input
                  id={fieldId}
                  className="field admin-form-input"
                  value={id}
                  autoComplete="off"
                  aria-describedby={hintId}
                  onChange={(event) => {
                    setId(event.target.value.trim().toLowerCase());
                  }}
                />
              )}
            </Field>
            <Field label="Name" hint={`${String(name.length)} of 40 characters.`}>
              {(fieldId, hintId) => (
                <input
                  id={fieldId}
                  className="field admin-form-input"
                  value={name}
                  maxLength={40}
                  aria-describedby={hintId}
                  onChange={(event) => {
                    setName(event.target.value);
                  }}
                />
              )}
            </Field>
            <Field label="Line" hint={`Who it suits. ${String(blurb.length)} of 140 characters.`} wide>
              {(fieldId, hintId) => (
                <input
                  id={fieldId}
                  className="field admin-form-input"
                  value={blurb}
                  maxLength={140}
                  aria-describedby={hintId}
                  onChange={(event) => {
                    setBlurb(event.target.value);
                  }}
                />
              )}
            </Field>
            <Field label="Place" hint="0 to 1000; smaller comes first.">
              {(fieldId, hintId) => (
                <input
                  id={fieldId}
                  className="field admin-form-input admin-form-short"
                  inputMode="numeric"
                  value={sort}
                  aria-describedby={hintId}
                  onChange={(event) => {
                    setSort(event.target.value);
                  }}
                />
              )}
            </Field>
            <div className="admin-form-field">
              <span className="admin-form-label">Featured</span>
              <label className="admin-form-check">
                <input
                  type="checkbox"
                  checked={featured}
                  onChange={(event) => {
                    setFeatured(event.target.checked);
                  }}
                />
                Offer it first
              </label>
            </div>
          </>
        )}

        <Field
          label="Monthly price, $"
          hint={
            moneyLocked
              ? 'Stays as it is.'
              : `${cents(MONTHLY_CENTS.least)} to ${cents(MONTHLY_CENTS.most)} a month.${base === undefined ? '' : ` Now ${cents(base.monthly_cents)}.`}`
          }
        >
          {(fieldId, hintId) => (
            <input
              id={fieldId}
              className="field admin-form-input admin-form-short"
              inputMode="decimal"
              value={monthly}
              readOnly={moneyLocked}
              aria-describedby={hintId}
              onChange={(event) => {
                setMonthly(event.target.value);
                setBelowRefused(null);
              }}
            />
          )}
        </Field>
        <Field
          label="Annual price, $"
          hint={
            monthlyCents === null
              ? 'A year billed at once; empty for no annual billing.'
              : `Up to ${cents(monthlyCents * 12 - 1)}, less than twelve monthly payments; empty for none.`
          }
        >
          {(fieldId, hintId) => (
            <input
              id={fieldId}
              className="field admin-form-input admin-form-short"
              inputMode="decimal"
              value={annual}
              aria-describedby={hintId}
              onChange={(event) => {
                setAnnual(event.target.value);
                setBelowRefused(null);
              }}
            />
          )}
        </Field>
        <Field
          label="Credits a week"
          hint={
            moneyLocked
              ? 'Stays as it is; the same on either interval.'
              : most === null
                ? 'The same on either interval.'
                : `1 to ${creditCount(most)}: over a month, at most twice what the monthly price buys at ${cents(offers.credit_usd * 100)} a credit.`
          }
        >
          {(fieldId, hintId) => (
            <input
              id={fieldId}
              className="field admin-form-input admin-form-short"
              inputMode="numeric"
              value={credits}
              readOnly={moneyLocked}
              aria-describedby={hintId}
              onChange={(event) => {
                setCredits(event.target.value);
                setBelowRefused(null);
              }}
            />
          )}
        </Field>

        {mode.kind === 'version' && (
          <div className="admin-form-field" data-wide="true">
            <span className="admin-form-label">Takes over</span>
            <div className="admin-form-checks">
              <label className="admin-form-check">
                <input
                  type="radio"
                  name="effective"
                  checked={!scheduled}
                  onChange={() => {
                    setScheduled(false);
                  }}
                />
                Now
              </label>
              <label className="admin-form-check">
                <input
                  type="radio"
                  name="effective"
                  checked={scheduled}
                  onChange={() => {
                    setScheduled(true);
                  }}
                />
                {`At a time, within ${String(MOST_DAYS)} days`}
              </label>
            </div>
          </div>
        )}
        {mode.kind === 'version' && scheduled && (
          <MomentField
            label="Takes over at"
            value={effective}
            onChange={setEffective}
            hint={`by ${localText(now + MOST_DAYS * 86_400_000)}`}
          />
        )}
      </div>

      {money !== null && (
        <ul className="admin-form-facts">
          {perMonth !== null && monthlyCents !== null && annualCents !== null && (
            <li>
              {`Annual card: ${cents(monthlyCents)} crossed out, ${cents(perMonth)}/month billed annually (${cents(annualCents)} a year) · save ${String(Math.floor((100 * (monthlyCents - perMonth)) / monthlyCents))}% · ${monthsFreeText(Math.floor((12 * monthlyCents - annualCents) / monthlyCents))}.`}
            </li>
          )}
          <li>
            {`A credit sells for ${perCreditText(perCredit(money.monthly_cents, money.week_credits))} monthly${
              money.annual_cents === null ? '' : `, ${perCreditText(perCredit(money.annual_cents / 12, money.week_credits))} annually`
            }; the cost floor is ${perCreditText(offers.cost_floor_usd_per_credit)}.`}
          </li>
          {mode.kind === 'version' && base !== undefined && money.monthly_cents > base.monthly_cents && (
            <li>
              {`A raise: from when it takes over, new subscribers pay ${cents(money.monthly_cents)}, and a monthly promotion crosses out ${cents(money.monthly_cents)}, the regular price that follows it. Subscribers on v${String(base.version)} keep paying ${cents(base.monthly_cents)} until they change plan.`}
            </li>
          )}
          {mode.kind === 'version' && base !== undefined && money.monthly_cents < base.monthly_cents && (
            <li>
              {`A cut: from when it takes over, a monthly promotion crosses out ${cents(money.monthly_cents)}. Subscribers on v${String(base.version)} keep paying ${cents(base.monthly_cents)} until they change plan.`}
            </li>
          )}
        </ul>
      )}

      <RuleLine problem={problem} />
      <BelowCostBox
        lines={lines}
        floor={offers.cost_floor_usd_per_credit}
        refused={belowRefused}
        accepted={accepted}
        onAccept={setAccepted}
      />
      <Refused message={refused} />
      <div className="admin-grant-actions">
        <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
          Cancel
        </button>
        <button type="submit" className="btn btn-primary btn-sm" aria-disabled={busy}>
          {busy ? 'Sending…' : submitLabel}
        </button>
      </div>
    </form>
  );
}

/**
 * Renders the form of a plan's details: its name, line, place, and whether it is featured.
 *
 * @param props The component's props.
 * @param props.plan The plan.
 * @returns The form.
 */
function DetailsForm({ plan, titleId, write, onClose }: FormProps & { plan: AdminPlan }) {
  const [name, setName] = useState(plan.name);
  const [blurb, setBlurb] = useState(plan.blurb);
  const [sort, setSort] = useState(String(plan.sort));
  const [featured, setFeatured] = useState(plan.featured);
  const [refused, setRefused] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const place = parseNumber(sort);
  const problem = place === null ? 'A plan’s place is a whole number from 0 to 1000.' : (detailsProblem({ name, blurb, sort: place })?.message ?? null);

  /**
   * Sends the details that changed.
   *
   * @param event The form's submission.
   */
  const submit = (event: SubmitEvent<HTMLFormElement>): void => {
    event.preventDefault();
    if (busy) {
      return;
    }
    const edit = {
      ...(name.trim() === plan.name ? {} : { name: name.trim() }),
      ...(blurb.trim() === plan.blurb ? {} : { blurb: blurb.trim() }),
      ...(featured === plan.featured ? {} : { featured }),
      ...(place === null || place === plan.sort ? {} : { sort: place }),
    };
    if (Object.keys(edit).length === 0) {
      onClose();
      return;
    }
    setBusy(true);
    setRefused(null);
    write((client) => client.updatePlan(plan.id, edit)).then(onClose, (error: unknown) => {
      setBusy(false);
      setRefused(error instanceof Error ? error.message : 'The control plane did not answer.');
    });
  };

  return (
    <form className="admin-form" onSubmit={submit} noValidate>
      <h2 id={titleId} className="admin-grant-title">
        {`${plan.name} details`}
      </h2>
      <p className="admin-form-text">
        {`Its name and line show on the public page and in Stripe; its price and credits change only by a new version, and its id (${plan.id}) never changes.`}
      </p>
      <div className="admin-form-grid">
        <Field label="Name" hint={`${String(name.length)} of 40 characters.`}>
          {(fieldId, hintId) => (
            <input
              id={fieldId}
              className="field admin-form-input"
              value={name}
              maxLength={40}
              aria-describedby={hintId}
              onChange={(event) => {
                setName(event.target.value);
              }}
            />
          )}
        </Field>
        <Field label="Place" hint="0 to 1000; smaller comes first.">
          {(fieldId, hintId) => (
            <input
              id={fieldId}
              className="field admin-form-input admin-form-short"
              inputMode="numeric"
              value={sort}
              aria-describedby={hintId}
              onChange={(event) => {
                setSort(event.target.value);
              }}
            />
          )}
        </Field>
        <Field label="Line" hint={`${String(blurb.length)} of 140 characters.`} wide>
          {(fieldId, hintId) => (
            <input
              id={fieldId}
              className="field admin-form-input"
              value={blurb}
              maxLength={140}
              aria-describedby={hintId}
              onChange={(event) => {
                setBlurb(event.target.value);
              }}
            />
          )}
        </Field>
        <div className="admin-form-field">
          <span className="admin-form-label">Featured</span>
          <label className="admin-form-check">
            <input
              type="checkbox"
              checked={featured}
              onChange={(event) => {
                setFeatured(event.target.checked);
              }}
            />
            Offer it first
          </label>
        </div>
      </div>
      <RuleLine problem={problem} />
      <Refused message={refused} />
      <div className="admin-grant-actions">
        <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
          Cancel
        </button>
        <button type="submit" className="btn btn-primary btn-sm" aria-disabled={busy}>
          {busy ? 'Sending…' : 'Save'}
        </button>
      </div>
    </form>
  );
}
