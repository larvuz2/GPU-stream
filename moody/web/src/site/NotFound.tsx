/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The page an address with no page gets (`dist/404.html`, which the host serves for any such
 * address): the navigation, a short message, and links to the landing page and the hubs, the pages
 * that lead everywhere else. Its head asks search engines to leave it out (`head.ts`).
 * @module
 */
import { ArrowRight } from 'lucide-react';
import { MoodyFace } from '../components/Moody';
import { brand } from '../lib/catalog';
import type { SiteData } from './data';
import { pagePath, siteLinks } from './links';
import { SiteShell } from './SiteShell';

/** Props of {@link NotFound}. */
interface NotFoundProps {
  /** The page's data. */
  site: SiteData;
}

/**
 * Renders the 404 page.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function NotFound({ site }: NotFoundProps) {
  const links = siteLinks({ landing: false, promptBox: false, slugs: new Set(site.directory.map((link) => link.slug)) });
  const ways = [
    { href: '/', label: `${brand} home`, line: 'The studio, what it makes, and pricing.' },
    ...site.directory
      .filter((link) => link.cluster === 'hub')
      .map((link) => ({ href: pagePath(link.slug), label: link.label, line: null })),
  ];
  return (
    <SiteShell site={site} links={links}>
      <section className="hero" aria-labelledby="not-found-title">
        <div className="shell">
          <div className="max-w-3xl">
            <span className="tile-icon">
              <MoodyFace className="h-12" idle />
            </span>
            <p className="eyebrow mt-8 text-fg">
              <span className="size-2 bg-fg" aria-hidden="true" />
              Error 404
            </p>
            <h1 id="not-found-title" className="display mt-5 text-[2.5rem] sm:text-6xl">
              There is no page here
            </h1>
            <p className="lede mt-6 max-w-xl text-[1.0625rem] sm:text-lg">
              The address may be mistyped, or the page may have moved. These are good places to start.
            </p>
          </div>
          <ul className="mt-12 grid grid-cols-[minmax(0,1fr)] gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {ways.map((way) => (
              <li key={way.href} className="flex">
                <a href={way.href} className="glass glass-hover group flex w-full items-center justify-between gap-4 p-5">
                  <span>
                    <span className="block text-lg font-semibold tracking-tight">{way.label}</span>
                    {way.line === null ? null : <span className="lede mt-1 block text-sm">{way.line}</span>}
                  </span>
                  <ArrowRight
                    className="size-4 flex-none text-faint transition-transform group-hover:translate-x-0.5"
                    aria-hidden="true"
                  />
                </a>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </SiteShell>
  );
}
