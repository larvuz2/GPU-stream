/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What an "unlimited" perk covers and where it stops, in plain words: the model, how long it runs
 * from the first covered generation, its fair-use caps a day and in total, what happens past them,
 * and a link to the terms.
 *
 * The caps, the days, and the unit are the perk's own, as the offers state them; nothing here is a
 * figure of its own. The pricing page's perk chip shows it one tap or hover away (`PerkChip.tsx`),
 * and the in-app cards the same.
 * @module
 */
import { countOf, dayText, unitText } from '../../lib/format';
import type { OfferPerk } from '../../lib/offers';

/** Props of {@link FairUseNote}. */
interface FairUseNoteProps {
  /** The perk. */
  perk: OfferPerk;
  /** Where the offer terms are. */
  termsUrl: string;
}

/**
 * Renders the note.
 *
 * @param props The component's props.
 * @returns The note's sentences and the terms link.
 */
export function FairUseNote({ perk, termsUrl }: FairUseNoteProps) {
  const what = perk.kind === 'image' ? 'images' : 'video';
  return (
    <>
      <span className="block font-semibold text-fg">{perk.headline}</span>
      <span className="mt-1 block">
        {perk.model_label} {what} made in the studio cost no credits for {countOf(perk.days, 'day')} from your first
        one{perk.new_subscribers_only ? ', for new subscribers' : ''}. Start by {dayText(perk.ends_at)}.
      </span>
      <span className="mt-1 block">
        Fair use: {unitText(perk.day_cap, perk.unit)} a day, {unitText(perk.period_cap, perk.unit)} in total. Past
        that, normal credit prices apply.
      </span>
      <a className="link mt-1.5 inline-block" href={termsUrl}>
        Offer terms
      </a>
    </>
  );
}
