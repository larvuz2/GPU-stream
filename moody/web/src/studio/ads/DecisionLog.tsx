/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The dashboard's record of decisions: every change Moody tried on an ad platform, newest first, with
 * why, where, who decided, and what became of it.
 *
 * Each reads first as the sentence Moody gave for it, then as what it does, in the control plane's
 * line, where one was kept. The platform's own words stand under one that failed, and what the person
 * was shown as they were asked is folded under the rest.
 * @module
 */
import { useState } from 'react';
import type { AdsDecision } from '../../lib/adsDepartment';
import { brand } from '../../lib/catalog';
import { useNow } from '../hooks';
import { ErrorNotice } from '../Notice';
import { toolTitle } from '../toolWords';
import { agoText, momentText } from './figures';
import { OutcomeChip, PlatformMark } from './parts';
import { platformName } from './requests';
import type { Department } from './useDepartment';

/**
 * Says who decided a change.
 *
 * @param decision The decision.
 * @returns Text such as `You approved it`.
 */
function whoText({ decided_by, outcome }: AdsDecision): string {
  if (decided_by === 'moody') {
    return `${brand} decided`;
  }
  return outcome === 'declined' ? 'You declined it' : outcome === 'expired' ? 'You did not answer in time' : 'You approved it';
}

/**
 * Names the subagent that asked for a change.
 *
 * @param agent Its name.
 * @returns Text such as `Proposed by the ads specialist`.
 */
function agentText(agent: string): string {
  return `Proposed by ${agent === 'ads' ? 'the ads specialist' : agent}`;
}

/** Props of {@link DecisionLog}. */
interface DecisionLogProps {
  /** The project's decisions, and the way to read more. */
  department: Department;
  /** The identifier of the heading that names the list. */
  titledBy: string;
}

/**
 * Renders the decisions, with "Show more" while older ones follow.
 *
 * @param props The component's props.
 * @returns The list, or a line where nothing was decided.
 */
export function DecisionLog({ department, titledBy }: DecisionLogProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const now = useNow(true, 60_000);
  if (department.decisions.length === 0) {
    return (
      <p className="text-sm text-muted">
        Nothing decided yet. Each change {brand} proposes shows here, with the reason and what you answered.
      </p>
    );
  }

  /** Reads the next older decisions, saying why where they could not be. */
  async function more(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await department.older();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <ol aria-labelledby={titledBy} className="ads-decisions">
        {department.decisions.map((decision) => (
          <li key={decision.id}>
            <time dateTime={decision.at} title={momentText(decision.at)} className="ads-decision-time">
              {agoText(decision.at, now)}
            </time>
            <div className="min-w-0">
              <p className="text-sm text-pretty break-words">{decision.summary === '' ? toolTitle(decision.tool) : decision.summary}</p>
              {decision.change === '' ? null : <p className="mt-1 text-xs text-pretty break-words text-soft">{decision.change}</p>}
              <p className="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
                <span className="flex items-center gap-2">
                  <PlatformMark platform={decision.platform} />
                  <span aria-hidden="true">{platformName(decision.platform)}</span>
                </span>
                <span className="break-words" title={decision.tool}>
                  {toolTitle(decision.tool)}
                </span>
                {decision.agent === '' ? null : <span>{agentText(decision.agent)}</span>}
                <span>{whoText(decision)}</span>
              </p>
              {decision.error === '' ? null : (
                <p className="mt-1.5 text-xs break-words text-bad">
                  {platformName(decision.platform)} said: {decision.error}
                </p>
              )}
              {decision.detail === '' ? null : (
                <details className="ads-detail">
                  <summary>What you were asked</summary>
                  <p>{decision.detail}</p>
                </details>
              )}
            </div>
            <OutcomeChip outcome={decision.outcome} />
          </li>
        ))}
      </ol>
      {error === null ? null : (
        <div className="mt-3">
          <ErrorNotice error={error} />
        </div>
      )}
      {department.more ? (
        <button
          type="button"
          className="btn btn-ghost btn-sm mt-4"
          disabled={busy}
          onClick={() => {
            void more();
          }}
        >
          {busy ? <span className="spinner size-3" aria-hidden="true" /> : null}
          Show more
        </button>
      ) : null}
    </>
  );
}
