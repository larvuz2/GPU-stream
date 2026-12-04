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
 * engines by their number.
 * @module
 */
import { creditCount, price, shortDate, shortDateTime, spanText, timestamp, tokenCount } from '../lib/format';
import type { Person, UserRow } from './api';
import { loopName, modelName, personName } from './present';
import { Table, type Column } from './Table';

/** Writes a whole number with thousands separators. */
const whole = new Intl.NumberFormat('en-US');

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
