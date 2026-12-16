/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Files a reply shows in place: pictures and GIFs, video, sound, and documents to open.
 *
 * A paragraph that is nothing but pictures, or one link to a file, is an embed (`markdown.ts`).
 * Pictures sit in a row that wraps, each opening larger in a dialog; a video shows its first frame
 * and plays only when asked, in the studio's own player with its controls out of the picture
 * (`VideoPlayer.tsx`), in a box of the clip's own shape (`videoShape.ts`); sound gets the browser's own player; and anything else (a PDF, a
 * spreadsheet, a deck) is a row naming the file that opens it in a new tab. Every address is the
 * agent's, so an element is only ever a picture, a player, or a link, which run nothing; a file
 * that does not load gives way to a quiet line naming it rather than a broken picture.
 *
 * Sound and video fetch only their metadata until played (`preload="metadata"`), so a reply that
 * shows ten clips does not download ten files.
 * @module
 */
import { useId, useState } from 'react';
import { ExternalLink, FileText, ImageOff } from 'lucide-react';
import { Dialog } from '../../components/Dialog';
import type { Embed } from '../markdown';
import { LiveAudio } from '../LiveAudio';
import { VideoPlayer } from '../VideoPlayer';
import { useVideoShape } from '../videoShape';

/** Props of {@link Embeds}. */
interface EmbedsProps {
  /** The files. */
  items: readonly Embed[];
}

/**
 * Renders the files of an embed.
 *
 * @param props The component's props.
 * @returns The files.
 */
export function Embeds({ items }: EmbedsProps) {
  const pictures = items.filter((item) => item.kind === 'image');
  const others = items.filter((item) => item.kind !== 'image');
  return (
    <div className="rich-embeds">
      {pictures.length > 0 ? (
        <div className="rich-pictures" data-count={Math.min(pictures.length, 3)}>
          {pictures.map((item, index) => (
            <Picture key={`${String(index)}-${item.url}`} item={item} />
          ))}
        </div>
      ) : null}
      {others.map((item, index) => (
        <OtherFile key={`${String(index)}-${item.url}`} item={item} />
      ))}
    </div>
  );
}

/** Props of the views of one file. */
interface FileProps {
  /** The file. */
  item: Embed;
}

/**
 * Renders a picture that opens larger.
 *
 * @param props The component's props.
 * @returns The picture.
 */
function Picture({ item }: FileProps) {
  const [open, setOpen] = useState(false);
  const [failed, setFailed] = useState(false);
  const title = useId();
  if (failed) {
    return <Missing item={item} />;
  }
  return (
    <>
      <button
        type="button"
        className="rich-picture"
        aria-label={`Open ${item.label} larger`}
        onClick={() => {
          setOpen(true);
        }}
      >
        <img
          src={item.url}
          alt={item.label}
          loading="lazy"
          decoding="async"
          referrerPolicy="no-referrer"
          onError={() => {
            setFailed(true);
          }}
        />
      </button>
      <Dialog
        open={open}
        onClose={() => {
          setOpen(false);
        }}
        labelledBy={title}
        wide
      >
        <p id={title} className="mono truncate pr-10 text-xs text-muted">
          {item.label}
        </p>
        <img src={item.url} alt={item.label} className="rich-picture-large" referrerPolicy="no-referrer" />
      </Dialog>
    </>
  );
}

/**
 * Renders a video, a sound, or a document to open.
 *
 * @param props The component's props.
 * @returns The player or the row.
 */
function OtherFile({ item }: FileProps) {
  const [failed, setFailed] = useState(false);
  const shape = useVideoShape(item.url);
  const fail = (): void => {
    setFailed(true);
  };
  if (failed) {
    return <Missing item={item} />;
  }
  switch (item.kind) {
    case 'video':
      return (
        <VideoPlayer
          className="rich-video video-fit video-shape max-w-[40rem]"
          style={shape.style}
          pictureClassName="w-full object-contain"
          src={item.url}
          label={item.label}
          onError={fail}
          onShape={shape.onShape}
        />
      );
    case 'audio':
      return (
        <div className="rich-audio">
          <span className="rich-file-name">{item.label}</span>
          <LiveAudio src={item.url} controls preload="metadata" aria-label={item.label} onError={fail} />
        </div>
      );
    default:
      return (
        <a className="rich-file" href={item.url} target="_blank" rel="noopener noreferrer">
          <FileText className="size-4 shrink-0 text-muted" aria-hidden="true" />
          <span className="rich-file-name">{item.label}</span>
          <ExternalLink className="size-3.5 shrink-0 text-faint" aria-hidden="true" />
        </a>
      );
  }
}

/**
 * Says quietly that a file no longer loads.
 *
 * @param props The component's props.
 * @returns The line.
 */
function Missing({ item }: FileProps) {
  return (
    <span className="rich-missing">
      <ImageOff className="size-4" aria-hidden="true" />
      {item.label} could not be loaded here.
    </span>
  );
}
