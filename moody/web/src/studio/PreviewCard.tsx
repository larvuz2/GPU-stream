/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A preview: work in progress the agent shows in the conversation (`preview` in `moody/STUDIO.md`).
 *
 * It is drawn as every file the conversation shows is (`MediaBlock.tsx`): the media, one line with
 * its caption, and one menu. Its line starts with the word `Draft`, so it never reads as the result,
 * and it names the engine it came from where that is known. It shows whatever the agent chose to
 * render, of any kind and length: a picture that opens larger in the studio's media viewer
 * (`viewer/`), sound and video that play in place, a video opening larger by its corner button, a
 * before and after pair, a PDF as a row that opens it in the viewer, and any other file as a row
 * that opens it in a tab. A frame is as tall as a preview may be at most, so a vertical video is
 * narrower than the block: on a phone, where a block's media spans the column, it stands in the
 * middle ({@link framed}).
 *
 * A long turn can show many previews, and each address is a signed one fetched on demand, so the
 * card stays light. A picture loads lazily. Sound and video are given their address only once
 * the card is near the view (`nearView.ts`), and then only their metadata is fetched: the
 * first frame and the length, never the file, until the person plays it. Nothing autoplays. A
 * file that fails to load says so quietly; its address is its identity here, so one the log later
 * returns under a fresh address is loaded again.
 *
 * A pair of pictures is compared under one slider: the "after" picture lies under the "before",
 * which is clipped at the handle. The slider is a native range input laid over the pair, so it
 * works by pointer, touch, and the arrow keys with no handler of its own. A pair of anything
 * else sits side by side under "Before" and "After".
 *
 * A preview that is a `step`, a look at the work under way such as a screenshot, is no block: it is
 * a medium thumbnail with its caption in one small line ({@link StepPictures}), several in a row
 * where they follow each other, since it shows the way and not the result, which is also why it has
 * no menu.
 * @module
 */
import { useMemo, useState, type CSSProperties, type ReactNode } from 'react';
import { FileText, ImageOff, Maximize2, Music } from 'lucide-react';
import type { PreviewItem } from '../lib/api';
import { cx } from '../lib/cx';
import type { Picture } from './calls';
import { FileLink } from './FileLink';
import { MediaBlock } from './MediaBlock';
import { LiveAudio } from './LiveAudio';
import { useNearView } from './nearView';
import { VideoPlayer } from './VideoPlayer';
import { aspectOf, useVideoShape } from './videoShape';
import { viewerItem } from './viewer/items';
import { ExpandButton, Viewable } from './viewer/Viewable';

/** The shape a frame takes for a file whose size on screen is not known. */
const DEFAULT_ASPECT = '16 / 9';

/**
 * Writes a length as a person reads one: `0:07`, `3:49`, `1:02:10`.
 *
 * @param seconds The length in seconds.
 * @returns The length as minutes and seconds, with hours where there are any.
 */
function clock(seconds: number): string {
  const whole = Math.max(0, Math.round(seconds));
  const hours = Math.floor(whole / 3600);
  const minutes = Math.floor((whole % 3600) / 60);
  const rest = String(whole % 60).padStart(2, '0');
  return hours > 0 ? `${hours}:${String(minutes).padStart(2, '0')}:${rest}` : `${minutes}:${rest}`;
}

/**
 * The shape of a file's frame, from its size on screen where that is known.
 *
 * @param file The file.
 * @returns A CSS `aspect-ratio` value.
 */
function aspect(file: PreviewItem): string {
  return file.width !== undefined && file.height !== undefined && file.width > 0 && file.height > 0
    ? `${file.width} / ${file.height}`
    : DEFAULT_ASPECT;
}

/**
 * A frame's shape as its style: the `aspect-ratio`, and the same ratio as `--preview-aspect`, from
 * which a phone's layout works out how wide a frame of the tallest height is and places it
 * (`studio.css`).
 *
 * @param file The file the frame shows.
 * @returns The frame's style.
 */
function framed(file: PreviewItem): CSSProperties {
  const ratio = aspect(file);
  return { aspectRatio: ratio, '--preview-aspect': ratio };
}

/** Props of {@link PreviewCard}. */
interface PreviewCardProps {
  /** What the preview shows, in the agent's words. */
  caption: string;
  /** The files, in the order to show them. */
  files: PreviewItem[];
  /** Whether two files are a before and after pair, the one before first. */
  compare: boolean;
  /** The name of the engine they came from, where it is known. */
  engine: string | null;
}

/**
 * Renders one preview: its files and, under them, one line with the caption and the menu
 * (`MediaBlock.tsx`), the caption's first word saying it is a draft.
 *
 * @param props The component's props.
 * @returns The block.
 */
export function PreviewCard({ caption, files, compare, engine }: PreviewCardProps) {
  const [before, after] = files;
  const pair = compare && files.length === 2 && before !== undefined && after !== undefined;
  const pictures = files.filter((file) => file.kind === 'image');
  const others = files.filter((file) => file.kind !== 'image');
  return (
    <MediaBlock className="preview-card max-w-lg" caption={caption} facts={engine ?? undefined} draft files={files}>
      {files.length === 0 ? (
        <Gone name="This preview" />
      ) : pair && before.kind === 'image' && after.kind === 'image' ? (
        <ComparePictures key={`${before.url} ${after.url}`} before={before} after={after} />
      ) : pair ? (
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          <Side label="Before">
            <PreviewFile key={before.url} file={before} />
          </Side>
          <Side label="After">
            <PreviewFile key={after.url} file={after} />
          </Side>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-2">
          {pictures.length === 0 ? null : (
            <div className={cx('grid gap-2', pictures.length > 1 ? 'preview-shared grid-cols-2' : 'grid-cols-1')}>
              {pictures.map((file, index) => (
                // A preview's files never reorder, and two of them may share an address.
                <PreviewFile key={`${index}:${file.url}`} file={file} />
              ))}
            </div>
          )}
          {others.map((file, index) => (
            <PreviewFile key={`${index}:${file.url}`} file={file} />
          ))}
        </div>
      )}
    </MediaBlock>
  );
}

/** Props of {@link StepPictures}. */
interface StepPicturesProps {
  /** The previews that are steps, in order. */
  pictures: readonly Picture[];
}

/**
 * Renders previews that are steps (screenshots of the work under way) as medium thumbnails in a
 * row, each with its caption as one line of small muted text, and no card or edge that would make
 * it read as a result. A picture opens larger as a card's does.
 *
 * @param props The component's props.
 * @returns The row.
 */
export function StepPictures({ pictures }: StepPicturesProps) {
  return (
    <ul className="step-shots" aria-label="Pictures of the work under way">
      {pictures.map(({ key, caption, files }) => (
        <li key={key} data-entry={key}>
          <figure className="step-shot">
            {files.length === 0 ? <Gone name="This picture" /> : null}
            {files.map((file, index) => (
              // A preview's files never reorder, and two of them may share an address.
              <PreviewFile key={`${index}:${file.url}`} file={file} />
            ))}
            <figcaption className="step-caption" title={caption}>
              {caption}
            </figcaption>
          </figure>
        </li>
      ))}
    </ul>
  );
}

/** Props of {@link Side}. */
interface SideProps {
  /** Which side of the pair it is. */
  label: string;
  /** The file. */
  children: ReactNode;
}

/**
 * Renders one side of a before and after pair that is not two pictures.
 *
 * @param props The component's props.
 * @returns The labeled side.
 */
function Side({ label, children }: SideProps) {
  return (
    <div className="min-w-0">
      <p className="mono mb-1 text-[0.6875rem] tracking-wider text-faint uppercase">{label}</p>
      {children}
    </div>
  );
}

/** Props of {@link Gone}. */
interface GoneProps {
  /** What is no longer there. */
  name: string;
}

/**
 * Renders the quiet placeholder of a file whose address no longer serves it.
 *
 * @param props The component's props.
 * @returns The placeholder.
 */
function Gone({ name }: GoneProps) {
  return (
    <div className="mt-2 flex items-center gap-2 rounded-lg bg-ink-800 px-3 py-2 text-xs text-faint">
      <ImageOff className="size-4 flex-none" aria-hidden="true" />
      <span className="min-w-0 truncate">{name} is no longer available here.</span>
    </div>
  );
}

/** Props of {@link PreviewFile}. */
interface PreviewFileProps {
  /** The file. */
  file: PreviewItem;
}

/**
 * Renders one file of a preview by its kind. A document is a row whose link is stretched over all
 * of it, so the whole row but the icon at its end opens the file.
 *
 * @param props The component's props.
 * @returns The file's view.
 */
function PreviewFile({ file }: PreviewFileProps) {
  switch (file.kind) {
    case 'image':
      return <PreviewPicture file={file} />;
    case 'audio':
      return <PreviewSound file={file} />;
    case 'video':
      return <PreviewVideo file={file} />;
    case 'file': {
      const pdf = viewerItem(file);
      if (pdf !== null) {
        return (
          <div className="preview-row relative hover:border-white/25">
            <Viewable items={[pdf]} className="flex min-w-0 flex-1 items-center gap-2 text-left after:absolute after:inset-0">
              <FileText className="size-4 flex-none text-muted" aria-hidden="true" />
              <span className="min-w-0 flex-1 truncate">{file.name}</span>
              <span className="text-xs text-faint">Open</span>
            </Viewable>
          </div>
        );
      }
      return (
        <div className="preview-row relative hover:border-white/25">
          <FileLink
            href={file.url}
            name={file.name}
            target="_blank"
            rel="noopener noreferrer"
            className="flex min-w-0 flex-1 items-center gap-2 after:absolute after:inset-0"
          >
            <FileText className="size-4 flex-none text-muted" aria-hidden="true" />
            <span className="min-w-0 flex-1 truncate">{file.name}</span>
            <span className="text-xs text-faint">Open</span>
          </FileLink>
        </div>
      );
    }
  }
}

/**
 * Renders a picture that opens larger in a dialog.
 *
 * @param props The component's props.
 * @returns The picture, or its placeholder once it fails to load.
 */
function PreviewPicture({ file }: PreviewFileProps) {
  const [failed, setFailed] = useState(false);
  const items = useMemo(() => {
    const item = viewerItem(file, file.name, file.width === undefined || file.height === undefined ? undefined : `${file.width} × ${file.height}`);
    return item === null ? [] : [item];
  }, [file]);
  if (failed) {
    return <Gone name={file.name} />;
  }
  return (
    <div className="min-w-0">
      <Viewable items={items} className="preview-frame group relative block" style={framed(file)}>
        <img
          src={file.url}
          alt={file.name}
          loading="lazy"
          decoding="async"
          className="size-full object-contain"
          onError={() => {
            setFailed(true);
          }}
        />
        <span className="preview-badge right-1.5 bottom-1.5 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
          <Maximize2 className="size-3" aria-hidden="true" />
        </span>
      </Viewable>
    </div>
  );
}

/**
 * Renders a sound as a named player.
 *
 * @param props The component's props.
 * @returns The player, or its placeholder once the file fails to load.
 */
function PreviewSound({ file }: PreviewFileProps) {
  const [frame, near] = useNearView<HTMLDivElement>();
  const [failed, setFailed] = useState(false);
  if (failed) {
    return <Gone name={file.name} />;
  }
  return (
    <div ref={frame} className="preview-row flex-col items-stretch gap-2">
      <span className="flex items-center gap-2">
        <Music className="size-4 flex-none text-lavender" aria-hidden="true" />
        <span className="min-w-0 flex-1 truncate">{file.name}</span>
        {file.seconds === undefined ? null : <span className="mono text-xs text-faint">{clock(file.seconds)}</span>}
      </span>
      <LiveAudio
        src={near ? file.url : undefined}
        controls
        preload="metadata"
        aria-label={file.name}
        className="h-9 w-full"
        onError={() => {
          setFailed(true);
        }}
      />
    </div>
  );
}

/**
 * Renders a video that plays in place, in a frame of the clip's shape: the size the preview names,
 * else the poster's, then the video's own, as they load (`videoShape.ts`).
 *
 * @param props The component's props.
 * @returns The player, or its placeholder once the file fails to load.
 */
function PreviewVideo({ file }: PreviewFileProps) {
  const [frame, near] = useNearView<HTMLDivElement>();
  const [failed, setFailed] = useState(false);
  const shape = useVideoShape(file.url, aspectOf(file.width, file.height));
  const items = useMemo(() => {
    const item = viewerItem(file);
    return item === null ? [] : [item];
  }, [file]);
  if (failed) {
    return <Gone name={file.name} />;
  }
  const ratio = String(shape.aspect);
  return (
    <div className="min-w-0">
      <div ref={frame} className="preview-frame group relative" style={{ aspectRatio: ratio, '--preview-aspect': ratio }}>
        <ExpandButton items={items} className="top-1.5 left-1.5" />
        <VideoPlayer
          src={near ? file.url : undefined}
          poster={file.thumb_url}
          label={file.name}
          className="size-full"
          pictureClassName="w-full object-contain"
          onError={() => {
            setFailed(true);
          }}
          onShape={shape.onShape}
          badge={
            file.seconds === undefined ? null : <span className="preview-badge top-1.5 right-1.5">{clock(file.seconds)}</span>
          }
        />
      </div>
    </div>
  );
}

/** Props of {@link ComparePictures}. */
interface ComparePicturesProps {
  /** The picture before the change. */
  before: PreviewItem;
  /** The picture after it. */
  after: PreviewItem;
}

/**
 * Renders two pictures under one slider: left of the handle is before, right of it after.
 *
 * @param props The component's props.
 * @returns The pair, or its placeholder once either picture fails to load.
 */
function ComparePictures({ before, after }: ComparePicturesProps) {
  const [split, setSplit] = useState(50);
  const [failed, setFailed] = useState(false);
  if (failed) {
    return <Gone name={`${before.name} and ${after.name}`} />;
  }
  const fail = (): void => {
    setFailed(true);
  };
  return (
    <>
      <div className="preview-frame relative select-none" style={framed(after)}>
        <img src={after.url} alt={`After: ${after.name}`} loading="lazy" decoding="async" className="size-full object-contain" onError={fail} />
        <img
          src={before.url}
          alt={`Before: ${before.name}`}
          loading="lazy"
          decoding="async"
          className="absolute inset-0 size-full object-contain"
          style={{ clipPath: `inset(0 ${100 - split}% 0 0)` }}
          onError={fail}
        />
        <span className="compare-divider" style={{ left: `${split}%` }} aria-hidden="true" />
        <span className="preview-badge top-1.5 left-1.5" aria-hidden="true">
          Before
        </span>
        <span className="preview-badge top-1.5 right-1.5" aria-hidden="true">
          After
        </span>
        <input
          type="range"
          min={0}
          max={100}
          value={split}
          aria-label="How much of the picture shows as it was before"
          className="compare-range"
          onChange={(event) => {
            setSplit(event.target.valueAsNumber);
          }}
        />
      </div>
    </>
  );
}
