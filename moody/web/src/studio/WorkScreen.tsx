/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The work on the Screen, drawn where an engine's stream would stand, by what it is:
 *
 * - a page the agent published, running small (`WorkPage.tsx`);
 * - a picture, or a document's first page, whole on the dark box (`WorkPicture.tsx`);
 * - a video in the studio's quiet player ({@link MediaView}), which never plays by itself;
 * - a sound with its waveform (`WorkSound.tsx`);
 * - a 3D model on its stage (`WorkModel.tsx`);
 * - a text document's opening (`DocumentPreview.tsx`), all of it where the Screen is its full view.
 *
 * The box is as wide as the column and takes the work's shape up to a height that leaves the panels
 * under it in reach (`.work-box` in `studio.css`): 16:9 for anything as wide as that or wider, and
 * taller for an upright picture, page, or clip, which would be tiny in a wide box. In focus mode it
 * fills the center.
 *
 * A click anywhere on the work opens its full view (`workOpen.ts`), and what lies under that click
 * takes no pointer, key, or focus of its own. A video and a sound are played where they stand, so
 * theirs is a button at the corner, which stops the video its viewer opens over. Where the Screen
 * is the full view already, the model is turned and the text read in it.
 * @module
 */
import { useEffect, useRef, useState, type ReactNode } from 'react';
import type { Media } from '../lib/api';
import { cx } from '../lib/cx';
import { DocumentPreview } from './DocumentPreview';
import { useLiveSource } from './freshAddress';
import { MediaView } from './MediaView';
import { OpenCorner, OpenLayer } from './OpenLayer';
import { useVideoShape, WIDE_ASPECT } from './videoShape';
import type { FileWork, PageWork } from './work';
import { WorkModel } from './WorkModel';
import { WorkPage } from './WorkPage';
import { WorkPicture } from './WorkPicture';
import { WorkSound } from './WorkSound';

/** The shape of the box a model is turned or a text is read in, on a screen with no other full view for them. */
const HELD_ASPECT = 4 / 5;

/** Props of {@link WorkScreen}. */
interface WorkScreenProps {
  /** The work: a page, or a file. */
  work: PageWork | FileWork;
  /** Whether the Screen fills the center (focus mode). */
  wide: boolean;
  /** Whether it can be seen, so it may run: the Screen is unfolded and nothing stands over it. */
  live: boolean;
  /** Opens its full view, or `null` where the Screen is that view already. */
  onOpen: (() => void) | null;
}

/**
 * Renders the work.
 *
 * @param props The component's props.
 * @returns The work's picture, and the way to open it.
 */
export function WorkScreen({ work, wide, live, onOpen }: WorkScreenProps) {
  const shape = useVideoShape(work.key, work.kind === 'file' ? (work.aspect ?? undefined) : undefined);
  const played = work.kind === 'file' && (work.file === 'video' || work.file === 'audio');
  const under = onOpen !== null && !played;
  const held = onOpen === null && !played;
  const video = useRef<HTMLMediaElement | null>(null);
  useEffect(() => {
    if (!live) {
      video.current?.pause();
    }
  }, [live]);
  return (
    <div
      className="stream-box work-box group"
      style={wide ? undefined : { '--work-shape': held ? HELD_ASPECT : Math.min(WIDE_ASPECT, shape.aspect) }}
    >
      <div className="work-fill" inert={under}>
        {work.kind === 'page' ? (
          // Opened, folded, or out of sight, the page is not there at all, so nothing of it runs.
          live ? <WorkPage key={work.version.artifact.name} version={work.version} /> : null
        ) : (
          <FileScreen
            work={work}
            live={live}
            whole={onOpen === null}
            onShape={shape.onShape}
            onVideo={(element) => {
              video.current = element;
            }}
          />
        )}
      </div>
      {onOpen === null ? null : played ? (
        <OpenCorner
          name={work.name}
          onOpen={() => {
            video.current?.pause();
            onOpen();
          }}
        />
      ) : (
        <OpenLayer name={work.name} onOpen={onOpen} />
      )}
    </div>
  );
}

/** Props of {@link FileScreen}. */
interface FileScreenProps {
  /** The file. */
  work: FileWork;
  /** Whether it can be seen, so it may run. */
  live: boolean;
  /** Whether the Screen is its full view. */
  whole: boolean;
  /** Is told its shape, width over height, once it is known. */
  onShape: (aspect: number) => void;
  /** Is given a video's player, and `null` once it is gone. */
  onVideo: (element: HTMLMediaElement | null) => void;
}

/**
 * Renders a file by its kind.
 *
 * @param props The component's props.
 * @returns The file's view.
 */
function FileScreen({ work, live, whole, onShape, onVideo }: FileScreenProps): ReactNode {
  const { media, name, key } = work;
  switch (work.file) {
    case 'image':
      return <WorkPicture url={media.url} thumb={media.thumb_url} name={name} onShape={onShape} />;
    case 'video':
      return <Clip key={key} media={media} name={name} onShape={onShape} onVideo={onVideo} />;
    case 'audio':
      return <WorkSound key={key} media={media} name={name} live={live} />;
    case 'model':
      return <WorkModel key={key} media={media} name={name} live={live} />;
    case 'document':
    case 'archive':
    case 'file':
      return media.thumb_url === undefined ? (
        <Text key={key} media={media} name={name} whole={whole} />
      ) : (
        <WorkPicture url={media.thumb_url} thumb={undefined} name={name} onShape={onShape} />
      );
  }
}

/** Props of {@link Clip}. */
interface ClipProps {
  /** The video. */
  media: Media;
  /** What it is called. */
  name: string;
  /** Is told its shape, width over height, once it is known. */
  onShape: (aspect: number) => void;
  /** Is given its player, and `null` once it is gone. */
  onVideo: (element: HTMLMediaElement | null) => void;
}

/**
 * Renders a video in the studio's player.
 *
 * @param props The component's props.
 * @returns The player, or a line for a file whose address leads nowhere, until it has another.
 */
function Clip({ media, name, onShape, onVideo }: ClipProps) {
  const [gone, setGone] = useState<string | null>(null);
  if (gone === media.url) {
    return <p className="work-gone">{name} is no longer available here.</p>;
  }
  return (
    <MediaView
      media={media}
      label={name}
      className="work-fill"
      onShape={onShape}
      onFail={() => {
        setGone(media.url);
      }}
      onPlayer={onVideo}
    />
  );
}

/** Props of {@link Text}. */
interface TextProps {
  /** The document. */
  media: Media;
  /** What it is called. */
  name: string;
  /** Whether all of it is read, which scrolls, rather than its opening. */
  whole: boolean;
}

/**
 * Renders a document that has no picture, from an address kept live.
 *
 * @param props The component's props.
 * @returns Its text, or a tile with its name.
 */
function Text({ media, name, whole }: TextProps) {
  const { src } = useLiveSource(media.url);
  return (
    <div className={cx('work-text', whole && 'work-text-whole')}>
      {src === undefined ? null : <DocumentPreview media={{ ...media, url: src }} name={name} whole={whole} />}
    </div>
  );
}
