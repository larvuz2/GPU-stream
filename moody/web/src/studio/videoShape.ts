/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The shape a video's box takes: the clip's own, so a vertical, a square, or an ultra-wide clip
 * fills its box with no bars, as a wide one does.
 *
 * The shape comes from the earliest source that knows it, each later one correcting it:
 *
 * 1. the size the caller holds before anything loads, such as a preview's `width` and `height`,
 *    which draws the box in its shape from the start;
 * 2. the poster's own size once it has loaded, the first frame the control plane drew at a smaller
 *    size, which comes before the film's metadata and is what the box shows first anyway;
 * 3. the video's own size once its metadata has loaded (`videoWidth`, `videoHeight`).
 *
 * The player reports the last two (`VideoPlayer`'s `onShape`). A media file from the control plane
 * carries no size, so a tool's video starts as a wide box and settles on the poster's shape as
 * soon as the small picture has loaded, before the play button is pressed. A later report
 * that differs by less than {@link SAME_SHAPE} is taken as the same shape, so a poster scaled to
 * whole pixels does not move the box when the metadata comes.
 *
 * The box is sized in CSS (`video-player.css`): the element that holds the player and what is
 * drawn under it carries `video-fit` and the shape as `--video-aspect` ({@link VideoShape.style}),
 * which makes it as wide as its column but no wider than the shape at the tallest a video may
 * stand (`--video-tall`, the smaller of 70% of the window's height and 30rem, which a caller can
 * set lower); the player inside carries `video-shape`, which gives it the shape at that width.
 * @module
 */
import { useCallback, useState, type CSSProperties } from 'react';

/** The shape of a box whose video's shape is not known yet: a wide one. */
export const WIDE_ASPECT = 16 / 9;

/** How far apart, as a fraction, two shapes may be and still be taken as one. */
const SAME_SHAPE = 0.01;

/**
 * A shape as width over height, from a size.
 *
 * @param width The width, where known.
 * @param height The height, where known.
 * @returns The shape, or `undefined` where either side is missing or not more than 0.
 */
export function aspectOf(width: number | null | undefined, height: number | null | undefined): number | undefined {
  return width != null && height != null && width > 0 && height > 0 ? width / height : undefined;
}

/** What {@link useVideoShape} gives a view that shows one video. */
export interface VideoShape {
  /** The shape the box takes now, width over height. */
  aspect: number;
  /** Hands the hook a shape the player found, to pass to `VideoPlayer`'s or `MediaView`'s `onShape`. */
  onShape: (aspect: number) => void;
  /** The style that carries the shape to the box (`--video-aspect`). */
  style: CSSProperties;
}

/**
 * Follows the shape of one video for the box that shows it.
 *
 * @param source The video's address, or another key of the file shown: a shape found for one
 *   file is forgotten when the view shows another.
 * @param known The shape the caller holds before anything loads, where it holds one.
 * @returns The shape, how to report a found one, and the style that carries it.
 */
export function useVideoShape(source: string, known?: number): VideoShape {
  const [found, setFound] = useState<{ source: string; aspect: number } | null>(null);
  const onShape = useCallback(
    (aspect: number): void => {
      setFound((held) => {
        const shown = held !== null && held.source === source ? held.aspect : known;
        return shown !== undefined && Math.abs(shown / aspect - 1) < SAME_SHAPE ? held : { source, aspect };
      });
    },
    [source, known],
  );
  const aspect = (found !== null && found.source === source ? found.aspect : undefined) ?? known ?? WIDE_ASPECT;
  return { aspect, onShape, style: { '--video-aspect': aspect } };
}
