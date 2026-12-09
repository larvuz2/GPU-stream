/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The landing page's guides: a link to every content page, grouped by cluster with the line each
 * cluster is summed up in (`site/Directory.tsx`).
 *
 * It is how the landing page links the whole site from its static markup, so a crawler that starts
 * at `/` reaches every page in one step. The list is the page's data (`site/data.ts`), which the
 * build writes from the registry, so the section shows exactly the pages that exist and is left out
 * while none does.
 * @module
 */
import { brand } from '../lib/catalog';
import type { PageLink } from '../site/data';
import { Directory } from '../site/Directory';
import { DIRECTORY_ID } from '../site/links';
import { SectionHeading } from './SectionHeading';

/** Props of {@link Explore}. */
interface ExploreProps {
  /** Every content page. */
  directory: readonly PageLink[];
}

/**
 * Renders the guides section.
 *
 * @param props The component's props.
 * @returns The section, or nothing while no page is written.
 */
export function Explore({ directory }: ExploreProps) {
  if (directory.length === 0) {
    return null;
  }
  return (
    <section id={DIRECTORY_ID} className="section" aria-labelledby="explore-title">
      <div className="shell">
        <SectionHeading
          id="explore-title"
          eyebrow="Guides"
          title="Find the page for what you make"
          lede={`Each guide says what ${brand} does for one kind of work, and starts a project in it.`}
        />
        <Directory directory={directory} />
      </div>
    </section>
  );
}
