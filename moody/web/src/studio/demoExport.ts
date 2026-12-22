/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's `export` and `exports` scenes: the film with a last turn in which the person asked
 * for files to take away, and the agent exported them from the engine and kept them in the
 * library (`library_keep`), ending on a line that says what is in them.
 *
 * `export` keeps one archive the person asked for, and before it an archive and a document the
 * agent kept on its own, which show the card and the quiet lines side by side. `exports` keeps
 * three files, all asked for, and `exports-many` six, which the conversation lists in one card
 * rather than a card each. The files are the page's own (`data:`
 * addresses), so a download saves them with no control plane, and their sizes are the ones the
 * library would have recorded for the full exports.
 * @module
 */
import type { Asset, Media } from '../lib/api';
import { asset, SECOND, type Scheduled } from './demoKit';

/** An empty zip archive: its end record alone, which every unzip opens as an archive of nothing. */
const EMPTY_ZIP = 'data:application/zip;base64,UEsFBgAAAAAAAAAAAAAAAAAAAAAAAA==';

/**
 * A file the turn keeps, as the library records it.
 *
 * @param name Its name.
 * @param size Its size in bytes.
 * @param text Its words, for a file read as text; an archive is an empty one.
 * @returns The file.
 */
function file(name: string, size: number, text?: string): Media {
  return {
    kind: 'file',
    url: text === undefined ? EMPTY_ZIP : `data:text/plain;charset=utf-8,${encodeURIComponent(text)}`,
    name,
    size,
  };
}

/** A file a scene keeps, with the entry it goes in. */
interface KeptFile {
  /** The entry's tag. */
  tag: string;
  /** The entry's name. */
  name: string;
  /** What the entry says of it. */
  description: string;
  /** The file. */
  media: Media;
}

/** Each file the scenes keep, in the order the agent keeps them. */
const KEPT: readonly KeptFile[] = [
  {
    tag: '@storyboards',
    name: 'Storyboards',
    description: 'The twelve boards of the cold open as PNG files, in shot order.',
    media: file('storyboards.zip', 12_400_000),
  },
  {
    tag: '@shot-list',
    name: 'Shot list',
    description: 'Every shot of the cold open with its length, lens, and the board it follows.',
    media: file('shot-list.csv', 4_200, 'shot,seconds,lens,board\n1,4,24mm,1\n2,3,50mm,2\n'),
  },
  {
    tag: '@cold-open-script',
    name: 'Cold open script',
    description: 'The cold open as written, with every line Pip says.',
    media: file('cold-open.fountain', 9_800, 'INT. WORKSHOP - NIGHT\n\nThe lights die. PIP looks up.\n'),
  },
  {
    tag: '@boards-full-size',
    name: 'Boards at full size',
    description: 'The same twelve boards at 4K, for print.',
    media: file('boards-4k.zip', 86_000_000),
  },
  {
    tag: '@cue-sheet',
    name: 'Cue sheet',
    description: 'Where each sound starts and ends.',
    media: file('cue-sheet.txt', 1_900, 'Cue 1, 0:00 to 0:04: the hum dies.\n'),
  },
  {
    tag: '@palette',
    name: 'Palette',
    description: 'The dusk palette as swatches.',
    media: file('dusk-palette.ase', 2_300, 'dusk palette'),
  },
];

/** What a turn keeps, by whether the person asked for it; each in the order it is kept. */
interface Exported<T> {
  /** What the agent kept on its own, before the rest. */
  aside: readonly T[];
  /** What the person asked for. */
  asked: readonly T[];
}

/** The scenes this module plays, by name, and the files each keeps. */
const EXPORT_SCENES: Readonly<Record<string, Exported<KeptFile>>> = {
  export: { aside: KEPT.slice(3, 5), asked: KEPT.slice(0, 1) },
  exports: { aside: [], asked: KEPT.slice(0, 3) },
  'exports-many': { aside: [], asked: KEPT },
};

/**
 * The library entries a scene's turn keeps.
 *
 * @param scene The scene, or `null` for none.
 * @param at When they were kept.
 * @returns The entries; none for a scene this module does not play.
 */
export function exportedAssets(scene: string | null, at: number): Exported<Asset> {
  const files = scene === null ? undefined : EXPORT_SCENES[scene];
  const entryOf = (kept: KeptFile): Asset =>
    asset(
      {
        id: `demo-export-${kept.tag.slice(1)}`,
        section: 'Exports',
        name: kept.name,
        tag: kept.tag,
        description: kept.description,
        media: [kept.media],
      },
      at,
    );
  return { aside: files?.aside.map(entryOf) ?? [], asked: files?.asked.map(entryOf) ?? [] };
}

/**
 * The film's last turn in an export scene: the person asks for the files, the agent exports them
 * in FilmCraft, keeps each in the library, and says in a line what is in them.
 *
 * @param exported The entries it keeps ({@link exportedAssets}).
 * @param at When the person wrote.
 * @returns The events, with their times.
 */
export function exportTurn(exported: Exported<Asset>, at: number): Scheduled[] {
  const turn = 'turn-export';
  const kept = [...exported.aside, ...exported.asked];
  const one = exported.asked.length === 1;
  const asked = one
    ? 'Can you put all the storyboard frames in a compressed folder I can download?'
    : 'Can you export everything for the cold open so I can take it with me?';
  const said = one
    ? 'Here it is: storyboards.zip holds the twelve boards of the cold open as PNG files, in shot order.'
    : `Here they are: ${String(exported.asked.length)} files for the cold open, the boards, the shot list, and the script among them.`;
  const events: Scheduled[] = [
    { at, event: { turn_id: turn, kind: 'user_message', data: { text: asked } } },
    {
      at: at + 2 * SECOND,
      event: { turn_id: turn, kind: 'tool_start', data: { call_id: 'x1', tool: 'filmcraft', title: 'FilmCraft: file.exportBoards' } },
    },
    {
      at: at + 6 * SECOND,
      event: { turn_id: turn, kind: 'tool_end', data: { call_id: 'x1', ok: true, summary: 'exports/ · 12 boards' } },
    },
  ];
  kept.forEach((entry, index) => {
    const name = entry.media[0]?.name ?? entry.name;
    const call = `x${String(index + 2)}`;
    const then = at + (7 + index) * SECOND;
    const asked = exported.asked.includes(entry);
    events.push(
      {
        at: then,
        event: { turn_id: turn, kind: 'tool_start', data: { call_id: call, tool: 'library_keep', title: `Keeping ${name} in the library` } },
      },
      { at: then, event: { turn_id: turn, kind: 'library', data: asked ? { asset: entry, asked: true } : { asset: entry } } },
      {
        at: then,
        event: { turn_id: turn, kind: 'tool_end', data: { call_id: call, ok: true, summary: `Kept ${name} in ${entry.tag ?? ''} (Exports)` } },
      },
    );
  });
  const end = at + (8 + kept.length) * SECOND;
  events.push(
    { at: end, event: { turn_id: turn, kind: 'text', data: { text: said } } },
    { at: end, event: { turn_id: turn, kind: 'turn_end', data: {} } },
  );
  return events;
}
