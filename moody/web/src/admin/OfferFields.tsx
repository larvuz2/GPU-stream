/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The pieces the pricing strategy's dialogs are built of: a labeled field with its bound beneath,
 * a moment typed in the operator's zone with its UTC value beside it, a pick of plans, the rules a
 * form breaks as it stands, the cost-floor acknowledgement, the control plane's refusal, and a
 * dialog that asks before a switch that cannot be taken back.
 *
 * A rule is shown as the operator types, in the words the control plane refuses with
 * (`strategy.ts`), and never stops a form being sent: the control plane decides, and its own
 * sentence replaces the page's when it refuses. An offer under the cost floor is the one refusal
 * the operator may overrule, by ticking the acknowledgement, which shows what a credit sells for
 * at each price against the floor; the form is then sent again with `accept_below_cost`.
 * @module
 */
import { AlertTriangle } from 'lucide-react';
import { useId, useState, type ReactNode } from 'react';
import { Dialog } from '../components/Dialog';
import { brand } from '../lib/catalog';
import type { AdminPlan } from './api';
import { perCreditText, utcText, localText, toLocalField, fromLocalField, type BelowCostLine } from './strategy';

/**
 * Renders a moment in a table: in the operator's zone, with its UTC value on hover and to
 * assistive technology.
 *
 * @param props The component's props.
 * @param props.at An ISO 8601 timestamp.
 * @returns The moment.
 */
export function Moment({ at }: { at: string }) {
  return (
    <time dateTime={at} title={utcText(at)} className="admin-moment">
      {localText(at, true)}
      <span className="sr-only">{`, ${utcText(at)}`}</span>
    </time>
  );
}

/** Props of {@link Field}. */
interface FieldProps {
  /** The field's label. */
  label: string;
  /** The bound or the help beneath it, if any. */
  hint?: ReactNode;
  /** The control, which the label is given to by `id`. */
  children: (id: string, hintId: string) => ReactNode;
  /** Whether it spans the form's width. */
  wide?: boolean;
}

/**
 * Renders a labeled field with its bound beneath.
 *
 * @param props The component's props.
 * @returns The field.
 */
export function Field({ label, hint, children, wide = false }: FieldProps) {
  const id = useId();
  const hintId = useId();
  return (
    <div className="admin-form-field" data-wide={wide}>
      <label htmlFor={id} className="admin-form-label">
        {label}
      </label>
      {children(id, hintId)}
      {hint !== undefined && (
        <p id={hintId} className="admin-form-hint">
          {hint}
        </p>
      )}
    </div>
  );
}

/** Props of {@link MomentField}. */
interface MomentFieldProps {
  /** The field's label. */
  label: string;
  /** The moment, in milliseconds since the epoch, or `null` while none is typed. */
  value: number | null;
  /** Takes a new moment, or `null` for an unreadable one. */
  onChange: (value: number | null) => void;
  /** Whether it may not be changed, with why. */
  locked?: string;
  /** A bound beneath it, if any. */
  hint?: ReactNode;
  /** Whether it offers a button that sets it to now. */
  now?: boolean;
}

/**
 * Renders a moment typed in the operator's time zone, with its UTC value beneath.
 *
 * @param props The component's props.
 * @returns The field.
 */
export function MomentField({ label, value, onChange, locked, hint, now = false }: MomentFieldProps) {
  const [draft, setDraft] = useState<string | null>(null);
  const shown = draft ?? (value === null ? '' : toLocalField(value));
  return (
    <Field
      label={label}
      hint={
        <>
          {value === null ? 'Required.' : utcText(value)}
          {locked !== undefined && ` · ${locked}`}
          {hint !== undefined && <> · {hint}</>}
        </>
      }
    >
      {(id, hintId) => (
        <span className="admin-form-row">
          <input
            id={id}
            type="datetime-local"
            className="field admin-form-input admin-form-moment"
            value={shown}
            readOnly={locked !== undefined}
            aria-describedby={hintId}
            onChange={(event) => {
              setDraft(event.target.value);
              onChange(fromLocalField(event.target.value));
            }}
          />
          {now && locked === undefined && (
            <button
              type="button"
              className="btn btn-quiet btn-sm"
              onClick={() => {
                setDraft(null);
                onChange(Date.now());
              }}
            >
              Now
            </button>
          )}
        </span>
      )}
    </Field>
  );
}

/** Props of {@link PlanPicker}. */
interface PlanPickerProps {
  /** Every plan. */
  plans: AdminPlan[];
  /** The plans picked, or `null` for every plan on sale where that is offered. */
  value: string[] | null;
  /** Takes a new pick. */
  onChange: (value: string[] | null) => void;
  /** Whether "every plan on sale" is a choice of its own. */
  every?: boolean;
  /** The field's label. */
  label: string;
}

/**
 * Renders a pick of plans: each plan's box, and where offered, every plan on sale.
 *
 * @param props The component's props.
 * @returns The pick.
 */
export function PlanPicker({ plans, value, onChange, every = false, label }: PlanPickerProps) {
  return (
    <fieldset className="admin-form-field" data-wide="true">
      <legend className="admin-form-label">{label}</legend>
      <div className="admin-form-checks">
        {every && (
          <label className="admin-form-check">
            <input
              type="checkbox"
              checked={value === null}
              onChange={(event) => {
                onChange(event.target.checked ? null : plans.filter((plan) => plan.on_sale).map((plan) => plan.id));
              }}
            />
            Every plan on sale, now and later
          </label>
        )}
        {plans.map((plan) => (
          <label key={plan.id} className="admin-form-check" data-off={!plan.on_sale}>
            <input
              type="checkbox"
              disabled={value === null}
              checked={value === null ? plan.on_sale : value.includes(plan.id)}
              onChange={(event) => {
                const picked = (value ?? []).filter((id) => id !== plan.id);
                onChange(event.target.checked ? [...picked, plan.id] : picked);
              }}
            />
            {plan.name}
            {!plan.on_sale && <span className="admin-sub">off sale</span>}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/**
 * Renders the rules a form breaks as it stands, or nothing where it breaks none.
 *
 * @param props The component's props.
 * @param props.problem The first rule it breaks, or `null`.
 * @returns The line.
 */
export function RuleLine({ problem }: { problem: string | null }) {
  if (problem === null) {
    return null;
  }
  return (
    <p className="admin-form-rule" role="status">
      <AlertTriangle className="size-4 shrink-0" aria-hidden="true" />
      <span>{`The control plane will refuse this: ${problem}`}</span>
    </p>
  );
}

/** Props of {@link BelowCostBox}. */
interface BelowCostBoxProps {
  /** The prices under the floor, as the page works them out. */
  lines: BelowCostLine[];
  /** The floor, in US dollars a credit. */
  floor: number;
  /** The control plane's own sentence, where it refused the form for it. */
  refused: string | null;
  /** Whether the operator accepted it. */
  accepted: boolean;
  /** Takes the operator's acceptance. */
  onAccept: (accepted: boolean) => void;
}

/**
 * Renders the cost-floor acknowledgement: each price under the floor with what a credit sells for,
 * the control plane's sentence where it refused, and the box that accepts it.
 *
 * @param props The component's props.
 * @returns The box, or nothing where no price is under the floor and nothing was refused.
 */
export function BelowCostBox({ lines, floor, refused, accepted, onAccept }: BelowCostBoxProps) {
  if (lines.length === 0 && refused === null) {
    return null;
  }
  return (
    <div className="admin-below" role="group" aria-label="Below the cost floor">
      <p className="admin-below-title">
        <AlertTriangle className="size-4 shrink-0" aria-hidden="true" />
        Below the cost floor
      </p>
      {refused !== null && <p className="admin-below-refused">{refused}</p>}
      {lines.length > 0 && (
        <ul className="admin-counts admin-below-lines">
          {lines.map((line) => (
            <li key={line.label}>
              <span>{line.label}</span>
              <span>{`${perCreditText(line.usdPerCredit)} a credit`}</span>
            </li>
          ))}
          <li data-total="true">
            <span>Cost floor</span>
            <span>{`${perCreditText(floor)} a credit`}</span>
          </li>
        </ul>
      )}
      <p className="admin-note">
        {`The floor is what a credit costs ${brand} when it is spent on the lowest-margin item. A price under it loses money on every credit spent that way; ${brand} then earns only on credits left unspent and on higher-margin items.`}
      </p>
      <label className="admin-form-check admin-below-accept">
        <input
          type="checkbox"
          checked={accepted}
          onChange={(event) => {
            onAccept(event.target.checked);
          }}
        />
        I accept selling credits below cost with this offer.
      </label>
    </div>
  );
}

/**
 * Renders what the control plane said of the last attempt, or nothing.
 *
 * @param props The component's props.
 * @param props.message Its sentence, or `null`.
 * @returns The line.
 */
export function Refused({ message }: { message: string | null }) {
  return (
    <p className="admin-form-refused" role="alert" aria-live="assertive">
      {message}
    </p>
  );
}

/** Props of {@link ConfirmDialog}. */
interface ConfirmDialogProps {
  /** What is asked, or `null` while the dialog is closed. */
  ask: { title: string; body: ReactNode; action: string; run: () => Promise<unknown> } | null;
  /** Closes the dialog. */
  onClose: () => void;
}

/**
 * Renders a dialog that asks before a switch, sends it, and says the control plane's refusal.
 *
 * It opens with focus on its title, so a stray Enter does not take the switch.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function ConfirmDialog({ ask, onClose }: ConfirmDialogProps) {
  const titleId = useId();
  return (
    <Dialog open={ask !== null} onClose={onClose} labelledBy={titleId} focusTitle>
      {ask !== null && <ConfirmBody ask={ask} titleId={titleId} onClose={onClose} />}
    </Dialog>
  );
}

/**
 * Renders the confirmation's title, its words, its buttons, and the refusal.
 *
 * @param props The component's props.
 * @param props.ask What is asked.
 * @param props.titleId The `id` the dialog is titled by.
 * @param props.onClose Closes the dialog.
 * @returns The body.
 */
function ConfirmBody({
  ask,
  titleId,
  onClose,
}: {
  ask: NonNullable<ConfirmDialogProps['ask']>;
  titleId: string;
  onClose: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const [refused, setRefused] = useState<string | null>(null);
  return (
    <div className="admin-form">
      <h2 id={titleId} className="admin-grant-title" tabIndex={-1}>
        {ask.title}
      </h2>
      <div className="admin-form-text">{ask.body}</div>
      <Refused message={refused} />
      <div className="admin-grant-actions">
        <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
          Cancel
        </button>
        <button
          type="button"
          className="btn btn-primary btn-sm"
          aria-disabled={busy}
          onClick={() => {
            if (busy) {
              return;
            }
            setBusy(true);
            setRefused(null);
            ask.run().then(onClose, (error: unknown) => {
              setBusy(false);
              setRefused(error instanceof Error ? error.message : 'The control plane did not answer.');
            });
          }}
        >
          {ask.action}
        </button>
      </div>
    </div>
  );
}
