/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the conversation reaches the scheduled tasks: the list its lines and cards read what a task
 * may do from, and the way to open one.
 * @module
 */
import { createContext } from 'react';
import type { Task } from '../../lib/api';

/** What the workspace offers the conversation. */
export interface ScheduleLink {
  /** The project's tasks, as far as they are read. */
  tasks: readonly Task[];
  /** Opens a task's page. */
  open: (taskId: string) => void;
  /** Opens the full view of the scheduled tasks. */
  openList: () => void;
}

/** The open project's scheduled tasks; `null` outside a workspace and where there are none to show. */
export const ScheduleContext = createContext<ScheduleLink | null>(null);
