/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The picks of a look, side by side, each a small picture with its part and its name.
 *
 * On an open card the row stays at the foot of the view while the person looks through the cards,
 * and each pick is a button that opens its tab; the open tab's is outlined in chalk, since lime
 * marks what was picked and all of these are. On a locked card it is the card's short row, its
 * pictures larger and nothing to press.
 * @module
 */
import { useState } from 'react';
import { ImagePlus } from 'lucide-react';
import type { Swatch } from '../../../looks/library';
import type { LookPart } from '../values';

/** One pick. */
export interface LookPick {
  part: LookPart;
  /** The part's name, as its tab says it. */
  label: string;
  /** What is picked. */
  name: string;
  /** The address of its picture, or `null` for a style in the person's own words. */
  picture: string | null;
  /** The two colors behind its picture, which stay where the picture is missing. */
  tint?: readonly [string, string];
  /** The palette's colors, for a color. */
  swatches?: readonly Swatch[];
}

/** Props of {@link LookPicks}. */
interface LookPicksProps {
  /** The picks, in the order of the tabs. */
  picks: readonly LookPick[];
  /** The part whose tab is open. */
  open: LookPart | null;
  /** Opens a part's tab, or `null` for a locked card. */
  onOpen: ((part: LookPart) => void) | null;
}

/**
 * A pick's picture, or the colors that stand in for it, hidden from assistive technology since the
 * name beside it says what it is.
 *
 * @param props The component's props.
 * @returns The picture.
 */
function Thumb({ pick }: { pick: LookPick }) {
  const [missing, setMissing] = useState<string | null>(null);
  return (
    <span className="look-thumb" aria-hidden="true" style={{ '--sc-a': pick.tint?.[0], '--sc-b': pick.tint?.[1] }}>
      {pick.picture === null ? <ImagePlus className="size-4" /> : null}
      {pick.picture !== null && pick.picture !== missing ? (
        <img
          src={pick.picture}
          alt=""
          loading="lazy"
          decoding="async"
          draggable={false}
          onError={() => {
            setMissing(pick.picture);
          }}
        />
      ) : null}
      {pick.swatches === undefined ? null : (
        <span className="look-strip">
          {pick.swatches.map((swatch) => (
            <span key={swatch.hex} style={{ flexGrow: swatch.share, background: swatch.hex }} />
          ))}
        </span>
      )}
    </span>
  );
}

/**
 * Renders the picks.
 *
 * @param props The component's props.
 * @returns The row.
 */
export function LookPicks({ picks, open, onOpen }: LookPicksProps) {
  return (
    <ul className="look-picks" data-locked={onOpen === null ? '' : undefined} aria-label="Your picks">
      {picks.map((pick) => {
        const words = (
          <>
            <Thumb pick={pick} />
            <span className="look-words">
              <span className="look-part">{pick.label}</span> <span className="look-name">{pick.name}</span>
            </span>
          </>
        );
        return (
          <li key={pick.part}>
            {onOpen === null ? (
              <span className="look-pick">{words}</span>
            ) : (
              <button
                type="button"
                className="look-pick"
                aria-current={pick.part === open ? 'true' : undefined}
                onClick={() => {
                  onOpen(pick.part);
                }}
              >
                {words}
              </button>
            )}
          </li>
        );
      })}
    </ul>
  );
}
