/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A picture of the landing page, shown in its own colors from the first paint, and taken out of
 * the page when its file cannot be loaded.
 *
 * A file with smaller copies offers them as a `srcset`, and the caller says how wide it is shown.
 * It carries its file's `width` and `height`, so its box is reserved before a byte arrives, and is
 * lazy unless it is the page's first visual. Its frame (the classes around it) paints a gradient,
 * so a picture that fails leaves a finished panel instead of a broken image. On a prerendered page
 * an image can fail before React attaches its handlers, and the browser reports `error` once, so
 * the picture also checks itself as it mounts: a finished image with no pixels is a failed one. A
 * picture may name a second file to show in its place when the first is missing, such as art of an
 * engine where its screenshot has not been taken.
 * @module
 */
import { useState } from 'react';
import { cx } from '../lib/cx';
import type { PictureFile } from './media';

/** Props of {@link Picture}. */
interface PictureProps {
  /** The file. */
  file: PictureFile;
  /** What the picture shows; empty for one the text beside it already says. */
  alt: string;
  /** Whether it is fetched at once, for a picture in the first screen. */
  priority?: boolean;
  /** The image's classes. */
  className?: string;
  /** The file shown when the first is missing; nothing is shown when it is left out. */
  fallback?: PictureFile;
  /** How wide the picture is shown, as an `<img>`'s `sizes`, which picks among a file's `srcSet`. */
  sizes?: string;
}

/**
 * Renders the picture, or its fallback once the first file is known to be missing.
 *
 * @param props The component's props.
 * @returns The image, or nothing once every file it names is known to be missing.
 */
export function Picture({ file, alt, priority = false, className, fallback, sizes }: PictureProps) {
  const [failures, setFailures] = useState(0);
  const shown = [file, ...(fallback === undefined ? [] : [fallback])][failures];
  if (shown === undefined) {
    return null;
  }
  // A failure is counted once per file, however often the browser or the mount check reports it.
  const fail = (): void => {
    setFailures((count) => Math.max(count, failures + 1));
  };
  return (
    <img
      key={shown.src}
      ref={(image) => {
        if (image !== null && image.complete && image.naturalWidth === 0) {
          fail();
        }
      }}
      src={shown.src}
      srcSet={shown.srcSet}
      sizes={shown.srcSet === undefined ? undefined : sizes}
      alt={alt}
      width={shown.width}
      height={shown.height}
      loading={priority ? 'eager' : 'lazy'}
      fetchPriority={priority ? 'high' : 'auto'}
      decoding="async"
      className={cx('block h-auto w-full', className)}
      onError={fail}
    />
  );
}
