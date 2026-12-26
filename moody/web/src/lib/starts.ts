/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a new or empty project offers to do, and which session a person coming back is offered to go
 * on with. Both are read off the catalog and the project list, so they need nothing of the page.
 * @module
 */
import type { Project } from './api';
import type { Start } from './catalog';

/**
 * Whether a file is one a start asks for.
 *
 * @param file The file's name and content type.
 * @param accept A file input's `accept`: endings such as `.blend`, and types such as `image/*`.
 * @returns `true` where one of them matches.
 */
export function accepts(file: { name: string; type: string }, accept: string): boolean {
  const name = file.name.toLowerCase();
  return accept.split(',').some((wanted) => {
    const one = wanted.trim().toLowerCase();
    if (one.startsWith('.')) {
      return name.endsWith(one);
    }
    return one.endsWith('/*') ? file.type.startsWith(one.slice(0, -1)) : file.type === one;
  });
}

/**
 * What files dropped on an empty project ask for: the words of the first start that takes all of
 * them.
 *
 * @param files The files.
 * @param starts The project's starts.
 * @returns That start's message, or the empty string where none takes them.
 */
export function askFor(files: readonly { name: string; type: string }[], starts: readonly Start[]): string {
  if (files.length === 0) {
    return '';
  }
  const start = starts.find(({ accept }) => accept !== undefined && files.every((file) => accepts(file, accept)));
  return start?.ask ?? '';
}

/**
 * What to do now with the message a project was opened with.
 *
 * @param message Whether it is sent at once, and whether only where no turn runs, as the message that
 *   goes on with a session is: queued under a running turn it would be an instruction nobody wrote.
 * @param running Whether a turn of the project is running, or `null` until the control plane has said.
 * @returns `send`; `keep`, to send nothing; or `wait`, to ask again once it is known.
 */
export function firstSend(
  message: { send: boolean; idleOnly?: boolean },
  running: boolean | null,
): 'send' | 'keep' | 'wait' {
  if (!message.send) {
    return 'keep';
  }
  if (message.idleOnly !== true) {
    return 'send';
  }
  if (running === null) {
    return 'wait';
  }
  return running ? 'keep' : 'send';
}

/**
 * The session a person is offered to go on with: the last worked in of those, other than the one
 * open, that have a name and something left, a step of the plan not done or a question waiting.
 *
 * @param projects The person's projects.
 * @param open The open project's identifier, or `null` in a new conversation.
 * @param untitled The name of a project that has none yet.
 * @returns The session, or `null` where nothing is waiting.
 */
export function unfinished(projects: readonly Project[], open: string | null, untitled: string): Project | null {
  const waiting = projects.filter(
    (project) =>
      project.id !== open &&
      project.name !== untitled &&
      (project.attention === 'input' || project.plan.some((step) => step.status !== 'done')),
  );
  return waiting.toSorted((a, b) => Date.parse(b.updated_at) - Date.parse(a.updated_at))[0] ?? null;
}
