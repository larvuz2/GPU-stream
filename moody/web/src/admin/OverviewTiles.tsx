/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The overview's figures (`GET /v1/admin/overview`): a row of plain stat tiles, and beneath the
 * charts, how the period's spend, engines, projects, and turns divide.
 *
 * Above the tiles, a line for each service now refusing Moody's account (`Overview.outages`).
 *
 * A tile is a label, a figure, and a line that says what the figure is made of; figures are in the
 * site's sans with proportional digits, and a breakdown is a short list of names and figures, the
 * figures right-aligned in tabular digits so they line up.
 * @module
 */
import type { ReactNode } from 'react';
import { creditCount, price, shortDateTime, spanText, tokenCount } from '../lib/format';
import { OUTCOMES, type Overview } from './api';
import { appName, disciplineName, loopName, modelName, OUTCOME_LOOKS, tierName } from './present';

/** What an outage of each service says is being refused. */
const REFUSED = { generation: 'Pictures and videos are being refused', model: "The agent's model is refusing turns" };

/** Writes a whole number with thousands separators. */
const whole = new Intl.NumberFormat('en-US');

/**
 * Writes a count of something, its noun singular for one.
 *
 * @param count The count.
 * @param noun The noun, singular.
 * @returns Text such as `1 error` or `4 errors`.
 */
function counted(count: number, noun: string): string {
  return `${whole.format(count)} ${noun}${count === 1 ? '' : 's'}`;
}

/** Props of {@link Tile}. */
interface TileProps {
  /** What the figure is. */
  label: string;
  /** The figure. */
  value: string;
  /** What it is made of. */
  detail: ReactNode;
}

/**
 * Renders one stat tile.
 *
 * @param props The component's props.
 * @returns The tile.
 */
function Tile({ label, value, detail }: TileProps) {
  return (
    <div className="admin-tile">
      <dt className="admin-tile-label">{label}</dt>
      <dd className="admin-tile-value">{value}</dd>
      <dd className="admin-tile-detail">{detail}</dd>
    </div>
  );
}

/** Props of {@link OverviewTiles}. */
interface OverviewProps {
  /** The overview. */
  overview: Overview;
  /** The period as a phrase, such as `in the last 7 days`. */
  phrase: string;
}

/**
 * Renders what is refusing Moody's account now.
 *
 * @param props The component's props.
 * @returns A line for each, or nothing where nothing is refused.
 */
export function Outages({ overview }: Pick<OverviewProps, 'overview'>) {
  return (overview.outages ?? []).map((outage) => (
    <p key={outage.service} className="admin-problem" role="alert">
      {REFUSED[outage.service]} since {shortDateTime(outage.since)} ({counted(outage.refusals, 'refusal')}, the latest{' '}
      {shortDateTime(outage.latest)}).
    </p>
  ));
}

/**
 * Renders the row of stat tiles.
 *
 * @param props The component's props.
 * @returns The tiles.
 */
export function OverviewTiles({ overview, phrase }: OverviewProps) {
  const { users, projects, turns, spend, tokens, engines } = overview;
  const limits = turns.limits.budget + turns.limits.steps;
  return (
    <dl className="admin-tiles" aria-label="Overview">
      <Tile label="Users" value={whole.format(users.total)} detail={`${whole.format(users.new)} new ${phrase}`} />
      <Tile
        label="Active users"
        value={whole.format(users.active_7d)}
        detail={`in 7 days · ${whole.format(users.active_1d)} in 1 · ${whole.format(users.active_30d)} in 30`}
      />
      <Tile
        label="Turns"
        value={whole.format(turns.total)}
        detail={`${counted(turns.errors, 'error')} · ${counted(limits, 'limit')} hit`}
      />
      <Tile
        label="Model spend"
        value={price(spend.model_usd)}
        detail={`${tokenCount(tokens.input)} tokens in · ${tokenCount(tokens.output)} out`}
      />
      <Tile
        label="Generation spend"
        value={price(spend.generation_usd)}
        detail={counted(spend.generations, 'generation')}
      />
      <Tile
        label="Cost per turn"
        value={price(spend.turn_average_usd)}
        detail={`average · ${price(spend.turn_median_usd)} median`}
      />
      <Tile
        label="Engine sessions"
        value={whole.format(engines.sessions)}
        detail={`${spanText(engines.minutes * 60_000)} · ${creditCount(engines.credits)} credits (${price(engines.credits * engines.credit_usd)})`}
      />
      <Tile
        label="Projects"
        value={whole.format(projects.total)}
        detail={`${whole.format(projects.new)} new ${phrase}`}
      />
    </dl>
  );
}

/** Props of {@link Breakdown}. */
interface BreakdownProps {
  /** What divides. */
  title: string;
  /** Its rows: a name and a figure each. */
  rows: { name: string; figure: string; note?: string }[];
  /** What it says with no rows. */
  empty: string;
}

/**
 * Renders one short list of names and figures.
 *
 * @param props The component's props.
 * @returns The list.
 */
export function Breakdown({ title, rows, empty }: BreakdownProps) {
  return (
    <section className="admin-breakdown" aria-label={title}>
      <h3 className="admin-breakdown-title">{title}</h3>
      {rows.length === 0 ? (
        <p className="admin-breakdown-empty">{empty}</p>
      ) : (
        <ul>
          {rows.map((row) => (
            <li key={row.name}>
              <span className="admin-breakdown-name" title={row.name}>
                {row.name}
              </span>
              {row.note !== undefined && <span className="admin-breakdown-note">{row.note}</span>}
              <span className="admin-breakdown-figure">{row.figure}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/**
 * Renders how the period's spend, turns, engines, and projects divide.
 *
 * @param props The component's props.
 * @returns The breakdowns.
 */
export function OverviewBreakdowns({ overview, phrase }: OverviewProps) {
  const { spend, turns, engines, projects } = overview;
  return (
    <div className="admin-breakdowns">
      <Breakdown
        title="Spend by model"
        rows={spend.by_model.map((row) => ({ name: modelName(row.model), note: counted(row.turns, 'turn'), figure: price(row.usd) }))}
        empty={`No model spend ${phrase}.`}
      />
      <Breakdown
        title="Spend by loop"
        rows={spend.by_loop.map((row) => ({ name: loopName(row.loop), note: counted(row.turns, 'turn'), figure: price(row.usd) }))}
        empty={`No model spend ${phrase}.`}
      />
      <Breakdown
        title="How turns ended"
        rows={OUTCOMES.filter((outcome) => (turns.outcomes[outcome] ?? 0) > 0).map((outcome) => ({
          name: OUTCOME_LOOKS[outcome].label,
          figure: whole.format(turns.outcomes[outcome] ?? 0),
          note:
            outcome === 'limit'
              ? `${whole.format(turns.limits.budget)} spend · ${whole.format(turns.limits.steps)} steps`
              : undefined,
        }))}
        empty={`No turns ${phrase}.`}
      />
      <Breakdown
        title="Engines by app"
        rows={engines.by_app.map((row) => ({ name: appName(row.app), figure: whole.format(row.sessions) }))}
        empty={`No engines ${phrase}.`}
      />
      <Breakdown
        title="Engines by tier"
        rows={engines.by_tier.map((row) => ({ name: tierName(row.tier), figure: whole.format(row.sessions) }))}
        empty={`No engines ${phrase}.`}
      />
      <Breakdown
        title="Projects by discipline"
        rows={projects.by_discipline.map((row) => ({
          name: disciplineName(row.discipline),
          figure: whole.format(row.projects),
        }))}
        empty="No projects yet."
      />
    </div>
  );
}
