/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Every video style Moody can start from, as the generated catalog lists it (`catalog.json`,
 * written by the control plane's build of the styles and committed), and what the pages work out
 * from it: where a style's poster and clip are served, which styles a choice of filters leaves,
 * how many each filter would leave, which styles suit an explainer or answer a few words, and the
 * kind of project a style starts. It carries the example libraries too: the kinds of light and the
 * camera moves the styles' films show, each with the styles that show it best.
 *
 * The catalog holds two kinds of style. An **art style** is how a video made by a video model looks
 * whatever it shows, such as hyper-realistic or clay: it names its group ({@link StyleEntry.art})
 * and has two examples, the look on a place and on a person ({@link exampleOf}). Every other style
 * is a **drawn** one, a film with a subject and a way of being made of its own. The two answer
 * different questions, so a card that asks for a look offers one kind or the other ({@link isArtStyle}).
 *
 * Filters combine as a shop's do: a style must match every group that has a choice (AND across
 * groups) and any one of the choices within a group (OR within it), and the Simple switch keeps
 * only the styles marked simple. A filter's count is how many styles would show with it added to
 * the current choice ({@link facetCounts}), so a count never promises styles that a click would
 * not show, and a filter that would show none says so.
 *
 * A media path that starts with `/` is a site path, used as it is (Moody's own films). Any other is
 * a file of the styles' storage bucket ({@link mediaUrl}): served from the bucket's public address
 * on a build that names the Supabase project (`VITE_SUPABASE_URL`, read in `lib/env.ts`), and from
 * the catalog's `media_base` on one that does not (a local build, the demo), where only the few
 * sample styles have files. A style whose files are missing still has its frame painted from its
 * color ({@link styleTint}), never an empty or broken picture.
 * @module
 */
import { supabaseUrl } from '../lib/env';
import raw from './catalog.json';

/** One choice of a filter group, as the catalog names and counts it. */
export interface StyleFilter {
  /** Its identifier, as styles list it. */
  id: string;
  /** Its name on the page. */
  label: string;
  /** How many styles of the whole catalog have it. */
  count: number;
}

/** The filter groups a style is tagged in. */
export type FilterKey = 'visual' | 'subject' | 'mood' | 'color';

/** One example of a style: a short clip and the poster shown before it. */
export interface StyleExample {
  /** The poster, a lit frame of the clip: a site path, or a path in the bucket ({@link mediaUrl}). */
  poster: string;
  /** The clip, addressed as the poster is. */
  clip: string;
  /** The poster's and the clip's width in pixels. */
  width: number;
  /** Their height in pixels. */
  height: number;
  /** The clip's length in seconds. */
  seconds: number;
}

/** What an example of an art style shows the look on: a place, on a wide clip, or a person, on a tall one. */
export type StyleScene = 'place' | 'person';

/** One style of the catalog, with its example; an art style's is the look on a place. */
export interface StyleEntry extends StyleExample {
  /** Its identifier, such as `cf-503` ({@link isStyleId} in `id.ts`). */
  id: string;
  /** Its name. */
  name: string;
  /** One plain sentence on what its example shows. */
  line: string;
  /** The skill that makes it, such as `code-film`. */
  skill: string;
  /** What it is made with, in a few words. */
  made_with: string;
  /** Its visual styles' identifiers. */
  visual: readonly string[];
  /** Its subjects' identifiers. */
  subject: readonly string[];
  /** Its moods' identifiers. */
  mood: readonly string[];
  /** Its colors' identifiers. */
  color: readonly string[];
  /** Whether it is one of the simple styles, which the Simple switch keeps. */
  simple: boolean;
  /** The group of art styles it is in ({@link StyleCatalog.art}), such as `painted`; absent for a drawn style. */
  art?: string;
  /** An art style's second example, the look on a person; absent for a drawn style. */
  person?: StyleExample;
  /** Whether its files are among the few kept with the site for development (`public/media/styles`). */
  sample?: boolean;
}

/** One kind of an example library, such as a light or a camera move. */
export interface ExampleKind {
  /** Its identifier. */
  id: string;
  /** Its name on the page. */
  label: string;
  /** What it does, in a few words. */
  line: string;
  /** The styles whose films show it, the clearest first. */
  styles: readonly string[];
}

/** One group of the art styles. */
export interface ArtGroup {
  /** Its identifier, as the styles in it name it. */
  id: string;
  /** Its name on the page. */
  label: string;
}

/** The example libraries, by what their kinds are kinds of. */
export type ExampleLibrary = 'light' | 'camera';

/** The catalog file. */
export interface StyleCatalog {
  /** The site path the bucket's files are served under where no Supabase project is named. */
  media_base: string;
  /** The Supabase storage bucket the files live in. */
  bucket: string;
  /** Each group's choices, in the order the page shows them. */
  filters: Readonly<Record<FilterKey, readonly StyleFilter[]>>;
  /** Each example library's kinds, in the order the page shows them. */
  libraries: Readonly<Record<ExampleLibrary, readonly ExampleKind[]>>;
  /** The groups of the art styles, in the order the page shows them. */
  art: readonly ArtGroup[];
  /** Every style, in the order the page shows them. */
  styles: readonly StyleEntry[];
}

/** The catalog. */
export const STYLE_CATALOG: StyleCatalog = raw;

/**
 * Whether a style is an art style: a look a video model gives whatever it is asked to show, rather
 * than a film drawn or made one way.
 *
 * @param entry The style.
 * @returns `true` for one the catalog files under a group of art styles.
 */
export function isArtStyle(entry: StyleEntry): boolean {
  return entry.art !== undefined;
}

/** The styles that are not art styles, in catalog order: what a video drawn in code chooses from. */
export const DRAWN_STYLES: readonly StyleEntry[] = STYLE_CATALOG.styles.filter((entry) => !isArtStyle(entry));

/**
 * The example of a style on a place or on a person.
 *
 * @param entry The style.
 * @param scene What the example shows.
 * @returns The example, which for a drawn style is its one example whatever was asked for.
 */
export function exampleOf(entry: StyleEntry, scene: StyleScene): StyleExample {
  return scene === 'person' ? (entry.person ?? entry) : entry;
}

/** A filter group as the page shows it. */
export interface FilterGroup {
  /** The key styles are tagged under. */
  key: FilterKey;
  /** Its name on the page. */
  label: string;
}

/** The filter groups, in the order the page shows them. */
export const FILTER_GROUPS: readonly FilterGroup[] = [
  { key: 'visual', label: 'Visual style' },
  { key: 'subject', label: 'Subject' },
  { key: 'mood', label: 'Mood' },
  { key: 'color', label: 'Color' },
];

/** What the visitor chose: the identifiers picked in each group, and whether only simple styles show. */
export interface StyleSelection {
  /** The identifiers picked in each group; an empty group lets every style through. */
  groups: Readonly<Record<FilterKey, ReadonlySet<string>>>;
  /** Whether only simple styles show. */
  simple: boolean;
}

/** The selection with nothing chosen, which shows every style. */
export const NO_SELECTION: StyleSelection = {
  groups: { visual: new Set(), subject: new Set(), mood: new Set(), color: new Set() },
  simple: false,
};

/**
 * Whether anything is chosen.
 *
 * @param selection The selection.
 * @returns `true` where a filter or the Simple switch is on.
 */
export function isFiltered(selection: StyleSelection): boolean {
  return selection.simple || FILTER_GROUPS.some((group) => selection.groups[group.key].size > 0);
}

/**
 * Whether a style passes a selection.
 *
 * @param entry The style.
 * @param selection The selection.
 * @param skip A group to leave out of the test, for the counts of that group's own choices.
 * @param simple Whether the Simple switch is tested.
 * @returns `true` where the style matches every group with a choice, and the switch where it is on.
 */
function passes(entry: StyleEntry, selection: StyleSelection, skip: FilterKey | null, simple: boolean): boolean {
  if (simple && selection.simple && !entry.simple) {
    return false;
  }
  return FILTER_GROUPS.every(({ key }) => {
    const chosen = selection.groups[key];
    return key === skip || chosen.size === 0 || entry[key].some((id) => chosen.has(id));
  });
}

/**
 * The styles a selection shows, in catalog order.
 *
 * @param styles The styles.
 * @param selection The selection.
 * @returns The styles that pass it.
 */
export function filterStyles(styles: readonly StyleEntry[], selection: StyleSelection): StyleEntry[] {
  return styles.filter((entry) => passes(entry, selection, null, true));
}

/** How many styles each choice would show, and the Simple switch. */
export interface FacetCounts {
  /** For each group, a choice's identifier to the count. */
  groups: Readonly<Record<FilterKey, ReadonlyMap<string, number>>>;
  /** How many styles would show with the Simple switch on. */
  simple: number;
}

/**
 * How many styles each choice would show with the current selection.
 *
 * A choice's count holds the other groups and the switch as they are and adds the choice to its
 * own group: since a group's choices are joined by OR, that is the styles which pass every other
 * group and have the choice.
 *
 * @param styles The styles.
 * @param selection The selection.
 * @returns The counts.
 */
export function facetCounts(styles: readonly StyleEntry[], selection: StyleSelection): FacetCounts {
  const tally = (key: FilterKey): Map<string, number> => {
    const counts = new Map<string, number>();
    for (const entry of styles) {
      if (passes(entry, selection, key, true)) {
        for (const id of entry[key]) {
          counts.set(id, (counts.get(id) ?? 0) + 1);
        }
      }
    }
    return counts;
  };
  const simple = styles.filter((entry) => entry.simple && passes(entry, selection, null, false)).length;
  return {
    groups: { visual: tally('visual'), subject: tally('subject'), mood: tally('mood'), color: tally('color') },
    simple,
  };
}

/**
 * Finds a style by its identifier.
 *
 * @param id The identifier.
 * @returns The style, or `undefined` for one the catalog does not list.
 */
export function findStyleEntry(id: string): StyleEntry | undefined {
  return STYLE_CATALOG.styles.find((entry) => entry.id === id);
}

/**
 * The address of one of a style's files: the one place a catalog path becomes an address.
 *
 * @param path The file's path as the catalog writes it: a site path starting with `/`, or a path in the bucket.
 * @returns A site path as it is; a bucket path under the bucket's public address where the build
 *   names a Supabase project, else under `media_base`.
 */
export function mediaUrl(path: string): string {
  if (path.startsWith('/')) {
    return path;
  }
  const base =
    supabaseUrl === null
      ? STYLE_CATALOG.media_base.replace(/\/+$/, '')
      : `${supabaseUrl}/storage/v1/object/public/${STYLE_CATALOG.bucket}`;
  return `${base}/${path}`;
}

/**
 * One of a style's files as a CSS image, for a backdrop painted from the same picture as the
 * element in front of it, so it costs no request of its own.
 *
 * @param path The file's path as the catalog writes it.
 * @returns A `url()` holding {@link mediaUrl}'s address as a quoted string.
 */
export function mediaImage(path: string): string {
  return `url(${JSON.stringify(mediaUrl(path))})`;
}

/**
 * The names of a style's choices in one group, in the order the group lists them.
 *
 * @param entry The style.
 * @param key The group.
 * @returns The choices' names; an identifier the group does not list is left out.
 */
export function labelsOf(entry: StyleEntry, key: FilterKey): string[] {
  return STYLE_CATALOG.filters[key].filter((filter) => entry[key].includes(filter.id)).map((filter) => filter.label);
}

/** The looks that draw a thing plainly, on a clear ground, which is what an explanation is read on. */
const PLAIN_LOOKS: ReadonlySet<string> = new Set(['graphic-design', 'drawing-print', 'scientific-imaging']);

/** The subjects that are things to explain, rather than scenes. */
const THINGS: ReadonlySet<string> = new Set(['science-space', 'machines', 'objects']);

/**
 * What kind of look a style is, in a word or two, as its tile says it under its name.
 *
 * @param entry The style.
 * @returns An art style's group, whose filters say what its examples show rather than what it is;
 *   a drawn style's first visual style; `undefined` where the catalog names neither.
 */
export function lookOf(entry: StyleEntry): string | undefined {
  return isArtStyle(entry) ? STYLE_CATALOG.art.find((group) => group.id === entry.art)?.label : labelsOf(entry, 'visual')[0];
}

/** The skill of the films drawn in code, which are most of the library; every other drawn style is a film of Moody's own. */
const CODE_FILM = 'code-film';

/**
 * The styles that suit an explainer: Moody's own films, then the code films that explain well.
 *
 * Moody's own come first because the skill that opens an explainer makes most of them: a
 * whiteboard, a chart, a map, or bold words under a narrator. Of the code films, which show one
 * action each, the ones that explain are marked simple (one subject, little else in the frame) and
 * drawn plainly ({@link PLAIN_LOOKS}), so the eye goes to the thing and the words stay readable
 * beside it. The ones about a thing come before the ones about a scene.
 *
 * @param styles The drawn styles ({@link DRAWN_STYLES}); an art style explains nothing.
 * @returns The ones that suit it, in that order.
 */
export function explainerStyles(styles: readonly StyleEntry[]): StyleEntry[] {
  const films = styles.filter(
    (entry) => entry.skill === CODE_FILM && entry.simple && entry.visual.some((look) => PLAIN_LOOKS.has(look)),
  );
  const shows = (entry: StyleEntry): boolean => entry.subject.some((subject) => THINGS.has(subject));
  return [
    ...styles.filter((entry) => entry.skill !== CODE_FILM),
    ...films.filter(shows),
    ...films.filter((entry) => !shows(entry)),
  ];
}

/**
 * The styles a few words find: every word is in the style's name, in the sentence on its example,
 * or in the name of a filter it carries, so "food" and "tense" find what the filters would.
 *
 * @param styles The styles.
 * @param query The words.
 * @returns The styles that have them all, in catalog order; every style for no words.
 */
export function searchStyles(styles: readonly StyleEntry[], query: string): StyleEntry[] {
  const words = query.toLowerCase().split(/\s+/).filter((word) => word !== '');
  return styles.filter((entry) => {
    const said = [entry.name, entry.line, ...FILTER_GROUPS.flatMap(({ key }) => labelsOf(entry, key))].join(' ').toLowerCase();
    return words.every((word) => said.includes(word));
  });
}

/** The kind of project a style starts: a discipline of the product catalog, and one of its formats where the style settles it. */
export interface StyleKind {
  /** The discipline's identifier. */
  discipline: string;
  /** The format; absent for a look any format can have, which what the person asks for then decides. */
  format?: string;
}

/** The kind each skill's styles start, by the skill's name. */
const SKILL_KINDS: Readonly<Record<string, StyleKind>> = {
  [CODE_FILM]: { discipline: 'animation', format: 'Short' },
  'animated-short': { discipline: 'animation', format: 'Short' },
  motion: { discipline: 'animation', format: 'Motion graphics' },
  cinematic: { discipline: 'media', format: 'Film & TV' },
  video: { discipline: 'media' },
};

/** The kind of a style whose skill {@link SKILL_KINDS} does not name. */
const DEFAULT_KIND: StyleKind = { discipline: 'animation', format: 'Short' };

/**
 * The kind of project a style starts.
 *
 * @param entry The style.
 * @returns Its skill's kind, or an animated short for a skill not named here.
 */
export function styleKind(entry: StyleEntry): StyleKind {
  return SKILL_KINDS[entry.skill] ?? DEFAULT_KIND;
}

/** The two colors a frame is painted with for each color choice, before or without its picture. */
const COLOR_TINTS: Readonly<Record<string, readonly [string, string]>> = {
  orange: ['#e8954f', '#7a3a1c'],
  blue: ['#3d7be0', '#1f2b5c'],
  red: ['#d9503c', '#5c1c1c'],
  teal: ['#2bb6a8', '#134a4a'],
  gold: ['#e8c04f', '#6a4a14'],
  neutral: ['#a8a295', '#3a3833'],
  green: ['#2bb673', '#1f4a32'],
  pink: ['#ff6f9c', '#6a2440'],
  violet: ['#9a86e8', '#33265c'],
};

/**
 * The two colors a style's frame is painted with, which show where its poster has not loaded or
 * is missing.
 *
 * @param entry The style.
 * @returns Its first color choice's pair, or a pair drawn from its identifier for a choice not named here.
 */
export function styleTint(entry: StyleEntry): readonly [string, string] {
  for (const id of entry.color) {
    const tint = COLOR_TINTS[id];
    if (tint !== undefined) {
      return tint;
    }
  }
  let hash = 0;
  for (const character of entry.id) {
    hash = (hash * 31 + (character.codePointAt(0) ?? 0)) % 360;
  }
  return [`hsl(${hash} 55% 55%)`, `hsl(${(hash + 40) % 360} 45% 28%)`];
}

/**
 * How many styles there are, in words.
 *
 * @param count The number.
 * @returns "1 style", "312 styles".
 */
export function styleCount(count: number): string {
  return `${count.toLocaleString('en-US')} ${count === 1 ? 'style' : 'styles'}`;
}
