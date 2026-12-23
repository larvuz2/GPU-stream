/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A service's mark in its own colors on a small square tile, as the connect dialog's rows open with
 * (`Connections.tsx`), from the colors of `brandTiles.ts`.
 * @module
 */
import { brandTile } from './brandTiles';
import { SocialMark } from './SocialMarks';

/** Props of {@link BrandTile}. */
interface BrandTileProps {
  /** The identifier of the service's mark. */
  mark: string;
  /** The service's name, whose first letter stands in where there is no mark for it. */
  name: string;
}

/**
 * Renders a service's tile; one with no colors of its own yet stands on the studio's plain tile,
 * in one ink.
 *
 * @param props The component's props.
 * @returns The tile, hidden from assistive technology: the name beside it says it.
 */
export function BrandTile({ mark, name }: BrandTileProps) {
  const tile = brandTile(mark);
  if (tile === undefined) {
    return (
      <span className="brand-tile" aria-hidden="true">
        <SocialMark network={mark} name={name} />
      </span>
    );
  }
  const side = tile.box ?? 24;
  return (
    <span className="brand-tile" style={{ background: tile.background }} aria-hidden="true">
      <svg viewBox={`0 0 ${String(side)} ${String(side)}`}>
        {tile.layers.map(({ d, fill, stroke, offset = 0 }) => (
          <path
            key={`${fill} ${d}`}
            d={d}
            fill={fill}
            stroke={stroke}
            transform={offset === 0 ? undefined : `translate(${String(offset)} ${String(offset)})`}
          />
        ))}
      </svg>
    </span>
  );
}
