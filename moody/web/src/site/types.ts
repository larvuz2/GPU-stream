/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The shape of the site's content pages: one page per job a visitor searches for ("ai film
 * maker", "blender on ipad"), each served at the root under its slug (`/ai-film-maker/`) and
 * prerendered to static HTML at build time, so a search engine or an AI crawler reads the whole
 * page without running a script.
 *
 * A page is data, not a component: the content files under `content/` hold one array of
 * {@link ContentPage} each, the registry (`registry.ts`) joins them, and one template renders
 * every page. So a page's copy, its structured data (`FAQPage`, `BreadcrumbList`), its entry in
 * the sitemap and in `llms.txt`, and the links other pages make to it all come from the same
 * record, and a page is added by adding a record.
 *
 * Prose fields take one inline form beside plain text: a link written `[label](/slug/)` to another
 * page of the site, or `[label](https://...)` to an outside source. The template renders it as an
 * anchor, and the build refuses a page whose internal link names no page.
 * @module
 */
import type { Slug } from './slugs';

/** The groups the site's pages fall in, each with a hub its pages link up to. */
export type Cluster = 'hub' | 'generate' | 'engines' | 'film' | 'design' | 'games' | 'compare';

/** A question a visitor asks about the page's job, and its answer, which becomes `FAQPage` data. */
export interface FaqEntry {
  /** The question, as a visitor would type it. */
  question: string;
  /** The answer: two to five sentences of prose, inline links allowed. */
  answer: string;
}

/** An upright video a page shows as an example under its prompt box, with its own sound, played only when a visitor presses play. */
export interface PageFilm {
  /** The video's address, an MP4 of 9:16. */
  src: string;
  /** The picture shown before it plays. */
  poster: string;
  /** What it is: the style's name and the film's title. */
  caption: string;
}

/** One titled part of a page's body. */
export interface PageSection {
  /** The heading (an `h2`), worded as a searcher's phrase or a synonym of the page's term. */
  heading: string;
  /** Its paragraphs, in order, inline links allowed. */
  paragraphs: readonly string[];
  /** A list after the paragraphs, each item a sentence or a short phrase, inline links allowed. */
  bullets?: readonly string[];
}

/** One step of how the job gets done in Moody, in order. */
export interface PageStep {
  /** The step's name, a short imperative ("Describe the film"). */
  title: string;
  /** What happens in it: one or two sentences. */
  body: string;
}

/** How the page's prompt box starts a project in the studio (`newProjectUrl` in `landing/studio.ts`). */
export interface PageStart {
  /** The catalog discipline the project opens in (`catalog.json`, `disciplines[].id`). */
  discipline: string;
  /** One of that discipline's formats, by its name as the catalog lists it. */
  format?: string;
  /** The prompt box's placeholder: an example of what a visitor would ask for. */
  placeholder: string;
  /** Three to five example prompts a visitor can pick, each a sentence a person would type. */
  examples: readonly string[];
}

/** A content page: everything its template, head, structured data, sitemap, and `llms.txt` need. */
export interface ContentPage {
  /** Its address without slashes; the page is served at `/<slug>/`. */
  slug: Slug;
  /** The group it belongs to. */
  cluster: Cluster;
  /** The search term the page answers first, lower case ("ai film maker"). */
  keyword: string;
  /** The document title: at most 60 characters, the term first, the brand paired ("Moody AI"). */
  title: string;
  /** The meta description: 120 to 160 characters, a promise the page keeps. */
  description: string;
  /** A short label above the heading ("AI film"). */
  eyebrow: string;
  /** The page's one `h1`, carrying the search term. */
  h1: string;
  /** One or two sentences under the heading that answer the query outright. */
  lede: string;
  /** What the prompt box opens. */
  start: PageStart;
  /** The line under the prompt box, where the page's job needs a plain one of its own instead of `START_FREE`. */
  startLine?: string;
  /** Two example videos of what the page's job makes, shown right after the prompt box. */
  films?: readonly PageFilm[];
  /** The catalog apps the page's job runs in (`catalog.json`, `apps[].id`), the most central first; none on the pricing page. */
  apps: readonly string[];
  /** The body, in reading order: four to seven sections. */
  sections: readonly PageSection[];
  /** How the job gets done in Moody: three to five steps, or none on the pricing page. */
  steps: readonly PageStep[];
  /** Questions and answers: four to seven. */
  faq: readonly FaqEntry[];
  /** Pages this one links to as related work: four to eight, siblings first, then other clusters. */
  related: readonly Slug[];
  /** When the copy last changed in substance, as `YYYY-MM-DD`: the sitemap's `lastmod`. */
  updated: string;
}

/** What a cluster is called and where its hub is. */
export interface ClusterInfo {
  /** The cluster. */
  id: Cluster;
  /** Its name in navigation and footers ("AI film"). */
  label: string;
  /** One sentence on what its pages are for. */
  summary: string;
}

/** The clusters, in the order navigation lists them. */
export const CLUSTERS: readonly ClusterInfo[] = [
  { id: 'hub', label: 'Creative AI', summary: 'What Moody is: an AI creative studio where an agent makes the work with you.' },
  { id: 'generate', label: 'AI generation', summary: 'Images, video, music, voices, and sound effects, generated and then edited.' },
  { id: 'film', label: 'AI film', summary: 'Films, animation, commercials, and edits, from script to final cut.' },
  { id: 'engines', label: 'Apps in the browser', summary: 'Blender, Unreal Engine, and Three.js in a browser tab, on a cloud machine or in the tab itself.' },
  { id: 'games', label: 'Games and 3D', summary: 'Games, 3D models, rigs, textures, and pixel art made with an agent.' },
  { id: 'design', label: 'Design and architecture', summary: 'CAD, buildings, interiors, products, logos, and fashion.' },
  { id: 'compare', label: 'Comparisons', summary: 'How Moody differs from other AI video and cloud workstation tools.' },
];
