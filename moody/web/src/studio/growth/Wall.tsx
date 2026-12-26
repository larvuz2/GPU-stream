/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The wall: every post as its vertical picture, sized by how it did against the typical post, winners
 * big and weak ones small, one not judged yet at the typical size and marked "Too early".
 *
 * It is pure of its props. Where `progress` is given it draws that frame of the change from a wall of
 * equal tiles to the sized one, with no transition of its own, so a renderer can drive it; where it is
 * not, it draws the sized wall and a tile whose size changes glides to it (`growth.css`).
 * @module
 */
import { ratioText, wallLayout, type WallTile } from './figures';
import './growth.css';

/** Props of {@link Wall}. */
export interface WallProps {
  /** The posts, in the order they are placed (`wallTiles`). */
  tiles: readonly WallTile[];
  /** The wall's width in pixels. */
  width: number;
  /**
   * How far from the equal wall (0) to the sized one (1), a tile starting a little after the one
   * before it. Ratios and "Too early" fade in over the last part. Omit for the live, sized wall.
   */
  progress?: number;
  /** Opens a post. Omit for a wall that only shows. */
  onOpen?: (id: string) => void;
}

/**
 * How a tile reads: a winner at half again the typical post or better, a weak one at two thirds or
 * below, `early` while it is not judged, and `typical` between.
 *
 * @param ratio The post's ratio.
 * @returns The grade.
 */
function gradeOf(ratio: number | null): 'win' | 'weak' | 'early' | 'typical' {
  if (ratio === null) {
    return 'early';
  }
  if (ratio >= 1.5) {
    return 'win';
  }
  return ratio <= 1 / 1.5 ? 'weak' : 'typical';
}

/**
 * Says where a post stands, for a tile that has no ratio.
 *
 * @param tile The tile.
 * @returns The words.
 */
function standingText(tile: WallTile): string {
  if (tile.status === 'failed') {
    return 'Not posted';
  }
  return tile.status === 'publishing' ? 'Publishing' : 'Too early';
}

/**
 * Says a tile to a screen reader.
 *
 * @param tile The tile.
 * @returns Its name.
 */
function tileName(tile: WallTile): string {
  const how = tile.ratio === null ? standingText(tile) : `${ratioText(tile.ratio)} your typical post`;
  return [tile.title, tile.lane, how].filter((part) => part !== '').join(', ');
}

/**
 * Renders the wall.
 *
 * @param props The component's props.
 * @returns The wall.
 */
export function Wall({ tiles, width, progress, onOpen }: WallProps) {
  const driven = progress !== undefined;
  const at = progress ?? 1;
  const { boxes, height } = wallLayout(
    tiles.map((tile) => tile.ratio),
    width,
    at,
  );
  const shown = Math.min(1, Math.max(0, (at - 0.6) / 0.4));
  return (
    <ul className="wall" data-driven={driven} style={{ height }} aria-label="Posts">
      {tiles.map((tile, index) => {
        const box = boxes[index];
        if (box === undefined) {
          return null;
        }
        const grade = gradeOf(tile.ratio);
        const body = (
          <>
            {tile.poster === null ? (
              <span className="wall-blank">{tile.title}</span>
            ) : (
              <img src={tile.poster} alt="" decoding="async" />
            )}
            <span className="wall-mark" style={{ opacity: shown }} aria-hidden="true">
              <span className="wall-ratio">{tile.ratio === null ? standingText(tile) : ratioText(tile.ratio)}</span>
              {box.width >= 190 && tile.lane !== '' ? <span className="wall-lane">{tile.lane}</span> : null}
            </span>
          </>
        );
        return (
          <li
            key={tile.id}
            className="wall-cell"
            style={{ width: box.width, height: box.height, transform: `translate(${box.x}px, ${box.y}px)` }}
          >
            {onOpen === undefined ? (
              <div className="wall-tile" data-grade={grade}>
                {body}
              </div>
            ) : (
              <button
                type="button"
                className="wall-tile"
                data-grade={grade}
                data-post={tile.id}
                aria-label={tileName(tile)}
                title={tileName(tile)}
                onClick={() => {
                  onOpen(tile.id);
                }}
              >
                {body}
              </button>
            )}
          </li>
        );
      })}
    </ul>
  );
}
