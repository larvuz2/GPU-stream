/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The switch between monthly and annual billing over the plans, with the largest annual saving
 * beside "Annual".
 *
 * It is a pair of radio buttons styled as the site's segmented control, so arrow keys move between
 * them and a screen reader hears a choice of two. The saving is the offers' `max_saving_percent`
 * for the interval, the largest any plan really has, and is shown only where it is above zero.
 * @module
 */
import { useId } from 'react';
import { cx } from '../../lib/cx';
import type { BillingInterval, Offers } from '../../lib/offers';

/** Props of {@link IntervalToggle}. */
interface IntervalToggleProps {
  /** The interval chosen. */
  value: BillingInterval;
  /** Chooses another. */
  onChange: (interval: BillingInterval) => void;
  /** The largest saving on each interval, as the offers state it. */
  savings: Offers['max_saving_percent'];
}

/** The two choices, in order, and their words. */
const CHOICES: readonly { interval: BillingInterval; label: string }[] = [
  { interval: 'month', label: 'Monthly' },
  { interval: 'year', label: 'Annual' },
];

/**
 * Renders the switch.
 *
 * @param props The component's props.
 * @returns The radio group.
 */
export function IntervalToggle({ value, onChange, savings }: IntervalToggleProps) {
  const name = useId();
  return (
    <fieldset className="offer-toggle">
      <legend className="sr-only">Billing</legend>
      {CHOICES.map(({ interval, label }) => {
        const saving = savings[interval];
        return (
          <label key={interval} className={cx('offer-toggle-choice', value === interval && 'offer-toggle-on')}>
            <input
              type="radio"
              className="sr-only"
              name={name}
              value={interval}
              checked={value === interval}
              onChange={() => {
                onChange(interval);
              }}
            />
            {label}
            {saving > 0 ? <span className="offer-toggle-saving">Save up to {saving}%</span> : null}
          </label>
        );
      })}
    </fieldset>
  );
}
