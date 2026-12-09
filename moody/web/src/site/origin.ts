/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The site's public address, which every absolute URL the build writes starts with: the canonical
 * links, the link previews, the structured data, the sitemap, `robots.txt`, and `llms.txt`.
 *
 * Netlify sets `URL` to the site's primary domain on every build, deploy previews included, so a
 * preview's pages still name production as their canonical address. A build elsewhere names its
 * address in `SITE_URL`, and one with neither writes production's, so every build carries the
 * tags rather than leaving them out where the host is unknown. The environment is passed in rather
 * than read here, so the rule is the same for the prerender, which runs in Node, and for the
 * development server's configuration.
 * @module
 */

/** The production address, for a build whose environment names none. */
export const DEFAULT_ORIGIN = 'https://moody.tools';

/** The variables a build's environment may set, by name. */
export type BuildEnv = Readonly<Record<string, string | undefined>>;

/**
 * The origin of an address, when it is one of the given schemes.
 *
 * @param value The variable's value, which may be unset or blank.
 * @param schemes The protocols accepted, such as `https:`.
 * @returns The origin without a trailing slash, or `null` for anything else.
 */
function originOf(value: string | undefined, schemes: readonly string[]): string | null {
  const trimmed = value?.trim() ?? '';
  if (!URL.canParse(trimmed)) {
    return null;
  }
  const url = new URL(trimmed);
  return schemes.includes(url.protocol) ? url.origin : null;
}

/**
 * The site's public origin for a build.
 *
 * @param env The build's environment variables (`process.env` in Node).
 * @returns `URL` where it is an `https` address, else `SITE_URL` where it is an `http(s)` one,
 *   else {@link DEFAULT_ORIGIN}; always without a trailing slash.
 */
export function siteOrigin(env: BuildEnv): string {
  return originOf(env.URL, ['https:']) ?? originOf(env.SITE_URL, ['https:', 'http:']) ?? DEFAULT_ORIGIN;
}
