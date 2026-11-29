/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The engine sessions table (`GET /v1/admin/sessions`): one row per engine of the period, a
 * session on a machine or an app in a person's browser tab, with whose it was, its app and tier,
 * where it stands, when it ran, its minutes, and its credits.
 * @module
 */
import { creditCount, spanText, timestamp } from '../lib/format';
import type { SessionRow } from './api';
import { appName, engineLook, personName, tierName } from './present';
import { Table, When, Who, type Column } from './Table';

/** Props of {@link SessionsTable}. */
interface SessionsTableProps {
  /** The rows to show, already searched. */
  rows: SessionRow[];
  /** What the table says with no rows. */
  empty: string;
}

/**
 * Renders the engine sessions table.
 *
 * @param props The component's props.
 * @returns The table.
 */
export function SessionsTable({ rows, empty }: SessionsTableProps) {
  const columns: Column<SessionRow>[] = [
    {
      id: 'started',
      label: 'Started',
      sort: (row) => timestamp(row.started_at ?? row.created_at),
      numeric: true,
      render: (row) => <When at={row.started_at ?? row.created_at} />,
    },
    {
      id: 'user',
      label: 'User',
      sort: (row) => personName(row.user).toLowerCase(),
      className: 'admin-who-cell',
      render: (row) => (
        <Who person={row.user} />
      ),
    },
    {
      id: 'project',
      label: 'Project',
      sort: (row) => row.project?.name.toLowerCase() ?? null,
      render: (row) => row.project?.name ?? '—',
    },
    { id: 'app', label: 'App', sort: (row) => appName(row.app), render: (row) => appName(row.app) },
    { id: 'tier', label: 'Tier', sort: (row) => tierName(row.tier), render: (row) => tierName(row.tier) },
    {
      id: 'status',
      label: 'Status',
      sort: (row) => row.status,
      render: (row) => {
        const look = engineLook(row.status);
        return (
          <span className="admin-status" title={row.end_reason ?? undefined}>
            <span className={`dot ${look.dot}`} aria-hidden="true" />
            {look.label}
            {row.end_reason !== null && <span className="admin-sub"> · {row.end_reason}</span>}
          </span>
        );
      },
    },
    {
      id: 'ended',
      label: 'Ended',
      sort: (row) => timestamp(row.ended_at),
      numeric: true,
      render: (row) => <When at={row.ended_at} />,
    },
    {
      id: 'minutes',
      label: 'Time',
      sort: (row) => row.minutes,
      numeric: true,
      render: (row) => (row.minutes === null ? '—' : spanText(row.minutes * 60_000)),
    },
    { id: 'credits', label: 'Credits', sort: (row) => row.credits, numeric: true, render: (row) => creditCount(row.credits) },
  ];
  return (
    <Table
      label="Engine sessions"
      columns={columns}
      rows={rows}
      rowKey={(row) => row.id}
      initialSort={{ column: 'started', direction: 'desc' }}
      empty={empty}
    />
  );
}
