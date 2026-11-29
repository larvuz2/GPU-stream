/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The square that stands for a library entry or one of its files: its picture where it has one,
 * else an icon for what it is (`kinds.ts`), so a sound, a video, a 3D model, or a document never
 * reads as an empty square. The library's grid and an entry's files, and the conversation's line
 * for an entry the agent made, draw it alike, from the icons the rest of the page uses for the same
 * kinds (lucide's): a picture whose address no longer loads gives way to its kind's icon too.
 * @module
 */
import { useState } from 'react';
import { Box, FileArchive, FileIcon, FileText, Film, ImageIcon, Music, type LucideIcon } from 'lucide-react';
import type { Asset, Media } from '../lib/api';
import { cx } from '../lib/cx';
import { entryKind, entryPicture, fileKind, type FileKind } from './kinds';

/** The icon of each kind of file. */
const KIND_ICONS: Readonly<Record<FileKind, LucideIcon>> = {
  image: ImageIcon,
  video: Film,
  audio: Music,
  model: Box,
  document: FileText,
  archive: FileArchive,
  file: FileIcon,
};

/** Props of {@link KindIcon}. */
interface KindIconProps {
  /** What the file is. */
  kind: FileKind;
  /** Classes for the icon, such as its size and color. */
  className?: string;
}

/**
 * Renders the icon of a kind of file, as decoration beside the name that says what it is.
 *
 * @param props The component's props.
 * @returns The icon.
 */
export function KindIcon({ kind, className }: KindIconProps) {
  const Icon = KIND_ICONS[kind];
  return <Icon className={className} aria-hidden="true" />;
}

/** Props of {@link Square}. */
interface SquareProps {
  /** The picture to show, or `null` for none. */
  picture: string | null;
  /** What it is, whose icon shows where there is no picture. */
  kind: FileKind;
  /** Classes for the square, such as its size and corners. */
  className?: string;
  /** Classes for the icon. */
  iconClassName?: string;
}

/**
 * Renders a picture in a square, or the icon of its kind where there is none or it fails to load.
 *
 * @param props The component's props.
 * @returns The square.
 */
function Square({ picture, kind, className, iconClassName = 'size-1/3' }: SquareProps) {
  // The address that failed: a new one, as a fresh reading of the log brings, is tried again.
  const [failed, setFailed] = useState<string | null>(null);
  const shown = picture !== null && picture !== failed;
  return (
    <span className={cx('asset-thumb block', className)} data-kind={shown ? undefined : kind}>
      {shown ? (
        <img
          src={picture}
          alt=""
          loading="lazy"
          decoding="async"
          onError={() => {
            setFailed(picture);
          }}
        />
      ) : (
        <span className="absolute inset-0 grid place-items-center text-faint">
          <KindIcon kind={kind} className={iconClassName} />
        </span>
      )}
    </span>
  );
}

/** Props of {@link AssetThumb}. */
interface AssetThumbProps {
  /** The entry. */
  asset: Asset;
  /** Classes for the square. */
  className?: string;
  /** Classes for the icon. */
  iconClassName?: string;
}

/**
 * Renders the square that stands for a library entry.
 *
 * @param props The component's props.
 * @returns The square.
 */
export function AssetThumb({ asset, className, iconClassName }: AssetThumbProps) {
  return (
    <Square picture={entryPicture(asset)} kind={entryKind(asset)} className={className} iconClassName={iconClassName} />
  );
}

/** Props of {@link MediaThumb}. */
interface MediaThumbProps {
  /** The file. */
  media: Media;
  /** Classes for the square. */
  className?: string;
  /** Classes for the icon. */
  iconClassName?: string;
}

/**
 * Renders the square that stands for one file of an entry.
 *
 * @param props The component's props.
 * @returns The square.
 */
export function MediaThumb({ media, className, iconClassName }: MediaThumbProps) {
  return (
    <Square
      picture={media.kind === 'image' ? media.url : null}
      kind={fileKind(media)}
      className={className}
      iconClassName={iconClassName}
    />
  );
}
