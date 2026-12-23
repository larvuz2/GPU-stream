/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The marks the studio names the social networks and the ad platforms with, as decoration beside
 * each one's name.
 *
 * Each is one path on a 24-unit square in `currentColor`, so a mark takes the ink of the text it
 * stands beside, as GitHub's does (`GitHubMark` in `Menu.tsx`): muted in a panel's row, dark on the
 * primary button.
 * The paths are `markPaths.ts`'s. A network that has none there under its own identifier (LinkedIn,
 * whose mark is a square already) gets the first letter of its name in a rounded square instead. An
 * ad platform is keyed by the catalog's platform identifier (`ads` in `catalog.json`): Meta Ads
 * takes Meta's mark and Google Ads its own. The connect dialog's first step draws the marks in
 * their brands' colors instead (`BrandTile.tsx`).
 * @module
 */
import { MARK_PATHS } from './markPaths';

/** The paths, looked up by an identifier that may have none. */
const PATHS: Readonly<Record<string, string>> = MARK_PATHS;

/** Props of {@link SocialMark}. */
interface SocialMarkProps {
  /** The network, by the catalog's identifier. */
  network: string;
  /** The network's name, whose first letter stands in where there is no path for it. */
  name: string;
  /** Classes that size the mark. */
  className?: string;
}

/**
 * Renders a social network's mark, or its lettered stand-in.
 *
 * @param props The component's props.
 * @returns The mark, hidden from assistive technology: the network's name beside it says it.
 */
export function SocialMark({ network, name, className }: SocialMarkProps) {
  const path = Object.hasOwn(PATHS, network) ? PATHS[network] : undefined;
  if (path === undefined) {
    return (
      <svg viewBox="0 0 24 24" className={className} aria-hidden="true">
        <rect x="1.5" y="1.5" width="21" height="21" rx="5" fill="none" stroke="currentColor" strokeWidth="2" />
        <text x="12" y="16.4" textAnchor="middle" fontSize="13" fontWeight="700" fill="currentColor">
          {name.charAt(0).toUpperCase()}
        </text>
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 24 24" fill="currentColor" className={className} aria-hidden="true">
      <path d={path} />
    </svg>
  );
}
