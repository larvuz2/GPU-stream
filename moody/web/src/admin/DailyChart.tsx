/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The overview's series by UTC day: turns, and what they cost, as two small column charts side by
 * side, with the figures of every day as a table beneath.
 *
 * The two measures have different scales, so they are two charts on one axis each, never one chart
 * with two. Each holds one series, which its title names, so neither has a legend, and both draw it
 * in the same color: a step of the site's lime that sits inside the chart band on the dark surface
 * (validated with the dataviz skill's checker against `--color-ink-900`), lit to the brand lime
 * where the reader points. Columns are at most 24 pixels wide with a 4-pixel rounded top, a 2-pixel
 * gap between them, on hairline gridlines at zero, half, and a clean maximum.
 *
 * A day is read by pointing anywhere in its slot, which is the whole height of the plot, or with
 * the arrow keys once the plot has focus; either shows its date and its figure, and the same is
 * announced. Every figure is also in the table, which is open to anyone who asks for it, so the
 * tooltip never holds a value alone.
 * @module
 */
import { useId, useState, type KeyboardEvent, type PointerEvent } from 'react';
import { price } from '../lib/format';
import type { DailyFigures } from './api';
import { dayText } from './present';

/** The leading digits a clean maximum may have, each with a clean half. */
const CLEAN_STEPS = [1, 2, 4, 6, 8, 10];

/**
 * Rounds the largest value up to a clean top of the axis, whose half is clean too.
 *
 * @param largest The largest value plotted.
 * @param whole Whether the values are whole numbers, whose axis tops out at no less than one.
 * @returns The top of the axis.
 */
function cleanTop(largest: number, whole: boolean): number {
  if (largest <= 0) {
    return 1;
  }
  const scale = 10 ** Math.floor(Math.log10(largest));
  const top = (CLEAN_STEPS.find((step) => step * scale >= largest) ?? 10) * scale;
  return whole ? Math.max(1, Math.ceil(top)) : top;
}

/** Props of {@link ColumnChart}. */
interface ColumnChartProps {
  /** What the chart shows, which is its title. */
  title: string;
  /** The period's total, shown beside the title. */
  total: string;
  /** The days, oldest first. */
  days: DailyFigures[];
  /** The figure each day plots. */
  value: (day: DailyFigures) => number;
  /** How a figure is written. */
  format: (value: number) => string;
  /** Whether the figures are whole numbers. */
  whole: boolean;
}

/**
 * Renders one column chart of the series.
 *
 * @param props The component's props.
 * @returns The chart.
 */
function ColumnChart({ title, total, days, value, format, whole }: ColumnChartProps) {
  const [active, setActive] = useState<number | null>(null);
  const [focused, setFocused] = useState(false);
  const titleId = useId();
  const values = days.map(value);
  const top = cleanTop(Math.max(0, ...values), whole);
  const ticks = whole && top === 1 ? [0, 1] : [0, top / 2, top];
  const shown = active ?? (focused ? days.length - 1 : null);
  const shownDay = shown === null ? undefined : days[shown];

  /**
   * Points at the day whose slot is under the pointer.
   *
   * @param event The pointer's move over the plot.
   */
  const point = (event: PointerEvent<HTMLDivElement>): void => {
    const box = event.currentTarget.getBoundingClientRect();
    const place = Math.floor(((event.clientX - box.left) / box.width) * days.length);
    setActive(Math.min(days.length - 1, Math.max(0, place)));
  };

  /**
   * Moves between days with the arrow keys, Home, and End.
   *
   * @param event The key pressed while the plot has focus.
   */
  const step = (event: KeyboardEvent<HTMLDivElement>): void => {
    const from = shown ?? days.length - 1;
    const moves: Record<string, number> = { ArrowLeft: from - 1, ArrowRight: from + 1, Home: 0, End: days.length - 1 };
    const to = moves[event.key];
    if (to !== undefined) {
      event.preventDefault();
      setActive(Math.min(days.length - 1, Math.max(0, to)));
    }
  };

  return (
    <figure className="admin-chart">
      <figcaption className="admin-chart-head">
        <span id={titleId} className="admin-chart-title">
          {title}
        </span>
        <span className="admin-chart-total">{total}</span>
      </figcaption>
      <div className="admin-plot">
        <div className="admin-ticks" aria-hidden="true">
          {ticks.map((tick) => (
            <span key={tick} className="admin-tick" style={{ bottom: `${(tick / top) * 100}%` }}>
              {format(tick)}
            </span>
          ))}
        </div>
        <div
          className="admin-bars"
          role="group"
          aria-labelledby={titleId}
          aria-describedby={`${titleId}-hint`}
          tabIndex={0}
          onPointerMove={point}
          onPointerLeave={() => {
            setActive(null);
          }}
          onFocus={() => {
            setFocused(true);
          }}
          onBlur={() => {
            setFocused(false);
            setActive(null);
          }}
          onKeyDown={step}
        >
          {ticks.map((tick) => (
            <span key={tick} className="admin-grid" data-base={tick === 0} style={{ bottom: `${(tick / top) * 100}%` }} />
          ))}
          {days.map((day, index) => (
            <span key={day.day} className="admin-slot" data-active={index === shown}>
              <span className="admin-bar" style={{ height: `${((values[index] ?? 0) / top) * 100}%` }} />
            </span>
          ))}
          {shownDay !== undefined && shown !== null && (
            <span
              className="admin-tip"
              data-side={shown > days.length / 2 ? 'left' : 'right'}
              style={{ left: `${((shown + 0.5) / days.length) * 100}%` }}
            >
              <strong>{format(values[shown] ?? 0)}</strong>
              <span>{dayText(shownDay.day)}</span>
            </span>
          )}
        </div>
        <span id={`${titleId}-hint`} className="sr-only">
          Use the arrow keys to read each day.
        </span>
        <span className="sr-only" aria-live="polite">
          {shownDay === undefined || shown === null ? '' : `${dayText(shownDay.day)}: ${format(values[shown] ?? 0)}`}
        </span>
      </div>
      <div className="admin-axis" aria-hidden="true">
        <span>{days[0] === undefined ? '' : dayText(days[0].day)}</span>
        {days.length > 2 && <span>{dayText(days[Math.floor(days.length / 2)]?.day ?? '')}</span>}
        <span>{days.length > 1 ? dayText(days[days.length - 1]?.day ?? '') : ''}</span>
      </div>
    </figure>
  );
}

/** Props of {@link DailyCharts}. */
interface DailyChartsProps {
  /** The overview's series. */
  days: DailyFigures[];
  /** The period's turns. */
  turns: number;
  /** What the period's turns cost. */
  spend: number;
}

/**
 * Renders the two charts of the series, and its table on request.
 *
 * @param props The component's props.
 * @returns The charts.
 */
export function DailyCharts({ days, turns, spend }: DailyChartsProps) {
  const whole = (value: number): string => new Intl.NumberFormat('en-US').format(value);
  return (
    <section className="admin-card" aria-label="By day">
      <div className="admin-charts">
        <ColumnChart
          title="Turns per day"
          total={whole(turns)}
          days={days}
          value={(day) => day.turns}
          format={whole}
          whole
        />
        <ColumnChart
          title="Spend per day"
          total={price(spend)}
          days={days}
          value={(day) => day.spend_usd}
          format={price}
          whole={false}
        />
      </div>
      <details className="admin-chart-table">
        <summary>Show as a table</summary>
        <div className="admin-table-frame">
          <table className="admin-table" aria-label="By day">
            <thead>
              <tr>
                <th scope="col">Day (UTC)</th>
                <th scope="col" className="num">
                  Turns
                </th>
                <th scope="col" className="num">
                  Active users
                </th>
                <th scope="col" className="num">
                  Spend
                </th>
              </tr>
            </thead>
            <tbody>
              {days.map((day) => (
                <tr key={day.day}>
                  <td>{dayText(day.day)}</td>
                  <td className="num">{whole(day.turns)}</td>
                  <td className="num">{whole(day.active_users)}</td>
                  <td className="num">{price(day.spend_usd)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
