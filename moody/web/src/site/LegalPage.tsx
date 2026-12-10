/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The template of a legal page (`legal.ts`): the Terms of Service and the Privacy Policy, in the
 * site's shell.
 *
 * A plain reading layout rather than the content page's: an eyebrow, the title, the date the text
 * last changed, a lede, then each headed section's paragraphs and list in one narrow column, closed
 * by a contact section that gives the one address `legal.ts` keeps and links the other legal page.
 * Headings and body text are set smaller than a content page's, since the page is read through
 * rather than scanned. The date is written in UTC so that the server's markup and the browser's
 * first render agree wherever the browser is.
 * @module
 */
import type { SiteData } from './data';
import { CONTACT_EMAIL, LEGAL_LINKS, LEGAL_UPDATED, legalLabel, type LegalDocument } from './legal';
import { pagePath, siteLinks } from './links';
import { SiteShell } from './SiteShell';

/** Props of {@link LegalPage}. */
interface LegalPageProps {
  /** The page's data. */
  site: SiteData;
  /** The legal page. */
  document: LegalDocument;
}

/** Writes the date the legal pages last changed as "December 10, 2026". */
const LONG_DATE = new Intl.DateTimeFormat('en-US', { dateStyle: 'long', timeZone: 'UTC' });

/**
 * The `id` of a section, from its heading.
 *
 * @param heading The section's heading.
 * @returns The heading in lower case, its words joined by hyphens.
 */
function sectionId(heading: string): string {
  return heading
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');
}

/**
 * Renders a legal page.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function LegalPage({ site, document }: LegalPageProps) {
  const links = siteLinks({ landing: false, promptBox: false, slugs: new Set(site.directory.map((link) => link.slug)) });
  const others = LEGAL_LINKS.filter((link) => link.slug !== document.slug);
  return (
    <SiteShell site={site} links={links}>
      <article className="section" aria-labelledby="legal-title">
        <div className="shell">
          <div className="mx-auto max-w-3xl">
            <p className="eyebrow text-fg">
              <span className="size-2 bg-fg" aria-hidden="true" />
              Legal
            </p>
            <h1 id="legal-title" className="display mt-5 text-[2.25rem] sm:text-5xl">
              {legalLabel(document.slug)}
            </h1>
            <p className="mt-4 text-sm text-faint">
              Last updated <time dateTime={LEGAL_UPDATED}>{LONG_DATE.format(new Date(`${LEGAL_UPDATED}T00:00:00Z`))}</time>
            </p>
            <p className="lede mt-6 text-[1.0625rem] sm:text-lg">{document.lede}</p>
            <div className="mt-12 grid gap-10 border-t border-line pt-10">
              {document.sections.map((section) => {
                const id = sectionId(section.heading);
                return (
                  <section key={id} id={id} aria-labelledby={`${id}-title`}>
                    <h2 id={`${id}-title`} className="text-xl font-semibold tracking-tight sm:text-2xl">
                      {section.heading}
                    </h2>
                    {section.paragraphs.map((paragraph) => (
                      <p key={paragraph} className="mt-4 leading-relaxed text-pretty text-soft">
                        {paragraph}
                      </p>
                    ))}
                    {section.bullets === undefined || section.bullets.length === 0 ? null : (
                      <ul className="mt-4 grid gap-2.5">
                        {section.bullets.map((bullet) => (
                          <li key={bullet} className="flex gap-3.5 leading-relaxed text-soft">
                            <span className="mt-2.5 size-1.5 flex-none bg-lime" aria-hidden="true" />
                            <span>{bullet}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </section>
                );
              })}
              <section id="contact" aria-labelledby="contact-title">
                <h2 id="contact-title" className="text-xl font-semibold tracking-tight sm:text-2xl">
                  Contact us
                </h2>
                <p className="mt-4 leading-relaxed text-pretty text-soft">
                  Questions, requests, and notices about this page go to{' '}
                  <a href={`mailto:${CONTACT_EMAIL}`} className="link">
                    {CONTACT_EMAIL}
                  </a>
                  .{' '}
                  {others.map((link) => (
                    <span key={link.slug}>
                      See also the{' '}
                      <a href={pagePath(link.slug)} className="link">
                        {link.label}
                      </a>
                      .
                    </span>
                  ))}
                </p>
              </section>
            </div>
          </div>
        </div>
      </article>
    </SiteShell>
  );
}
