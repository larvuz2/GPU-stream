/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The gate a step that needs Epic's license for Unreal Engine asks through: a publish of an Unreal
 * game, and its link made again. Starting Unreal asks nothing.
 *
 * The studio puts the gate in a context (`UnrealAgreement.tsx`, which draws the dialog it asks
 * with), as it puts the way to more credits (`billing/credits.ts`), so the Screen's Share asks
 * without the gate being handed down to it. Outside a studio the gate lets everything through and
 * answers no refusal.
 * @module
 */
import { createContext, useContext } from 'react';

/** What a step that needs Epic's license asks before it runs, and after the control plane refused it. */
export interface UnrealGate {
  /**
   * Asks the person to agree to Epic's license where they have not.
   *
   * @returns `true` once the step may run: at once where nothing is to be asked, else once the
   *   person agreed and it was recorded; `false` where they declined.
   */
  agree: () => Promise<boolean>;
  /**
   * Answers a failed step: where the control plane refused it for want of the agreement, reads the
   * account again and asks.
   *
   * @param failure What the step rejected with.
   * @returns `true` where the step should be tried once more; `false` for any other failure, and
   *   where the person declined.
   */
  refused: (failure: unknown) => Promise<boolean>;
}

/** The gate outside a studio: nothing is asked, and no refusal is answered. */
const OPEN_GATE: UnrealGate = {
  agree: () => Promise.resolve(true),
  refused: () => Promise.resolve(false),
};

/** The studio's gate for the steps that need Epic's license. */
export const UnrealGateContext = createContext<UnrealGate>(OPEN_GATE);

/**
 * Reads the studio's gate for the steps that need Epic's license.
 *
 * @returns The gate.
 */
export function useUnrealGate(): UnrealGate {
  return useContext(UnrealGateContext);
}
