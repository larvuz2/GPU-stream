/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A style's picture, wherever the style library is shown: the AI video maker page's explorer and
 * the studio's style picker card draw every style with it.
 *
 * The frame is painted in the style's colors (`styleTint`), which is what shows where a file is
 * slow or missing; its poster, lazy and sized from the catalog so nothing moves as it loads, covers
 * them, and a poster that fails is taken out rather than shown broken. Every frame keeps one wide
 * shape so a grid stays even: a tall poster (Moody's own films are vertical) is shown whole in it,
 * centered over the same picture blurred and dimmed to fill the frame, a backdrop painted once the
 * poster has loaded, from the image already fetched, so the colors never show beside a picture.
 * The clip plays over the poster the same way while its tile asks it to, muted and looping,
 * mounted only then and shown only once it is playing, so a frame never goes black. No media is a
 * link, and the clip has no browser controls, which would offer its file.
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import { cx } from '../lib/cx';
import { mediaImage, mediaUrl, styleTint, type StyleEntry } from './catalog';
import './library.css';

/** Props of {@link StyleFrame}. */
interface StyleFrameProps {
  /** The style. */
  entry: StyleEntry;
  /** Whether its clip plays. */
  playing: boolean;
  /** Whether the frame is a detail's, which is shown at the clip's own proportions. */
  large?: boolean;
  /** Whether the poster is fetched at once rather than as it nears the screen. */
  eager?: boolean;
  /** Called when its clip cannot be played, so it is not offered again. */
  onClipFailed?: () => void;
}

/**
 * Renders a style's picture: its colors, its poster over them, and its clip over the poster while
 * it plays, shown once its first frame is drawn. Once the poster has loaded the frame is marked
 * `data-loaded`, which hides the colors and, for a tall picture, paints the blurred backdrop.
 *
 * @param props The component's props.
 * @returns The frame.
 */
export function StyleFrame({ entry, playing, large = false, eager = false, onClipFailed }: StyleFrameProps) {
  const [posterFailed, setPosterFailed] = useState(false);
  const [posterLoaded, setPosterLoaded] = useState(false);
  const [drawn, setDrawn] = useState(false);
  const video = useRef<HTMLVideoElement>(null);
  const [first, second] = styleTint(entry);
  const tall = entry.height > entry.width;

  if (!playing && drawn) {
    setDrawn(false);
  }

  useEffect(() => {
    const element = video.current;
    if (element === null || !playing) {
      return;
    }
    // Set on the element, since React does not write `muted` as an attribute and only a muted clip may start by itself.
    element.muted = true;
    element.play().catch(() => undefined);
  }, [playing]);

  return (
    <span
      className={cx('sx-frame', large && 'sx-frame-large')}
      data-tall={tall ? '' : undefined}
      data-loaded={posterLoaded ? '' : undefined}
      style={{
        '--sx-a': first,
        '--sx-b': second,
        '--sx-ratio': String(entry.width / entry.height),
        '--sx-poster': tall ? mediaImage(entry.poster) : undefined,
      }}
    >
      {posterFailed ? null : (
        <img
          ref={(image) => {
            // A poster that settled before the page was hydrated fired its events with no one listening.
            if (image?.complete === true) {
              if (image.naturalWidth === 0) {
                setPosterFailed(true);
              } else {
                setPosterLoaded(true);
              }
            }
          }}
          src={mediaUrl(entry.poster)}
          alt=""
          width={entry.width}
          height={entry.height}
          loading={eager ? 'eager' : 'lazy'}
          decoding="async"
          draggable={false}
          onLoad={() => {
            setPosterLoaded(true);
          }}
          onError={() => {
            setPosterFailed(true);
          }}
        />
      )}
      {playing ? (
        <video
          ref={video}
          className={cx(drawn && 'sx-video-on')}
          src={mediaUrl(entry.clip)}
          poster={mediaUrl(entry.poster)}
          width={entry.width}
          height={entry.height}
          preload="auto"
          muted
          loop
          playsInline
          disablePictureInPicture
          disableRemotePlayback
          controlsList="nodownload noplaybackrate"
          onPlaying={() => {
            setDrawn(true);
          }}
          onError={() => {
            onClipFailed?.();
          }}
          onContextMenu={(event) => {
            event.preventDefault();
          }}
        />
      ) : null}
    </span>
  );
}
