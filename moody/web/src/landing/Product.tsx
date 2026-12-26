/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The product, shown by real screenshots of the app: the whole studio large, then the conversation
 * and the library side by side, each with one line under it.
 *
 * Each screenshot sits in a window frame lit from behind by a soft gradient (`ShotFrame`), at its
 * own proportions. The conversation is tall and the library wide, so their columns are sized in the
 * ratio that gives the two frames one height side by side. The large
 * one starts tilted back and settles flat as it scrolls into view, and the pair drift at slightly
 * different speeds; both are CSS scroll-driven animations of `transform` alone (`landing.css`),
 * applied only where the browser supports them and never under reduced motion, so the frames rest
 * flat and still everywhere else.
 * @module
 */
import { cx } from '../lib/cx';
import { SHOTS, type PictureFile } from './media';
import { Picture } from './Picture';
import { SectionHeading } from './SectionHeading';

/** Props of {@link ShotFrame}. */
interface ShotFrameProps {
  /** The screenshot. */
  file: PictureFile;
  /** What the screenshot shows. */
  alt: string;
  /** How wide it is shown, as an `<img>`'s `sizes`. */
  sizes: string;
  /** Extra classes for the frame. */
  className?: string;
}

/**
 * Renders a screenshot in a window frame with a glow behind it.
 *
 * @param props The component's props.
 * @returns The frame.
 */
export function ShotFrame({ file, alt, sizes, className }: ShotFrameProps) {
  return (
    <div className={cx('shot-frame', className)}>
      <div className="shot-window">
        <div className="shot-bar" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>
        <div className="shot-canvas" style={{ aspectRatio: `${String(file.width)} / ${String(file.height)}` }}>
          <Picture file={file} alt={alt} sizes={sizes} />
        </div>
      </div>
    </div>
  );
}

/** A screenshot of the pair under the large one. */
interface PairShot {
  /** The screenshot. */
  file: PictureFile;
  /** What it shows. */
  alt: string;
  /** How wide it is shown, as an `<img>`'s `sizes`. */
  sizes: string;
  /** Its one line. */
  caption: string;
}

/** The conversation and the library. */
const PAIR: readonly PairShot[] = [
  {
    file: SHOTS.chat,
    alt: 'A conversation with the agent, with the pictures and clips it made in the thread',
    sizes: '(min-width: 1280px) 24.5rem, (min-width: 768px) 31vw, 90vw',
    caption: 'It asks about the big choices. Pick an option, or say it your way.',
  },
  {
    file: SHOTS.library,
    alt: 'The library panel, full of images, clips, sounds, and 3D models',
    sizes: '(min-width: 1280px) 46rem, (min-width: 768px) 59vw, 90vw',
    caption: 'Every image, clip, and sound lands in your library, ready to use again.',
  },
];

/**
 * Renders the product section.
 *
 * @returns The section.
 */
export function Product() {
  return (
    <section id="product" className="section" aria-labelledby="product-title">
      <div className="shell">
        <SectionHeading
          id="product-title"
          eyebrow="The studio"
          title="Talk to it. Watch it work."
          lede="Chat on one side, the real app on the other. The agent does the clicking, and you can take over any time."
          centered
        />
        <figure className="mt-14 sm:mt-16">
          <ShotFrame
            file={SHOTS.studio}
            alt="The studio: the chat with the agent, the app it is working in, and the project's panels"
            sizes="(min-width: 1280px) 72rem, 94vw"
            className="shot-hero"
          />
          <figcaption className="mt-6 text-center text-[0.9375rem] text-muted">
            One window: your chat, your app, and your files.
          </figcaption>
        </figure>
        <ul className="mt-12 grid grid-cols-[minmax(0,1fr)] gap-10 md:grid-cols-[minmax(0,1fr)_minmax(0,1.88fr)] md:gap-8">
          {PAIR.map((shot, index) => (
            <li key={shot.file.src}>
              <figure>
                <ShotFrame
                  file={shot.file}
                  alt={shot.alt}
                  sizes={shot.sizes}
                  className={index === 0 ? 'shot-drift-slow' : 'shot-drift-fast'}
                />
                <figcaption className="mt-5 text-[0.9375rem] text-muted">{shot.caption}</figcaption>
              </figure>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
