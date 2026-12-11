/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What every surface that presents Moody's Unreal engine says of it, written once: the line that
 * says the engine is a fork kept apart from Epic's own releases, and the two credits Epic asks for
 * wherever a product made with Unreal Engine is offered.
 *
 * The words are the operator's, set in the site's typography (a curly apostrophe). The studio
 * (the engine's row and the agreement dialog), the site (the Unreal page, `llms.txt`, and the
 * footer), and the play page of a shared Unreal game all read these, so the wording cannot drift
 * between them. Each takes the name it speaks for, since the play page credits the game rather
 * than Moody, and the credits take the year from the caller's own clock (the build's on the site,
 * the control plane's on the play page) so the markup a server wrote and the page a browser draws
 * agree. The module imports nothing, so the play page, which carries none of the catalog, can use
 * it. The play site's page of a published game has the same two credits from the control plane's
 * one copy of them (`unreal_trademark` and `unreal_copyright` in `moody/control/service.py`).
 * @module
 */

/** The catalog's identifier of Unreal Engine. */
export const UNREAL_APP = 'unreal';

/**
 * The line that says what Moody's Unreal engine is.
 *
 * @param maker The name that runs it: the brand.
 * @returns The sentence.
 */
export function unrealFork(maker: string): string {
  return `${maker}’s Unreal engine is a fork of Unreal Engine that is independently maintained.`;
}

/**
 * Epic's trademark notice, for a product made with Unreal Engine.
 *
 * @param maker The product: the brand, or a shared game's name.
 * @returns The notice.
 */
export function unrealTrademark(maker: string): string {
  return `${maker} uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere.`;
}

/**
 * Epic's copyright notice for Unreal Engine.
 *
 * @param year The current year.
 * @returns The notice.
 */
export function unrealCopyright(year: number): string {
  return `Unreal® Engine, Copyright 1998 – ${String(year)}, Epic Games, Inc. All rights reserved.`;
}
