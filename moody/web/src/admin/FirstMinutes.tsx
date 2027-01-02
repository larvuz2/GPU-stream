/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The first minutes (`GET /v1/admin/first-minutes`): how long the person of each opened project
 * waited for its first words and its first real thing, over the page's period and over all time,
 * with the median and the share of all opened projects that had it within each mark.
 * @module
 */
import { useEffect, useState } from 'react';
import { AdminError, type AdminClient, type FirstMinutes as Figures, type FirstWait, type Period } from './api';
import { PERIOD_NAMES } from './present';

/** Props of {@link FirstMinutes}. */
interface FirstMinutesProps {
  /** Reads the route. */
  client: AdminClient;
  /** The page's period, the first of the two read. */
  period: Period;
  /** Changes when the page reads its figures again. */
  readKey: string;
  /** Closes the page because the password was refused. */
  onPasswordRefused: (error: unknown) => void;
}

/**
 * A median wait as the table writes it.
 *
 * @param seconds The median, or `null` where nothing had it.
 * @returns Such as `12 s` or `2.5 min`, or a dash.
 */
function waitText(seconds: number | null): string {
  if (seconds === null) {
    return '—';
  }
  return seconds < 90 ? `${Math.round(seconds)} s` : `${(seconds / 60).toFixed(1)} min`;
}

/**
 * A share of the opened projects as the table writes it.
 *
 * @param share From 0 to 1, or `null` where no project was opened.
 * @returns Such as `72%`, or a dash.
 */
function shareText(share: number | null): string {
  return share === null ? '—' : `${Math.round(share * 100)}%`;
}

/** The two things a person waits for, as the rows name them. */
const WAITS: readonly { id: 'word' | 'thing'; name: string }[] = [
  { id: 'word', name: 'First words' },
  { id: 'thing', name: 'First real thing' },
];

/**
 * Renders the first-minutes card.
 *
 * @param props The component's props.
 * @returns The card.
 */
export function FirstMinutes({ client, period, readKey, onPasswordRefused }: FirstMinutesProps) {
  const [read, setRead] = useState<{ period: Figures; all: Figures } | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  useEffect(() => {
    let current = true;
    Promise.all([client.firstMinutes(period), client.firstMinutes(0)]).then(
      ([ofPeriod, all]) => {
        if (current) {
          setRead({ period: ofPeriod, all });
          setProblem(null);
        }
      },
      (error: unknown) => {
        if (!current) {
          return;
        }
        if (error instanceof AdminError && (error.status === 401 || error.status === 429)) {
          onPasswordRefused(error);
        } else {
          setProblem(error instanceof Error ? error.message : 'The waits could not be read.');
        }
      },
    );
    return () => {
      current = false;
    };
  }, [client, period, readKey, onPasswordRefused]);

  const columns: { name: string; figures: Figures }[] =
    read === null
      ? []
      : [
          { name: PERIOD_NAMES[period].short, figures: read.period },
          { name: 'All time', figures: read.all },
        ];

  return (
    <section className="admin-card admin-pricing" aria-labelledby="first-minutes-title">
      <div className="admin-pricing-head">
        <h2 id="first-minutes-title" className="admin-pricing-title">
          First minutes
        </h2>
        <p className="admin-note">
          From the first message of each project opened, without the team or guests. Shares are of all opened projects.
        </p>
      </div>
      {problem !== null && (
        <p className="admin-problem" role="alert">
          {problem}
        </p>
      )}
      {columns.map(({ name, figures }) => (
        <div key={name} className="admin-table-frame">
          <table className="admin-table">
            <caption className="admin-note">{`${name} · ${figures.projects} projects`}</caption>
            <thead>
              <tr>
                <th scope="col">Waited for</th>
                <th scope="col" className="num">
                  Median
                </th>
                {figures.marks.map((mark) => (
                  <th key={mark} scope="col" className="num">
                    {`Within ${mark / 60} min`}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {WAITS.map(({ id, name: waited }) => {
                const wait: FirstWait = figures[id];
                return (
                  <tr key={id}>
                    <th scope="row">{waited}</th>
                    <td className="num">{waitText(wait.median_seconds)}</td>
                    <td className="num">{shareText(wait.within_minute)}</td>
                    <td className="num">{shareText(wait.within_three)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ))}
    </section>
  );
}
