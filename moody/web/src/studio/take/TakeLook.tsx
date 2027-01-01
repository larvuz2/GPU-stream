/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The look row of a take card: a small picture of the style the takes are written in, its name, and
 * Change, which opens the look picker's Style tab right there (`ui/components/LookPickerBody.tsx`),
 * "Your own" included. It loads with the style library, only once a card holds a look.
 *
 * The picker is drawn as on a card of its own, over a card made here of one input: the choice. It
 * closes on a pick; the card decides what a pick other than the one the takes were written in does.
 * @module
 */
import { useCallback, useId, useMemo, useState } from "react";
import { findStyleEntry } from "../../styles/catalog";
import type { TakeLook as Look } from "../../lib/api";
import { LookPicker } from "../ui/components/LookPicker";
import { CardContext, type Card } from "../ui/context";
import type { Playing } from "../ui/oneSound";
import { artPiece } from "../ui/showcase/libraryTabs";
import type { UiNode } from "../ui/tree";
import type { Attaching } from "../useAttachments";
import { choiceOf, choiceWords, shownChoice, type LookChoice } from "./take";

/** The styles the picker leads with, after the card's own: the two that lead every offer, then a spread. */
const OFFERED = ["mf-hyperreal", "mf-3d", "mf-anime", "mf-watercolor", "mf-wool", "mf-oil"];

/** Props of {@link TakeLook}. */
export interface TakeLookProps {
  /** The look the takes are written in. */
  look: Look;
  /** The look now chosen: the card's own, or another. */
  choice: LookChoice;
  /** The picture of the reference the look is taken from, where it is one. */
  picture: string | null;
  /** Whether the choice can be changed. */
  disabled: boolean;
  /** The files being attached to the next message, which a style of their own takes a picture from. */
  attachments: Attaching | null;
  /**
   * Takes another choice.
   *
   * @param choice The choice.
   * @param attached Whether the files being attached go with it.
   */
  onChoose: (choice: LookChoice, attached: boolean) => void;
  /**
   * Holds the card's buttons while a picture of theirs is on its way, or releases them.
   *
   * @param why Why they wait, or `null`.
   */
  onHold: (why: string | null) => void;
}

/**
 * Renders the look row, and the picker under it while it is open.
 *
 * @param props The component's props.
 * @returns The row.
 */
export default function TakeLook({
  look,
  choice,
  picture,
  disabled,
  attachments,
  onChoose,
  onHold,
}: TakeLookProps) {
  const uid = useId();
  const [open, setOpen] = useState(false);
  const [sounds] = useState(() => new Set<Playing>());
  const scene = look.scene === "person" ? "person" : "place";
  const entry = "id" in choice ? findStyleEntry(choice.id) : undefined;
  const poster = entry === undefined ? picture : artPiece(entry, scene).poster;
  const node = useMemo((): UiNode => {
    const styles = look.id === "" ? OFFERED : [look.id, ...OFFERED.filter((id) => id !== look.id)];
    return {
      type: "look_picker",
      path: "look",
      props: { id: "look", label: "Look", scene, styles, own: true },
      children: [],
    };
  }, [look.id, scene]);
  const value = useMemo(
    () => ("own" in choice ? { own: { line: choice.own } } : { style: choice }),
    [choice],
  );
  const hold = useCallback(
    (_key: string, why: string | null) => {
      onHold(why);
    },
    [onHold],
  );
  const card = useMemo(
    (): Card => ({
      state: { look: value },
      set: (_id, picked, attached = false) => {
        const next = choiceOf(picked);
        if (next !== null) {
          onChoose(next, attached);
          setOpen(false);
        }
      },
      media: () => null,
      frozen: disabled,
      locked: false,
      instant: false,
      upload: null,
      attachments,
      hold,
      sounds,
      title: "Look",
      words: () => choiceWords(choice),
      names: new Map(),
      uid,
    }),
    [value, disabled, attachments, hold, sounds, choice, onChoose, uid],
  );
  const panel = `${uid}-looks`;
  const written = shownChoice(look);
  return (
    <div className="take-look">
      <div className="take-look-row">
        {poster === null ? null : <img src={poster} alt="" className="take-look-picture" />}
        <p className="take-look-name">
          <span className="ui-hint">Look</span> {choiceWords(choice)}
        </p>
        {disabled ? null : (
          <button
            type="button"
            className="ui-default"
            aria-expanded={open}
            aria-controls={panel}
            aria-label={`Change the look, now ${choiceWords(written)}`}
            onClick={() => {
              setOpen((was) => !was);
            }}
          >
            {open ? "Close" : "Change"}
          </button>
        )}
      </div>
      {open && !disabled ? (
        <div id={panel}>
          <CardContext value={card}>
            <LookPicker node={node} render={() => null} />
          </CardContext>
        </div>
      ) : null}
    </div>
  );
}
