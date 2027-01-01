/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Stands in for the program's commands of Find (`./use-palette-commands`): the same, without the
 * ones that open what the Score Room does not have.
 * @module
 */
import { usePaletteCommands as useProgramCommands, type PaletteActions } from '@/pages/live/use-palette-commands';
import type { PaletteCommand } from '@/pages/live/palette';

export * from '@/pages/live/use-palette-commands';

const GONE: ReadonlySet<string> = new Set(['panel.publish', 'panel.agent', 'agent.stop']);

/** The program's commands that the Score Room has. */
export function usePaletteCommands(actions: PaletteActions): PaletteCommand[] {
  return useProgramCommands(actions).filter((command) => !GONE.has(command.id));
}
