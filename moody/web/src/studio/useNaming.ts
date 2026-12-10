/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Brings a project's inferred name, and its kind, into the page as soon as the control plane has
 * them.
 *
 * A project made without a name is called `catalog.untitled` until its first message names it: the
 * control plane asks a small model beside the agent's first turn, which also finds the project's
 * discipline and kind where it had none (`moody/control/naming.py`). The answer changes the project
 * and nothing in its log, so while the open project still has that placeholder after the person has
 * written to it, it is read again every {@link NAMING_READ_MS} for a while ({@link NAMING_READS}
 * times), and each reading takes its place in the sidebar and the header without a reload. The
 * reading stops as soon as the name arrives; one that does not arrive in that time is read with the
 * project list's own polling, and the person's next message asks for the name again.
 * @module
 */
import { useEffect } from 'react';
import type { ControlPlane, Project } from '../lib/api';
import { catalog } from '../lib/catalog';

/** How often an unnamed project is read again while its name is being inferred. */
const NAMING_READ_MS = 1500;

/** How many times it is read before the list's own polling is left to bring the name. */
const NAMING_READS = 20;

/**
 * Reads the open project again while its name is being inferred.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param project The open project.
 * @param written Whether the person has written to it, which is what its name is inferred from.
 * @param onProject Takes each reading in place of the project held.
 */
export function useNaming(
  client: ControlPlane | null,
  project: Project,
  written: boolean,
  onProject: (project: Project) => void,
): void {
  const waiting = written && project.name === catalog.untitled;
  const projectId = project.id;
  useEffect(() => {
    if (!waiting || client === null) {
      return;
    }
    let reads = 0;
    const timer = window.setInterval(() => {
      reads += 1;
      if (reads > NAMING_READS) {
        window.clearInterval(timer);
        return;
      }
      client
        .getProject(projectId)
        .then(onProject)
        .catch(() => {
          // The next reading tries again.
        });
    }, NAMING_READ_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [waiting, client, projectId, onProject]);
}
