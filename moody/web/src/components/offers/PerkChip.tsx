/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A perk on a plan's card, such as "Unlimited Nano Banana 3 for 30 days", with its fair-use caps one
 * tap or hover away.
 *
 * The chip is a button that opens a small note under it ({@link FairUseNote}): pointing at it opens
 * the note as well, for a mouse, and Escape or a tap elsewhere closes it. The button says whether the
 * note is open (`aria-expanded`) and names it (`aria-controls`), so a screen reader reaches the caps
 * the same way; nothing about "unlimited" is said without the caps beside it.
 * @module
 */
import { Infinity as Unlimited } from 'lucide-react';
import { useEffect, useId, useRef, useState } from 'react';
import { countOf } from '../../lib/format';
import type { OfferPerk } from '../../lib/offers';
import { FairUseNote } from './FairUseNote';

/** Props of {@link PerkChip}. */
interface PerkChipProps {
  /** The perk. */
  perk: OfferPerk;
  /** Where the offer terms are. */
  termsUrl: string;
}

/**
 * Renders the chip and its note.
 *
 * @param props The component's props.
 * @returns The chip.
 */
export function PerkChip({ perk, termsUrl }: PerkChipProps) {
  const [open, setOpen] = useState(false);
  const noteId = useId();
  const box = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    /**
     * Closes the note on a tap outside the chip.
     *
     * @param event The pointer going down.
     */
    const onPointer = (event: PointerEvent): void => {
      if (event.target instanceof Node && box.current?.contains(event.target) !== true) {
        setOpen(false);
      }
    };
    /**
     * Closes the note on Escape.
     *
     * @param event The key.
     */
    const onKey = (event: KeyboardEvent): void => {
      if (event.key === 'Escape') {
        setOpen(false);
      }
    };
    document.addEventListener('pointerdown', onPointer);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('pointerdown', onPointer);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  return (
    <span ref={box} className="offer-perk" data-open={open}>
      <button
        type="button"
        className="offer-perk-chip"
        aria-expanded={open}
        aria-controls={noteId}
        onClick={() => {
          setOpen((shown) => !shown);
        }}
      >
        <Unlimited className="size-3.5 flex-none" aria-hidden="true" />
        <span>
          Unlimited {perk.model_label} for {countOf(perk.days, 'day')}
        </span>
        <span className="offer-perk-more">Fair use</span>
      </button>
      <span id={noteId} role="note" className="offer-perk-note">
        <FairUseNote perk={perk} termsUrl={termsUrl} />
      </span>
    </span>
  );
}
