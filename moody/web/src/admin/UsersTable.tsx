/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The users table (`GET /v1/admin/users`): one row per account, with its use of the period.
 *
 * A user's name is a button that shows that user's turns, which is how the operator goes from who
 * to what they did; beneath it are their address and whether the invite list names them. Beneath
 * a user's credits is the action that grants them more by hand (`GrantDialog.tsx`). A cell
 * that stacks two figures sorts by the first: spend by the model's and generations' together,
 * engines by their number. The source column says how the user found the product: their answer to
 * the studio's question, by the catalog's name, with what they wrote beside it, or that they
 * skipped it, and beneath it the site that linked their first visit and its `utm_source`; a
 * control plane that records none leaves it empty. Above the table, {@link SourcesTally} counts the
 * answers.
 * @module
 */
import { catalog } from '../lib/catalog';
import { creditCount, price, shortDate, shortDateTime, spanText, timestamp, tokenCount } from '../lib/format';
import type { Person, SourceCount, UserRow, UserSource } from './api';
import { Breakdown } from './OverviewTiles';
import { loopName, modelName, personName } from './present';
import { Table, type Column } from './Table';

/** Writes a whole number with thousands separators. */
const whole = new Intl.NumberFormat('en-US');

/**
 * Names how a user found the product.
 *
 * @param source What was recorded, or absent or `null` for nothing.
 * @returns The answer's name, with what was written beside it, or "Skipped"; empty for no answer.
 */
function answerText(source: UserSource | null | undefined): string {
  if (source?.answer !== undefined && source.answer !== null) {
    const answer = source.answer;
    const name = catalog.signup_sources.find((option) => option.id === answer)?.name ?? answer;
    return source.detail === undefined || source.detail === null || source.detail === '' ? name : `${name}: ${source.detail}`;
  }
  return source?.skipped === true ? 'Skipped' : '';
}

/**
 * Says where a user's first visit came from.
 *
 * @param source What was recorded, or absent or `null` for nothing.
 * @returns The referring site's host and the `utm_source`, those present, or empty for neither.
 */
function arrivalText(source: UserSource | null | undefined): string {
  return [source?.referrer, source?.utm_source].filter((part) => typeof part === 'string' && part !== '').join(' · ');
}

/** Props of {@link SourcesTally}. */
interface SourcesTallyProps {
  /** How many found the product each way, most first. */
  sources: SourceCount[];
}

/**
 * Renders how many users found the product each way.
 *
 * @param props The component's props.
 * @returns The tally.
 */
export function SourcesTally({ sources }: SourcesTallyProps) {
  return (
    <div className="admin-breakdowns mb-3">
      <Breakdown
        title="Where sign-ups came from"
        rows={sources.map((source) => ({ name: source.name, figure: whole.format(source.count) }))}
        empty="No sign-ups yet."
      />
    </div>
  );
}

/** Props of {@link UsersTable}. */
interface UsersTableProps {
  /** The rows to show, already searched. */
  rows: UserRow[];
  /** Shows a user's turns. */
  onShowTurns: (person: Person) => void;
  /** Opens the dialog that grants a user credits by hand. */
  onGrant: (row: UserRow) => void;
  /** What the table says with no rows. */
  empty: string;
}

/**
 * Renders the users table.
 *
 * @param props The component's props.
 * @returns The table.
 */
export function UsersTable({ rows, onShowTurns, onGrant, empty }: UsersTableProps) {
  const columns: Column<UserRow>[] = [
    {
      id: 'user',
      label: 'User',
      sort: (row) => personName(row).toLowerCase(),
      className: 'admin-person-cell',
      render: (row) => (
        <button
          type="button"
          className="admin-person"
          title={`Show the turns of ${row.email}`}
          onClick={() => {
            onShowTurns(row);
          }}
        >
          <span className="admin-person-name">{personName(row)}</span>
          {row.name !== '' && <span className="admin-person-email">{row.email}</span>}
          <span className="admin-person-email">{row.invited ? 'Invited' : 'Not invited'}</span>
        </button>
      ),
    },
    {
      id: 'signed_up',
      label: 'Signed up',
      sort: (row) => timestamp(row.signed_up),
      numeric: true,
      render: (row) => shortDate(row.signed_up),
    },
    {
      id: 'last_active',
      label: 'Last active',
      sort: (row) => timestamp(row.last_active),
      numeric: true,
      render: (row) => shortDateTime(row.last_active),
    },
    {
      id: 'credits',
      label: 'Credits',
      sort: (row) => row.credits,
      numeric: true,
      render: (row) => (
        <span className="admin-stack">
          <span>{creditCount(row.credits)}</span>
          <button
            type="button"
            className="admin-grant-open"
            aria-label={`Grant credits to ${row.email}`}
            onClick={() => {
              onGrant(row);
            }}
          >
            Grant credits
          </button>
        </span>
      ),
    },
    { id: 'projects', label: 'Projects', sort: (row) => row.projects, numeric: true, render: (row) => whole.format(row.projects) },
    { id: 'turns', label: 'Turns', sort: (row) => row.turns, numeric: true, render: (row) => whole.format(row.turns) },
    {
      id: 'tokens',
      label: 'Tokens in / out',
      sort: (row) => row.input_tokens + row.output_tokens,
      numeric: true,
      render: (row) => `${tokenCount(row.input_tokens)} / ${tokenCount(row.output_tokens)}`,
    },
    {
      id: 'spend',
      label: 'Spend',
      sort: (row) => row.model_usd + row.generation_usd,
      numeric: true,
      render: (row) => (
        <span className="admin-stack">
          <span>{price(row.model_usd + row.generation_usd)}</span>
          <span className="admin-sub">
            {`${price(row.model_usd)}\u00a0model · ${price(row.generation_usd)}\u00a0gen.`}
          </span>
        </span>
      ),
    },
    { id: 'tool_calls', label: 'Tools', sort: (row) => row.tool_calls, numeric: true, render: (row) => whole.format(row.tool_calls) },
    {
      id: 'engines',
      label: 'Engines',
      sort: (row) => row.engine_sessions,
      numeric: true,
      render: (row) => (
        <span className="admin-stack">
          <span>{whole.format(row.engine_sessions)}</span>
          {row.engine_sessions > 0 && (
            <span className="admin-sub">
              {`${spanText(row.engine_minutes * 60_000).replaceAll(' ', '\u00a0')} · ${creditCount(row.engine_credits)}\u00a0cr`}
            </span>
          )}
        </span>
      ),
    },
    {
      id: 'source',
      label: 'Source',
      sort: (row) => answerText(row.source).toLowerCase(),
      render: (row) => {
        const answer = answerText(row.source);
        const arrival = arrivalText(row.source);
        return (
          <span className="admin-stack">
            {answer === '' ? null : <span>{answer}</span>}
            {arrival === '' ? null : <span className="admin-sub">{arrival}</span>}
          </span>
        );
      },
    },
    {
      id: 'agent',
      label: 'Last model',
      sort: (row) => row.model,
      render: (row) =>
        row.loop === null ? (
          '—'
        ) : (
          <span className="admin-stack">
            <span>{modelName(row.model)}</span>
            <span className="admin-sub">{loopName(row.loop)}</span>
          </span>
        ),
    },
  ];
  return (
    <Table
      label="Users"
      columns={columns}
      rows={rows}
      rowKey={(row) => row.id}
      initialSort={{ column: 'last_active', direction: 'desc' }}
      empty={empty}
    />
  );
}
