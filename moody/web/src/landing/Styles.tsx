/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The art styles gallery: eight portraits in eight looks, from anime to photoreal, in staggered
 * columns that drift at different speeds as the page scrolls.
 *
 * The columns are four on a wide screen and two on a narrow one, every other one set lower, so the
 * gallery reads as a hand-hung wall rather than a grid. The drift is a CSS scroll-driven animation
 * of `transform` alone (`.styles-col` in `landing.css`), each column's distance its `--drift`; where
 * the browser lacks it, or the visitor asks for reduced motion, the columns rest staggered and still.
 * @module
 */
import { cx } from '../lib/cx';
import { ART_STYLES, type ArtStyle } from './media';
import { Picture } from './Picture';
import { SectionHeading } from './SectionHeading';

/** How far each column drifts as it crosses the screen, in pixels, and how each card is turned. */
const COLUMNS = [
  { drift: '-24px', tilt: ['-1.5deg', '1deg'] },
  { drift: '36px', tilt: ['1.2deg', '-1deg'] },
  { drift: '-40px', tilt: ['-0.8deg', '1.4deg'] },
  { drift: '28px', tilt: ['1deg', '-1.3deg'] },
] as const;

/**
 * Splits the styles into columns of two, in reading order.
 *
 * @param styles The styles.
 * @returns The columns.
 */
function columnsOf(styles: readonly ArtStyle[]): ArtStyle[][] {
  const columns: ArtStyle[][] = [];
  for (let index = 0; index < styles.length; index += 2) {
    columns.push(styles.slice(index, index + 2));
  }
  return columns;
}

/**
 * Renders the section.
 *
 * @returns The section.
 */
export function Styles() {
  return (
    <section id="styles" className="section overflow-hidden" aria-labelledby="styles-title">
      <div className="shell">
        <SectionHeading
          id="styles-title"
          eyebrow="Art styles"
          title="Any style you can describe"
          lede="Anime, photoreal, clay, watercolor, and more. Name the look once, and the agent keeps it in every shot."
          centered
        />
        <ul className="styles-wall mt-14">
          {columnsOf(ART_STYLES).map((column, index) => {
            const layout = COLUMNS[index % COLUMNS.length] ?? COLUMNS[0];
            return (
              <li
                key={column[0]?.name ?? index}
                className={cx('styles-col', index % 2 === 1 && 'styles-col-low')}
                style={{ '--drift': layout.drift }}
              >
                <ul className="grid gap-4 sm:gap-5">
                  {column.map((style, row) => (
                    <li key={style.name}>
                      <figure className="style-card" style={{ '--tilt': layout.tilt[row % 2] }}>
                        <Picture file={style.picture} alt={style.alt} sizes="(min-width: 1024px) 17rem, (min-width: 640px) 44vw, 45vw" />
                        <figcaption className="style-label">{style.name}</figcaption>
                      </figure>
                    </li>
                  ))}
                </ul>
              </li>
            );
          })}
        </ul>
      </div>
    </section>
  );
}
