/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The dashboard's campaigns: a table on a wide window and a list on a narrow one, both in the order
 * the person picks, with what each can be asked to do.
 *
 * The table's headings are the buttons that order it; the list, which has none, takes its order from
 * a field above it. The bar under what a campaign spent is its part of all spent in the same
 * currency, so campaigns in different currencies are never measured against each other.
 *
 * "Pause" stands on an active campaign, "Resume" on a paused one, and "Change budget" on both, and on
 * one in a state of the platform's own; an ended one has none. Each writes a request for Moody
 * (`requests.ts`), "Change budget" once the person has said what to, on a line under the campaign.
 * @module
 */
import { Fragment, useId, useRef, useState, type SyntheticEvent } from 'react';
import { ArrowDown, ArrowUp, ChevronsUpDown } from 'lucide-react';
import type { AdCampaign } from '../../lib/adsDepartment';
import { brand } from '../../lib/catalog';
import { cx } from '../../lib/cx';
import { useMediaQuery } from '../hooks';
import {
  countText,
  moneyText,
  pressColumn,
  rateText,
  resultText,
  shareText,
  sortCampaigns,
  spendShare,
  type CampaignColumn,
  type CampaignOrder,
} from './figures';
import { PlatformMark, StatusChip } from './parts';
import { budgetRequest, pauseRequest, resumeRequest, type BudgetSpan } from './requests';

/** The columns, in order, with their headings. */
const COLUMNS: readonly { by: CampaignColumn; name: string; figure: boolean }[] = [
  { by: 'name', name: 'Campaign', figure: false },
  { by: 'status', name: 'Status', figure: false },
  { by: 'spend', name: 'Spend', figure: true },
  { by: 'results', name: 'Results', figure: true },
  { by: 'cost_per_result', name: 'Cost per result', figure: true },
  { by: 'ctr', name: 'CTR', figure: true },
];

/** Below this width the campaigns are a list. */
const NARROW = '(max-width: 899.98px)';

/**
 * Tells one campaign from every other.
 *
 * @param campaign The campaign.
 * @returns Its key, since an identifier is a platform's own.
 */
function keyOf(campaign: AdCampaign): string {
  return `${campaign.platform}/${campaign.account}/${campaign.campaign}`;
}

/** Props of {@link CampaignsTable}. */
interface CampaignsTableProps {
  /** The campaigns. */
  campaigns: readonly AdCampaign[];
  /** The plan's currency, whose campaigns stand first in an order by money. */
  currency: string;
  /** The identifier of the heading that names them. */
  titledBy: string;
  /** Whether an ad account is connected, without which there is nothing to ask. */
  canAsk: boolean;
  /** Asks Moody for something. */
  onAsk: (text: string) => void;
}

/**
 * Renders the campaigns.
 *
 * @param props The component's props.
 * @returns The table, or the list on a narrow window.
 */
export function CampaignsTable({ campaigns, currency, titledBy, canAsk, onAsk }: CampaignsTableProps) {
  const narrow = useMediaQuery(NARROW);
  const [order, setOrder] = useState<CampaignOrder>({ by: 'spend', descending: true });
  // The campaign whose new budget is being written
  const [budgeting, setBudgeting] = useState<string | null>(null);
  const opener = useRef<HTMLButtonElement | null>(null);
  const sorted = sortCampaigns(campaigns, order, currency);

  /** Puts the budget's line away, giving the focus back to its button. */
  function closeBudget(): void {
    setBudgeting(null);
    opener.current?.focus();
  }

  const actions = (campaign: AdCampaign) => (
    <CampaignActions
      campaign={campaign}
      disabled={!canAsk}
      budgeting={budgeting === keyOf(campaign)}
      onAsk={onAsk}
      onBudget={(from) => {
        opener.current = from;
        setBudgeting(budgeting === keyOf(campaign) ? null : keyOf(campaign));
      }}
    />
  );
  const budget = (campaign: AdCampaign) =>
    budgeting === keyOf(campaign) ? <BudgetRequest campaign={campaign} onAsk={onAsk} onCancel={closeBudget} /> : null;

  if (narrow) {
    return (
      <>
        <OrderField order={order} onOrder={setOrder} />
        <ul aria-labelledby={titledBy} className="ads-list">
          {sorted.map((campaign) => (
            <li key={keyOf(campaign)}>
              <div className="flex items-start gap-2.5">
                <PlatformMark platform={campaign.platform} />
                <p className="min-w-0 flex-1 pt-0.5 text-sm font-medium break-words">{campaign.name}</p>
                <StatusChip status={campaign.status} />
              </div>
              <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2.5">
                <Figure name="Spend" value={moneyText(campaign.spend, campaign.currency)}>
                  <ShareBar share={spendShare(campaign, campaigns)} />
                </Figure>
                <Figure name="Results" value={countText(campaign.results)}>
                  <ResultKind name={campaign.result_name} />
                </Figure>
                <Figure name="Cost per result" value={moneyText(campaign.cost_per_result, campaign.currency)} />
                <Figure name="CTR" value={rateText(campaign.ctr)} />
              </dl>
              <div className="mt-2 -ml-2">{actions(campaign)}</div>
              {budget(campaign)}
            </li>
          ))}
        </ul>
      </>
    );
  }
  return (
    <table className="ads-table" aria-labelledby={titledBy}>
      <thead>
        <tr>
          {COLUMNS.map(({ by, name, figure }) => (
            <th
              key={by}
              scope="col"
              data-figure={figure}
              aria-sort={order.by !== by ? 'none' : order.descending ? 'descending' : 'ascending'}
            >
              <button
                type="button"
                className="ads-sort"
                onClick={() => {
                  setOrder(pressColumn(order, by));
                }}
              >
                {name}
                {order.by !== by ? (
                  <ChevronsUpDown aria-hidden="true" />
                ) : order.descending ? (
                  <ArrowDown aria-hidden="true" />
                ) : (
                  <ArrowUp aria-hidden="true" />
                )}
              </button>
            </th>
          ))}
          <th scope="col">
            <span className="sr-only">Actions</span>
          </th>
        </tr>
      </thead>
      <tbody>
        {sorted.map((campaign) => (
          <Fragment key={keyOf(campaign)}>
            <tr>
              <th scope="row">
                <span className="flex items-center gap-2.5">
                  <PlatformMark platform={campaign.platform} />
                  <span className="line-clamp-2 min-w-0 break-words" title={campaign.name}>
                    {campaign.name}
                  </span>
                </span>
              </th>
              <td>
                <StatusChip status={campaign.status} />
              </td>
              <td data-figure="true">
                {moneyText(campaign.spend, campaign.currency)}
                <ShareBar share={spendShare(campaign, campaigns)} />
              </td>
              <td data-figure="true">
                {countText(campaign.results)}
                <ResultKind name={campaign.result_name} />
              </td>
              <td data-figure="true">{moneyText(campaign.cost_per_result, campaign.currency)}</td>
              <td data-figure="true">{rateText(campaign.ctr)}</td>
              <td className="ads-table-actions">{actions(campaign)}</td>
            </tr>
            {budgeting === keyOf(campaign) ? (
              <tr className="ads-table-under">
                <td colSpan={COLUMNS.length + 1}>{budget(campaign)}</td>
              </tr>
            ) : null}
          </Fragment>
        ))}
      </tbody>
    </table>
  );
}

/** Props of {@link OrderField}. */
interface OrderFieldProps {
  /** The order. */
  order: CampaignOrder;
  /** Changes it. */
  onOrder: (order: CampaignOrder) => void;
}

/**
 * Renders the field that orders the list, with the button that turns the order round.
 *
 * @param props The component's props.
 * @returns The field.
 */
function OrderField({ order, onOrder }: OrderFieldProps) {
  const id = useId();
  return (
    <div className="mb-3 flex items-center gap-2">
      <label htmlFor={id} className="flex-none text-xs text-muted">
        Sort by
      </label>
      <select
        id={id}
        className="field field-sm min-w-0 flex-1"
        value={order.by}
        onChange={(event) => {
          const column = COLUMNS.find(({ by }) => by === event.target.value);
          if (column !== undefined) {
            onOrder(pressColumn(order, column.by));
          }
        }}
      >
        {COLUMNS.map(({ by, name }) => (
          <option key={by} value={by}>
            {name}
          </option>
        ))}
      </select>
      <button
        type="button"
        className="icon-btn"
        aria-label={order.descending ? 'Descending. Turn the order round' : 'Ascending. Turn the order round'}
        title="Turn the order round"
        onClick={() => {
          onOrder({ ...order, descending: !order.descending });
        }}
      >
        {order.descending ? <ArrowDown aria-hidden="true" /> : <ArrowUp aria-hidden="true" />}
      </button>
    </div>
  );
}

/** Props of {@link Figure}. */
interface FigureProps {
  /** What the figure is. */
  name: string;
  /** The figure. */
  value: string;
  /** What stands under it. */
  children?: React.ReactNode;
}

/**
 * Renders one figure of a campaign in the list.
 *
 * @param props The component's props.
 * @returns The figure.
 */
function Figure({ name, value, children }: FigureProps) {
  return (
    <div className="min-w-0">
      <dt className="text-xs text-muted">{name}</dt>
      <dd className="mt-0.5 text-sm tabular-nums">
        {value}
        {children}
      </dd>
    </div>
  );
}

/** Props of {@link ResultKind}. */
interface ResultKindProps {
  /** What one of the campaign's results is, or `null` where it is not known. */
  name: string | null;
}

/**
 * Renders what a campaign's results are, under how many there were.
 *
 * @param props The component's props.
 * @returns The words, or nothing where they are not known.
 */
function ResultKind({ name }: ResultKindProps) {
  if (name === null) {
    return null;
  }
  const words = resultText(name);
  return (
    <span className="ads-kind" title={words}>
      {words}
    </span>
  );
}

/** Props of {@link ShareBar}. */
interface ShareBarProps {
  /** The campaign's part of what was spent, or `null` for none known. */
  share: number | null;
}

/**
 * Renders a campaign's part of all that was spent as a thin bar.
 *
 * @param props The component's props.
 * @returns The bar, with the part in words on hover and to a screen reader.
 */
function ShareBar({ share }: ShareBarProps) {
  if (share === null) {
    return null;
  }
  const words = `${shareText(share)} of all spend`;
  return (
    <span className="ads-share" title={words}>
      <span aria-hidden="true" style={{ width: `${share * 100}%` }} />
      <span className="sr-only">, {words}</span>
    </span>
  );
}

/** Props of {@link CampaignActions}. */
interface CampaignActionsProps {
  /** The campaign. */
  campaign: AdCampaign;
  /** Whether nothing can be asked now. */
  disabled: boolean;
  /** Whether its new budget is being written. */
  budgeting: boolean;
  /** Asks Moody for something. */
  onAsk: (text: string) => void;
  /** Opens or puts away the line that asks for its new budget. */
  onBudget: (from: HTMLButtonElement) => void;
}

/**
 * Renders what a campaign can be asked to do.
 *
 * @param props The component's props.
 * @returns The buttons, or nothing for an ended campaign.
 */
function CampaignActions({ campaign, disabled, budgeting, onAsk, onBudget }: CampaignActionsProps) {
  const { status, name } = campaign;
  if (status === 'ended') {
    return null;
  }
  const button = 'btn btn-quiet btn-sm h-8 px-2 text-xs';
  return (
    <div className="ads-row-actions">
      {status === 'other' ? null : (
        <button
          type="button"
          className={button}
          aria-label={`${status === 'active' ? 'Pause' : 'Resume'} ${name}`}
          disabled={disabled}
          onClick={() => {
            onAsk(status === 'active' ? pauseRequest(campaign) : resumeRequest(campaign));
          }}
        >
          {status === 'active' ? 'Pause' : 'Resume'}
        </button>
      )}
      <button
        type="button"
        className={cx(button, budgeting && 'text-fg')}
        aria-label={`Change budget of ${name}`}
        aria-expanded={budgeting}
        disabled={disabled}
        onClick={(event) => {
          onBudget(event.currentTarget);
        }}
      >
        Change budget
      </button>
    </div>
  );
}

/** Props of {@link BudgetRequest}. */
interface BudgetRequestProps {
  /** The campaign. */
  campaign: AdCampaign;
  /** Asks Moody for something. */
  onAsk: (text: string) => void;
  /** Puts the line away. */
  onCancel: () => void;
}

/**
 * Renders the line that asks what a campaign's budget should be. Escape puts it away and leaves the
 * dashboard open.
 *
 * @param props The component's props.
 * @returns The line.
 */
function BudgetRequest({ campaign, onAsk, onCancel }: BudgetRequestProps) {
  const amountId = useId();
  const errorId = useId();
  const [amount, setAmount] = useState('');
  const [span, setSpan] = useState<BudgetSpan>('day');
  const [refused, setRefused] = useState(false);

  /**
   * Asks for the budget, or says that the amount is not one.
   *
   * @param event The form's submission.
   */
  function submit(event: SyntheticEvent): void {
    event.preventDefault();
    const value = Number(amount);
    if (amount.trim() === '' || !Number.isFinite(value) || value <= 0) {
      setRefused(true);
      return;
    }
    onAsk(budgetRequest(campaign, value, span));
  }

  return (
    <form
      noValidate
      className="ads-budget"
      onSubmit={submit}
      onKeyDown={(event) => {
        if (event.key === 'Escape') {
          event.preventDefault();
          event.stopPropagation();
          onCancel();
        }
      }}
    >
      <label htmlFor={amountId} className="text-xs text-muted">
        New budget{campaign.currency === '' ? '' : ` in ${campaign.currency}`}
      </label>
      <input
        id={amountId}
        ref={focusOnMount}
        className="field field-sm w-28 tabular-nums"
        type="number"
        inputMode="decimal"
        min="0"
        step="any"
        value={amount}
        aria-invalid={refused}
        aria-describedby={refused ? errorId : undefined}
        onChange={(event) => {
          setAmount(event.target.value);
          setRefused(false);
        }}
      />
      <select
        className="field field-sm w-28"
        aria-label="What the budget is for"
        value={span}
        onChange={(event) => {
          setSpan(event.target.value === 'total' ? 'total' : 'day');
        }}
      >
        <option value="day">a day</option>
        <option value="total">in total</option>
      </select>
      <button type="submit" className="btn btn-ghost btn-sm">
        Ask {brand}
      </button>
      <button type="button" className="btn btn-quiet btn-sm" onClick={onCancel}>
        Cancel
      </button>
      {refused ? (
        <p id={errorId} role="alert" className="w-full text-xs text-bad">
          Enter an amount greater than zero.
        </p>
      ) : null}
    </form>
  );
}

/**
 * Gives an element the focus as it appears.
 *
 * @param element The element, or `null` as it goes.
 */
function focusOnMount(element: HTMLElement | null): void {
  element?.focus();
}
