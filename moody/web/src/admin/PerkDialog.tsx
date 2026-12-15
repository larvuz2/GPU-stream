/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The perk dialog of the pricing strategy: a new perk (`POST /v1/admin/perks`), or a change to
 * one's names and window (`PATCH /v1/admin/perks/{id}`).
 *
 * A perk makes one model of the cost study free on chosen plans for some days from an account's
 * first covered generation, up to two fair-use caps that are always required: a number a UTC day
 * and a number over the perk, in images or seconds of video. Its window, when accounts may claim
 * it, follows the promotions' rules (an end within 90 days of the start, only sooner once it
 * runs). The form shows each bound for the model's unit, the sentence the public page will state,
 * and the most one account's perk can cost in fal's charges at the study's price, so the caps are
 * set against money rather than guessed.
 * @module
 */
import { useId, useState, type SubmitEvent } from 'react';
import { Dialog } from '../components/Dialog';
import { brand } from '../lib/catalog';
import { creditCount, price } from '../lib/format';
import type { AdminOffers, AdminPerk, NewPerk, OfferWrite, WindowEdit } from './api';
import { Field, MomentField, PlanPicker, Refused, RuleLine } from './OfferFields';
import {
  CAPS,
  DAY_MS,
  editProblem,
  lengthText,
  localText,
  MOST_DAYS,
  parseNumber,
  perkProblem,
  perkSentence,
  stateAt,
  unitText,
} from './strategy';
import { useNow } from './useNow';

/** What the perk dialog does. */
export type PerkDialogMode = { kind: 'create' } | { kind: 'edit'; perk: AdminPerk };

/** Props of {@link PerkDialog}. */
interface PerkDialogProps {
  /** What it does, or `null` while it is closed. */
  mode: PerkDialogMode | null;
  /** The strategy as last read. */
  offers: AdminOffers;
  /** Sends a write. */
  write: OfferWrite;
  /** Closes the dialog. */
  onClose: () => void;
}

/**
 * Renders the perk dialog.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function PerkDialog({ mode, offers, write, onClose }: PerkDialogProps) {
  const titleId = useId();
  return (
    <Dialog open={mode !== null} onClose={onClose} labelledBy={titleId} wide required>
      {mode?.kind === 'create' && <CreateForm titleId={titleId} offers={offers} write={write} onClose={onClose} />}
      {mode?.kind === 'edit' && <EditForm perk={mode.perk} titleId={titleId} write={write} onClose={onClose} />}
    </Dialog>
  );
}

/** Props of the dialog's forms. */
interface FormProps {
  /** The `id` the dialog is titled by. */
  titleId: string;
  /** Sends a write. */
  write: OfferWrite;
  /** Closes the dialog. */
  onClose: () => void;
}

/**
 * Renders the form of a new perk.
 *
 * @param props The component's props.
 * @param props.offers The strategy as last read.
 * @returns The form.
 */
function CreateForm({ titleId, offers, write, onClose }: FormProps & { offers: AdminOffers }) {
  const [opened] = useState(() => Date.now());
  const [modelId, setModelId] = useState(offers.models[0]?.id ?? '');
  const [name, setName] = useState('');
  const [headline, setHeadline] = useState<string | null>(null);
  const [planIds, setPlanIds] = useState<string[]>(offers.plans.filter((plan) => plan.on_sale && plan.featured).map((plan) => plan.id));
  const [newOnly, setNewOnly] = useState(false);
  const [days, setDays] = useState('30');
  const [dayCap, setDayCap] = useState('');
  const [periodCap, setPeriodCap] = useState('');
  const [start, setStart] = useState<number | null>(opened);
  const [end, setEnd] = useState<number | null>(opened + 28 * DAY_MS);
  const [refused, setRefused] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const now = useNow();
  const model = offers.models.find((candidate) => candidate.id === modelId);
  const shownHeadline = headline ?? (model === undefined ? '' : `${model.name} Unlimited`);
  const dayCount = parseNumber(days);
  const dayLimit = parseNumber(dayCap, 3);
  const periodLimit = parseNumber(periodCap, 3);
  const body: NewPerk | null =
    dayCount === null || dayLimit === null || periodLimit === null || start === null || end === null
      ? null
      : {
          name: name.trim(),
          headline: shownHeadline.trim(),
          model: modelId,
          plan_ids: planIds,
          new_subscribers_only: newOnly,
          days: dayCount,
          day_cap: dayLimit,
          period_cap: periodLimit,
          starts_at: new Date(start).toISOString(),
          ends_at: new Date(end).toISOString(),
        };
  const unreadable =
    dayCount === null
      ? `Type the days it lasts, 1 to ${String(MOST_DAYS)}.`
      : dayLimit === null || periodLimit === null
        ? 'Both fair-use caps are required: a number a day and a number in total.'
        : 'A start and an end are required.';
  const problem = body === null ? unreadable : (perkProblem(body, offers.plans, offers.models, now)?.message ?? null);
  const caps = model === undefined ? null : CAPS[model.unit];
  const perUnit = model === undefined ? null : model.standard_job_usd / model.standard_job_units;
  const unit = model?.unit ?? 'image';

  /**
   * Sends the perk.
   *
   * @param event The form's submission.
   */
  const submit = (event: SubmitEvent<HTMLFormElement>): void => {
    event.preventDefault();
    if (busy) {
      return;
    }
    if (body === null) {
      setRefused(unreadable);
      return;
    }
    setBusy(true);
    setRefused(null);
    write((client) => client.createPerk(body)).then(onClose, (error: unknown) => {
      setBusy(false);
      setRefused(error instanceof Error ? error.message : 'The control plane did not answer.');
    });
  };

  return (
    <form className="admin-form" onSubmit={submit} noValidate>
      <h2 id={titleId} className="admin-grant-title">
        New perk
      </h2>
      <p className="admin-form-text">
        {`Unlimited use of one model, up to fair-use caps, for some days from an account's first generation with it on a covered plan. Generations past a cap are charged at normal prices. Switching a perk off stops new claims; accounts that claimed it keep their days.`}
      </p>
      <div className="admin-form-grid">
        <Field
          label="Model"
          hint={
            model === undefined
              ? 'No model has cost data; the cost study is missing.'
              : `${model.category === 'image' ? 'Images' : 'Video, in seconds'} · ${price(perUnit ?? 0)} an ${model.unit === 'image' ? 'image' : 'second'} at the study's price`
          }
        >
          {(id, hintId) => (
            <select
              id={id}
              className="field admin-form-input"
              value={modelId}
              aria-describedby={hintId}
              onChange={(event) => {
                setModelId(event.target.value);
              }}
            >
              {offers.models.map((candidate) => (
                <option key={candidate.id} value={candidate.id}>
                  {`${candidate.name} (${candidate.category})`}
                </option>
              ))}
            </select>
          )}
        </Field>
        <Field label="Name" hint={`For this page. ${String(name.length)} of 80 characters.`}>
          {(id, hintId) => (
            <input
              id={id}
              className="field admin-form-input"
              value={name}
              maxLength={80}
              aria-describedby={hintId}
              onChange={(event) => {
                setName(event.target.value);
              }}
            />
          )}
        </Field>
        <Field label="Headline" hint={`On the cards. ${String(shownHeadline.length)} of 48 characters.`}>
          {(id, hintId) => (
            <input
              id={id}
              className="field admin-form-input"
              value={shownHeadline}
              maxLength={48}
              aria-describedby={hintId}
              onChange={(event) => {
                setHeadline(event.target.value);
              }}
            />
          )}
        </Field>
        <Field label="Days" hint={`1 to ${String(MOST_DAYS)}, from the account's first covered generation.`}>
          {(id, hintId) => (
            <input
              id={id}
              className="field admin-form-input admin-form-short"
              inputMode="numeric"
              value={days}
              aria-describedby={hintId}
              onChange={(event) => {
                setDays(event.target.value);
              }}
            />
          )}
        </Field>
        <Field
          label={`Daily cap, ${unitText(unit, 2)}`}
          hint={caps === null ? 'Required.' : `Required. Above 0, at most ${creditCount(caps.day)} a UTC day.`}
        >
          {(id, hintId) => (
            <input
              id={id}
              className="field admin-form-input admin-form-short"
              inputMode="decimal"
              value={dayCap}
              aria-describedby={hintId}
              onChange={(event) => {
                setDayCap(event.target.value);
              }}
            />
          )}
        </Field>
        <Field
          label={`Total cap, ${unitText(unit, 2)}`}
          hint={caps === null ? 'Required.' : `Required. At least the daily cap, at most ${creditCount(caps.period)}.`}
        >
          {(id, hintId) => (
            <input
              id={id}
              className="field admin-form-input admin-form-short"
              inputMode="decimal"
              value={periodCap}
              aria-describedby={hintId}
              onChange={(event) => {
                setPeriodCap(event.target.value);
              }}
            />
          )}
        </Field>
        <PlanPicker
          label="Plans"
          plans={offers.plans}
          value={planIds}
          onChange={(picked) => {
            setPlanIds(picked ?? []);
          }}
        />
        <div className="admin-form-field" data-wide="true">
          <label className="admin-form-check">
            <input
              type="checkbox"
              checked={newOnly}
              onChange={(event) => {
                setNewOnly(event.target.checked);
              }}
            />
            New subscribers only: no account that had a plan before it opens
          </label>
        </div>
        <MomentField label="Claims open" value={start} onChange={setStart} now hint="not in the past" />
        <MomentField
          label="Claims close"
          value={end}
          onChange={setEnd}
          hint={
            start === null
              ? `at most ${String(MOST_DAYS)} days after it opens`
              : `${end === null || end <= start ? '' : `open ${lengthText(end - start)}; `}by ${localText(start + MOST_DAYS * DAY_MS)}`
          }
        />
      </div>

      {body !== null && model !== undefined && perUnit !== null && (
        <div className="admin-form-preview">
          <p className="admin-form-label">The public page will say</p>
          <ul className="admin-form-facts">
            <li>{perkSentence({ label: model.name, unit: model.unit, days: body.days, day_cap: body.day_cap, period_cap: body.period_cap })}</li>
            <li>
              {`At the study's price, one account's perk costs ${brand} at most ${price(perUnit * body.period_cap)} in fal charges (${price(perUnit * body.day_cap)} a day), with no credits paid for it.`}
            </li>
          </ul>
        </div>
      )}

      <RuleLine problem={problem} />
      <Refused message={refused} />
      <div className="admin-grant-actions">
        <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
          Cancel
        </button>
        <button type="submit" className="btn btn-primary btn-sm" aria-disabled={busy}>
          {busy ? 'Sending…' : 'Create perk'}
        </button>
      </div>
    </form>
  );
}

/**
 * Renders the form of a change to a perk's names and window.
 *
 * @param props The component's props.
 * @param props.perk The perk.
 * @returns The form.
 */
function EditForm({ perk, titleId, write, onClose }: FormProps & { perk: AdminPerk }) {
  const [name, setName] = useState(perk.name);
  const [headline, setHeadline] = useState(perk.headline);
  const [start, setStart] = useState<number | null>(Date.parse(perk.starts_at));
  const [end, setEnd] = useState<number | null>(Date.parse(perk.ends_at));
  const [refused, setRefused] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const now = useNow();
  const state = stateAt(perk, now);
  const edit: WindowEdit = {
    ...(name.trim() === perk.name ? {} : { name: name.trim() }),
    ...(headline.trim() === perk.headline ? {} : { headline: headline.trim() }),
    ...(start === null || start === Date.parse(perk.starts_at) ? {} : { starts_at: new Date(start).toISOString() }),
    ...(end === null || end === Date.parse(perk.ends_at) ? {} : { ends_at: new Date(end).toISOString() }),
  };
  const problem = start === null || end === null ? 'A start and an end are required.' : (editProblem(perk, edit, now, 'perk')?.message ?? null);

  /**
   * Sends what changed.
   *
   * @param event The form's submission.
   */
  const submit = (event: SubmitEvent<HTMLFormElement>): void => {
    event.preventDefault();
    if (busy) {
      return;
    }
    if (Object.keys(edit).length === 0) {
      onClose();
      return;
    }
    setBusy(true);
    setRefused(null);
    write((client) => client.updatePerk(perk.id, edit)).then(onClose, (error: unknown) => {
      setBusy(false);
      setRefused(error instanceof Error ? error.message : 'The control plane did not answer.');
    });
  };

  return (
    <form className="admin-form" onSubmit={submit} noValidate>
      <h2 id={titleId} className="admin-grant-title">
        {perk.name}
      </h2>
      <p className="admin-form-text">
        {`${perkSentence({ label: perk.model_label, unit: perk.unit, days: perk.days, day_cap: perk.day_cap, period_cap: perk.period_cap })} Its model, caps, days, and plans never change; switch it off and make another to change them.`}
      </p>
      <div className="admin-form-grid">
        <Field label="Name" hint={`${String(name.length)} of 80 characters.`}>
          {(id, hintId) => (
            <input
              id={id}
              className="field admin-form-input"
              value={name}
              maxLength={80}
              aria-describedby={hintId}
              onChange={(event) => {
                setName(event.target.value);
              }}
            />
          )}
        </Field>
        <Field label="Headline" hint={`${String(headline.length)} of 48 characters.`}>
          {(id, hintId) => (
            <input
              id={id}
              className="field admin-form-input"
              value={headline}
              maxLength={48}
              aria-describedby={hintId}
              onChange={(event) => {
                setHeadline(event.target.value);
              }}
            />
          )}
        </Field>
        <MomentField
          label="Claims open"
          value={start}
          onChange={setStart}
          now={state === 'scheduled'}
          locked={state === 'scheduled' ? undefined : 'it has opened, so its start stays'}
        />
        <MomentField
          label="Claims close"
          value={end}
          onChange={setEnd}
          locked={state === 'ended' ? 'it has closed' : undefined}
          hint={
            state === 'running'
              ? 'open: only sooner, and not before now'
              : start === null
                ? undefined
                : `by ${localText(start + MOST_DAYS * DAY_MS)}`
          }
        />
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
