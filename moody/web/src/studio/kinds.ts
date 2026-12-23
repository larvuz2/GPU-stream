/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What kind of thing a file or a library entry is, for the square that stands for it where it has
 * no picture (`AssetThumb.tsx`), and for the library's choice between a square and a row that
 * plays (`entrySound`).
 *
 * The control plane sorts a file into four kinds by its content type (`media_kind` in
 * `moody/control/service.py`): a picture, a video, a sound, and a file for everything else, a 3D
 * model and a script among them. The square tells those last apart by the extension of the file's
 * name, or of its address where it has no name: a 3D model, a document, an archive, or any other
 * file.
 *
 * A file is drawn by its small picture (`thumb_url`: a picture scaled down, a video's opening
 * frame, a document's first page) where the control plane made one, and a picture without one by
 * itself. An entry is drawn by the picture of its newest file that has one, else by its first
 * image, and otherwise by the kind of its newest file, which the control plane lists first. An
 * entry with no file yet is a picture still to come, which is what a library entry is first made
 * for: a character, a place, or a product waiting for its reference.
 *
 * An entry whose newest file is of the control plane's fourth kind is a file to take away
 * ({@link takeAway}): the conversation plays or shows no such file where it stands, so a turn that
 * keeps one the person asked for answers with it and its download. The control plane reads the same kind to end such a
 * turn on a line rather than a question (`Agent.delivered` in `moody/control/agent.py`). A page the
 * agent published is kept as such a file too, but its own card opens it, so it is none.
 * @module
 */
import type { Asset, Media } from '../lib/api';

/** What a file is, as its square draws it. */
export type FileKind = 'image' | 'video' | 'audio' | 'model' | 'document' | 'archive' | 'file';

/** The extensions of 3D models: scenes, meshes, and CAD solids. */
const MODEL_EXTENSIONS: ReadonlySet<string> = new Set([
  '3ds',
  '3mf',
  'abc',
  'blend',
  'dae',
  'fbx',
  'glb',
  'gltf',
  'iges',
  'igs',
  'obj',
  'ply',
  'step',
  'stl',
  'stp',
  'usd',
  'usda',
  'usdc',
  'usdz',
  'vrm',
  'x3d',
]);

/** The extensions of documents: what is read rather than played, such as a script or a brief. */
const DOCUMENT_EXTENSIONS: ReadonlySet<string> = new Set([
  'csv',
  'doc',
  'docx',
  'epub',
  'fdx',
  'fountain',
  'htm',
  'html',
  'key',
  'markdown',
  'md',
  'odp',
  'ods',
  'odt',
  'pages',
  'pdf',
  'ppt',
  'pptx',
  'rtf',
  'tsv',
  'txt',
  'xls',
  'xlsx',
]);

/** The extensions of archives: files of files, which an engine unpacks. */
const ARCHIVE_EXTENSIONS: ReadonlySet<string> = new Set(['7z', 'bz2', 'gz', 'rar', 'tar', 'tgz', 'xz', 'zip', 'zst']);

/**
 * The extension of a file, lowercase, from its name or else its address.
 *
 * @param media The file.
 * @returns The extension without its dot, or an empty string for a file that has none.
 */
function extensionOf(media: Media): string {
  const name = media.name ?? new URL(media.url, 'https://moody.invalid/').pathname;
  const dot = name.lastIndexOf('.');
  return dot < 0 || dot < name.lastIndexOf('/') ? '' : name.slice(dot + 1).toLowerCase();
}

/**
 * The name a file goes by: the one it was given, else the last segment of its address's path,
 * which a file the control plane stored ends in. The log carries no name for a generated file, so
 * its address is the only place its name is.
 *
 * @param media The file.
 * @returns Its name, or `null` for an address with no path to read one from (a `data:` address).
 */
export function mediaName(media: Media): string | null {
  if (media.name !== undefined) {
    return media.name;
  }
  const address = new URL(media.url, 'https://moody.invalid/');
  const segment = address.protocol === 'data:' ? undefined : address.pathname.split('/').findLast((part) => part !== '');
  if (segment === undefined) {
    return null;
  }
  try {
    return decodeURIComponent(segment);
  } catch {
    // A segment with a stray `%` is not encoded, so it is its own name.
    return segment;
  }
}

/**
 * What a file is, as its square draws it.
 *
 * @param media The file.
 * @returns Its kind: the control plane's for a picture, a video, or a sound, and for any other
 *   file a 3D model, a document, or an archive where its extension says so.
 */
export function fileKind(media: Media): FileKind {
  if (media.kind !== 'file') {
    return media.kind;
  }
  const extension = extensionOf(media);
  return MODEL_EXTENSIONS.has(extension)
    ? 'model'
    : DOCUMENT_EXTENSIONS.has(extension)
      ? 'document'
      : ARCHIVE_EXTENSIONS.has(extension)
        ? 'archive'
        : 'file';
}

/**
 * The picture that stands for a file.
 *
 * @param media The file.
 * @returns Its small picture, else the file itself where it is a picture, else `null`.
 */
export function filePicture(media: Media): string | null {
  return media.thumb_url ?? (media.kind === 'image' ? media.url : null);
}

/**
 * The file whose picture stands for an entry.
 *
 * @param asset The entry.
 * @returns Its newest file with a small picture, else its first image, else `undefined`.
 */
export function entryCover(asset: Asset): Media | undefined {
  return asset.media.find((media) => media.thumb_url !== undefined) ?? asset.media.find((media) => media.kind === 'image');
}

/**
 * The picture that stands for an entry.
 *
 * @param asset The entry.
 * @returns Its cover's picture ({@link entryCover}), else its thumbnail, else `null`.
 */
export function entryPicture(asset: Asset): string | null {
  const cover = entryCover(asset);
  return (cover === undefined ? null : filePicture(cover)) ?? asset.thumbnail_url;
}

/**
 * The sound an entry plays, where its newest file is one: the library lists such an entry as a
 * row with a play button rather than a square.
 *
 * @param asset The entry.
 * @returns Its newest file where that is a sound, else `undefined`.
 */
export function entrySound(asset: Asset): Media | undefined {
  const [newest] = asset.media;
  return newest !== undefined && fileKind(newest) === 'audio' ? newest : undefined;
}

/**
 * What an entry is, for the square that stands for it where it has no picture to show.
 *
 * @param asset The entry.
 * @returns A picture where it has one or has no file yet, else the kind of its newest file.
 */
export function entryKind(asset: Asset): FileKind {
  const [newest] = asset.media;
  return entryPicture(asset) !== null || newest === undefined ? 'image' : fileKind(newest);
}

/**
 * The mark in an entry's details that the control plane gives the entry of a page the agent
 * published (`ARTIFACT_MARK` in `moody/control/agent.py`).
 */
const ARTIFACT_MARK = 'artifact';

/**
 * The file an entry hands the person to take away: its newest, where that is of the control
 * plane's `file` kind, one the conversation neither plays nor shows.
 *
 * @param asset The entry.
 * @returns That file, or `undefined` for an entry whose newest file is a picture, a video, or a
 *   sound, one with no file, and a published page's.
 */
export function takeAway(asset: Asset): Media | undefined {
  const [newest] = asset.media;
  return newest?.kind === 'file' && asset.metadata?.[ARTIFACT_MARK] !== true ? newest : undefined;
}

/**
 * What type of file it is, in the words a file manager uses: its extension in capitals.
 *
 * @param media The file.
 * @returns Text such as `ZIP`, or `null` for a file with no extension.
 */
export function typeText(media: Media): string | null {
  const extension = extensionOf(media);
  return extension === '' ? null : extension.toUpperCase();
}
