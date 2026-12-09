/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The directory of every content page, grouped by cluster: the landing page's guides section and
 * the closing list of every hub page.
 *
 * Each cluster is a panel with its name, the line `CLUSTERS` says of it, and a link to each of its
 * pages, labeled with the page's search term (`data.ts`, `linkLabel`). A group carries the cluster's
 * anchor (`links.ts`, `clusterAnchor`), which the breadcrumb of each of its pages links up to on the
 * landing page. The page being read, on a hub, is marked as the current one and not linked to
 * itself.
 * @module
 */
import { ArrowRight } from 'lucide-react';
import { clusterGroups, type PageLink } from './data';
import { clusterAnchor, pagePath } from './links';
import type { Slug } from './slugs';

/** Props of {@link Directory}. */
interface DirectoryProps {
  /** Every content page. */
  directory: readonly PageLink[];
  /** The page being read, when it is one of them. */
  current?: Slug;
}

/**
 * Renders the clusters' panels.
 *
 * @param props The component's props.
 * @returns The grid, or nothing while no page is written.
 */
export function Directory({ directory, current }: DirectoryProps) {
  const groups = clusterGroups(directory);
  if (groups.length === 0) {
    return null;
  }
  return (
    <div className="mt-12 grid grid-cols-[minmax(0,1fr)] gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {groups.map(({ cluster, links }) => {
        const anchor = clusterAnchor(cluster.id);
        return (
          <section key={cluster.id} id={anchor} aria-labelledby={`${anchor}-title`} className="glass flex flex-col p-6">
            <h3 id={`${anchor}-title`} className="text-lg font-semibold tracking-tight">
              {cluster.label}
            </h3>
            <p className="lede mt-1.5 text-sm">{cluster.summary}</p>
            <ul className="mt-4 grid gap-0.5 border-t border-line pt-3">
              {links.map((link) => (
                <li key={link.slug}>
                  {link.slug === current ? (
                    <span aria-current="page" className="-mx-2 flex items-center gap-2 px-2 py-1.5 text-[0.9375rem] font-semibold">
                      <span className="size-1.5 flex-none bg-lime" aria-hidden="true" />
                      {link.label}
                    </span>
                  ) : (
                    <a
                      href={pagePath(link.slug)}
                      className="group -mx-2 flex items-center justify-between gap-3 rounded-md px-2 py-1.5 text-[0.9375rem] font-medium text-soft transition-colors hover:bg-ink-700 hover:text-fg"
                    >
                      {link.label}
                      <ArrowRight
                        className="size-3.5 flex-none text-faint opacity-0 transition-opacity group-hover:opacity-100"
                        aria-hidden="true"
                      />
                    </a>
                  )}
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </div>
  );
}
