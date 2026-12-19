/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a take card asks the control plane as the person edits it: the take assembled and priced
 * as it stands ({@link ControlPlane.previewTake}), and the project's library, which references are
 * added from. The conversation provides it around each take card, from the workspace's control
 * plane; without one, a card has neither and shows the prompt and the price the agent wrote, and
 * no way to add a reference.
 * @module
 */
import { createContext, useContext } from "react";
import type {
  ControlPlane,
  Library,
  TakeFields,
  TakePreview,
} from "../../lib/api";

/** The control plane's answers a take card uses, for one project. */
export interface TakeServices {
  /**
   * Assembles and prices a take as it stands.
   *
   * @param uiId The card.
   * @param take The take.
   * @returns The prompt and the price, or what is wrong.
   */
  preview: (uiId: string, take: TakeFields) => Promise<TakePreview>;
  /**
   * Reads the project's library.
   *
   * @returns The library.
   */
  library: () => Promise<Library>;
}

/** The services of the project the conversation is of, or `null` outside a workspace. */
export const TakeServicesContext = createContext<TakeServices | null>(null);

/**
 * The take services of a project.
 *
 * @param client The control plane, or `null` before it is reached.
 * @param projectId The project.
 * @returns The services, or `null` without a control plane.
 */
export function takeServices(
  client: ControlPlane | null,
  projectId: string,
): TakeServices | null {
  if (client === null) {
    return null;
  }
  return {
    preview: (uiId, take) => client.previewTake(projectId, uiId, take),
    library: () => client.getLibrary(projectId),
  };
}

/**
 * The take services the card is under.
 *
 * @returns The services, or `null`.
 */
export function useTakeServices(): TakeServices | null {
  return useContext(TakeServicesContext);
}
