/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The shape of a style's identifier, apart from the catalog, so that the studio's links can check
 * one without loading every style.
 *
 * An identifier is a two-letter prefix that names the family of the style (`cf-` a code film, `mo-`
 * a motion style, `as-` an animated short, `mf-` a look Moody generates: the art styles and the
 * photoreal mini film), a hyphen, and lowercase letters, digits, and hyphens (`cf-503`,
 * `mo-theater`, `mf-hyperreal`). A link carries one as the visitor's choice, so anything
 * else in its place is dropped rather than passed on.
 * @module
 */

/** What a style's identifier looks like. */
const STYLE_ID = /^[a-z]{2}-[a-z0-9][a-z0-9-]{0,63}$/;

/**
 * Whether text has the shape of a style's identifier.
 *
 * @param text The text, as a link carries it.
 * @returns `true` for an identifier such as `cf-503`.
 */
export function isStyleId(text: string): boolean {
  return STYLE_ID.test(text);
}
