/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The apps that run on a cloud GPU in a browser tab, and Blender driven by an AI agent.
 * @module
 */
import type { ContentPage } from '../types';

/** The cluster's pages, in the order its hub and the footer list them. */
export const enginePages: readonly ContentPage[] = [];
