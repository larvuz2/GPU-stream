/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A theory: its claim, its test, where it stands, and the posts behind that as dots, those that carry it
 * against the others, with the 3 a verdict needs of each marked.
 *
 * It is pure of its props; `progress` fills the dots and then turns "Testing" into the verdict.
 * @module
 */
import type { ReactNode } from 'react';
import type { GrowthTheory, TheoryStatus } from '../../lib/growth';
import { cx } from '../../lib/cx';
import { ENOUGH_POSTS, ratioText, secondText, theoryCounts, THEORY_NAMES } from './figures';
import './growth.css';

/** The light of each verdict. */
const DOTS: Readonly<Record<TheoryStatus, string>> = {
  testing: 'dot-busy',
  held: 'dot-done',
  failed: 'dot-bad',
  unclear: 'dot-warn',
  dropped: 'dot-idle',
};

/** The most dots drawn for one side; past it the count alone says the rest. */
const MOST_DOTS = 16;

/** How far the progress comes before the verdict shows. */
const VERDICT_AT = 0.75;

/** Props of {@link Posts}. */
interface PostsProps {
  /** Which side. */
  label: string;
  /** How many posts it has. */
  count: number;
  /** How many dots are lit so far. */
  lit: number;
}

/**
 * Renders one side's posts as dots, with empty ones up to the number a verdict needs.
 *
 * @param props The component's props.
 * @returns The dots.
 */
function Posts({ label, count, lit }: PostsProps) {
  const slots = Math.min(MOST_DOTS, Math.max(count, ENOUGH_POSTS));
  return (
    <span className="theory-side">
      <span className="theory-side-name">{label}</span>
      <span className="theory-dots" aria-hidden="true">
        {Array.from({ length: slots }, (_, index) => (
          <span key={index} data-lit={index < lit} />
        ))}
      </span>
      <span className="tabular-nums">{count}</span>
    </span>
  );
}

/** Props of {@link TheoryRow}. */
export interface TheoryRowProps {
  /** The theory. */
  theory: GrowthTheory;
  /** 0 to 1: the dots fill, then the verdict shows from 0.75. Omit for the theory as it stands. */
  progress?: number;
  /** Controls under it. */
  children?: ReactNode;
}

/**
 * Renders the theory.
 *
 * @param props The component's props.
 * @returns The row's content.
 */
export function TheoryRow({ theory, progress, children }: TheoryRowProps) {
  const at = Math.min(1, Math.max(0, progress ?? 1));
  const fill = Math.min(1, at / VERDICT_AT);
  const status = at >= VERDICT_AT || theory.status === 'dropped' ? theory.status : 'testing';
  const total = theory.with + theory.without;
  const lit = Math.round(total * fill);
  const needs = theory.status === 'testing' && theory.with < ENOUGH_POSTS ? ENOUGH_POSTS - theory.with : 0;
  return (
    <div className="theory" data-status={status} data-driven={progress !== undefined}>
      <div className="theory-head">
        <p className="theory-claim">{theory.claim}</p>
        <span className="status-chip">
          <span className={cx('dot', DOTS[status])} aria-hidden="true" />
          {THEORY_NAMES[status]}
        </span>
      </div>
      <p className="theory-test">
        <span className="text-faint">Test </span>
        {theory.test}
        {theory.second === null ? null : <span className="text-faint"> · at {secondText(theory.second)}</span>}
      </p>
      {theory.because === '' ? null : <p className="theory-because">{theory.because}</p>}
      <div className="theory-counts" aria-label={theoryCounts({ ...theory, status })} role="img">
        <Posts label="With it" count={theory.with} lit={Math.min(theory.with, lit)} />
        <Posts label="Without" count={theory.without} lit={Math.max(0, lit - theory.with)} />
        {status === 'testing' || theory.ratio === null ? (
          needs > 0 ? (
            <span className="text-faint">
              {needs} more with it to judge
            </span>
          ) : null
        ) : (
          <span className="theory-ratio">{ratioText(theory.ratio)} with it</span>
        )}
      </div>
      {theory.note === '' ? null : <p className="theory-because">{theory.note}</p>}
      {children}
    </div>
  );
}
