/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Media the agent generated or the person uploaded: images, videos, audio, and other files.
 *
 * Every address is a signed one that expires, so a file that no longer loads gives way to a quiet
 * placeholder naming it rather than a broken image. A video plays inline only when asked, in the
 * studio's own player ({@link VideoPlayer}), whose controls stay out of the picture while it plays.
 *
 * A video always shows a picture before it plays and after it ends: its `thumb_url` as its poster
 * where the control plane made one, else what the player finds for it (`VideoPlayer.tsx`). A
 * caller whose box takes the clip's shape is told it (`onShape`, `videoShape.ts`).
 *
 * A document is a row whose link is stretched over all of it, so the whole row opens the file but
 * for a control the caller puts at its end: a PDF in the studio's media viewer (`viewer/`), where
 * its pages scroll and zoom, and any other document in a tab of its own.
 * @module
 */
import { useState, type ReactNode } from 'react';
import { FileText, ImageOff, Music } from 'lucide-react';
import type { Media } from '../lib/api';
import { cx } from '../lib/cx';
import { FileLink } from './FileLink';
import { LiveAudio } from './LiveAudio';
import { VideoPlayer } from './VideoPlayer';
import { viewerItem } from './viewer/items';
import { Viewable } from './viewer/Viewable';

/** Props of {@link MediaView}. */
interface MediaViewProps {
  /** The file. */
  media: Media;
  /** A name for it when the file carries none, such as the asset's. */
  label?: string;
  /** Extra classes for the frame. */
  className?: string;
  /** Whether the view fills its frame, cropping, rather than showing the whole file. */
  cover?: boolean;
  /** Is handed the element that plays a video or a sound, and `null` when it goes, for a caller that follows its clock. */
  onPlayer?: (player: HTMLMediaElement | null) => void;
  /** Whether a video's controls show its time; off where the caller shows the time itself. */
  timed?: boolean;
  /** A control for the end of the row a sound or a document is drawn as. */
  aside?: ReactNode;
  /** Is told when the file fails to load and the placeholder takes its place. */
  onFail?: () => void;
  /** Is told a video's shape, width over height, for a caller that sizes its box to it (`videoShape.ts`). */
  onShape?: (aspect: number) => void;
}

/**
 * Renders one file.
 *
 * @param props The component's props.
 * @returns The file's view.
 */
export function MediaView({ media, label, className, cover = false, onPlayer, timed = true, aside, onFail, onShape }: MediaViewProps) {
  const [failed, setFailed] = useState(false);
  const name = media.name ?? label ?? media.kind;
  const fail = (): void => {
    setFailed(true);
    onFail?.();
  };

  if (failed) {
    return (
      <div className={cx('grid place-items-center gap-1 bg-ink-800 p-4 text-center text-xs text-faint', className)}>
        <ImageOff className="size-5" aria-hidden="true" />
        <span>{name} is no longer available here.</span>
      </div>
    );
  }
  switch (media.kind) {
    case 'image':
      return (
        <img
          src={media.url}
          alt={name}
          loading="lazy"
          decoding="async"
          className={cx('block bg-ink-800', cover ? 'object-cover' : 'object-contain', className)}
          onError={fail}
        />
      );
    case 'video':
      return (
        <VideoPlayer
          src={media.url}
          poster={media.thumb_url}
          label={name}
          className={className}
          pictureClassName={cx('w-full', cover ? 'object-cover' : 'object-contain')}
          timed={timed}
          onPlayer={onPlayer}
          onError={fail}
          onShape={onShape}
        />
      );
    case 'audio':
      return (
        <div className={cx('flex flex-col gap-2 rounded-xl border border-line bg-white/[0.03] p-3', className)}>
          <span className="flex items-center gap-2 text-sm text-muted">
            <Music className="size-4 flex-none" aria-hidden="true" />
            <span className="min-w-0 flex-1 truncate">{name}</span>
            {aside}
          </span>
          <LiveAudio ref={onPlayer} src={media.url} controls preload="metadata" className="w-full" onError={fail} />
        </div>
      );
    case 'file': {
      const pdf = viewerItem(media, label);
      if (pdf !== null) {
        return (
          <div className={cx('relative flex items-center gap-2 rounded-xl border border-line bg-white/[0.03] p-3 text-sm', className)}>
            <Viewable items={[pdf]} className="flex min-w-0 flex-1 items-center gap-2 text-left after:absolute after:inset-0">
              <FileText className="size-4 flex-none text-muted" aria-hidden="true" />
              <span className="truncate">{name}</span>
            </Viewable>
            {aside}
          </div>
        );
      }
      return (
        <div className={cx('relative flex items-center gap-2 rounded-xl border border-line bg-white/[0.03] p-3 text-sm', className)}>
          <FileLink
            href={media.url}
            name={name}
            target="_blank"
            rel="noopener noreferrer"
            className="flex min-w-0 flex-1 items-center gap-2 after:absolute after:inset-0"
          >
            <FileText className="size-4 flex-none text-muted" aria-hidden="true" />
            <span className="truncate">{name}</span>
          </FileLink>
          {aside}
        </div>
      );
    }
  }
}
