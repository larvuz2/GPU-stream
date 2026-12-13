/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The end of every page: the last call to action, which sends the visitor back to a prompt box,
 * and the footer, which links the site and carries the notice that the product names on the page
 * are their owners' and that the art is illustrative, Epic's credits for Unreal Engine, which
 * Moody runs (`lib/unreal.ts`), and the credit of the style library (`styles/notice.ts`).
 *
 * The call to action is a panel lit from below by the brand's pastels (`.cta-panel`), where the
 * wordmark falls into place: its pixels drop in under gravity and
 * bounce to rest each time the block is scrolled to (`lib/moody.ts`, Gravity). The footer's first
 * column is the landing page's sections and the pages about Moody itself (pricing, about); a column
 * per cluster then links every content page the directory lists (`site/data.ts`), so each page links
 * every other from the static markup. It closes on the wordmark at the width of the page, as a
 * static drawing. The copyright line carries the links to the legal pages (`site/legal.ts`). The
 * copyright year, Moody's and the one Epic's credit ends on, is the build's, read from the page's
 * data, so the markup the server wrote and the one the browser renders agree in every year.
 * @module
 */
import { ArrowRight } from 'lucide-react';
import { Brand } from '../components/Brand';
import { MoodyMotion } from '../components/Moody';
import { brand, catalog } from '../lib/catalog';
import { ANIMATION, GRID_COLS, GRID_ROWS, RAW, type View } from '../lib/moody';
import { clusterGroups, type PageLink } from '../site/data';
import { LEGAL_LINKS } from '../site/legal';
import { STYLE_LIBRARY_NOTICE } from '../styles/notice';
import { unrealCopyright, unrealTrademark } from '../lib/unreal';
import { pagePath, sectionHref, type SiteLinks } from '../site/links';

/** The call to action's view of the wordmark: its width, and the height its pixels fall through. */
const DROP_VIEW: View = { cx: 0, cy: -3, cols: GRID_COLS + 4, rows: 16 };

/** Props of {@link FinalCta}. */
interface FinalCtaProps {
  /** Where the page's links point. */
  links: SiteLinks;
}

/**
 * Renders the closing call to action.
 *
 * @param props The component's props.
 * @returns The section.
 */
export function FinalCta({ links }: FinalCtaProps) {
  return (
    <section className="section" aria-labelledby="cta-title">
      <div className="shell">
        <div className="stage cta-panel px-6 pt-4 pb-14 text-center sm:px-12 sm:pb-20">
          <MoodyMotion
            animation={ANIMATION.gravity}
            loop={false}
            view={DROP_VIEW}
            className="relative mx-auto aspect-[30/16] w-full max-w-xl"
          />
          <h2 id="cta-title" className="display relative mx-auto mt-2 max-w-3xl text-[2.4rem] sm:text-6xl lg:text-7xl">
            What will you make?
          </h2>
          <p className="lede relative mx-auto mt-5 max-w-xl text-[1.0625rem] sm:text-lg">
            Describe it in a sentence, and {brand} starts making it with you. Your first{' '}
            {catalog.signup_credits} credits are free.
          </p>
          <div className="relative mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <a href={links.create} className="btn btn-primary btn-lg w-full sm:w-auto">
              Start creating
              <ArrowRight className="size-4" aria-hidden="true" />
            </a>
            <a href={links.pricing} className="btn btn-ghost btn-lg w-full sm:w-auto">
              See pricing
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}

/** A link of the footer. */
interface FooterLink {
  /** Where it goes. */
  href: string;
  /** What it says. */
  label: string;
}

/**
 * The footer's first column: the landing page's sections, and the pages about Moody itself.
 *
 * @param links Where the page's links point.
 * @returns The links, in reading order.
 */
function moodyLinks(links: SiteLinks): FooterLink[] {
  const section = (hash: string, label: string): FooterLink => ({ href: sectionHref(links, hash), label });
  return [
    section('#product', 'Product'),
    section('#agents', 'Many agents'),
    section('#video', 'Video'),
    section('#studios', 'Studios'),
    section('#styles', 'Art styles'),
    { href: links.pricing, label: 'Pricing' },
    section('#faq', 'FAQ'),
    ...(links.about === null ? [] : [{ href: links.about, label: 'About' }]),
    section('#signin', 'Sign in'),
  ];
}

/** The slugs the first column links, which the cluster columns leave out. */
const MOODY_PAGES: ReadonlySet<string> = new Set(['pricing', 'about']);

/** Props of {@link Footer}. */
interface FooterProps {
  /** Where the page's links point. */
  links: SiteLinks;
  /** Every content page. */
  directory: readonly PageLink[];
  /** The year the copyright line names: the build's. */
  year: number;
}

/**
 * Renders the footer.
 *
 * @param props The component's props.
 * @returns The footer.
 */
export function Footer({ links, directory, year }: FooterProps) {
  const columns = [
    { id: 'moody', title: brand, links: moodyLinks(links) },
    ...clusterGroups(directory.filter((link) => !MOODY_PAGES.has(link.slug))).map(({ cluster, links: pages }) => ({
      id: cluster.id,
      title: cluster.label,
      links: pages.map((page) => ({ href: pagePath(page.slug), label: page.label })),
    })),
  ];
  return (
    <footer className="relative border-t border-line">
      <div className="shell pt-12">
        <div className="grid gap-10 lg:grid-cols-[15rem_minmax(0,1fr)] lg:gap-12">
          <div>
            <Brand href={links.home} />
            <p className="eyebrow mt-2 flex text-fg">
              <span className="dot dot-live" aria-hidden="true" />
              Made for the endlessly curious.
            </p>
          </div>
          <nav aria-label="Footer" className="grid grid-cols-2 gap-x-6 gap-y-10 sm:grid-cols-3 xl:grid-cols-4">
            {columns.map((column) => (
              <div key={column.id}>
                <h2 id={`footer-${column.id}`} className="text-xs font-semibold tracking-[0.14em] text-faint uppercase">
                  {column.title}
                </h2>
                <ul aria-labelledby={`footer-${column.id}`} className="mt-3 grid gap-2.5 text-sm text-muted">
                  {column.links.map((link) => (
                    <li key={link.href}>
                      <a href={link.href} className="rounded transition-colors hover:text-fg">
                        {link.label}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </nav>
        </div>
        <div className="mt-12 grid gap-3 border-t border-line pt-8 text-xs leading-relaxed text-faint">
          <p>
            Product names on this page are trademarks of their owners, and {brand} is not affiliated with them. The
            artwork is illustrative, made for this page, and is not anyone&apos;s project.
          </p>
          <p>
            {unrealTrademark(brand)}
            <br />
            {unrealCopyright(year)}
          </p>
          <p>{STYLE_LIBRARY_NOTICE}</p>
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
            <p>
              © {year} {brand}
            </p>
            <nav aria-label="Legal">
              <ul className="flex flex-wrap gap-x-5 gap-y-2">
                {LEGAL_LINKS.map((link) => (
                  <li key={link.slug}>
                    <a href={pagePath(link.slug)} className="rounded transition-colors hover:text-fg">
                      {link.label}
                    </a>
                  </li>
                ))}
              </ul>
            </nav>
          </div>
        </div>
        <svg
          viewBox={`0 0 ${GRID_COLS} ${GRID_ROWS}`}
          fill="currentColor"
          shapeRendering="crispEdges"
          className="mt-12 block w-full text-ink-700"
          aria-hidden="true"
        >
          {RAW.map(([x, y]) => (
            <rect key={`${x}-${y}`} x={x} y={y} width="1" height="1" />
          ))}
        </svg>
      </div>
    </footer>
  );
}
