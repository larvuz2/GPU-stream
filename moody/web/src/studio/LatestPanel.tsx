/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The body of the Latest module of the right column: the newest version of the piece, at hand
 * whatever the conversation has moved on to.
 *
 * It shows the newest version the session showed (`versions` in `transcript.ts`: the previews
 * the agent called a version, or failing one the newest video or sound) and, under it, one line:
 * the version's name, and three controls that lead to where it was shown in the conversation,
 * hand its file to the person to keep under an address signed as it is clicked ({@link FileLink}),
 * and put it on the full screen. Where there are several versions, the name is a button that
 * opens a menu of them all, the newest first: the one chosen shows in the newest one's place
 * until the person chooses again or a newer version arrives.
 *
 * A video plays in the studio's quiet player and a sound in the browser's own ({@link MediaView}).
 * A video's frame takes the clip's shape (`videoShape.ts`), its height kept to the smaller of 60%
 * of the window and 26rem so a vertical clip stands in the panel's middle rather than filling its
 * width.
 * A document the agent named a version shows a preview in the player's place
 * ({@link DocumentPreview}). A picture or a PDF opens in the studio's media viewer (`viewer/`) by
 * the button at the frame's corner, where it zooms, and a PDF's pages scroll.
 *
 * Full screen is the browser's own, asked of the player's frame: a video, a picture, or a
 * document fills the screen, and a sound, which has nothing to fill it with, is shown under the
 * version's name. A browser that offers none (a phone's, which gives a video its own full screen
 * control) is not offered the button. Nothing plays by itself.
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import {
  AudioLines,
  Check,
  ChevronDown,
  Download,
  Film,
  FileText,
  Image,
  Maximize2,
  MessageSquare,
  type LucideIcon,
} from 'lucide-react';
import type { Media } from '../lib/api';
import { cx } from '../lib/cx';
import { FileLink } from './FileLink';
import { MadeWithButton } from './MadeWith';
import { MediaView } from './MediaView';
import { Menu } from './Menu';
import { Prose } from './Prose';
import { versionName, type Version } from './transcript';
import { useVideoShape } from './videoShape';
import { viewerItems } from './viewer/items';
import { ExpandButton } from './viewer/Viewable';

/** The icon that says what kind of file a version is. */
const KIND_ICONS: Readonly<Record<Media['kind'], LucideIcon>> = {
  video: Film,
  audio: AudioLines,
  image: Image,
  file: FileText,
};

/** The documents whose opening a preview reads, by extension, and how it draws them. */
const TEXT_FORMATS: ReadonlyMap<string, 'markdown' | 'text'> = new Map([
  ['md', 'markdown'],
  ['markdown', 'markdown'],
  ['txt', 'text'],
]);

/** The most of a text document's opening that its preview reads, in characters. */
const OPENING = 4000;

/** Props of {@link LatestBody}. */
interface LatestBodyProps {
  /** The versions the session showed, the newest first. */
  versions: readonly Version[];
  /** Leads to where a version was shown in the conversation. */
  onShow: (version: Version) => void;
}

/**
 * Renders the version on show with its player, and the line under it.
 *
 * @param props The component's props.
 * @returns The module's body, or nothing while there is no version.
 */
export function LatestBody({ versions, onShow }: LatestBodyProps) {
  const frame = useRef<HTMLDivElement>(null);
  // The version chosen in the menu shows until a newer one arrives, which the newest's key tells.
  const [picked, setPicked] = useState<{ key: string; newest: string } | null>(null);
  const newest = versions[0];
  const playing =
    newest === undefined
      ? undefined
      : ((picked?.newest === newest.key ? versions.find((version) => version.key === picked.key) : undefined) ?? newest);
  const shape = useVideoShape(playing?.key ?? '', playing?.aspect ?? undefined);
  if (newest === undefined || playing === undefined) {
    return null;
  }
  const name = versionName(playing);
  const video = playing.media.kind === 'video';

  return (
    <div className="grid grid-cols-1 gap-2">
      <div
        ref={frame}
        className={cx('latest-frame group relative', video && 'video-fit mx-auto [--video-tall:min(60dvh,26rem)]')}
        style={video ? shape.style : undefined}
        data-kind={playing.media.kind}
      >
        {video ? null : <ExpandButton items={viewerItems([playing.media], name)} className="top-2 right-2" />}
        <p className="latest-name text-2xl font-semibold tracking-tight">{name}</p>
        {playing.media.kind === 'file' ? (
          <DocumentPreview key={playing.key} media={playing.media} name={name} />
        ) : (
          <MediaView
            key={playing.key}
            media={playing.media}
            label={name}
            className={playing.media.kind === 'audio' ? 'border-0 bg-transparent [&>span]:hidden' : video ? 'video-shape' : 'aspect-video w-full'}
            onShape={shape.onShape}
          />
        )}
      </div>
      <div className="flex items-center gap-1">
        <div className="min-w-0 flex-1">
          {versions.length < 2 ? (
            <p className="truncate px-1 text-sm">{name}</p>
          ) : (
            <Menu
              label={`${name}, one of ${String(versions.length)} versions`}
              trigger={
                <>
                  <span className="truncate">{name}</span>
                  <ChevronDown className="size-3.5 flex-none text-faint" aria-hidden="true" />
                </>
              }
              triggerClassName="latest-pick"
              placement="below-start"
              menuClassName="w-72 max-w-[calc(100vw-2rem)]"
              items={
                <>
                  {versions.map((version) => {
                    const Icon = KIND_ICONS[version.media.kind];
                    return (
                      <button
                        key={version.key}
                        type="button"
                        role="menuitem"
                        className="menu-item"
                        aria-current={version === playing ? 'true' : undefined}
                        onClick={() => {
                          setPicked(version === newest ? null : { key: version.key, newest: newest.key });
                        }}
                      >
                        <Icon aria-hidden="true" />
                        <span className="min-w-0 flex-1 truncate">{versionName(version)}</span>
                        {version === newest ? <span className="text-xs text-faint">Latest</span> : null}
                        {version === playing ? (
                          <>
                            <Check aria-hidden="true" />
                            <span className="sr-only">, showing</span>
                          </>
                        ) : (
                          <span className="size-4 flex-none" />
                        )}
                      </button>
                    );
                  })}
                </>
              }
            />
          )}
        </div>
        <button
          type="button"
          className="icon-btn icon-btn-sm"
          aria-label="Show it in the conversation"
          title="Show it in the conversation"
          onClick={() => {
            onShow(playing);
          }}
        >
          <MessageSquare aria-hidden="true" />
        </button>
        <MadeWithButton media={playing.media} />
        <FileLink download={playing.media} className="icon-btn icon-btn-sm" aria-label="Download" title="Download">
          <Download aria-hidden="true" />
        </FileLink>
        {document.fullscreenEnabled ? (
          <button
            type="button"
            className="icon-btn icon-btn-sm"
            aria-label="Full screen"
            title="Full screen"
            onClick={() => {
              frame.current?.requestFullscreen().catch(() => {
                // Refused by the browser: the player stays where it is.
              });
            }}
          >
            <Maximize2 aria-hidden="true" />
          </button>
        ) : null}
      </div>
    </div>
  );
}

/**
 * Reads the opening of a text file, taking no more of it than the preview shows: a document may
 * run to megabytes, and the preview is its first lines.
 *
 * @param response The file's response.
 * @returns Its first `OPENING` characters, or fewer where it is shorter.
 */
async function openingOf(response: Response): Promise<string> {
  const reader = response.body?.getReader();
  if (reader === undefined) {
    return (await response.text()).slice(0, OPENING);
  }
  const decoder = new TextDecoder();
  let text = '';
  while (text.length < OPENING) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    text += decoder.decode(value, { stream: true });
  }
  void reader.cancel();
  return text.slice(0, OPENING);
}

/** Props of {@link DocumentPreview}. */
interface DocumentPreviewProps {
  /** The document. */
  media: Media;
  /** The version's name. */
  name: string;
}

/**
 * Renders a preview of a document in the player's place.
 *
 * A document with a `thumb_url` (a PDF's first page, as the control plane draws it) shows that
 * picture. A Markdown file's opening is read from its address and drawn as the conversation
 * draws the agent's text ({@link Prose}), and a plain text file's opening as it is, its spacing
 * kept. Anything else, and a text that is still on its way or cannot be read, is a still tile of
 * the kind's icon and the document's name: never a loading animation. The site's content
 * security policy lets the page read any `https:` address (`connect-src`) and show any `https:`
 * picture (`img-src`), and embeds no document (`object-src 'none'`), which is why a PDF is shown
 * by its picture.
 *
 * @param props The component's props.
 * @returns The preview.
 */
function DocumentPreview({ media, name }: DocumentPreviewProps) {
  const [opening, setOpening] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const extension = /\.([a-z]+)$/i.exec(media.name ?? new URL(media.url, window.location.href).pathname)?.[1] ?? '';
  const format = media.thumb_url === undefined ? (TEXT_FORMATS.get(extension.toLowerCase()) ?? null) : null;
  const url = media.url;

  useEffect(() => {
    if (format === null) {
      return;
    }
    const leaving = new AbortController();
    fetch(url, { signal: leaving.signal })
      .then((response) => (response.ok ? openingOf(response) : null))
      .then((text) => {
        if (text !== null) {
          setOpening(text);
        }
      })
      .catch(() => {
        // Gone, or the page moved on: the tile stays.
      });
    return () => {
      leaving.abort();
    };
  }, [url, format]);

  if (media.thumb_url !== undefined && !failed) {
    return (
      <img
        src={media.thumb_url}
        alt={name}
        decoding="async"
        className="latest-page"
        onError={() => {
          setFailed(true);
        }}
      />
    );
  }
  if (opening !== null && format !== null) {
    return (
      <div className="latest-doc" role="document" aria-label={name}>
        {format === 'markdown' ? <Prose text={opening} /> : <pre className="mono text-[0.6875rem]">{opening}</pre>}
      </div>
    );
  }
  return (
    <div className="grid aspect-video w-full place-content-center justify-items-center gap-2 p-4 text-xs text-faint">
      <FileText className="size-6" aria-hidden="true" />
      <span className="max-w-full truncate">{name}</span>
    </div>
  );
}
