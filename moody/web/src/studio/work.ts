/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a project is working on, read from its log: the piece the Screen shows while no engine is on
 * it, so opening any project shows where it was left, and a running turn shows what it is making.
 *
 * Everything a turn made is not the work: a turn that updates a page also takes pictures of it to
 * check it, keeps a texture, and writes a note. So what the log holds is weighed ({@link WEIGHT}),
 * and a turn stands for its heaviest thing, the newest of those:
 *
 * - a movie, or a version with its edit, which the Screen draws over their tracks;
 * - a page the agent published, the project's game once something of it was changed, a preview the
 *   agent called a version, a video;
 * - a 3D model, a sound, or a document the person asked for;
 * - a picture kept in the library, or a picture of the work in its engine.
 *
 * A picture of the work under way taken in the workspace (a step, a contact sheet) is a look, never
 * the work: it says how the piece stands and is shown beside it, and stands in for it only while
 * the project has made nothing else.
 *
 * The work is the newest turn's that made something. A turn that has ended takes the place of any
 * before it, since the project was left there. One still running takes it only with something as
 * heavy as what is shown, so a page stays on the Screen while the agent draws the pictures of its
 * next version, and gives way as that version is published.
 *
 * A web page the person asked for as a file is a page like a published one. Where the project has
 * published any, such a file is a copy of the work to take away, and what the Screen shows stays
 * the published page, which is known to run here.
 *
 * An entry of the library counts where it brings a file the log has not shown: an entry renamed,
 * approved, or described again is no newer work. The look fixed for a scene is none at all, since its
 * frame is what the work is matched to ({@link holdsLook}). The starter game of a project whose kind
 * is a game is nobody's work until the log says it changed (`game`).
 *
 * Nothing here fetches or renders. `Workspace.tsx` reads it, and `WorkScreen.tsx` draws it.
 * @module
 */
import { fileAddress, holdsLook, type Media, type PreviewData, type StudioEvent, type TurnId } from '../lib/api';
import { fileKind, mediaName, takeAway, type FileKind } from './kinds';
import { deliveredVideo, type ArtifactVersion, type TranscriptItem } from './transcript';

/** How much a thing the log holds counts as the work, the heaviest the most. */
export const WEIGHT = { look: 0, picture: 1, part: 2, piece: 3, edit: 4 } as const;

/** What every piece of work carries, whatever it is. */
interface WorkBase {
  /** A key of its own, which changes with every new version of the same thing. */
  key: string;
  /** The event that showed it. */
  id: number;
  /** What it is called. */
  name: string;
  /** When it was made, as an ISO 8601 timestamp. */
  at: string;
  /** The turn that made it, or `null` for something outside a turn. */
  turn: TurnId | null;
  /** How much it counts, one of {@link WEIGHT}. */
  weight: number;
}

/** A page the agent published, or handed over as a file, as it stands. */
export interface PageWork extends WorkBase {
  kind: 'page';
  /** The page. */
  version: ArtifactVersion;
}

/** The project's game, played in the tab. */
export interface GameWork extends WorkBase {
  kind: 'game';
}

/** A movie, or versions with their edits, which the Screen draws over their tracks. */
export interface EditWork extends WorkBase {
  kind: 'movie' | 'versions';
}

/** One file: a picture, a video, a sound, a 3D model, or a document. */
export interface FileWork extends WorkBase {
  kind: 'file';
  /** The file. */
  media: Media;
  /** What it is. */
  file: FileKind;
  /** What the agent called this version of the piece, where it is one; else `null`. */
  label: string | null;
  /** Its shape, width over height, where the log says it; else `null`. */
  aspect: number | null;
}

/** Something the project is working on. */
export type Work = PageWork | GameWork | EditWork | FileWork;

/** What a project is working on now. */
export interface WorkNow {
  /** The work, the newest first: what the Screen shows is the first, and the rest it can go back to. */
  pieces: readonly Work[];
  /** The newest look at the work a running turn has shown since its last piece, or `null`. */
  look: FileWork | null;
}

/** The most pieces the Screen offers to go back to. */
const MOST = 12;

/** The engine a preview taken in the workspace names (`moody/control/agent.py`), which is no app the work lives in. */
const WORKSPACE = 'workspace';

/** The kinds of file the Screen can show, by how much one the project kept counts. */
const KEPT: Readonly<Partial<Record<FileKind, number>>> = {
  video: WEIGHT.piece,
  model: WEIGHT.part,
  audio: WEIGHT.part,
  image: WEIGHT.picture,
};

/** The kinds a preview's file is chosen by, the first it holds winning. */
const SHOWN_FIRST: readonly FileKind[] = ['video', 'model', 'audio', 'image', 'document'];

/** The 3D models the page can draw: binary glTF. */
const DRAWN_MODEL = /\.glb$/i;

/** A web page's file. */
const WEB_PAGE = /\.html?$/i;

/**
 * Whether the Screen can show a file.
 *
 * @param media The file.
 * @returns Whether it is one it plays, shows, or draws.
 */
function isShowable(media: Media): boolean {
  const kind = fileKind(media);
  return kind === 'model' ? DRAWN_MODEL.test(mediaName(media) ?? '') : SHOWN_FIRST.includes(kind);
}

/**
 * How much a preview counts.
 *
 * @param preview The preview.
 * @param kind What the file it is shown by is.
 * @returns Its weight.
 */
function previewWeight(preview: PreviewData, kind: FileKind): number {
  if (preview.version !== undefined) {
    return WEIGHT.piece;
  }
  const engine = preview.engine_id !== WORKSPACE;
  if (preview.step === true || kind === 'image') {
    return engine ? WEIGHT.picture : WEIGHT.look;
  }
  return KEPT[kind] ?? WEIGHT.look;
}

/**
 * Reads what one event shows of the work.
 *
 * @param event The event.
 * @param seen The files the log has shown before it, by {@link fileAddress}, which it adds its own to.
 * @param published Whether the project has published a page.
 * @returns What it shows, or `null` for an event that shows none.
 */
function readWork(event: StudioEvent, seen: Set<string>, published: boolean): Work | null {
  const base = { key: String(event.id), id: event.id, at: event.created_at, turn: event.turn_id };
  /** The work a file is. */
  const fileWork = (media: Media, name: string, weight: number): FileWork => ({
    ...base,
    kind: 'file',
    name,
    weight,
    media,
    file: fileKind(media),
    label: null,
    aspect: null,
  });
  switch (event.kind) {
    case 'artifact':
      return {
        ...base,
        kind: 'page',
        name: event.data.title,
        weight: WEIGHT.piece,
        version: { id: event.id, artifact: event.data },
      };
    case 'game':
      return { ...base, kind: 'game', name: 'The game', weight: WEIGHT.piece };
    case 'ui': {
      const video = deliveredVideo(event.data);
      return video === null ? null : fileWork(video, event.data.title, WEIGHT.piece);
    }
    case 'preview': {
      const preview = event.data;
      const file = SHOWN_FIRST.flatMap((kind) => preview.items.filter((item) => fileKind(item) === kind)).find(isShowable);
      if (file === undefined) {
        return null;
      }
      const label = preview.version ?? null;
      const name = label ?? preview.caption;
      const movie = preview.items.some((item) => item.timeline !== undefined);
      if (movie || (label !== null && preview.items.some((item) => item.edit !== undefined))) {
        return { ...base, kind: movie ? 'movie' : 'versions', name, weight: WEIGHT.edit };
      }
      const { width = 0, height = 0 } = file;
      return {
        ...fileWork(file, name, previewWeight(preview, fileKind(file))),
        label,
        aspect: width > 0 && height > 0 ? width / height : null,
      };
    }
    case 'library': {
      if (!('asset' in event.data)) {
        return null;
      }
      const { asset, asked } = event.data;
      if (holdsLook(asset)) {
        return null;
      }
      const fresh = asset.media.filter((media) => !seen.has(fileAddress(media.url)));
      for (const media of fresh) {
        seen.add(fileAddress(media.url));
      }
      const file = fresh.find(isShowable);
      if (file === undefined) {
        return null;
      }
      const kind = fileKind(file);
      // The entry of a published page is the page's own file, which the page's event shows.
      const document = kind === 'document' && asked === true && takeAway(asset) !== undefined;
      const stored = mediaName(file) ?? '';
      if (document && WEB_PAGE.test(stored)) {
        const name = stored
          .replace(WEB_PAGE, '')
          .toLowerCase()
          .replace(/[^a-z0-9]+/g, '-');
        const artifact = { name, title: asset.name, path: '', url: file.url, media: [] };
        return published
          ? null
          : { ...base, kind: 'page', name: asset.name, weight: WEIGHT.piece, version: { id: event.id, artifact } };
      }
      const weight = document ? WEIGHT.part : KEPT[kind];
      return weight === undefined ? null : fileWork(file, asset.name, weight);
    }
    default:
      return null;
  }
}

/** The mark the control plane puts before a file's name in storage, which a copy of the file has another of. */
const STORED_MARK = /^[0-9a-f]{12}-/;

/**
 * What tells one thing from another as it is shown again: a page's name, the game, the movie, what
 * the agent called a version, or a file's name in storage, which its preview, its entry in the
 * library, and its card share.
 *
 * @param work The work.
 * @returns The thing.
 */
function sameThing(work: Work): string {
  switch (work.kind) {
    case 'page':
      return `page ${work.version.artifact.name}`;
    case 'file': {
      if (work.label !== null) {
        return `version ${work.label}`;
      }
      const stored = mediaName({ kind: work.media.kind, url: work.media.url });
      return `file ${stored?.replace(STORED_MARK, '') ?? work.key}`;
    }
    case 'game':
    case 'movie':
    case 'versions':
      return work.kind;
  }
}

/**
 * Reads everything the log shows of the work, looks among it.
 *
 * @param events The project's log, in order.
 * @returns It, in log order.
 */
function readWorks(events: readonly StudioEvent[]): Work[] {
  const seen = new Set<string>();
  const published = events.some((event) => event.kind === 'artifact');
  return events.flatMap((event) => readWork(event, seen, published) ?? []);
}

/**
 * The work each turn stands for: its heaviest thing, the newest of those. What is outside a turn,
 * such as a game changed from the page, stands for itself.
 *
 * @param works What the log shows, in order.
 * @returns The work of each turn that showed any, in log order.
 */
function byTurn(works: readonly Work[]): Work[] {
  const best = new Map<TurnId | number, Work>();
  for (const work of works) {
    const turn = work.turn ?? work.id;
    const held = best.get(turn);
    if (held === undefined || work.weight >= held.weight) {
      best.set(turn, work);
    }
  }
  return [...best.values()].sort((one, other) => one.id - other.id);
}

/** Whether a file has a picture to be shown small by: it is one, or the control plane made one of it. */
function isPictured(work: FileWork): boolean {
  return work.file === 'image' || work.media.thumb_url !== undefined;
}

/**
 * The turn under way: the log's newest, unless the log has its end, as while a message just sent
 * has started none yet.
 *
 * @param events The project's log, in order.
 * @returns The turn, or `null` for none.
 */
function liveTurn(events: readonly StudioEvent[]): TurnId | null {
  const turn = events.findLast((event) => event.turn_id !== null)?.turn_id ?? null;
  return events.some((event) => event.kind === 'turn_end' && event.turn_id === turn) ? null : turn;
}

/**
 * Reads what the project is working on.
 *
 * @param events The project's log, in order.
 * @param running Whether the agent is at work.
 * @param playable Whether the project has a game the page can draw, which one whose kind is no game's has none of.
 * @returns The work now, and the newest look at it.
 */
export function workNow(events: readonly StudioEvent[], running: boolean, playable: boolean): WorkNow {
  const works = readWorks(events).filter((work) => playable || work.kind !== 'game');
  const turns = byTurn(works);
  const live = running ? liveTurn(events) : null;
  const made = turns.filter((work) => work.weight > WEIGHT.look);
  const newest = made.at(-1);
  if (newest === undefined) {
    return { pieces: turns.slice(-1), look: null };
  }
  const before = made.at(-2);
  // What a running turn has made so far waits behind a heavier piece until the turn makes one as heavy, or ends.
  const waits = live !== null && newest.turn === live && before !== undefined && newest.weight < before.weight;
  const shown = waits ? before : newest;
  const earlier = works.filter((work) => work.weight >= WEIGHT.piece || made.includes(work)).toReversed();
  const things = new Map<string, Work>();
  for (const work of [shown, ...earlier]) {
    const thing = sameThing(work);
    if (!things.has(thing)) {
      things.set(thing, work);
    }
  }
  const look =
    live === null
      ? undefined
      : works.findLast((work) => work.kind === 'file' && work.turn === live && work.id > shown.id && isPictured(work));
  return { pieces: [...things.values()].slice(0, MOST), look: look?.kind === 'file' ? look : null };
}

/**
 * Finds a page of the work by its name, for the viewer, which knows the published ones itself.
 *
 * @param work The work now.
 * @param name The page's name.
 * @returns The page as it stands, or `undefined` for none of that name.
 */
export function workPage(work: WorkNow, name: string): ArtifactVersion | undefined {
  return work.pieces.flatMap((piece) => (piece.kind === 'page' && piece.version.artifact.name === name ? [piece.version] : []))[0];
}

/**
 * Where in the conversation a piece of work was shown.
 *
 * @param work The work.
 * @param items The conversation.
 * @returns The key of its entry, or `null` where the conversation shows none, as of the game.
 */
export function workPlace(work: Work, items: readonly TranscriptItem[]): string | null {
  if (items.some((item) => item.key === work.key)) {
    return work.key;
  }
  const url = work.kind === 'file' ? work.media.url : work.kind === 'page' ? work.version.artifact.url : null;
  const file = url === null ? null : fileAddress(url);
  const holder = items.find(
    (item) => item.type === 'files' && item.assets.some((asset) => asset.media.some((media) => fileAddress(media.url) === file)),
  );
  return holder?.key ?? null;
}
