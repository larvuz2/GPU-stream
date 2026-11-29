/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What kind of thing a file or a library entry is, for the square that stands for it where it has
 * no picture (`AssetThumb.tsx`).
 *
 * The control plane sorts a file into four kinds by its content type (`media_kind` in
 * `moody/control/service.py`): a picture, a video, a sound, and a file for everything else, a 3D
 * model and a script among them. The square tells those last apart by the extension of the file's
 * name, or of its address where it has no name: a 3D model, a document, an archive, or any other
 * file.
 *
 * An entry is drawn by its picture where it has one (its thumbnail, else its first image), and
 * otherwise by the kind of its newest file, which the control plane lists first. An entry with no
 * file yet is a picture still to come, which is what a library entry is first made for: a
 * character, a place, or a product waiting for its reference.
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
 * The picture that stands for an entry.
 *
 * @param asset The entry.
 * @returns Its thumbnail, else its first image, else `null`.
 */
export function entryPicture(asset: Asset): string | null {
  return asset.thumbnail_url ?? asset.media.find((media) => media.kind === 'image')?.url ?? null;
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
