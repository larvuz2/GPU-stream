/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Comma- and tab-separated values, read and written for the spreadsheets a reply shows.
 *
 * Reading follows RFC 4180: a field in double quotes may hold the separator, line breaks, and a
 * doubled quote for a quote; anything else is the field as written. The scan is one pass, and a
 * sheet keeps its first {@link MAX_ROWS} rows and {@link MAX_COLUMNS} columns, so a huge paste
 * costs no more than that. A column whose every filled cell is a number is numeric: it is
 * aligned right and sorts by value rather than by its text.
 * @module
 */

/** How many rows a sheet keeps. */
export const MAX_ROWS = 5000;

/** How many columns a sheet keeps. */
export const MAX_COLUMNS = 64;

/** A sheet: its header and its rows, every row as wide as the header. */
export interface Sheet {
  head: string[];
  rows: string[][];
  /** Whether each column holds numbers alone. */
  numeric: boolean[];
  /** Whether rows past {@link MAX_ROWS} were left out. */
  truncated: boolean;
}

/** A number as a sheet writes one: a sign, digits with optional thousands commas, a decimal part, and a unit sign around it. */
const NUMBER = /^[-+]?[$€£¥]?\s?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s?%?$/;

/**
 * Reads the value of a numeric cell.
 *
 * @param cell The cell.
 * @returns Its value, or `NaN` for an empty or other cell.
 */
export function cellNumber(cell: string): number {
  const trimmed = cell.trim();
  return NUMBER.test(trimmed) ? Number(trimmed.replace(/[^\d.+-]/g, '')) : Number.NaN;
}

/**
 * Reads separated values into a sheet.
 *
 * @param text The values.
 * @param separator `,` or a tab.
 * @returns The sheet, its first row the header.
 */
export function parseSheet(text: string, separator: ',' | '\t'): Sheet {
  const records: string[][] = [];
  let record: string[] = [];
  let field = '';
  let quoted = false;
  let truncated = false;
  let index = 0;
  const source = text.replaceAll('\r\n', '\n');

  const endField = (): void => {
    if (record.length < MAX_COLUMNS) {
      record.push(field);
    }
    field = '';
  };
  const endRecord = (): void => {
    endField();
    if (!(record.length === 1 && record[0] === '')) {
      records.push(record);
    }
    record = [];
  };

  while (index < source.length) {
    if (records.length > MAX_ROWS) {
      truncated = true;
      break;
    }
    const character = source.charAt(index);
    if (quoted) {
      if (character === '"') {
        if (source.charAt(index + 1) === '"') {
          field += '"';
          index += 2;
          continue;
        }
        quoted = false;
      } else {
        field += character;
      }
      index += 1;
      continue;
    }
    if (character === '"' && field.trim() === '') {
      quoted = true;
      field = '';
    } else if (character === separator) {
      endField();
    } else if (character === '\n') {
      endRecord();
    } else {
      field += character;
    }
    index += 1;
  }
  if (!truncated && (field !== '' || record.length > 0)) {
    endRecord();
  }

  const width = Math.min(MAX_COLUMNS, Math.max(0, ...records.map((one) => one.length)));
  const square = records.slice(0, MAX_ROWS + 1).map((one) => Array.from({ length: width }, (_, column) => (one[column] ?? '').trim()));
  const head = square[0] ?? [];
  const rows = square.slice(1);
  const numeric = head.map((_, column) => {
    const filled = rows.map((row) => row[column] ?? '').filter((cell) => cell !== '');
    return filled.length > 0 && filled.every((cell) => !Number.isNaN(cellNumber(cell)));
  });
  return { head, rows, numeric, truncated };
}

/**
 * Writes rows as comma-separated values, quoting the fields that need it.
 *
 * @param rows The rows, the header first.
 * @returns The text.
 */
export function writeCsv(rows: readonly (readonly string[])[]): string {
  return rows
    .map((row) => row.map((cell) => (/[",\n\r]/.test(cell) || cell !== cell.trim() ? `"${cell.replaceAll('"', '""')}"` : cell)).join(','))
    .join('\n');
}

/**
 * Writes rows as tab-separated values, which paste into a spreadsheet as cells.
 *
 * @param rows The rows, the header first.
 * @returns The text, with the tabs and line breaks inside a cell made spaces.
 */
export function writeTsv(rows: readonly (readonly string[])[]): string {
  return rows.map((row) => row.map((cell) => cell.replace(/[\t\r\n]+/g, ' ')).join('\t')).join('\n');
}
