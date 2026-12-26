/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The one template every content page is rendered with, from its record (`types.ts`).
 *
 * It reads top to bottom as a visitor who searched the page's term needs it: the breadcrumb
 * (Home, the cluster's group on the landing page, the page), the eyebrow, the heading, and the
 * lede that answers the query, beside a prompt box that starts a project in the page's discipline
 * and format, with the page's example prompts as chips that fill it. A page with example videos
 * shows them there, since a visitor who followed a video here looks for one first. The pricing page
 * has the plan cards next, the landing page's own section with the buttons that buy. Then the apps the job runs in
 * that anyone can open today, each with what the catalog says of it (an app the public cannot open
 * yet is left out, however central to the job); the body's sections, with a list of them on a wide
 * screen; the steps; the questions, each a native disclosure that opens without a script; the
 * related pages as cards; on a hub, the directory of every page; and the closing call to action.
 *
 * Everything comes from the page's data (`data.ts`): the record, the related pages' cards, and the
 * directory, so the markup the build wrote and the one the browser hydrates are the same. Prose
 * renders its inline links as anchors (`Prose.tsx`); every other string is text.
 * @module
 */
import { ArrowRight, ChevronDown, ChevronRight } from 'lucide-react';
import { useRef } from 'react';
import { FinalCta } from '../landing/Footer';
import { Pricing } from '../landing/Pricing';
import { PromptBox } from '../landing/PromptBox';
import { SectionHeading } from '../landing/SectionHeading';
import { findApp, isAvailable, type CatalogApp } from '../lib/catalog';
import { cx } from '../lib/cx';
import { START_FREE } from '../lib/startFree';
import { useAuth } from '../lib/useAuth';
import { crumbCluster, type PageCard, type PageView, type SiteData } from './data';
import { Directory } from './Directory';
import { PART_HEADINGS } from './labels';
import { clusterAnchor, pagePath, siteLinks } from './links';
import { pauseOthers } from './oneFilm';
import { Prose } from './Prose';
import { SiteShell } from './SiteShell';
import { CLUSTERS, type ClusterInfo, type ContentPage, type PageFilm, type PageSection } from './types';

/**
 * The `id` of a body section's heading, from its words.
 *
 * @param sections The page's sections.
 * @returns An `id` per section, in order, each distinct.
 */
function sectionIds(sections: readonly PageSection[]): string[] {
  const seen = new Set<string>();
  return sections.map((section, index) => {
    const base =
      section.heading
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-|-$/g, '') || `section-${String(index + 1)}`;
    const id = seen.has(base) ? `${base}-${String(index + 1)}` : base;
    seen.add(id);
    return id;
  });
}

/**
 * Writes a count of two digits, as the steps are numbered.
 *
 * @param value The count.
 * @returns Text such as `03`.
 */
function twoDigits(value: number): string {
  return String(value).padStart(2, '0');
}

/** Props of {@link SitePage}. */
interface SitePageProps {
  /** The page's data. */
  site: SiteData;
  /** The page's own part of it. */
  view: PageView;
}

/**
 * Renders a content page.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function SitePage({ site, view }: SitePageProps) {
  const page = view.content;
  const plans = page.slug === 'pricing';
  const links = siteLinks({ landing: false, promptBox: true, plans, slugs: new Set(site.directory.map((link) => link.slug)) });
  const label = site.directory.find((link) => link.slug === page.slug)?.label ?? page.keyword;
  const cluster = crumbCluster(page.cluster, label);
  const apps = page.apps.flatMap((id) => findApp(id) ?? []).filter(isAvailable);
  return (
    <SiteShell site={site} links={links}>
      <section className="hero" aria-labelledby="page-title">
        <div className="shell grid grid-cols-[minmax(0,1fr)] gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)] lg:items-end">
          <div>
            <Breadcrumb cluster={cluster} label={label} />
            <p className="eyebrow mt-10 animate-rise text-fg">
              <span className="size-2 bg-fg" aria-hidden="true" />
              {page.eyebrow}
            </p>
            <h1
              id="page-title"
              className="display mt-5 animate-rise text-[2.5rem] [animation-delay:60ms] sm:text-6xl lg:text-[3.4rem] xl:text-[4rem]"
            >
              {page.h1}
            </h1>
            <p className="lede mt-6 max-w-xl animate-rise text-[1.0625rem] [animation-delay:120ms] sm:text-lg">
              <Prose text={page.lede} />
            </p>
          </div>
          <div className="animate-rise [animation-delay:180ms]">
            <PromptBox start={page.start} />
            <p className="mt-3 text-sm text-faint">{page.startLine ?? START_FREE}</p>
          </div>
        </div>
      </section>
      {page.films === undefined ? null : <Films films={page.films} />}
      {plans ? <Plans /> : null}
      {apps.length === 0 ? null : <Apps apps={apps} />}
      {page.sections.length === 0 ? null : <Body page={page} />}
      {page.steps.length === 0 ? null : <Steps page={page} />}
      {page.faq.length === 0 ? null : <Questions page={page} />}
      {view.related.length === 0 ? null : <Related cards={view.related} />}
      {page.cluster === 'hub' ? (
        <section className="section border-t border-line" aria-labelledby="directory-title">
          <div className="shell">
            <SectionHeading
              id="directory-title"
              eyebrow="Directory"
              title={PART_HEADINGS.directory}
              lede="Every page of the site, by what it helps you make."
            />
            <Directory directory={site.directory} current={page.slug} />
          </div>
        </section>
      ) : null}
      <FinalCta links={links} />
    </SiteShell>
  );
}

/**
 * Renders the plan cards for the visitor as they are signed in.
 *
 * @returns The landing page's pricing section, under a rule.
 */
function Plans() {
  const auth = useAuth();
  return (
    <div className="border-t border-line">
      <Pricing auth={auth.status} />
    </div>
  );
}

/** Props of {@link Breadcrumb}. */
interface BreadcrumbProps {
  /** The page's cluster, where the breadcrumb names it ({@link crumbCluster}). */
  cluster: ClusterInfo | null;
  /** The page's link label. */
  label: string;
}

/**
 * Renders where the page sits: the landing page, its cluster's group there, and the page.
 *
 * @param props The component's props.
 * @returns The breadcrumb.
 */
function Breadcrumb({ cluster, label }: BreadcrumbProps) {
  const separator = <ChevronRight className="size-3.5 flex-none text-faint" aria-hidden="true" />;
  return (
    <nav aria-label="Breadcrumb">
      <ol className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-muted">
        <li>
          <a href="/" className="rounded transition-colors hover:text-fg">
            Home
          </a>
        </li>
        {cluster === null ? null : (
          <li className="flex items-center gap-2">
            {separator}
            <a href={`/#${clusterAnchor(cluster.id)}`} className="rounded transition-colors hover:text-fg">
              {cluster.label}
            </a>
          </li>
        )}
        <li className="flex min-w-0 items-center gap-2">
          {separator}
          <span aria-current="page" className="truncate text-fg">
            {label}
          </span>
        </li>
      </ol>
    </nav>
  );
}

/** Props of {@link Apps}. */
interface AppsProps {
  /** The page's apps that anyone can open, the most central first. */
  apps: readonly CatalogApp[];
}

/**
 * Renders the apps the page's job runs in that anyone can open today.
 *
 * @param props The component's props.
 * @returns The section.
 */
function Apps({ apps }: AppsProps) {
  return (
    <section className="section border-t border-line" aria-labelledby="apps-title">
      <div className="shell">
        <SectionHeading id="apps-title" eyebrow="Apps" title={PART_HEADINGS.apps} />
        <ul className="mt-10 grid grid-cols-[minmax(0,1fr)] gap-4 md:grid-cols-2 lg:grid-cols-3">
          {apps.map((app) => (
            <li key={app.id} className="flex">
              <article className="glass flex w-full flex-col border-line-strong p-6">
                <div className="flex items-start justify-between gap-3">
                  <h3 className="text-xl font-semibold tracking-tight">{app.name}</h3>
                  <span className="pill flex-none">
                    <span className="dot dot-live" aria-hidden="true" />
                    Live
                  </span>
                </div>
                <p className="lede mt-2 flex-1 text-[0.9375rem]">{app.tagline}</p>
              </article>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

/** Props of the parts that render from the page's record alone. */
interface PartProps {
  /** The page. */
  page: ContentPage;
}

/** Props of {@link Films}. */
interface FilmsProps {
  /** The videos, in order. */
  films: readonly PageFilm[];
}

/**
 * Renders the page's example videos, side by side at every width, so that both show within one
 * phone screen. Only their posters load until a visitor presses play, since each has a voice and
 * weighs more than the page; and one plays at a time, so two voices are never heard together.
 *
 * @param props The component's props.
 * @returns The section.
 */
function Films({ films }: FilmsProps) {
  const grid = useRef<HTMLDivElement>(null);
  return (
    <section className="pb-16" aria-label={PART_HEADINGS.films}>
      <div ref={grid} className="shell grid grid-cols-2 gap-4 sm:gap-8 lg:justify-center lg:grid-cols-[repeat(2,20rem)]">
        {films.map((film) => (
          <figure key={film.src} className="max-w-80">
            <video
              src={film.src}
              poster={film.poster}
              aria-label={film.caption}
              className="aspect-[9/16] w-full rounded-xl border border-line object-cover"
              controls
              playsInline
              preload="none"
              onPlay={(event) => {
                pauseOthers(event.currentTarget, grid.current?.querySelectorAll('video') ?? []);
              }}
            />
            <figcaption className="mt-3 text-sm text-muted">{film.caption}</figcaption>
          </figure>
        ))}
      </div>
    </section>
  );
}

/**
 * Renders the body's sections, with a list of them beside on a wide screen.
 *
 * @param props The component's props.
 * @returns The body.
 */
function Body({ page }: PartProps) {
  const ids = sectionIds(page.sections);
  return (
    <div className="section border-t border-line">
      <div className="shell grid grid-cols-[minmax(0,1fr)] gap-12 lg:grid-cols-[minmax(0,1fr)_15rem] lg:gap-16">
        <div className="grid max-w-3xl gap-16">
          {page.sections.map((section, index) => {
            const id = ids[index] ?? `section-${String(index + 1)}`;
            return (
              <section key={id} id={id} aria-labelledby={`${id}-title`}>
                <h2 id={`${id}-title`} className="display text-[1.9rem] sm:text-4xl">
                  {section.heading}
                </h2>
                {section.paragraphs.map((paragraph) => (
                  <p key={paragraph} className="mt-5 text-[1.0625rem] leading-relaxed text-pretty text-soft">
                    <Prose text={paragraph} />
                  </p>
                ))}
                {section.bullets === undefined || section.bullets.length === 0 ? null : (
                  <ul className="mt-6 grid gap-3">
                    {section.bullets.map((bullet) => (
                      <li key={bullet} className="flex gap-3.5 text-[1.0625rem] leading-relaxed text-soft">
                        <span className="mt-2.5 size-1.5 flex-none bg-lime" aria-hidden="true" />
                        <span>
                          <Prose text={bullet} />
                        </span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            );
          })}
        </div>
        <nav aria-label="On this page" className="hidden lg:block">
          <div className="sticky top-28">
            <p className="eyebrow">On this page</p>
            <ul className="mt-4 grid gap-1 border-l border-line">
              {page.sections.map((section, index) => (
                <li key={ids[index]}>
                  <a
                    href={`#${ids[index] ?? ''}`}
                    className="-ml-px block border-l border-transparent py-1.5 pl-4 text-sm text-muted transition-colors hover:border-fg hover:text-fg"
                  >
                    {section.heading}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </nav>
      </div>
    </div>
  );
}

/**
 * Renders the steps, numbered.
 *
 * @param props The component's props.
 * @returns The section.
 */
function Steps({ page }: PartProps) {
  const count = page.steps.length;
  return (
    <section className="section border-y border-line bg-ink-900" aria-labelledby="steps-title">
      <div className="shell">
        <SectionHeading id="steps-title" eyebrow="Steps" title={PART_HEADINGS.steps} />
        <ol
          className={cx(
            'mt-10 grid grid-cols-[minmax(0,1fr)] gap-4 md:grid-cols-2',
            count === 3 ? 'xl:grid-cols-3' : count >= 4 && 'xl:grid-cols-4',
          )}
        >
          {page.steps.map((step, index) => (
            <li key={step.title} className="glass glass-hover relative flex flex-col bg-ink-950 p-6">
              <span className="numeral" aria-hidden="true">
                {twoDigits(index + 1)} / {twoDigits(count)}
              </span>
              <h3 className="mt-5 text-lg leading-snug font-semibold tracking-tight">{step.title}</h3>
              <p className="lede mt-2 flex-1 text-[0.9375rem]">
                <Prose text={step.body} />
              </p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

/**
 * Renders the questions, each a native disclosure, so an answer opens without a script.
 *
 * @param props The component's props.
 * @returns The section.
 */
function Questions({ page }: PartProps) {
  return (
    <section id="questions" className="section" aria-labelledby="questions-title">
      <div className="shell grid grid-cols-[minmax(0,1fr)] gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)] lg:gap-16">
        <div className="lg:sticky lg:top-28 lg:self-start">
          <SectionHeading id="questions-title" eyebrow="FAQ" title={PART_HEADINGS.faq} />
        </div>
        <div className="grid gap-3">
          {page.faq.map((entry) => (
            <details key={entry.question} className="faq glass group">
              <summary className="flex items-center justify-between gap-4 rounded-[inherit] p-5 sm:px-6">
                <h3 className="text-[1.0625rem] font-semibold tracking-tight">{entry.question}</h3>
                <ChevronDown
                  className="faq-chevron size-5 flex-none text-faint transition-transform duration-200"
                  aria-hidden="true"
                />
              </summary>
              <p className="lede px-5 pb-6 text-[0.9375rem] sm:px-6">
                <Prose text={entry.answer} />
              </p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}

/** Props of {@link Related}. */
interface RelatedProps {
  /** The related pages' cards. */
  cards: readonly PageCard[];
}

/**
 * Renders the related pages as cards, each a link to its page.
 *
 * @param props The component's props.
 * @returns The section.
 */
function Related({ cards }: RelatedProps) {
  return (
    <section className="section border-t border-line" aria-labelledby="related-title">
      <div className="shell">
        <SectionHeading id="related-title" eyebrow="Keep exploring" title={PART_HEADINGS.related} />
        <ul className="mt-10 grid grid-cols-[minmax(0,1fr)] gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {cards.map((card) => (
            <li key={card.slug} className="flex">
              <a href={pagePath(card.slug)} className="glass glass-hover group flex w-full flex-col p-6">
                <span className="eyebrow text-faint">
                  {CLUSTERS.find((cluster) => cluster.id === card.cluster)?.label ?? ''}
                </span>
                <h3 className="mt-3 text-xl font-semibold tracking-tight">{card.label}</h3>
                <p className="lede mt-2 flex-1 text-sm">{card.description}</p>
                <span className="mt-5 flex items-center gap-1.5 text-sm font-semibold" aria-hidden="true">
                  Read the guide
                  <ArrowRight className="size-4 transition-transform group-hover:translate-x-0.5" />
                </span>
              </a>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
