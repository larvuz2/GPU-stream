/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The library's reading of what a project is built from: the art style chosen, one entry for each
 * character and each place with every picture of it under it, the other sections' entries in use,
 * and the proposals that were not chosen.
 *
 * **Status.** What an entry is to the project is its status (`assetStatus` in `lib/api.ts`), which
 * the control plane writes when the person picks an option on a card, approves an entry here, or
 * the agent marks one (`moody/control/approval.py`). An entry with no status is read
 * ({@link standingOf}): the film's style entry (`@style`, or `@look` as the movie skill names it)
 * is the style chosen, and an entry that another entry's metadata names (a later shot's
 * `references`, a style's `picked_from`, a variant's `variant_of`) is in use, so approved;
 * anything else is unmarked. This is how a project made before statuses were written reads: its
 * chosen style, the face its shots were made from, and its places show, and the options nobody
 * built on wait among the proposals.
 *
 * **Sections.** The agent names a project's sections in the person's language, so a section's
 * part is read from its name ({@link sectionRole}): the art style (Style, Look, Art direction,
 * Dirección de arte), the characters (Cast, Characters, Personajes), the places (Locations,
 * Environments, Escenarios), and the archive where options are kept (Archive, Archivo). Every other
 * section (storyboards, shots, voices, sound, documents) is shown as it is, with its entries that
 * are not proposals. In the art style, the characters, and the places an unmarked entry is a
 * proposal, since those sections are where options are proposed; elsewhere it is shown.
 *
 * **One character, one tile.** A character's sheet, portrait, expressions, costumes, and the
 * candidate looks it was chosen from are entries of their own, since a reference to a tag sends
 * that entry's newest file. They are gathered under the character ({@link EntryGroup}): an entry
 * joins the one its `variant_of` names, else the entry of the same section, or of the archive,
 * whose tag its own extends (`@mara-wet`, `@mara-look-b` under `@mara`), the longest such tag. The
 * same serves places (`@kitchen-night-b` under `@kitchen-night`). A group is part of the project
 * where its main entry is approved, or where that entry is unmarked and anything in the group is.
 *
 * **By section.** The stacked view lays the same reading out by section ({@link sectionBlocks}):
 * the art style's sections first, then the characters', the places', and the rest, each with what of
 * it the view shows, a section with nothing yet included.
 *
 * **Each picture once.** An entry made from another's file (`media_from`, which records
 * `picked_from`) holds a copy of it: the option it was made from is left out of the project's view
 * and of the proposals, and is still under its section's own tab.
 * @module
 */
import { assetStatus, type Asset, type AssetStatus, type Media } from '../lib/api';
import { isRecord } from '../lib/narrow';
import { entryCover, entrySound } from './kinds';

/** What a section is to the project's view, read from its name. */
export type SectionRole = 'style' | 'characters' | 'places' | 'archive' | 'other';

/** What an entry is to the project: its status, or none where it has none and none is read. */
export type Standing = AssetStatus | 'unmarked';

/** The words, without accents and in lowercase, a section's name is read by, for each part. */
const ROLE_WORDS: readonly (readonly [Exclude<SectionRole, 'other'>, readonly string[]])[] = [
  [
    'style',
    [
      'style', 'styles', 'look', 'looks', 'art direction', 'art style', 'direccion de arte', 'direccion artistica',
      'estilo', 'estilos', 'estilo visual', 'direction artistique', 'direzione artistica', 'direcao de arte', 'stil',
    ],
  ],
  [
    'characters',
    [
      'cast', 'character', 'characters', 'personaje', 'personajes', 'reparto', 'elenco', 'personnages', 'personaggi',
      'personagens', 'figuren', 'charaktere',
    ],
  ],
  [
    'places',
    [
      'location', 'locations', 'place', 'places', 'environment', 'environments', 'set', 'sets', 'escenario',
      'escenarios', 'locacion', 'locaciones', 'lugar', 'lugares', 'entorno', 'entornos', 'ambientes', 'decors',
      'lieux', 'luoghi', 'cenarios', 'orte', 'drehorte',
    ],
  ],
  ['archive', ['archive', 'archives', 'archivo', 'archivio', 'archiv', 'arquivo', 'proposals', 'options', 'opciones']],
];

/** The tags a film's chosen style is kept under, by the cinematic and the movie skills. */
const STYLE_TAGS: ReadonlySet<string> = new Set(['@style', '@look']);

/** The metadata fields that name the entry another was made from, whose picture it copies. */
const COPIED_FROM = ['picked_from', 'source'] as const;

/**
 * A section's name as its part is read: without accents, in lowercase, its spaces single.
 *
 * @param name The section's name.
 * @returns The name to look up.
 */
function plain(name: string): string {
  return name
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[\s_-]+/g, ' ')
    .trim();
}

/**
 * What a section is to the project's view, by its name.
 *
 * @param name The section's name, in any language the agent wrote it in.
 * @returns Its part, or `other` for a section shown as it is.
 */
export function sectionRole(name: string): SectionRole {
  const key = plain(name);
  return ROLE_WORDS.find(([, words]) => words.includes(key))?.[0] ?? 'other';
}

/**
 * Every tag an entry's metadata names, in any field and at any depth, in lowercase.
 *
 * @param value The metadata, or a value inside it.
 * @param into Where the tags are gathered.
 */
function namedTags(value: unknown, into: Set<string>): void {
  if (typeof value === 'string') {
    if (/^@[\w-]+$/.test(value.trim())) {
      into.add(value.trim().toLowerCase());
    }
  } else if (Array.isArray(value)) {
    for (const item of value) {
      namedTags(item, into);
    }
  } else if (isRecord(value)) {
    for (const item of Object.values(value)) {
      namedTags(item, into);
    }
  }
}

/**
 * The tags later work names: every tag in the metadata of an entry not rejected, other than its own.
 *
 * @param assets The library's entries.
 * @returns The tags in use, in lowercase.
 */
export function tagsInUse(assets: readonly Asset[]): ReadonlySet<string> {
  const used = new Set<string>();
  for (const asset of assets) {
    if (assetStatus(asset) === 'rejected') {
      continue;
    }
    const named = new Set<string>();
    namedTags(asset.metadata, named);
    named.delete(asset.tag ?? '');
    for (const tag of named) {
      used.add(tag);
    }
  }
  return used;
}

/**
 * What an entry is to the project: its status, else approved where it is the film's style entry or
 * later work names it, else unmarked.
 *
 * @param asset The entry.
 * @param inUse The tags later work names ({@link tagsInUse}).
 * @returns Its standing.
 */
export function standingOf(asset: Asset, inUse: ReadonlySet<string>): Standing {
  const status = assetStatus(asset);
  if (status !== null) {
    return status;
  }
  const tag = asset.tag ?? '';
  return STYLE_TAGS.has(tag) || inUse.has(tag) ? 'approved' : 'unmarked';
}

/** A character or a place: its main entry and the entries gathered under it. */
export interface EntryGroup {
  /** The main entry, whose name and tag the group goes by. */
  root: Asset;
  /** The entries gathered under it, oldest first: variants, other views, the options it was chosen from. */
  members: Asset[];
  /** The entry whose picture stands for the group. */
  cover: Asset;
  /** Whether the project is built from it. */
  standing: AssetStatus;
  /** How many files the group shows, its main entry's and its members' together. */
  files: number;
}

/** A section's entries as a view lists them. */
export interface SectionEntries {
  /** The section. */
  section: string;
  /** Its entries, as the panel draws them. */
  assets: Asset[];
  /** Its characters or places, where it is a section of them. */
  groups: EntryGroup[];
}

/** The project's view of its library. */
export interface ProjectView {
  /** The art style chosen: usually one entry. */
  style: Asset[];
  /** One group for each character the project is built from. */
  characters: EntryGroup[];
  /** One group for each place the project is built from. */
  places: EntryGroup[];
  /** Every other section, in the project's order, with its entries in use; one with none is left out. */
  sections: SectionEntries[];
  /** What was proposed and not chosen, and the archive, by section in the project's order. */
  proposals: SectionEntries[];
  /** How many entries the proposals hold, a group counted as one. */
  proposalCount: number;
}

/**
 * Whether an entry is listed as a sound, a row that plays, rather than a picture.
 *
 * @param asset The entry.
 * @returns Whether its newest file is a sound.
 */
function isSound(asset: Asset): boolean {
  return entrySound(asset) !== undefined;
}

/**
 * The tags the entries that copied another's picture name as where it came from.
 *
 * @param assets The entries that are shown.
 * @returns The tags of the entries copied.
 */
function copiedTags(assets: readonly Asset[]): ReadonlySet<string> {
  const copied = new Set<string>();
  for (const asset of assets) {
    for (const field of COPIED_FROM) {
      const from = asset.metadata?.[field];
      if (typeof from === 'string' && from.toLowerCase() !== asset.tag) {
        copied.add(from.toLowerCase());
      }
    }
  }
  return copied;
}

/**
 * Gathers the entries of the sections of one part into one group for each character or place.
 *
 * @param own The entries of the part's sections.
 * @param archive The archive's entries, which join a group by their tag.
 * @param everyone Every entry of the library, which join a group their `variant_of` names.
 * @param inUse The tags later work names.
 * @returns The groups, in the order of their main entries, and the archive's entries gathered.
 */
function gather(
  own: readonly Asset[],
  archive: readonly Asset[],
  everyone: readonly Asset[],
  inUse: ReadonlySet<string>,
): { groups: EntryGroup[]; taken: ReadonlySet<string> } {
  const tagged = new Map(everyone.flatMap((asset) => (asset.tag === null ? [] : [[asset.tag, asset] as const])));
  const variantOf = (asset: Asset): Asset | undefined => {
    const named = asset.metadata?.variant_of;
    const found = typeof named === 'string' ? tagged.get(named.toLowerCase()) : undefined;
    return found === asset ? undefined : found;
  };
  const pictures = own.filter((asset) => !isSound(asset));
  // A main entry: one whose tag extends no other tag of its part, and that names no entry it varies
  const extended = (asset: Asset, candidates: readonly Asset[]): Asset | undefined =>
    candidates
      .filter((other) => other !== asset && other.tag !== null && asset.tag?.startsWith(`${other.tag}-`) === true)
      .sort((one, two) => (two.tag?.length ?? 0) - (one.tag?.length ?? 0))[0];
  const roots = pictures.filter((asset) => variantOf(asset) === undefined && extended(asset, pictures) === undefined);
  const rootTags = new Set(roots.map((root) => root.tag));
  const membersOf = new Map<Asset, Asset[]>(roots.map((root) => [root, []]));
  const taken = new Set<string>();
  const join = (asset: Asset): void => {
    let root = variantOf(asset);
    while (root !== undefined && !rootTags.has(root.tag) && variantOf(root) !== undefined) {
      root = variantOf(root);
    }
    const into = (root !== undefined && membersOf.has(root) ? root : undefined) ?? extended(asset, roots);
    if (into !== undefined && into !== asset) {
      membersOf.get(into)?.push(asset);
      taken.add(asset.id);
    }
  };
  for (const asset of [...pictures.filter((entry) => !roots.includes(entry)), ...archive.filter((entry) => !isSound(entry))]) {
    join(asset);
  }
  for (const asset of everyone) {
    if (!taken.has(asset.id) && !roots.includes(asset) && !isSound(asset) && variantOf(asset) !== undefined) {
      join(asset);
    }
  }
  const groups = roots.map((root): EntryGroup => {
    const members = (membersOf.get(root) ?? []).sort((one, two) => one.created_at.localeCompare(two.created_at));
    const rootStanding = standingOf(root, inUse);
    const standings = members.map((member) => standingOf(member, inUse));
    const standing: AssetStatus =
      rootStanding !== 'unmarked' ? rootStanding : standings.includes('approved') ? 'approved' : 'proposed';
    const shownMembers = members.filter((_, at) => standings[at] === 'approved');
    const cover =
      [root, ...shownMembers, ...members].find(
        (asset) => entryCover(asset) !== undefined && (asset !== root || rootStanding !== 'rejected'),
      ) ?? root;
    const files = [root, ...members].reduce((sum, asset) => sum + asset.media.length, 0);
    return { root, members, cover, standing, files };
  });
  return { groups, taken };
}

/**
 * Reads a project's library into its view: the style, the characters, the places, the other
 * sections, and the proposals. Every entry is either in the view, in a group, or among the
 * proposals, except an option a shown entry copied, which is under its section's own tab alone.
 *
 * @param sections The project's sections, in order.
 * @param assets Its entries.
 * @returns The view.
 */
export function projectView(sections: readonly string[], assets: readonly Asset[]): ProjectView {
  const inUse = tagsInUse(assets);
  const known = new Set(sections);
  const ordered = [...sections, ...new Set(assets.map((asset) => asset.section).filter((section) => !known.has(section)))];
  const roleOf = new Map(ordered.map((section) => [section, sectionRole(section)]));
  const inRole = (role: SectionRole): Asset[] => assets.filter((asset) => roleOf.get(asset.section) === role);
  const archive = inRole('archive');
  const characters = gather(inRole('characters'), archive, assets, inUse);
  const places = gather(inRole('places'), archive, assets, inUse);
  const grouped = new Set([
    ...characters.taken,
    ...places.taken,
    ...characters.groups.map((group) => group.root.id),
    ...places.groups.map((group) => group.root.id),
  ]);

  const styleCandidates = assets.filter(
    (asset) =>
      !grouped.has(asset.id) &&
      !isSound(asset) &&
      (roleOf.get(asset.section) === 'style' || STYLE_TAGS.has(asset.tag ?? '')),
  );
  const styleShown = styleCandidates.filter((asset) => standingOf(asset, inUse) === 'approved');
  const otherShown = assets.filter((asset) => {
    const standing = standingOf(asset, inUse);
    const role = roleOf.get(asset.section) ?? 'other';
    const roleSound = role !== 'archive' && role !== 'other' && isSound(asset) && !STYLE_TAGS.has(asset.tag ?? '');
    return (role === 'other' || roleSound) && !grouped.has(asset.id) && (standing === 'approved' || standing === 'unmarked');
  });
  const shownGroups = [...characters.groups, ...places.groups].filter((group) => group.standing === 'approved');
  // An option is left out where a shown entry of its own part copied it, and out of the proposals
  // where any shown entry did: a place made from the style's picture is no copy of the style
  const styleCopied = copiedTags(styleShown);
  const style = styleShown.filter((asset) => !styleCopied.has(asset.tag ?? ''));
  const copied = copiedTags([...style, ...otherShown, ...shownGroups.map((group) => group.root)]);

  const placed = new Set([...style, ...otherShown].map((asset) => asset.id));
  const proposedGroups = [...characters.groups, ...places.groups].filter((group) => group.standing !== 'approved');
  const proposed = assets.filter(
    (asset) => !placed.has(asset.id) && !grouped.has(asset.id) && !copied.has(asset.tag ?? '') && !styleShown.includes(asset),
  );
  const proposals = ordered
    .map((section) => ({
      section,
      assets: proposed.filter((asset) => asset.section === section),
      groups: proposedGroups.filter((group) => group.root.section === section),
    }))
    .filter((entries) => entries.assets.length + entries.groups.length > 0);
  const otherSections = ordered
    .map((section) => ({ section, assets: otherShown.filter((asset) => asset.section === section), groups: [] }))
    .filter((entries) => entries.assets.length > 0);
  return {
    style,
    characters: characters.groups.filter((group) => group.standing === 'approved'),
    places: places.groups.filter((group) => group.standing === 'approved'),
    sections: otherSections,
    proposals,
    proposalCount: proposals.reduce((sum, entries) => sum + entries.assets.length + entries.groups.length, 0),
  };
}

/** One section of the library as the stacked view shows it: what of it the project is built from. */
export interface SectionBlock extends SectionEntries {
  /** What the section is to the view, which gives its tiles their shape. */
  role: SectionRole;
}

/** The order the parts of the stacked view come in: the art style, the characters, the places, the rest. */
const BLOCK_ORDER: Readonly<Record<SectionRole, number>> = { style: 0, characters: 1, places: 2, other: 3, archive: 3 };

/**
 * The project's view of its library laid out by section, for the stacked view: every section, the
 * art style's first, then the characters', the places', and the others' in the project's order,
 * each with the entries and the characters or places of it the view shows, each once.
 *
 * A section with nothing shown yet is still a block, where more is added; the archive is one only
 * where the view shows something of it, since it keeps options, which are among the proposals.
 *
 * @param sections The project's sections, in order.
 * @param view The project's view ({@link projectView}).
 * @returns The blocks, in order.
 */
export function sectionBlocks(sections: readonly string[], view: ProjectView): SectionBlock[] {
  const shown = [...new Set([...view.style, ...view.sections.flatMap((entries) => entries.assets)])];
  const groups = [...view.characters, ...view.places];
  const known = new Set(sections);
  const extra = [...shown.map((asset) => asset.section), ...groups.map((group) => group.root.section)].filter(
    (section) => !known.has(section),
  );
  return [...sections, ...new Set(extra)]
    .map((section) => ({
      section,
      role: sectionRole(section),
      assets: shown.filter((asset) => asset.section === section),
      groups: groups.filter((group) => group.root.section === section),
    }))
    .filter((block) => block.role !== 'archive' || block.assets.length + block.groups.length > 0)
    .map((block, at) => ({ block, at }))
    .sort((one, two) => BLOCK_ORDER[one.block.role] - BLOCK_ORDER[two.block.role] || one.at - two.at)
    .map(({ block }) => block);
}

/** One file of a group, with the entry it belongs to. */
export interface GroupFile {
  /** The entry. */
  asset: Asset;
  /** The file. */
  media: Media;
}

/** A shelf of a group's dialog: what its files are of the character or the place. */
export interface GroupShelf {
  /** What they are, such as Sheet or Expressions. */
  label: string;
  /** The files, each with its entry. */
  files: GroupFile[];
}

/** The shelves a group's files are laid out on, in the order a person reads them. */
const SHELVES = ['Sheet', 'Plates', 'Portrait', 'Expressions', 'Looks', 'Costumes', 'Variants', 'References', 'Other options'];

/** The words a `view` is written in, by the shelf it names. */
const VIEW_SHELVES: Readonly<Record<string, string>> = {
  sheet: 'Sheet',
  turnaround: 'Sheet',
  plate: 'Plates',
  portrait: 'Portrait',
  face: 'Portrait',
  expression: 'Expressions',
  expressions: 'Expressions',
  look: 'Looks',
  costume: 'Costumes',
  wardrobe: 'Costumes',
  variant: 'Variants',
  reference: 'References',
  references: 'References',
};

/**
 * The shelf an entry of a group is laid out on: the `view` its metadata names, else what its
 * standing and its tag say.
 *
 * @param asset The entry.
 * @param group The group.
 * @param inUse The tags later work names.
 * @param places Whether the group is a place.
 * @returns The shelf's label.
 */
function shelfOf(asset: Asset, group: EntryGroup, inUse: ReadonlySet<string>, places: boolean): string {
  const view = asset.metadata?.view;
  if (typeof view === 'string' && view.trim() !== '') {
    const word = plain(view);
    return VIEW_SHELVES[word] ?? `${word.charAt(0).toUpperCase()}${word.slice(1)}`;
  }
  if (asset === group.root) {
    return places ? 'Plates' : 'Sheet';
  }
  const standing = standingOf(asset, inUse);
  if (standing === 'rejected' || (standing === 'proposed' && group.standing === 'approved')) {
    return 'Other options';
  }
  const words = (asset.tag ?? '').split('-');
  return words.includes('face') || words.includes('portrait')
    ? 'Portrait'
    : words.includes('look')
      ? 'Looks'
      : places
        ? 'Plates'
        : 'Variants';
}

/**
 * Lays a group's files out on shelves by what they are (its sheet, portrait, expressions, looks,
 * costumes, references, and the options not chosen), leaving out an option its main entry copied.
 *
 * @param group The character or the place.
 * @param assets Every entry of the library, for what later work names.
 * @param places Whether the group is a place, whose main entry's pictures are its plates.
 * @returns The shelves that hold a file, in reading order, any shelf the entries name themselves after.
 */
export function groupShelves(group: EntryGroup, assets: readonly Asset[], places: boolean): GroupShelf[] {
  const inUse = tagsInUse(assets);
  const copied = copiedTags([group.root]);
  const shelves = new Map<string, GroupFile[]>();
  for (const asset of [group.root, ...group.members]) {
    if (copied.has(asset.tag ?? '')) {
      continue;
    }
    const label = shelfOf(asset, group, inUse, places);
    shelves.set(label, [...(shelves.get(label) ?? []), ...asset.media.map((media) => ({ asset, media }))]);
  }
  const rank = (label: string): number => {
    const at = SHELVES.indexOf(label);
    return at === -1 ? SHELVES.length - 1.5 : at;
  };
  return [...shelves.entries()]
    .filter(([, files]) => files.length > 0)
    .sort(([one], [two]) => rank(one) - rank(two))
    .map(([label, files]) => ({ label, files }));
}
