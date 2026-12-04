/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The admin page's one table: sortable by any column, with rows that may open to show more.
 *
 * Each column says how a row reads in it (`render`) and what it sorts by (`sort`), so a column of
 * costs sorts by the number while it shows `$0.65`. A header is a button that sorts by its column,
 * descending first for numbers and ascending first for text, and toggles on a second press; the
 * header carries `aria-sort`, so the order is announced as well as drawn. Numbers are right
 * aligned in tabular figures, so a column of them lines up. A table wider than the screen scrolls
 * inside its own frame, never the page. A row that opens (`detail`) has a button in its first
 * cell, and its detail is a full-width row beneath it. A table of figures may end on a row of
 * totals (`footer`), which stays last whatever the order. Each cell carries its column's label
 * (`data-label`), so a table that a phone cannot fit may be laid out as one card per row instead.
 * @module
 */
import { ChevronDown, ChevronRight, ChevronUp } from 'lucide-react';
import { Fragment, useState, type ReactNode } from 'react';
import { cx } from '../lib/cx';
import { timestamp } from '../lib/format';
import type { Person } from './api';
import { personName } from './present';

/** One column of a {@link Table}. */
export interface Column<Row> {
  /** The column's id, unique in the table. */
  id: string;
  /** Its header. */
  label: string;
  /** How a row reads in it. */
  render: (row: Row) => ReactNode;
  /** What a row sorts by in it; a column without one does not sort. */
  sort?: (row: Row) => number | string | null;
  /** Whether it holds numbers, which are right-aligned and sort largest first. */
  numeric?: boolean;
  /** Extra classes for its cells, such as a width. */
  className?: string;
}

/** Which column a table is sorted by, and which way. */
export interface SortOrder {
  /** The column's id. */
  column: string;
  /** `desc` for largest or latest first. */
  direction: 'asc' | 'desc';
}

/** Writes the date of a moment in a cell, in the reader's time zone. */
const cellDate = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' });

/** Writes the time of a moment in a cell, in the reader's time zone. */
const cellTime = new Intl.DateTimeFormat('en-US', { hour: 'numeric', minute: '2-digit' });

/**
 * Renders a moment in a cell as its date over its time, which keeps a column of them narrow.
 *
 * @param props The component's props.
 * @param props.at An ISO 8601 timestamp, or `null`.
 * @returns The moment, or a dash for none.
 */
export function When({ at }: { at: string | null }) {
  const moment = timestamp(at);
  if (moment === null) {
    return '—';
  }
  return (
    <span className="admin-stack">
      <span>{cellDate.format(moment)}</span>
      <span className="admin-sub">{cellTime.format(moment)}</span>
    </span>
  );
}

/**
 * Renders whose a row is in a cell: their name, or their address with a place to break before its
 * `@`, so a long address wraps where it reads rather than mid-word.
 *
 * @param props The component's props.
 * @param props.person The person.
 * @returns The name.
 */
export function Who({ person }: { person: Person }) {
  const at = person.email.indexOf('@');
  return (
    <span className="admin-person-name" title={person.email}>
      {person.name !== '' || at <= 0 ? (
        personName(person)
      ) : (
        <>
          {person.email.slice(0, at)}
          <wbr />
          {person.email.slice(at)}
        </>
      )}
    </span>
  );
}

/** Props of {@link Table}. */
interface TableProps<Row> {
  /** The table's name, for assistive technology. */
  label: string;
  /** The columns, in order. */
  columns: Column<Row>[];
  /** The rows, in any order. */
  rows: Row[];
  /** A row's unique key. */
  rowKey: (row: Row) => string;
  /** The order it opens in. */
  initialSort: SortOrder;
  /** What it says when it has no rows. */
  empty: ReactNode;
  /** What a row shows when opened, for a table whose rows open. */
  detail?: (row: Row) => ReactNode;
  /** A last row that sums the rows, by what each column shows in it, for a table that has one. */
  footer?: (column: Column<Row>) => ReactNode;
}

/**
 * Compares two sort values, a missing one last whichever way the table is sorted.
 *
 * @param a The first value.
 * @param b The second value.
 * @param direction The table's direction.
 * @returns A negative number where `a` comes first.
 */
function compare(a: number | string | null, b: number | string | null, direction: 'asc' | 'desc'): number {
  if (a === null || b === null) {
    return a === b ? 0 : a === null ? 1 : -1;
  }
  const order = typeof a === 'number' && typeof b === 'number' ? a - b : String(a).localeCompare(String(b));
  return direction === 'asc' ? order : -order;
}

/**
 * Renders a sortable table, or what it says when it has no rows.
 *
 * @param props The component's props.
 * @returns The table.
 */
export function Table<Row>({ label, columns, rows, rowKey, initialSort, empty, detail, footer }: TableProps<Row>) {
  const [order, setOrder] = useState<SortOrder>(initialSort);
  const [open, setOpen] = useState<ReadonlySet<string>>(new Set());
  const sorting = columns.find((column) => column.id === order.column)?.sort;
  const sorted = sorting === undefined ? rows : [...rows].sort((a, b) => compare(sorting(a), sorting(b), order.direction));

  /**
   * Sorts by a column: its natural direction first, the other on a second press.
   *
   * @param column The column.
   */
  const sortBy = (column: Column<Row>): void => {
    setOrder((current) =>
      current.column === column.id
        ? { column: column.id, direction: current.direction === 'asc' ? 'desc' : 'asc' }
        : { column: column.id, direction: column.numeric === true ? 'desc' : 'asc' },
    );
  };

  /**
   * Opens a row, or closes it.
   *
   * @param key The row's key.
   */
  const toggle = (key: string): void => {
    setOpen((current) => {
      const next = new Set(current);
      if (!next.delete(key)) {
        next.add(key);
      }
      return next;
    });
  };

  if (rows.length === 0) {
    return <p className="admin-empty">{empty}</p>;
  }
  return (
    <div className="admin-table-frame">
      <table className="admin-table" aria-label={label}>
        <thead>
          <tr>
            {detail !== undefined && (
              <th scope="col" className="admin-toggle-cell">
                <span className="sr-only">Details</span>
              </th>
            )}
            {columns.map((column) => {
              const active = order.column === column.id;
              const Arrow = order.direction === 'asc' ? ChevronUp : ChevronDown;
              return (
                <th
                  key={column.id}
                  scope="col"
                  className={cx(column.numeric === true && 'num', column.className)}
                  aria-sort={active ? (order.direction === 'asc' ? 'ascending' : 'descending') : undefined}
                >
                  {column.sort === undefined ? (
                    column.label
                  ) : (
                    <button
                      type="button"
                      className="admin-sort"
                      data-active={active}
                      onClick={() => {
                        sortBy(column);
                      }}
                    >
                      {column.label}
                      <Arrow className="admin-sort-arrow" aria-hidden="true" />
                    </button>
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {sorted.map((row) => {
            const key = rowKey(row);
            const opened = open.has(key);
            return (
              <Fragment key={key}>
                <tr data-open={opened}>
                  {detail !== undefined && (
                    <td className="admin-toggle-cell">
                      <button
                        type="button"
                        className="admin-toggle"
                        aria-expanded={opened}
                        aria-controls={`detail-${key}`}
                        onClick={() => {
                          toggle(key);
                        }}
                      >
                        {opened ? (
                          <ChevronDown className="size-4" aria-hidden="true" />
                        ) : (
                          <ChevronRight className="size-4" aria-hidden="true" />
                        )}
                        <span className="sr-only">{opened ? 'Hide details' : 'Show details'}</span>
                      </button>
                    </td>
                  )}
                  {columns.map((column) => (
                    <td
                      key={column.id}
                      className={cx(column.numeric === true && 'num', column.className)}
                      data-label={column.label}
                    >
                      {column.render(row)}
                    </td>
                  ))}
                </tr>
                {detail !== undefined && opened && (
                  <tr className="admin-detail-row" id={`detail-${key}`}>
                    <td colSpan={columns.length + 1}>{detail(row)}</td>
                  </tr>
                )}
              </Fragment>
            );
          })}
        </tbody>
        {footer !== undefined && (
          <tfoot>
            <tr>
              {detail !== undefined && <td className="admin-toggle-cell" />}
              {columns.map((column) => (
                <td
                  key={column.id}
                  className={cx(column.numeric === true && 'num', column.className)}
                  data-label={column.label}
                >
                  {footer(column)}
                </td>
              ))}
            </tr>
          </tfoot>
        )}
      </table>
    </div>
  );
}
