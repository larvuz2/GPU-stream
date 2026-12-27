/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Scheduled tasks as the panel and the dialog show them: one project's, or the whole account's, read
 * from the control plane, and the actions over them.
 *
 * The list is read as it is first shown, again when the project's log holds a new `schedule` event,
 * when the person comes back to the tab, and after each action. It is polled once a minute only while
 * a task is running or due; with nothing due, one timer waits for the next task's time, so an idle
 * page asks nothing. A pause or resume shows at once and is put back, with the reason, where the
 * control plane refuses it. A control plane from before these routes answers 404, and one whose
 * database is not ready 503: either way nothing of the tasks is shown. An answer is taken only where
 * no later one was asked for.
 * @module
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { ApiError, isMissing, type ControlPlane, type Schedule, type Task, type TaskFields } from '../../lib/api';
import { describeError, NOT_CONFIGURED } from '../messages';
import { connected } from '../useAccount';

/** How often the list is read while something is running or due, in milliseconds. */
const POLL_MS = 60_000;
/** The longest delay a browser's timer takes. */
const MAX_DELAY_MS = 2 ** 31 - 1;

/** What has been read for a scope. */
interface Held {
  /** The project, or `null` for every project. */
  scope: string | null;
  /** The last reading, or `null` before the first. */
  schedule: Schedule | null;
  /** Why the last reading failed, or `null`. */
  error: unknown;
}

/** Scheduled tasks and the actions over them. */
export interface Scheduled {
  /** The last reading, or `null` before the first. */
  schedule: Schedule | null;
  /** Why the last reading failed, or `null`. */
  error: unknown;
  /** Whether the control plane does not run scheduled tasks, so nothing of them is shown. */
  missing: boolean;
  /** Why the last action on each task failed, by task. */
  failures: ReadonlyMap<string, string>;
  /** Reads the list again. */
  reload: () => Promise<void>;
  /** Pauses or resumes a task. */
  setPaused: (task: Task, paused: boolean) => Promise<void>;
  /** Makes a task due now. */
  runNow: (task: Task) => Promise<void>;
  /** Removes a task; resolves to whether it was removed. */
  remove: (task: Task) => Promise<boolean>;
  /** Makes a task in a project. Rejects with an `ApiError`. */
  create: (projectId: string, fields: TaskFields) => Promise<Task>;
  /** Changes a task. Rejects with an `ApiError`. */
  change: (task: Task, fields: TaskFields) => Promise<Task>;
}

/** @returns Whether a failure says this deployment has no scheduled tasks. */
function absent(error: unknown): boolean {
  return isMissing(error) || (error instanceof ApiError && error.status === NOT_CONFIGURED);
}

/** @returns The list with one task in its place, or appended where it is new. */
function withTask(schedule: Schedule | null, task: Task): Schedule | null {
  if (schedule === null) {
    return null;
  }
  const known = schedule.tasks.some((one) => one.id === task.id);
  return {
    ...schedule,
    tasks: known ? schedule.tasks.map((one) => (one.id === task.id ? task : one)) : [...schedule.tasks, task],
  };
}

/**
 * Whether a project has tasks to show: one that is live or paused, or the results of one that is done.
 *
 * @param scheduled The project's tasks.
 * @returns Whether it does, or `null` until they are read.
 */
export function hasTasks({ schedule, error }: Scheduled): boolean | null {
  if (schedule === null) {
    return error === null ? null : false;
  }
  return schedule.runs.length > 0 || schedule.tasks.some((task) => task.status !== 'done');
}

/**
 * Reads scheduled tasks while `on`.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param scope The project, or `null` for every project of the account.
 * @param on Whether to read them at all.
 * @param mark Changes when the project's log says the tasks did.
 * @param onChanged Called after an action went through, so the conversation and other lists read again.
 * @returns The tasks and the actions.
 */
export function useSchedule(
  client: ControlPlane | null,
  scope: string | null,
  on: boolean,
  mark: string,
  onChanged: () => void,
): Scheduled {
  const [held, setHeld] = useState<Held>({ scope, schedule: null, error: null });
  const [failures, setFailures] = useState<ReadonlyMap<string, string>>(new Map());
  const asked = useRef(0);
  const reads = on && client !== null;

  const reload = useCallback(async (): Promise<void> => {
    asked.current += 1;
    const ask = asked.current;
    let schedule: Schedule | null = null;
    let error: unknown = null;
    try {
      schedule = await connected(client).schedule(scope);
    } catch (failure) {
      error = failure;
    }
    if (ask !== asked.current) {
      return;
    }
    setHeld((previous) => ({
      scope,
      schedule: schedule ?? (previous.scope === scope ? previous.schedule : null),
      error,
    }));
  }, [client, scope]);

  useEffect(() => {
    if (reads) {
      void reload();
    }
  }, [reads, reload, mark]);

  useEffect(() => {
    if (!reads) {
      return;
    }
    const back = (): void => {
      if (document.visibilityState === 'visible') {
        void reload();
      }
    };
    window.addEventListener('focus', back);
    document.addEventListener('visibilitychange', back);
    return () => {
      window.removeEventListener('focus', back);
      document.removeEventListener('visibilitychange', back);
    };
  }, [reads, reload]);

  const mine = held.scope === scope ? held : { scope, schedule: null, error: null };
  const { schedule } = mine;
  useEffect(() => {
    if (!reads || schedule === null) {
      return;
    }
    const waiting = schedule.tasks.filter((task) => task.status === 'active' && task.next_run_at !== null);
    const next = Math.min(...waiting.map((task) => Date.parse(task.next_run_at ?? '')));
    const running = schedule.tasks.some((task) => task.running);
    if (!running && !Number.isFinite(next)) {
      return;
    }
    const delay = running ? POLL_MS : Math.min(MAX_DELAY_MS, Math.max(POLL_MS, next - Date.now()));
    const timer = window.setTimeout(() => {
      void reload();
    }, delay);
    return () => {
      window.clearTimeout(timer);
    };
    // Each reading, even one that changed nothing, sets the next timer.
  }, [reads, reload, schedule]);

  /**
   * Carries one action out, keeping why it failed beside its task.
   *
   * @param task The task.
   * @param action The action.
   * @returns Whether it went through.
   */
  const act = async (task: Task, action: () => Promise<void>): Promise<boolean> => {
    setFailures((previous) => {
      const next = new Map(previous);
      next.delete(task.id);
      return next;
    });
    let went = true;
    try {
      await action();
    } catch (failure) {
      went = false;
      setFailures((previous) => new Map(previous).set(task.id, describeError(failure)));
    }
    await reload();
    if (went) {
      onChanged();
    }
    return went;
  };

  const show = (task: Task): void => {
    setHeld((previous) => ({ ...previous, schedule: withTask(previous.schedule, task) }));
  };

  return {
    schedule,
    error: mine.error,
    missing: absent(mine.error),
    failures,
    reload,
    setPaused: async (task, paused) => {
      show({ ...task, status: paused ? 'paused' : 'active', paused_reason: paused ? 'person' : null });
      await act(task, async () => {
        show(await connected(client).updateScheduled(task.id, { status: paused ? 'paused' : 'active' }));
      });
    },
    runNow: async (task) => {
      await act(task, async () => {
        show(await connected(client).runScheduled(task.id));
      });
    },
    remove: (task) => act(task, () => connected(client).deleteScheduled(task.id)),
    create: async (projectId, fields) => {
      const task = await connected(client).createScheduled(projectId, fields);
      show(task);
      await reload();
      onChanged();
      return task;
    },
    change: async (before, fields) => {
      const task = await connected(client).updateScheduled(before.id, fields);
      show(task);
      await reload();
      onChanged();
      return task;
    },
  };
}
