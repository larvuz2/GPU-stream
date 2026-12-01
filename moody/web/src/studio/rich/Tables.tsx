/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Tables in a reply: a Markdown table as the text writes it, and a spreadsheet from separated values.
 *
 * Both sit in a box that scrolls sideways when the table is wider than the conversation, so a
 * column never squeezes its words to a letter a line; cells wrap at a readable measure and code in
 * a cell stays on one line. A Markdown table keeps the alignment its delimiter row gave each column
 * and offers a copy as tab-separated values, which paste into a spreadsheet as cells.
 *
 * A spreadsheet (a `csv` or `tsv` block, `csv.ts`) is the agent's data rather than its prose: it
 * numbers its rows, keeps its header in view as it scrolls, aligns numeric columns right, and sorts
 * by a column when its header is pressed (ascending, descending, then as written). It can be copied
 * and downloaded as a `.csv` file, made from a `blob:` address the page revokes once used.
 * @module
 */
import { useMemo, useState, type ReactNode } from 'react';
import { ArrowDown, ArrowUp, Download } from 'lucide-react';
import { plainText, type Align, type Inline } from '../markdown';
import { BlockFrame, CopyButton, IconButton } from './BlockFrame';
import { cellNumber, parseSheet, writeCsv, writeTsv } from './csv';

/** Props of {@link MarkdownTable}. */
interface MarkdownTableProps {
  /** Each column's alignment. */
  align: readonly Align[];
  /** The header's cells. */
  head: readonly Inline[][];
  /** The rows' cells. */
  rows: readonly Inline[][][];
  /** Renders a cell's runs. */
  inline: (runs: Inline[]) => ReactNode;
}

/**
 * Renders a Markdown table.
 *
 * @param props The component's props.
 * @returns The table in its box.
 */
export function MarkdownTable({ align, head, rows, inline }: MarkdownTableProps) {
  const copy = useMemo(() => writeTsv([head.map(plainText), ...rows.map((row) => row.map(plainText))]), [head, rows]);
  const style = (column: number): { textAlign: 'left' | 'center' | 'right' } | undefined => {
    const side = align[column];
    return side === null || side === undefined ? undefined : { textAlign: side };
  };
  return (
    <div className="rich-table">
      <div className="rich-table-tools">
        <CopyButton text={copy} label="Copy the table" />
      </div>
      <div className="rich-table-scroll">
        <table>
          <thead>
            <tr>
              {head.map((cell, column) => (
                <th key={column} scope="col" style={style(column)}>
                  {inline(cell)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, number) => (
              <tr key={number}>
                {row.map((cell, column) => (
                  <td key={column} style={style(column)}>
                    {inline(cell)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/** Props of {@link SheetBlock}. */
interface SheetBlockProps {
  /** The values as written. */
  text: string;
  /** What separates them. */
  separator: ',' | '\t';
}

/** A column a sheet is sorted by, and which way. */
interface Sort {
  column: number;
  descending: boolean;
}

/**
 * Renders a spreadsheet.
 *
 * @param props The component's props.
 * @returns The sheet in its frame.
 */
export function SheetBlock({ text, separator }: SheetBlockProps) {
  const sheet = useMemo(() => parseSheet(text, separator), [text, separator]);
  const [sort, setSort] = useState<Sort | null>(null);
  const order = useMemo(() => {
    const indices = sheet.rows.map((_, index) => index);
    if (sort === null) {
      return indices;
    }
    const { column, descending } = sort;
    const numeric = sheet.numeric[column] === true;
    const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });
    const value = (index: number): string => sheet.rows[index]?.[column] ?? '';
    return indices.sort((one, other) => {
      const a = value(one);
      const b = value(other);
      // Empty cells go last whichever way the column sorts.
      if (a === '' || b === '') {
        return a === b ? 0 : a === '' ? 1 : -1;
      }
      const compared = numeric ? cellNumber(a) - cellNumber(b) : collator.compare(a, b);
      return descending ? -compared : compared;
    });
  }, [sheet, sort]);

  const label = `Spreadsheet · ${sheet.rows.length.toLocaleString()} ${sheet.rows.length === 1 ? 'row' : 'rows'}${sheet.truncated ? ' shown' : ''}`;
  const download = (): void => {
    const url = URL.createObjectURL(new Blob([writeCsv([sheet.head, ...sheet.rows])], { type: 'text/csv' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'table.csv';
    link.click();
    window.setTimeout(() => {
      URL.revokeObjectURL(url);
    }, 0);
  };

  if (sheet.head.length === 0) {
    return null;
  }
  return (
    <BlockFrame
      label={label}
      copy={writeTsv([sheet.head, ...sheet.rows])}
      flush
      actions={
        <IconButton label="Download as CSV" onClick={download}>
          <Download className="size-3.5" aria-hidden="true" />
        </IconButton>
      }
    >
      <div className="rich-sheet">
        <table>
          <thead>
            <tr>
              <th scope="col" className="rich-sheet-index" aria-label="Row" />
              {sheet.head.map((cell, column) => {
                const sorted = sort?.column === column ? sort : null;
                return (
                  <th
                    key={column}
                    scope="col"
                    className={sheet.numeric[column] === true ? 'rich-number' : undefined}
                    aria-sort={sorted === null ? 'none' : sorted.descending ? 'descending' : 'ascending'}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setSort(sorted === null ? { column, descending: false } : sorted.descending ? null : { column, descending: true });
                      }}
                    >
                      {cell}
                      {sorted === null ? null : sorted.descending ? (
                        <ArrowDown className="size-3" aria-hidden="true" />
                      ) : (
                        <ArrowUp className="size-3" aria-hidden="true" />
                      )}
                    </button>
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody>
            {order.map((index, position) => (
              <tr key={index}>
                <td className="rich-sheet-index">{position + 1}</td>
                {(sheet.rows[index] ?? []).map((cell, column) => (
                  <td key={column} className={sheet.numeric[column] === true ? 'rich-number' : undefined}>
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </BlockFrame>
  );
}
