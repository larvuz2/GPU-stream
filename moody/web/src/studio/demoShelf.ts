/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The ready-made shelf of the demo's `catalog` scene: two dozen pieces in three packs, each drawn
 * here in a few flat shapes as an SVG picture, so the demo ships no model or picture of anyone
 * else's.
 *
 * The pieces stand in for the models the real shelf holds: they have names, packs, and tags to
 * search, and pictures in the shelf's square, but no file behind them ({@link DEMO_SHELF_FILES}
 * is an address that resolves nowhere, which nothing in the page follows). The search reads as
 * the control plane's does: every word of the query must start a word of the piece's name, tags,
 * or pack name, and an empty query lists the shelf by pack, then name.
 *
 * The scene opens on a new Three.js game with an empty library ({@link shelfProject}), the person
 * the shelf is for: someone with nothing made yet, who starts from what they see.
 * @module
 */
import type { Project, ReadyMadeItem, ReadyMadePack, ReadyMadePage, ReadyMadeQuery } from '../lib/api';

/** Where the demo's pieces' files would be, an address of the reserved `.invalid` domain. */
const DEMO_SHELF_FILES = 'https://shelf.moody.invalid';

/** The demo's source of every pack. */
const DEMO_SOURCE = 'moody-demo';

/** How many pieces a page answers where the query asks for no number. */
const DEFAULT_LIMIT = 30;

/** A pack of the demo, before its count is known. */
interface DemoPack {
  /** The pack's identifier. */
  id: string;
  /** Its name. */
  name: string;
  /** The word for what it holds. */
  theme: string;
}

/** A piece of the demo: its name, its pack, the words it is found by, and its drawing. */
interface DemoPiece {
  /** The pack it belongs to. */
  pack: DemoPack;
  /** Its name. */
  name: string;
  /** Words it is found by beyond its name and its pack's theme. */
  tags: string[];
  /** The drawing's SVG elements, on a 96-unit square. */
  drawing: string;
}

const FOREST: DemoPack = { id: `${DEMO_SOURCE}/forest`, name: 'Forest', theme: 'nature' };
const VILLAGE: DemoPack = { id: `${DEMO_SOURCE}/village`, name: 'Village', theme: 'town' };
const DUNGEON: DemoPack = { id: `${DEMO_SOURCE}/dungeon`, name: 'Dungeon', theme: 'fantasy' };

/** The soft shadow every piece stands on. */
const SHADOW = '<ellipse cx="48" cy="82" rx="28" ry="6" fill="#000" opacity=".28"/>';

/**
 * Draws a block seen a little from above and to the right: its front, its right side, and its top.
 *
 * @param x The left edge of its front.
 * @param base The bottom of its front.
 * @param width The front's width.
 * @param height The front's height.
 * @param depth How far its side runs back, drawn up and to the right.
 * @param colors Its top, front, and side colors.
 * @returns The SVG elements.
 */
function block(
  x: number,
  base: number,
  width: number,
  height: number,
  depth: number,
  colors: readonly [string, string, string],
): string {
  const [top, front, side] = colors;
  const up = base - height;
  const back = depth / 2;
  return [
    `<polygon points="${x},${up} ${x + depth},${up - back} ${x + width + depth},${up - back} ${x + width},${up}" fill="${top}"/>`,
    `<rect x="${x}" y="${up}" width="${width}" height="${height}" fill="${front}"/>`,
    `<polygon points="${x + width},${up} ${x + width + depth},${up - back} ${x + width + depth},${base - back} ${x + width},${base}" fill="${side}"/>`,
  ].join('');
}

/**
 * Draws a cone in two halves, lit from the left.
 *
 * @param cx Its middle.
 * @param tip The height of its point.
 * @param base The height of its base.
 * @param half Half its base's width.
 * @param light The lit half's color.
 * @param dark The shaded half's color.
 * @returns The SVG elements.
 */
function cone(cx: number, tip: number, base: number, half: number, light: string, dark: string): string {
  return (
    `<polygon points="${cx},${tip} ${cx},${base} ${cx - half},${base}" fill="${light}"/>` +
    `<polygon points="${cx},${tip} ${cx + half},${base} ${cx},${base}" fill="${dark}"/>`
  );
}

/**
 * Draws an upright cylinder: its side, shaded at the right, and its top.
 *
 * @param cx Its middle.
 * @param top The height of the middle of its top.
 * @param base The height of the middle of its bottom.
 * @param half Half its width.
 * @param colors Its top, side, and shade colors.
 * @returns The SVG elements.
 */
function cylinder(
  cx: number,
  top: number,
  base: number,
  half: number,
  colors: readonly [string, string, string],
): string {
  const [cap, side, shade] = colors;
  const ry = half / 3;
  return [
    `<path d="M${cx - half},${top} V${base} A${half},${ry} 0 0 0 ${cx + half},${base} V${top} Z" fill="${side}"/>`,
    `<path d="M${cx + half * 0.35},${top + ry * 0.9} V${base + ry * 0.9} A${half},${ry} 0 0 0 ${cx + half},${base} V${top} Z" fill="${shade}"/>`,
    `<ellipse cx="${cx}" cy="${top}" rx="${half}" ry="${ry}" fill="${cap}"/>`,
  ].join('');
}

/** The demo's pieces, each pack's in the order the shelf lists them. */
const PIECES: readonly DemoPiece[] = [
  {
    pack: FOREST,
    name: 'Pine tree',
    tags: ['tree', 'evergreen', 'plant'],
    drawing:
      '<rect x="44" y="64" width="8" height="18" fill="#7a5230"/>' +
      cone(48, 40, 70, 24, '#4fae6e', '#2f7a4a') +
      cone(48, 26, 54, 19, '#5cbf7b', '#378a55') +
      cone(48, 12, 38, 13, '#6fd08d', '#41995f'),
  },
  {
    pack: FOREST,
    name: 'Round tree',
    tags: ['tree', 'oak', 'plant'],
    drawing:
      '<rect x="44" y="56" width="8" height="26" fill="#7a5230"/>' +
      '<circle cx="48" cy="40" r="22" fill="#3f9a5c"/><circle cx="40" cy="34" r="14" fill="#5cbf7b"/>' +
      '<circle cx="58" cy="46" r="11" fill="#2f7a4a"/>',
  },
  {
    pack: FOREST,
    name: 'Bush',
    tags: ['shrub', 'plant', 'hedge'],
    drawing:
      '<circle cx="34" cy="66" r="14" fill="#3f9a5c"/><circle cx="62" cy="66" r="14" fill="#2f7a4a"/>' +
      '<circle cx="48" cy="58" r="17" fill="#5cbf7b"/><circle cx="42" cy="54" r="7" fill="#7dd69a"/>',
  },
  {
    pack: FOREST,
    name: 'Rock',
    tags: ['stone', 'boulder'],
    drawing:
      '<polygon points="22,80 28,56 46,44 66,50 76,72 70,82" fill="#8d8a86"/>' +
      '<polygon points="46,44 66,50 76,72 54,66" fill="#6f6c68"/>' +
      '<polygon points="28,56 46,44 54,66 34,70" fill="#a8a5a0"/>',
  },
  {
    pack: FOREST,
    name: 'Mossy rock',
    tags: ['stone', 'boulder', 'moss'],
    drawing:
      '<polygon points="20,80 26,60 44,48 68,52 78,74 70,82" fill="#7f7c78"/>' +
      '<polygon points="44,48 68,52 78,74 56,68" fill="#66635f"/>' +
      '<path d="M26,60 L44,48 68,52 72,60 C60,58 46,62 34,64 Z" fill="#6cbf6a"/>',
  },
  {
    pack: FOREST,
    name: 'Mushroom',
    tags: ['fungus', 'toadstool', 'plant'],
    drawing:
      '<rect x="41" y="50" width="14" height="30" rx="5" fill="#efe6d2"/>' +
      '<rect x="49" y="50" width="6" height="30" rx="3" fill="#d6cbb3"/>' +
      '<path d="M18,54 C18,30 78,30 78,54 Z" fill="#e0533d"/>' +
      '<circle cx="36" cy="42" r="4" fill="#fff"/><circle cx="54" cy="38" r="3" fill="#fff"/><circle cx="64" cy="47" r="3.5" fill="#fff"/>',
  },
  {
    pack: FOREST,
    name: 'Tree stump',
    tags: ['tree', 'wood', 'stump'],
    drawing:
      cylinder(48, 56, 78, 18, ['#d9b27a', '#8a5a33', '#6e4526']) +
      '<ellipse cx="48" cy="56" rx="11" ry="3.6" fill="none" stroke="#b88c55" stroke-width="1.5"/>' +
      '<ellipse cx="48" cy="56" rx="5" ry="1.6" fill="none" stroke="#b88c55" stroke-width="1.5"/>',
  },
  {
    pack: FOREST,
    name: 'Log',
    tags: ['wood', 'timber', 'tree'],
    drawing:
      '<rect x="18" y="58" width="52" height="20" rx="3" fill="#8a5a33"/>' +
      '<rect x="18" y="70" width="52" height="8" rx="3" fill="#6e4526"/>' +
      '<ellipse cx="70" cy="68" rx="7" ry="10" fill="#d9b27a"/>' +
      '<ellipse cx="70" cy="68" rx="3" ry="5" fill="none" stroke="#b88c55" stroke-width="1.5"/>',
  },
  {
    pack: FOREST,
    name: 'Flowers',
    tags: ['flower', 'plant', 'garden'],
    drawing:
      '<path d="M34,80 V52 M48,80 V44 M62,80 V56" stroke="#3f9a5c" stroke-width="3"/>' +
      '<circle cx="34" cy="50" r="7" fill="#f2c14e"/><circle cx="48" cy="42" r="8" fill="#f07878"/>' +
      '<circle cx="62" cy="54" r="7" fill="#c6c0f5"/>' +
      '<circle cx="34" cy="50" r="2.5" fill="#fff6d8"/><circle cx="48" cy="42" r="3" fill="#fff6d8"/><circle cx="62" cy="54" r="2.5" fill="#fff6d8"/>',
  },
  {
    pack: VILLAGE,
    name: 'Cottage',
    tags: ['house', 'home', 'building'],
    drawing:
      block(20, 82, 40, 26, 20, ['#e8dcc4', '#efe3c9', '#cdbf9f']) +
      '<polygon points="16,58 40,34 64,58" fill="#c0573e"/>' +
      '<polygon points="40,34 60,24 84,48 64,58" fill="#9c4230"/>' +
      '<rect x="34" y="66" width="12" height="16" fill="#7a5230"/>' +
      '<rect x="66" y="56" width="8" height="8" fill="#83b9f4" transform="skewY(-26.5) translate(0,33)"/>',
  },
  {
    pack: VILLAGE,
    name: 'Tower',
    tags: ['castle', 'building', 'stone'],
    drawing:
      cylinder(48, 36, 78, 16, ['#bdb8ae', '#a09b91', '#86817a']) +
      cone(48, 8, 36, 20, '#5b8cff', '#3f6ad6') +
      '<rect x="44" y="48" width="7" height="11" rx="3.5" fill="#3a3a3a"/>',
  },
  {
    pack: VILLAGE,
    name: 'Well',
    tags: ['water', 'stone', 'village'],
    drawing:
      cylinder(48, 62, 76, 20, ['#4b78a8', '#a09b91', '#86817a']) +
      '<rect x="28" y="30" width="4" height="34" fill="#7a5230"/><rect x="64" y="30" width="4" height="34" fill="#7a5230"/>' +
      '<polygon points="22,34 48,16 74,34" fill="#c0573e"/>' +
      '<path d="M48,34 V50" stroke="#555" stroke-width="1.5"/><rect x="44" y="50" width="8" height="7" fill="#8a5a33"/>',
  },
  {
    pack: VILLAGE,
    name: 'Fence',
    tags: ['wood', 'border', 'garden'],
    drawing:
      '<rect x="16" y="56" width="64" height="5" fill="#b0824f"/><rect x="16" y="68" width="64" height="5" fill="#b0824f"/>' +
      '<polygon points="20,82 20,48 25,43 30,48 30,82" fill="#d2a46a"/>' +
      '<polygon points="43,82 43,48 48,43 53,48 53,82" fill="#d2a46a"/>' +
      '<polygon points="66,82 66,48 71,43 76,48 76,82" fill="#d2a46a"/>',
  },
  {
    pack: VILLAGE,
    name: 'Lamp post',
    tags: ['light', 'street', 'lantern'],
    drawing:
      '<circle cx="48" cy="26" r="16" fill="#f2c14e" opacity=".18"/>' +
      '<rect x="45" y="34" width="6" height="46" fill="#3c3c44"/><rect x="40" y="78" width="16" height="4" fill="#3c3c44"/>' +
      '<polygon points="38,22 58,22 54,36 42,36" fill="#ffe9a3"/><rect x="36" y="18" width="24" height="5" fill="#3c3c44"/>',
  },
  {
    pack: VILLAGE,
    name: 'Bench',
    tags: ['seat', 'park', 'wood'],
    drawing:
      block(18, 66, 56, 5, 10, ['#d2a46a', '#b0824f', '#8a5a33']) +
      '<rect x="22" y="40" width="56" height="12" rx="2" fill="#b0824f" transform="translate(4,-2)"/>' +
      '<rect x="22" y="66" width="4" height="16" fill="#3c3c44"/><rect x="66" y="66" width="4" height="16" fill="#3c3c44"/>',
  },
  {
    pack: VILLAGE,
    name: 'Market stall',
    tags: ['shop', 'market', 'stand'],
    drawing:
      block(18, 82, 50, 18, 14, ['#d2a46a', '#b0824f', '#8a5a33']) +
      '<rect x="20" y="34" width="4" height="30" fill="#7a5230"/><rect x="62" y="34" width="4" height="30" fill="#7a5230"/>' +
      '<path d="M14,34 H70 L74,44 H18 Z" fill="#f2f0e8"/>' +
      '<path d="M24,34 H32 L36,44 H28 Z M42,34 H50 L54,44 H46 Z M60,34 H68 L72,44 H64 Z" fill="#e0533d"/>' +
      '<circle cx="30" cy="60" r="4" fill="#f07878"/><circle cx="40" cy="60" r="4" fill="#f2c14e"/><circle cx="50" cy="60" r="4" fill="#6dd6a0"/>',
  },
  {
    pack: VILLAGE,
    name: 'Cart',
    tags: ['wagon', 'wheel', 'wood'],
    drawing:
      block(20, 68, 48, 16, 12, ['#7a5230', '#b0824f', '#8a5a33']) +
      '<path d="M68,60 L86,52" stroke="#7a5230" stroke-width="3"/>' +
      '<circle cx="32" cy="72" r="10" fill="#3c3c44"/><circle cx="32" cy="72" r="4" fill="#8a8a8a"/>' +
      '<circle cx="60" cy="72" r="10" fill="#3c3c44"/><circle cx="60" cy="72" r="4" fill="#8a8a8a"/>',
  },
  {
    pack: VILLAGE,
    name: 'Signpost',
    tags: ['sign', 'direction', 'wood'],
    drawing:
      '<rect x="45" y="22" width="6" height="60" fill="#7a5230"/>' +
      '<polygon points="26,26 64,26 72,32 64,38 26,38" fill="#d2a46a"/>' +
      '<polygon points="70,44 32,44 24,50 32,56 70,56" fill="#b0824f"/>',
  },
  {
    pack: DUNGEON,
    name: 'Treasure chest',
    tags: ['chest', 'gold', 'loot'],
    drawing:
      block(20, 82, 46, 22, 14, ['#8a5a33', '#b0824f', '#7a5230']) +
      '<path d="M20,60 C20,44 66,44 66,60 Z" fill="#c08a52"/><path d="M66,60 C66,44 72,40 80,46 L80,53 Z" fill="#8a5a33"/>' +
      '<rect x="20" y="58" width="46" height="4" fill="#f2c14e"/><rect x="39" y="58" width="8" height="12" fill="#f2c14e"/>',
  },
  {
    pack: DUNGEON,
    name: 'Barrel',
    tags: ['container', 'wood', 'storage'],
    drawing:
      cylinder(48, 34, 78, 18, ['#c08a52', '#a06a3a', '#7a5230']) +
      '<path d="M30,44 A18,6 0 0 0 66,44 M30,68 A18,6 0 0 0 66,68" stroke="#4a4a50" stroke-width="3" fill="none"/>',
  },
  {
    pack: DUNGEON,
    name: 'Crate',
    tags: ['box', 'container', 'wood', 'storage'],
    drawing:
      block(22, 82, 40, 36, 16, ['#d2a46a', '#c08a52', '#9c6c3c']) +
      '<path d="M24,48 L60,80 M60,48 L24,80" stroke="#8a5a33" stroke-width="3"/>' +
      '<rect x="22" y="46" width="40" height="36" fill="none" stroke="#8a5a33" stroke-width="3"/>',
  },
  {
    pack: DUNGEON,
    name: 'Torch',
    tags: ['fire', 'light', 'flame'],
    drawing:
      '<circle cx="48" cy="30" r="20" fill="#f2c14e" opacity=".16"/>' +
      '<polygon points="44,44 52,44 50,82 46,82" fill="#7a5230"/><rect x="42" y="42" width="12" height="5" fill="#4a4a50"/>' +
      '<path d="M48,14 C58,26 58,36 48,42 C38,36 38,26 48,14 Z" fill="#f08a3c"/>' +
      '<path d="M48,24 C53,31 53,36 48,40 C43,36 43,31 48,24 Z" fill="#ffe9a3"/>',
  },
  {
    pack: DUNGEON,
    name: 'Pillar',
    tags: ['column', 'stone', 'ruin'],
    drawing:
      block(32, 82, 28, 6, 10, ['#c9c4ba', '#b0aba1', '#8f8a81']) +
      cylinder(46, 26, 74, 11, ['#d6d1c7', '#bdb8ae', '#9e998f']) +
      block(32, 28, 28, 6, 10, ['#d6d1c7', '#b0aba1', '#8f8a81']),
  },
  {
    pack: DUNGEON,
    name: 'Door',
    tags: ['gate', 'wood', 'entrance'],
    drawing:
      block(18, 82, 56, 56, 10, ['#8f8a81', '#a09b91', '#86817a']) +
      '<path d="M32,82 V46 C32,34 60,34 60,46 V82 Z" fill="#7a5230"/>' +
      '<path d="M41,38 V82 M51,38 V82" stroke="#5e3d22" stroke-width="2"/><circle cx="55" cy="62" r="2.5" fill="#f2c14e"/>',
  },
  {
    pack: DUNGEON,
    name: 'Potion',
    tags: ['bottle', 'magic', 'flask'],
    drawing:
      '<rect x="43" y="22" width="10" height="16" fill="#d6e7ef" opacity=".85"/><rect x="41" y="18" width="14" height="6" rx="2" fill="#8a5a33"/>' +
      '<circle cx="48" cy="60" r="20" fill="#d6e7ef" opacity=".85"/>' +
      '<path d="M29,64 A20,20 0 0 0 67,64 Z" fill="#9b6dff"/><circle cx="40" cy="52" r="4" fill="#fff" opacity=".7"/>',
  },
  {
    pack: DUNGEON,
    name: 'Gold pile',
    tags: ['coins', 'gold', 'treasure', 'loot'],
    drawing:
      '<path d="M18,80 C24,54 72,54 78,80 Z" fill="#e0a92e"/><path d="M48,58 C62,60 72,68 78,80 H48 Z" fill="#c48e1f"/>' +
      '<ellipse cx="38" cy="64" rx="6" ry="2.5" fill="#ffe08a"/><ellipse cx="56" cy="68" rx="6" ry="2.5" fill="#ffe08a"/>' +
      '<ellipse cx="46" cy="56" rx="6" ry="2.5" fill="#ffe08a"/>',
  },
];

/**
 * The address of a drawing as an SVG picture.
 *
 * @param drawing The drawing's elements.
 * @returns A `data:` address of the picture.
 */
function picture(drawing: string): string {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96">${SHADOW}${drawing}</svg>`;
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
}

/**
 * The last segment of a piece's identifier: its name, lowercase and joined by dashes.
 *
 * @param name The piece's name.
 * @returns The segment.
 */
function slug(name: string): string {
  return name.toLowerCase().replaceAll(/[^a-z0-9]+/g, '-');
}

/** The demo's pieces as the shelf answers them, by pack, then name. */
const ITEMS: readonly ReadyMadeItem[] = PIECES.map((piece) => ({
  id: `${piece.pack.id}/${slug(piece.name)}`,
  kind: 'model',
  name: piece.name,
  pack: piece.pack.id,
  pack_name: piece.pack.name,
  source: DEMO_SOURCE,
  tags: [...new Set([piece.pack.theme, ...piece.tags, ...piece.name.toLowerCase().split(' ')])],
  thumb: picture(piece.drawing),
  file: `${DEMO_SHELF_FILES}/${piece.pack.id}/${slug(piece.name)}.glb`,
  triangles: 600,
  size: [1, 1, 1],
})).sort((one, other) => one.pack_name.localeCompare(other.pack_name) || one.name.localeCompare(other.name));

/** The demo's packs, with how many pieces each holds. */
const PACKS: readonly ReadyMadePack[] = [FOREST, VILLAGE, DUNGEON]
  .map((pack) => ({
    id: pack.id,
    name: pack.name,
    source: DEMO_SOURCE,
    theme: pack.theme,
    count: ITEMS.filter((item) => item.pack === pack.id).length,
  }))
  .sort((one, other) => one.name.localeCompare(other.name));

/**
 * Whether a piece answers a query's words: each must start a word of its name, tags, or pack name.
 *
 * @param item The piece.
 * @param words The query's words, lowercase.
 * @returns `true` where every word does.
 */
function matches(item: ReadyMadeItem, words: readonly string[]): boolean {
  const own = [...item.name.toLowerCase().split(/\s+/), ...item.tags, ...item.pack_name.toLowerCase().split(/\s+/)];
  return words.every((word) => own.some((candidate) => candidate.startsWith(word)));
}

/**
 * Reads a page of the demo's shelf, as the control plane's route answers one.
 *
 * @param query What to search for, and which page.
 * @returns The page.
 */
export function demoShelfPage(query: ReadyMadeQuery): ReadyMadePage {
  const words = (query.q ?? '').toLowerCase().split(/\s+/).filter((word) => word !== '');
  const found = ITEMS.filter(
    (item) =>
      (query.pack === undefined || item.pack === query.pack) &&
      (query.kind === undefined || item.kind === query.kind) &&
      matches(item, words),
  );
  const offset = query.offset ?? 0;
  return {
    items: found.slice(offset, offset + (query.limit ?? DEFAULT_LIMIT)),
    total: found.length,
    packs: [...PACKS],
  };
}

/**
 * Finds a piece of the demo's shelf.
 *
 * @param id The piece's identifier.
 * @returns The piece, or `undefined` for one the shelf lacks.
 */
export function demoShelfItem(id: string): ReadyMadeItem | undefined {
  return ITEMS.find((item) => item.id === id);
}

/** What the demo's shelf answers in every scene but `catalog`: nothing published yet. */
export const EMPTY_SHELF: ReadyMadePage = { items: [], total: 0, packs: [] };

/** The project the `catalog` scene opens on. */
export const SHELF_PROJECT = 'demo-shelf';

/**
 * The project of the `catalog` scene: a Three.js game made a moment before the page opens, with
 * nothing in its library yet.
 *
 * @param now The time the demo opens at.
 * @returns The project.
 */
export function shelfProject(now: number): Project {
  const time = new Date(now).toISOString();
  return {
    id: SHELF_PROJECT,
    name: 'Meadow run',
    discipline: 'games',
    format: 'Three.js game',
    pinned: false,
    created_at: time,
    updated_at: time,
    github_repo: null,
    github_repos: [],
    library_sections: ['Props'],
    plan: [],
    permissions: {},
  };
}
