/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The promotion dialog of the pricing strategy: a new promotion (`POST /v1/admin/promotions`), or
 * a change to one's names and window (`PATCH /v1/admin/promotions/{id}`).
 *
 * A promotion discounts new subscriptions through checkout for a window with a required end, in one
 * of two ways the form offers as a choice: a percent off monthly billing for its first months, the
 * first year of annual billing, or both, on chosen plans or every plan on sale; or a price set for
 * each plan, for the first months of monthly billing, on the plans given a price. Each price row
 * shows the plan's list price crossed out beside the price typed and the saving, and holds it to
 * the control plane's bounds as it is typed (`fixedPriceProblem`). Its money (the percent or the
 * prices, the intervals, the months, the plans) never changes once it is made; to change it, end
 * it and make another. The form shows each rule the
 * control plane holds it to as it is typed: the end within 90 days of the start, the start not in
 * the past, no overlap with another promotion on a plan and interval they share, the seven days
 * after one ends before the next starts there, and once it runs, an end that only moves sooner. A
 * line per plan and interval shows what the public card will say, worked out from the version in
 * effect at the start and the promotion's percent or price, and the prices it would sell a credit
 * under the cost floor at are listed for the acknowledgement.
 * @module
 */
import { useId, useState, type SubmitEvent } from 'react';
import { Dialog } from '../components/Dialog';
import { isBelowCost, type AdminOffers, type AdminPlan, type AdminPromotion, type NewPromotion, type OfferWrite, type WindowEdit } from './api';
import { BelowCostBox, Field, MomentField, PlanPicker, Refused, RuleLine } from './OfferFields';
import {
  belowCost,
  cents,
  DAY_MS,
  editProblem,
  fixedPriceProblem,
  lengthText,
  localText,
  MOST_DAYS,
  MOST_PERCENT_OFF,
  parseDollars,
  parseNumber,
  promotionCard,
  promotionProblem,
  promotionTerms,
  PROMOTION_GAP_DAYS,
  savingPercent,
  stateAt,
  versionAt,
} from './strategy';
import { useNow } from './useNow';

/** What the promotion dialog does. */
export type PromotionDialogMode = { kind: 'create' } | { kind: 'edit'; promotion: AdminPromotion };

/** Props of {@link PromotionDialog}. */
interface PromotionDialogProps {
  /** What it does, or `null` while it is closed. */
  mode: PromotionDialogMode | null;
  /** The strategy as last read. */
  offers: AdminOffers;
  /** Sends a write. */
  write: OfferWrite;
  /** Closes the dialog. */
  onClose: () => void;
}

/**
 * Renders the promotion dialog.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function PromotionDialog({ mode, offers, write, onClose }: PromotionDialogProps) {
  const titleId = useId();
  return (
    <Dialog open={mode !== null} onClose={onClose} labelledBy={titleId} wide required>
      {mode?.kind === 'create' && <CreateForm titleId={titleId} offers={offers} write={write} onClose={onClose} />}
      {mode?.kind === 'edit' && (
        <EditForm promotion={mode.promotion} titleId={titleId} offers={offers} write={write} onClose={onClose} />
      )}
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
 * Renders the form of a new promotion.
 *
 * @param props The component's props.
 * @returns The form.
 */
function CreateForm({ titleId, offers, write, onClose }: FormProps) {
  const [opened] = useState(() => Date.now());
  const [name, setName] = useState('');
  const [headline, setHeadline] = useState('');
  const [fixed, setFixed] = useState(false);
  const [percent, setPercent] = useState('');
  const [prices, setPrices] = useState<Readonly<Record<string, string>>>({});
  const [monthly, setMonthly] = useState(true);
  const [months, setMonths] = useState('3');
  const [yearly, setYearly] = useState(false);
  const [planIds, setPlanIds] = useState<string[] | null>(null);
  const [newOnly, setNewOnly] = useState(true);
  const [limit, setLimit] = useState('');
  const [start, setStart] = useState<number | null>(opened);
  const [end, setEnd] = useState<number | null>(opened + 14 * DAY_MS);
  const [accepted, setAccepted] = useState(false);
  const [belowRefused, setBelowRefused] = useState<string | null>(null);
  const [refused, setRefused] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const now = useNow();
  const at = start ?? now;
  const percentOff = parseNumber(percent, 2);
  const monthCount = parseNumber(months);
  const most = limit.trim() === '' ? null : parseNumber(limit);
  const rows = priceRows(offers.plans, prices, at);
  const unreadablePrice = rows.find((row) => row.text !== '' && row.cents === null);
  const priced = rows.flatMap((row) => (row.cents === null ? [] : [{ id: row.plan.id, cents: row.cents }]));
  const discountsMonthly = fixed || monthly;
  const intervals = fixed ? (['month'] as const) : [...(monthly ? (['month'] as const) : []), ...(yearly ? (['year'] as const) : [])];
  const money: Pick<NewPromotion, 'percent_off' | 'prices'> | null = fixed
    ? unreadablePrice === undefined && priced.length > 0
      ? { prices: Object.fromEntries(priced.map((row) => [row.id, row.cents])) }
      : null
    : percentOff === null
      ? null
      : { percent_off: percentOff };
  const body: NewPromotion | null =
    money === null || start === null || end === null || (discountsMonthly && monthCount === null) || (limit.trim() !== '' && most === null)
      ? null
      : {
          name: name.trim(),
          headline: headline.trim(),
          ...money,
          intervals: [...intervals],
          months: discountsMonthly ? monthCount : null,
          plan_ids: fixed ? priced.map((row) => row.id) : planIds,
          new_subscribers_only: newOnly,
          max_redemptions: most,
          starts_at: new Date(start).toISOString(),
          ends_at: new Date(end).toISOString(),
        };
  const unreadable =
    money === null
      ? !fixed
        ? `Type the percent off, above 0 and at most ${String(MOST_PERCENT_OFF)}.`
        : unreadablePrice === undefined
          ? 'Type a price for at least one plan.'
          : `Type ${unreadablePrice.plan.name}’s price in dollars, such as 20 or 19.99.`
      : start === null || end === null
        ? 'A start and an end are required.'
        : discountsMonthly && monthCount === null
          ? 'Type the discounted months, 1 to 12.'
          : 'The most redemptions is a whole number, or empty for no limit.';
  const problem = body === null ? unreadable : (promotionProblem(body, offers.plans, offers.promotions, now)?.message ?? null);
  const covered = offers.plans.filter((plan) =>
    body?.plan_ids === null || body?.plan_ids === undefined ? plan.on_sale : body.plan_ids.includes(plan.id),
  );
  /**
   * What the promotion takes off one plan it covers.
   *
   * @param plan The plan.
   * @returns Its price where the promotion sets prices, else the percent off.
   */
  const discountOf = (plan: AdminPlan): { percent: number } | { cents: number } => {
    const price = body?.prices?.[plan.id];
    return price === undefined ? { percent: body?.percent_off ?? 0 } : { cents: price };
  };
  const cards =
    body === null
      ? []
      : covered
          .flatMap((plan) => intervals.map((interval) => promotionCard(plan, interval, discountOf(plan), body.months, at)))
          .filter((line) => line !== null);
  const lines =
    body === null
      ? []
      : covered.flatMap((plan) => {
          const version = versionAt(plan, at);
          const discount = discountOf(plan);
          return version === undefined
            ? []
            : belowCost(
                plan.name,
                version,
                offers.cost_floor_usd_per_credit,
                'cents' in discount ? discount : { percent: discount.percent, intervals: [...intervals] },
              );
        });

  /**
   * Sends the promotion, with the cost floor accepted where the box is ticked.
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
    write((client) => client.createPromotion({ ...body, ...(accepted ? { accept_below_cost: true } : {}) })).then(
      onClose,
      (error: unknown) => {
        setBusy(false);
        if (isBelowCost(error)) {
          setBelowRefused(error.message);
        } else {
          setRefused(error instanceof Error ? error.message : 'The control plane did not answer.');
        }
      },
    );
  };

  return (
    <form className="admin-form" onSubmit={submit} noValidate>
      <h2 id={titleId} className="admin-grant-title">
        New promotion
      </h2>
      <p className="admin-form-text">
        {`A percent off, or a price for each plan, on new subscriptions made through checkout before it ends. Its discount, intervals, and plans never change once it is made; end it and make another to change them. It needs an end, at most ${String(MOST_DAYS)} days after its start, and on each plan and interval it covers it starts at least ${String(PROMOTION_GAP_DAYS)} days after the last promotion there ended.`}
      </p>
      <div className="admin-form-grid">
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
        <Field label="Headline" hint={`On the banner and the cards. ${String(headline.length)} of 40 characters.`}>
          {(id, hintId) => (
            <input
              id={id}
              className="field admin-form-input"
              value={headline}
              maxLength={40}
              aria-describedby={hintId}
              onChange={(event) => {
                setHeadline(event.target.value);
              }}
            />
          )}
        </Field>
        <fieldset className="admin-form-field" data-wide="true">
          <legend className="admin-form-label">Discount</legend>
          <div className="admin-form-checks">
            <label className="admin-form-check">
              <input
                type="radio"
                name="promotion-money"
                checked={!fixed}
                onChange={() => {
                  setFixed(false);
                  setBelowRefused(null);
                }}
              />
              Percent off
            </label>
            <label className="admin-form-check">
              <input
                type="radio"
                name="promotion-money"
                checked={fixed}
                onChange={() => {
                  setFixed(true);
                  setBelowRefused(null);
                }}
              />
              Set prices
            </label>
          </div>
        </fieldset>
        {fixed ? (
          rows.map((row) => (
            <PriceField
              key={row.plan.id}
              row={row}
              onChange={(text) => {
                setPrices((was) => ({ ...was, [row.plan.id]: text }));
                setBelowRefused(null);
              }}
            />
          ))
        ) : (
          <Field label="Percent off" hint={`Above 0, at most ${String(MOST_PERCENT_OFF)}.`}>
            {(id, hintId) => (
              <span className="admin-form-row">
                <input
                  id={id}
                  className="field admin-form-input admin-form-short"
                  inputMode="decimal"
                  value={percent}
                  aria-describedby={hintId}
                  onChange={(event) => {
                    setPercent(event.target.value);
                    setBelowRefused(null);
                  }}
                />
                <span className="admin-margin-sign">%</span>
              </span>
            )}
          </Field>
        )}
        <Field label="Most redemptions" hint="Checkouts it may discount; empty for no limit.">
          {(id, hintId) => (
            <input
              id={id}
              className="field admin-form-input admin-form-short"
              inputMode="numeric"
              value={limit}
              aria-describedby={hintId}
              onChange={(event) => {
                setLimit(event.target.value);
              }}
            />
          )}
        </Field>
        <fieldset className="admin-form-field" data-wide="true">
          <legend className="admin-form-label">Discounts</legend>
          <div className="admin-form-checks">
            <label className="admin-form-check">
              {!fixed && (
                <input
                  type="checkbox"
                  checked={monthly}
                  onChange={(event) => {
                    setMonthly(event.target.checked);
                    setBelowRefused(null);
                  }}
                />
              )}
              {fixed ? 'Monthly billing only, for the first' : 'Monthly billing, for the first'}
              <input
                className="field admin-form-input admin-form-tiny"
                inputMode="numeric"
                aria-label="Discounted months, 1 to 12"
                value={months}
                disabled={!discountsMonthly}
                onChange={(event) => {
                  setMonths(event.target.value);
                }}
              />
              months (1 to 12)
            </label>
            {!fixed && (
              <label className="admin-form-check">
                <input
                  type="checkbox"
                  checked={yearly}
                  onChange={(event) => {
                    setYearly(event.target.checked);
                    setBelowRefused(null);
                  }}
                />
                The first year of annual billing
              </label>
            )}
          </div>
        </fieldset>
        {!fixed && <PlanPicker label="Plans" plans={offers.plans} value={planIds} onChange={setPlanIds} every />}
        <div className="admin-form-field" data-wide="true">
          <label className="admin-form-check">
            <input
              type="checkbox"
              checked={newOnly}
              onChange={(event) => {
                setNewOnly(event.target.checked);
              }}
            />
            New subscribers only: no account that ever had a plan
          </label>
        </div>
        <MomentField label="Starts" value={start} onChange={setStart} now hint="not in the past" />
        <MomentField
          label="Ends"
          value={end}
          onChange={setEnd}
          hint={
            start === null
              ? `at most ${String(MOST_DAYS)} days after the start`
              : `${end === null || end <= start ? '' : `lasts ${lengthText(end - start)}; `}by ${localText(start + MOST_DAYS * DAY_MS)}`
          }
        />
      </div>

      {cards.length > 0 && (
        <div className="admin-form-preview">
          <p className="admin-form-label">The public cards will say</p>
          <ul className="admin-form-facts">
            {cards.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </div>
      )}
      <ul className="admin-form-facts">
        <li>
          Once it starts, its end can only move sooner, never later, and it can be ended now at any time. A checkout opened
          before its end completes at its price.
        </li>
      </ul>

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
          {busy ? 'Sending…' : 'Create promotion'}
        </button>
      </div>
    </form>
  );
}

/**
 * Renders the form of a change to a promotion's names and window.
 *
 * @param props The component's props.
 * @param props.promotion The promotion.
 * @returns The form.
 */
function EditForm({ promotion, titleId, offers, write, onClose }: FormProps & { promotion: AdminPromotion }) {
  const [name, setName] = useState(promotion.name);
  const [headline, setHeadline] = useState(promotion.headline);
  const [start, setStart] = useState<number | null>(Date.parse(promotion.starts_at));
  const [end, setEnd] = useState<number | null>(Date.parse(promotion.ends_at));
  const [refused, setRefused] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const now = useNow();
  const state = stateAt(promotion, now);
  const edit: WindowEdit = {
    ...(name.trim() === promotion.name ? {} : { name: name.trim() }),
    ...(headline.trim() === promotion.headline ? {} : { headline: headline.trim() }),
    ...(start === null || start === Date.parse(promotion.starts_at) ? {} : { starts_at: new Date(start).toISOString() }),
    ...(end === null || end === Date.parse(promotion.ends_at) ? {} : { ends_at: new Date(end).toISOString() }),
  };
  const problem =
    start === null || end === null ? 'A start and an end are required.' : (editProblem(promotion, edit, now, 'promotion')?.message ?? null);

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
    write((client) => client.updatePromotion(promotion.id, edit)).then(onClose, (error: unknown) => {
      setBusy(false);
      setRefused(error instanceof Error ? error.message : 'The control plane did not answer.');
    });
  };

  const plans =
    promotion.plan_ids === null
      ? 'every plan on sale'
      : promotion.plan_ids.map((id) => offers.plans.find((plan) => plan.id === id)?.name ?? id).join(', ');
  return (
    <form className="admin-form" onSubmit={submit} noValidate>
      <h2 id={titleId} className="admin-grant-title">
        {promotion.name}
      </h2>
      <p className="admin-form-text">
        {`${promotionTerms(promotion, offers.plans)}, on ${plans}. These never change; end it and make another to change them.`}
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
        <Field label="Headline" hint={`${String(headline.length)} of 40 characters.`}>
          {(id, hintId) => (
            <input
              id={id}
              className="field admin-form-input"
              value={headline}
              maxLength={40}
              aria-describedby={hintId}
              onChange={(event) => {
                setHeadline(event.target.value);
              }}
            />
          )}
        </Field>
        <MomentField
          label="Starts"
          value={start}
          onChange={setStart}
          now={state === 'scheduled'}
          locked={state === 'scheduled' ? undefined : 'it has started, so its start stays'}
        />
        <MomentField
          label="Ends"
          value={end}
          onChange={setEnd}
          locked={state === 'ended' ? 'it has ended' : undefined}
          hint={
            state === 'running'
              ? 'running: only sooner, and not before now'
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

/** One plan on sale as the form of a promotion that sets prices offers it. */
interface PriceRow {
  /** The plan. */
  plan: AdminPlan;
  /** What was typed for it, trimmed; empty leaves it out. */
  text: string;
  /** The price typed, in cents, or `null` where nothing or no amount is typed. */
  cents: number | null;
  /** Its monthly list price in the version in effect at the start, or `null` where none is. */
  list: number | null;
}

/**
 * Reads the price typed for each plan on sale.
 *
 * @param plans Every plan.
 * @param typed What was typed, by plan id.
 * @param at When the promotion starts, which picks each plan's version.
 * @returns A row per plan on sale, in order.
 */
function priceRows(plans: AdminPlan[], typed: Readonly<Record<string, string>>, at: number): PriceRow[] {
  return plans
    .filter((plan) => plan.on_sale)
    .map((plan) => {
      const text = (typed[plan.id] ?? '').trim();
      return { plan, text, cents: text === '' ? null : parseDollars(text), list: versionAt(plan, at)?.monthly_cents ?? null };
    });
}

/**
 * Renders one plan's promotional price: the field, its list price crossed out beside the price
 * typed with the saving, and beneath, the bound it breaks or the range it may take.
 *
 * @param props The component's props.
 * @param props.row The plan and what was typed for it.
 * @param props.onChange Takes what is typed.
 * @returns The field.
 */
function PriceField({ row, onChange }: { row: PriceRow; onChange: (text: string) => void }) {
  const { plan, text, cents: price, list } = row;
  const problem =
    list === null
      ? null
      : text !== '' && price === null
        ? `Type ${plan.name}’s price in dollars, such as 20 or 19.99.`
        : price === null
          ? null
          : fixedPriceProblem(plan.name, price, list);
  const hint =
    list === null
      ? 'Not sold monthly at the start.'
      : problem ?? `List price ${cents(list)} a month. Empty leaves ${plan.name} out.`;
  return (
    <Field label={`${plan.name}, $`} hint={<span data-problem={problem !== null}>{hint}</span>}>
      {(id, hintId) => (
        <span className="admin-form-row">
          <input
            id={id}
            className="field admin-form-input admin-form-short"
            inputMode="decimal"
            value={text}
            aria-describedby={hintId}
            aria-invalid={problem !== null}
            onChange={(event) => {
              onChange(event.target.value);
            }}
          />
          {list !== null && (
            <span className="admin-card-price">
              <s className="admin-crossed" aria-label={`List price, ${cents(list)}`}>
                {cents(list)}
              </s>
              {price !== null && problem === null && (
                <>
                  <span aria-hidden="true">→</span>
                  <strong>{cents(price)}</strong>
                  <span className="admin-saving">{`${String(savingPercent(price, list))}% off`}</span>
                </>
              )}
            </span>
          )}
        </span>
      )}
    </Field>
  );
}
