/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What every page beside the landing page sits in: the backdrop, the skip link, the navigation, the
 * main landmark its content fills, and the footer, laid out as the landing page lays out its own.
 *
 * The sign-in is read once the markup is matched (`lib/useAuth.ts`), so the bar is rendered signed
 * out on the server and in the first render, and swaps the sign-in for the studio's link after.
 * @module
 */
import type { ReactNode } from 'react';
import { Footer } from '../landing/Footer';
import { Nav } from '../landing/Nav';
import { useAuth } from '../lib/useAuth';
import type { SiteData } from './data';
import type { SiteLinks } from './links';

/** Props of {@link SiteShell}. */
interface SiteShellProps {
  /** The page's data. */
  site: SiteData;
  /** Where the page's links point. */
  links: SiteLinks;
  /** The page's content, which the main landmark holds. */
  children: ReactNode;
}

/**
 * Renders a page's frame around its content.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function SiteShell({ site, links, children }: SiteShellProps) {
  const auth = useAuth();
  return (
    <div className="page">
      <div className="backdrop" aria-hidden="true" />
      <a
        href="#main"
        className="btn btn-primary fixed top-3 left-3 z-[60] -translate-y-20 focus-visible:translate-y-0"
      >
        Skip to content
      </a>
      <Nav signedIn={auth.status === 'signed-in'} links={links} />
      <main id="main">{children}</main>
      <Footer links={links} directory={site.directory} year={site.year} />
    </div>
  );
}
