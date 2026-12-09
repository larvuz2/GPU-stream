/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Writing text into HTML that the build assembles as strings: the head of every page and the data
 * blocks beside its markup.
 *
 * React escapes what it renders, but the head and the JSON blocks are written outside it, so
 * everything they carry passes through here. A JSON block (`application/json`, `application/ld+json`)
 * is not run, which is why the site's content policy (`script-src 'self'`) lets it be inline; its
 * text still ends at the first `</script`, so every `<` in it is written as a JSON escape, which
 * reads back as the same string.
 * @module
 */

/**
 * Escapes text for the content of an element such as `<title>`.
 *
 * @param text The text.
 * @returns The text with `&`, `<`, and `>` escaped.
 */
export function escapeText(text: string): string {
  return text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}

/**
 * Escapes text for a double-quoted attribute value.
 *
 * @param text The text.
 * @returns The text with `&`, `"`, `<`, and `>` escaped.
 */
export function escapeAttribute(text: string): string {
  return escapeText(text).replaceAll('"', '&quot;');
}

/**
 * Writes a value as JSON that can sit inside a `<script>` element.
 *
 * @param value The value; it must be serializable.
 * @returns Its JSON, with `<`, `>`, `&`, and the two line separators JavaScript reads as line ends
 *   written as escapes.
 */
export function scriptJson(value: unknown): string {
  return JSON.stringify(value)
    .replaceAll('<', '\\u003c')
    .replaceAll('>', '\\u003e')
    .replaceAll('&', '\\u0026')
    .replaceAll(' ', '\\u2028')
    .replaceAll(' ', '\\u2029');
}
