/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A project's ads as the panel and the dashboard show them: the overview read from the control
 * plane, the decisions older than it holds, and the plan saved.
 *
 * It is read as the project opens, each time the person comes back to the window, once a turn of the
 * project ends (the agent may have kept a reading, changed a campaign, or set the plan), and when the
 * dashboard opens; never on a timer, since the figures change only as the agent reads them. A reading
 * that fails leaves the last one in place, with the reason beside it. An answer is taken only where
 * no later one was asked for, so a slow one never replaces a newer.
 *
 * A control plane from before these routes answers 404, and then the project shows no ads plan at
 * all, as where ads are not for the person.
 * @module
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import type { AdsDecision, AdsOverview, AdsPlan } from '../../lib/adsDepartment';
import { isMissing, type ControlPlane } from '../../lib/api';
import { connected } from '../useAccount';
import { withOlder } from './figures';

/** How many older decisions are asked for at a time. */
const PAGE = 10;

/** How many decisions an overview holds at most: fewer means there are no older ones. */
const OVERVIEW_DECISIONS = 5;

/** What of a project's ads has been read. */
interface Held {
  /** The project. */
  projectId: string;
  /** The overview, or `null` until one is read. */
  overview: AdsOverview | null;
  /** What the last read rejected with, or `null` where it went through. */
  error: unknown;
  /** Whether the control plane does not serve the routes. */
  missing: boolean;
  /** The decisions shown, newest first. */
  decisions: AdsDecision[];
  /** Whether older ones follow. */
  more: boolean;
}

/** A project's ads, and the actions over them. */
export interface Department {
  /** The overview, or `null` until one is read. */
  overview: AdsOverview | null;
  /** What the last read rejected with, or `null` where it went through. */
  error: unknown;
  /** Whether the control plane does not serve the routes. */
  missing: boolean;
  /** The decisions, newest first. */
  decisions: AdsDecision[];
  /** Whether older ones follow. */
  more: boolean;
  /** Reads the overview again; settles once it has, either way. */
  reload: () => Promise<void>;
  /** Reads the next older decisions. Rejects with an `ApiError`. */
  older: () => Promise<void>;
  /** Saves the plan, then reads the overview it changes. Rejects with an `ApiError`, 400 naming the field refused. */
  savePlan: (plan: AdsPlan) => Promise<void>;
}

/**
 * Starts a project's state with nothing read.
 *
 * @param projectId The project.
 * @returns The state.
 */
function nothing(projectId: string): Held {
  return { projectId, overview: null, error: null, missing: false, decisions: [], more: false };
}

/**
 * Reads a project's ads while ads are for the person.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param projectId The open project.
 * @param on Whether ads are for the person, without which nothing is read.
 * @param running Whether a turn of the project is running, whose end reads them again.
 * @returns The project's ads.
 */
export function useDepartment(client: ControlPlane | null, projectId: string, on: boolean, running: boolean): Department {
  const [held, setHeld] = useState<Held>(() => nothing(projectId));
  const asked = useRef(0);

  const reload = useCallback(async (): Promise<void> => {
    asked.current += 1;
    const ask = asked.current;
    let read: AdsOverview | null = null;
    let error: unknown = null;
    try {
      read = await connected(client).adsOverview(projectId);
    } catch (failure) {
      error = failure;
    }
    if (ask !== asked.current) {
      return;
    }
    setHeld((previous) => {
      const base = previous.projectId === projectId ? previous : nothing(projectId);
      if (read === null) {
        return { ...base, error, missing: isMissing(error) };
      }
      const decisions = withOlder(read.decisions, base.decisions);
      return {
        projectId,
        overview: read,
        error: null,
        missing: false,
        decisions,
        // What followed the older ones held still does; otherwise a full overview may have older ones behind it.
        more: decisions.length > read.decisions.length ? base.more : read.decisions.length >= OVERVIEW_DECISIONS,
      };
    });
  }, [client, projectId]);

  const reads = on && client !== null;
  useEffect(() => {
    if (!reads) {
      return;
    }
    void reload();
    const onFocus = (): void => {
      void reload();
    };
    window.addEventListener('focus', onFocus);
    return () => {
      window.removeEventListener('focus', onFocus);
    };
  }, [reads, reload]);

  const wasRunning = useRef(running);
  useEffect(() => {
    if (wasRunning.current && !running && reads) {
      void reload();
    }
    wasRunning.current = running;
  }, [running, reads, reload]);

  const mine = held.projectId === projectId ? held : nothing(projectId);
  const before = mine.decisions.at(-1)?.at;
  const older = useCallback(async (): Promise<void> => {
    if (before === undefined) {
      return;
    }
    const page = await connected(client).adsDecisions(projectId, before, PAGE);
    setHeld((previous) => {
      if (previous.projectId !== projectId || previous.decisions.at(-1)?.at !== before) {
        return previous;
      }
      const known = new Set(previous.decisions.map((decision) => decision.id));
      const added = page.decisions.filter((decision) => !known.has(decision.id));
      return { ...previous, decisions: [...previous.decisions, ...added], more: page.more && added.length > 0 };
    });
  }, [client, projectId, before]);

  const savePlan = useCallback(
    async (plan: AdsPlan): Promise<void> => {
      await connected(client).saveAdsPlan(projectId, plan);
      await reload();
    },
    [client, projectId, reload],
  );

  return {
    overview: mine.overview,
    error: mine.error,
    missing: mine.missing,
    decisions: mine.decisions,
    more: mine.more,
    reload,
    older,
    savePlan,
  };
}
