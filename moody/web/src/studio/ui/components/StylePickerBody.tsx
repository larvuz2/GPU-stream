/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `style_picker` input's body: the styles the agent offers as a showcase
 * (`showcase/Showcase.tsx`), more of their kind behind its other tabs, and a style of the person's
 * own beside them.
 *
 * What is offered decides what the other tabs hold (`showcase/libraryTabs.ts`). Art styles, for a
 * video of filmed or animated scenes, come with the rest of the art styles by group, and nothing to
 * search, since there are few. Drawn styles come with all the drawn ones: the ones that suit an
 * explainer, all of them, with a search that finds a style by its name, its example, or any of its
 * tags, and each visual style. A style picked anywhere answers the card as an offered one does, and
 * takes the first place once the card is locked.
 *
 * Which example of an art style was pressed, the place or the person, is no part of the answer, so
 * the locked card keeps that example for as long as this page is open, and after that the one the
 * card's `scene` names. The others beside it are shown on the same scene, so the row is of one shape.
 *
 * A style of their own is a picture, a line, or both (`OwnStyle.tsx`).
 *
 * The answer is `{id, name}` for a style of the library and `{own: true, line}` for their own
 * (`values.ts`).
 * @module
 */
import { useDeferredValue, useMemo, useState } from 'react';
import { isString } from '../../../lib/narrow';
import {
  DRAWN_STYLES,
  findStyleEntry,
  isArtStyle,
  searchStyles,
  styleCount,
  type StyleEntry,
  type StyleScene,
} from '../../../styles/catalog';
import { useCard } from '../context';
import { artPiece, artTabs, offersArt, styleTabs } from '../showcase/libraryTabs';
import { answerOf, type Piece } from '../showcase/pieces';
import { Showcase } from '../showcase/Showcase';
import { flag, idOf, text, type UiNode } from '../tree';
import { useInput, type ViewProps } from '../view';
import { isOwnStyle, isPickedStyle, type OwnStyle } from '../values';
import { useOwnStyle } from './OwnStyle';

/** The key of the card a locked picker shows for a style of the person's own. */
const OWN = 'own';

/** What the examples of an art style show. */
const SCENES: readonly StyleScene[] = ['place', 'person'];

/**
 * Reads the styles a picker offers, in its order, each once, leaving out any the library lacks.
 *
 * @param node The picker.
 * @returns The styles.
 */
function offeredStyles(node: UiNode): StyleEntry[] {
  const ids = node.props.styles;
  if (!Array.isArray(ids)) {
    return [];
  }
  const entries: StyleEntry[] = [];
  for (const id of ids) {
    const entry = isString(id) ? findStyleEntry(id) : undefined;
    if (entry !== undefined && !entries.includes(entry)) {
      entries.push(entry);
    }
  }
  return entries;
}

/**
 * A style of the person's own as the card a locked picker keeps it as: words alone.
 *
 * @param own Their style.
 * @returns The card.
 */
function ownPiece(own: OwnStyle): Piece {
  return {
    key: OWN,
    name: 'Your own style',
    line: own.line === '' ? 'Your picture' : `“${own.line}”`,
    sentence: true,
    shape: 'horizontal',
    poster: null,
    clip: null,
    seconds: null,
  };
}

/**
 * The style that was picked, as the card a locked picker keeps it as.
 *
 * @param entry The style.
 * @param pressed The key of the card that was pressed for it, or `null` where this page did not see it pressed.
 * @param asked The scene the card shows its offered styles on.
 * @returns The card: for an art style the example that was pressed, or the one on the scene asked for.
 */
function pickedPiece(entry: StyleEntry, pressed: string | null, asked: StyleScene): Piece | null {
  if (isArtStyle(entry)) {
    const pieces = SCENES.map((scene) => artPiece(entry, scene));
    return pieces.find((piece) => piece.key === pressed) ?? artPiece(entry, asked);
  }
  return styleTabs([entry], [])[0]?.pieces[0] ?? null;
}

/**
 * Renders the picker.
 *
 * @param props The component's props.
 * @returns The picker.
 */
export function StylePickerBody({ node }: ViewProps) {
  const card = useCard();
  const input = useInput(node);
  const asked: StyleScene = text(node, 'scene') === 'person' ? 'person' : 'place';
  const own = flag(node, 'own') && !input.frozen;
  const [query, setQuery] = useState('');
  const [pressed, setPressed] = useState<string | null>(null);
  const sought = useDeferredValue(query);

  const pickedId = isPickedStyle(input.value) ? input.value.id : isOwnStyle(input.value) ? OWN : null;
  const picked = pickedId === null ? undefined : findStyleEntry(pickedId);
  const kept = isOwnStyle(input.value) ? ownPiece(input.value) : picked === undefined ? null : pickedPiece(picked, pressed, asked);

  const offered = useMemo(() => offeredStyles(node), [node]);
  const art = offersArt(offered);
  const found = useMemo(() => searchStyles(DRAWN_STYLES, sought), [sought]);
  // The others of a locked row are the offered ones, on the scene of the one it keeps.
  const scene: StyleScene = card.locked && kept !== null ? (kept.shape === 'vertical' ? 'person' : 'place') : asked;
  const tabs = useMemo(
    () => (art ? artTabs(offered, scene).slice(0, card.locked ? 1 : undefined) : styleTabs(offered, found)),
    [art, offered, scene, card.locked, found],
  );

  const mine = useOwnStyle((line, hasPicture) => {
    const id = idOf(node);
    if (id !== null) {
      card.set(id, { own: true, line }, hasPicture);
    }
  });

  const search = (
    <div className="sc-lead">
      <input
        type="search"
        className="ui-field"
        aria-label="Search the styles"
        placeholder={`Search ${styleCount(DRAWN_STYLES.length)}`}
        value={query}
        onChange={(event) => {
          setQuery(event.target.value);
        }}
      />
      {found.length === 0 ? <p className="sc-none">No style has all of those words.</p> : null}
    </div>
  );

  return (
    <Showcase
      label={input.label}
      tabs={tabs.map((tab) => (tab.id === 'all' ? { ...tab, lead: search } : tab))}
      borrow
      few={art}
      frames
      kept={card.locked ? kept : undefined}
      choice={{
        picked: pickedId,
        disabled: input.frozen,
        onPick: (piece) => {
          setPressed(piece.key);
          input.set({ id: answerOf(piece), name: piece.name });
        },
      }}
      aside={own ? mine.button : null}
      panel={own ? mine.panel : null}
    />
  );
}
