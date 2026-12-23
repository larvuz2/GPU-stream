/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A clip that plays over its own still picture, as moving decoration: muted, looping, and with no
 * controls.
 *
 * It is mounted only while it plays, and shows itself only once it draws, so the picture under it
 * is what is seen until then and the frame never goes black. The browser's own controls stay
 * away, its menu with them, since they would offer the file.
 * @module
 */
import { useEffect, useRef, useState } from 'react';

/** Props of {@link SilentClip}. */
interface SilentClipProps {
  /** The clip's address. */
  src: string;
  /** The address of the picture it covers, where there is one. */
  poster?: string;
  /** Its width in pixels, where known. */
  width?: number;
  /** Its height in pixels, where known. */
  height?: number;
  /** The class it takes once it draws, which shows it. */
  drawnClassName: string;
  /** Called when it cannot be played, so it is not offered again. */
  onFailed?: () => void;
  /** Called when the browser does not let it start by itself. */
  onRefused?: () => void;
}

/**
 * Renders the clip, playing.
 *
 * @param props The component's props.
 * @returns The video.
 */
export function SilentClip({ src, poster, width, height, drawnClassName, onFailed, onRefused }: SilentClipProps) {
  const video = useRef<HTMLVideoElement>(null);
  const refused = useRef(onRefused);
  const [drawn, setDrawn] = useState(false);

  useEffect(() => {
    refused.current = onRefused;
  }, [onRefused]);

  useEffect(() => {
    const element = video.current;
    if (element === null) {
      return;
    }
    // Set on the element, since React does not write `muted` as an attribute and only a muted clip may start by itself.
    element.muted = true;
    element.play().catch((reason: unknown) => {
      if (reason instanceof DOMException && reason.name === 'NotAllowedError') {
        refused.current?.();
      }
    });
  }, [src]);

  return (
    <video
      ref={video}
      className={drawn ? drawnClassName : undefined}
      src={src}
      poster={poster}
      width={width}
      height={height}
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
        onFailed?.();
      }}
      onContextMenu={(event) => {
        event.preventDefault();
      }}
    />
  );
}
