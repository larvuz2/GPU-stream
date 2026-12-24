/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studio's address of a published page open in a tab of its own: the studio itself on the same
 * project, with the page named in {@link PAGE_PARAMETER}. Every other parameter of the address is
 * kept, so what the tab was opened under (the demo's scene) holds in the new one.
 *
 * The name counts only for the project the address names beside it: the parameter is still there
 * as another project opens, which may have a page of the same name.
 * @module
 */
import { PROJECT_PARAMETER } from './useAccount';

/** The query parameter that names the published page a tab is open on. */
export const PAGE_PARAMETER = 'page';

/**
 * Writes the address that opens a page in a tab of its own.
 *
 * @param current The studio's address now.
 * @param project The page's project.
 * @param page The page's name.
 * @returns The absolute address.
 */
export function pageAddress(current: string, project: string, page: string): string {
  const address = new URL(current);
  address.searchParams.set(PROJECT_PARAMETER, project);
  address.searchParams.set(PAGE_PARAMETER, page);
  return address.href;
}

/**
 * Reads the page an address opens a project on.
 *
 * @param current The address.
 * @param project The open project.
 * @returns The page's name, or `null` where the address names none, or names another project.
 */
export function pageInAddress(current: string, project: string): string | null {
  const { searchParams } = new URL(current);
  return searchParams.get(PROJECT_PARAMETER) === project ? searchParams.get(PAGE_PARAMETER) : null;
}

/**
 * Drops the page from an address, unless it is the one on screen.
 *
 * @param current The address.
 * @param shown The name of the page the viewer is open on, or `null` while it is closed.
 * @returns The address as given where it names no page or that one, else without the parameter.
 */
export function withoutPage(current: string, shown: string | null): string {
  const address = new URL(current);
  const named = address.searchParams.get(PAGE_PARAMETER);
  if (named === null || named === shown) {
    return current;
  }
  address.searchParams.delete(PAGE_PARAMETER);
  return address.href;
}
