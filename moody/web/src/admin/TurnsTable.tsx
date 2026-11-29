/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The turns table (`GET /v1/admin/turns`): one row per turn of the agent, which is what the
 * operator calls a session: when, whose, in which project, what it was for (the first words of the
 * message that began it), what it ran on, how long it took, its context, its cost, its tools, and
 * how it ended.
 *
 * A row opens to show every tool it called with its count, the outside services it used, its
 * subagents, its generations, what its cost was made of, and the error it ended on.
 * @module
 */
import { price, spanText, timestamp, tokenCount } from '../lib/format';
import type { TurnRow } from './api';
import { disciplineName, loopName, modelName, OUTCOME_LOOKS, personName } from './present';
import { Table, When, Who, type Column } from './Table';

/** Writes a whole number with thousands separators. */
const whole = new Intl.NumberFormat('en-US');

/** The tools a row names before the rest are left to its details. */
const TOOLS_IN_ROW = 3;

/**
 * Renders what an opened row shows.
 *
 * @param props The component's props.
 * @param props.turn The turn.
 * @returns The details.
 */
function TurnDetail({ turn }: { turn: TurnRow }) {
  return (
    <div className="admin-detail">
      <section>
        <h4>Project</h4>
        <p>
          {turn.project === null
            ? 'None, or since deleted'
            : [turn.project.name, disciplineName(turn.project.discipline), turn.project.format]
                .filter((part) => part !== '')
                .join(' · ')}
        </p>
        <h4>Message</h4>
        <p className="admin-detail-message">{turn.message === '' ? '—' : turn.message}</p>
        {turn.error !== null && (
          <>
            <h4>Ended on</h4>
            <p className="admin-detail-error">{turn.error}</p>
          </>
        )}
        <h4>Cost</h4>
        <p>
          {price(turn.model_usd)} model · {price(turn.generation_usd)} for {whole.format(turn.generations)} generation
          {turn.generations === 1 ? '' : 's'}
        </p>
        <h4>Context</h4>
        <p>
          {whole.format(turn.input_tokens)} tokens in · {whole.format(turn.output_tokens)} out
        </p>
      </section>
      <section>
        <h4>
          Tools ({whole.format(turn.tool_calls)} call{turn.tool_calls === 1 ? '' : 's'})
        </h4>
        {turn.tools.length === 0 ? (
          <p>No tool calls.</p>
        ) : (
          <ul className="admin-counts">
            {turn.tools.map((tool) => (
              <li key={tool.tool}>
                <span className="mono">{tool.tool}</span>
                <span>{whole.format(tool.calls)}</span>
              </li>
            ))}
          </ul>
        )}
      </section>
      <section>
        <h4>Connectors</h4>
        {turn.connectors.length === 0 ? (
          <p>None: the turn reached nothing outside Moody.</p>
        ) : (
          <ul className="admin-counts">
            {turn.connectors.map((connector) => (
              <li key={connector.id}>
                <span>{connector.name}</span>
                <span>{connector.calls === 0 ? 'used' : whole.format(connector.calls)}</span>
              </li>
            ))}
          </ul>
        )}
        <h4>Subagents</h4>
        {turn.subagents.length === 0 ? (
          <p>None.</p>
        ) : (
          <ul className="admin-counts">
            {turn.subagents.map((agent, index) => (
              <li key={`${agent.name}-${String(index)}`}>
                <span>{agent.name}</span>
                <span>{agent.state}</span>
              </li>
            ))}
          </ul>
        )}
        <p className="admin-detail-id">
          Turn <span className="mono">{turn.id}</span>
        </p>
      </section>
    </div>
  );
}

/** Props of {@link TurnsTable}. */
interface TurnsTableProps {
  /** The rows to show, already searched. */
  rows: TurnRow[];
  /** What the table says with no rows. */
  empty: string;
}

/**
 * Renders the turns table.
 *
 * @param props The component's props.
 * @returns The table.
 */
export function TurnsTable({ rows, empty }: TurnsTableProps) {
  const columns: Column<TurnRow>[] = [
    {
      id: 'when',
      label: 'When',
      sort: (row) => timestamp(row.started_at),
      numeric: true,
      render: (row) => <When at={row.started_at} />,
    },
    {
      id: 'user',
      label: 'User · project',
      sort: (row) => personName(row.user).toLowerCase(),
      className: 'admin-who-cell',
      render: (row) => (
        <span className="admin-stack">
          <Who person={row.user} />
          <span className="admin-sub">
            {row.project === null ? 'No project' : row.project.name}
          </span>
        </span>
      ),
    },
    {
      id: 'message',
      label: 'What it was for',
      className: 'admin-message-cell',
      render: (row) => <span className="admin-message">{row.message === '' ? '—' : row.message}</span>,
    },
    {
      id: 'agent',
      label: 'Loop · model',
      sort: (row) => row.model,
      render: (row) => (
        <span className="admin-stack">
          <span>{modelName(row.model)}</span>
          <span className="admin-sub">{loopName(row.loop)}</span>
        </span>
      ),
    },
    {
      id: 'seconds',
      label: 'Took',
      sort: (row) => row.seconds,
      numeric: true,
      render: (row) => (row.seconds === null ? '—' : spanText(row.seconds * 1000)),
    },
    {
      id: 'tokens',
      label: 'Tokens in / out',
      sort: (row) => row.input_tokens + row.output_tokens,
      numeric: true,
      render: (row) => `${tokenCount(row.input_tokens)} / ${tokenCount(row.output_tokens)}`,
    },
    { id: 'cost', label: 'Cost', sort: (row) => row.cost_usd, numeric: true, render: (row) => price(row.cost_usd) },
    {
      id: 'tools',
      label: 'Tools',
      sort: (row) => row.tool_calls,
      numeric: true,
      render: (row) => (
        <span className="admin-stack">
          <span>{whole.format(row.tool_calls)}</span>
          {row.tools.length > 0 && (
            <span className="admin-sub">
              {row.tools
                .slice(0, TOOLS_IN_ROW)
                .map((tool) => `${tool.tool} ${String(tool.calls)}`)
                .join(', ')}
              {row.tools.length > TOOLS_IN_ROW ? ', …' : ''}
            </span>
          )}
        </span>
      ),
    },
    {
      id: 'connectors',
      label: 'Connectors',
      sort: (row) => row.connectors.length,
      numeric: true,
      render: (row) =>
        row.connectors.length === 0 ? (
          '—'
        ) : (
          <span className="admin-stack">
            <span>{whole.format(row.connectors.length)}</span>
            <span className="admin-sub">{row.connectors.map((connector) => connector.name).join(', ')}</span>
          </span>
        ),
    },
    {
      id: 'outcome',
      label: 'Ended',
      sort: (row) => row.outcome,
      render: (row) => (
        <span className="admin-status">
          <span className={`dot ${OUTCOME_LOOKS[row.outcome].dot}`} aria-hidden="true" />
          {OUTCOME_LOOKS[row.outcome].label}
        </span>
      ),
    },
  ];
  return (
    <Table
      label="Turns"
      columns={columns}
      rows={rows}
      rowKey={(row) => row.id}
      initialSort={{ column: 'when', direction: 'desc' }}
      empty={empty}
      detail={(row) => <TurnDetail turn={row} />}
    />
  );
}
