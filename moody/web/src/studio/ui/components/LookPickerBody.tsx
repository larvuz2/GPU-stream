/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The `look_picker` input's body: a showcase (`showcase/Showcase.tsx`) with the tabs Style,
 * Lighting, and Color, one pick on each, and the picks in a row under it (`LookPicks.tsx`).
 *
 * The card opens with the first of each list picked, the agent's recommendation (`values.ts`), so
 * its button sends an answer before anything is touched, and picking only marks a card: the person
 * moves between tabs, by their pills or by a pick in the row, or presses the button. A list the card
 * leaves out leaves its tab out.
 *
 * Each tab holds what the card offers first and then the rest of its library behind Show more: the
 * art styles on the card's scene and then on the other, and the frames of the look library
 * (`looks/library.ts`), of people and of places. Lighting and Color have a search, behind a button
 * so the tab stays quiet, over the names, lines, and words of their frames.
 *
 * A style of the person's own is given on the Style tab (`OwnStyle.tsx`) and takes the place of the
 * picked style until a card of one is pressed again. While it is picked and its picture is still on
 * its way, the card cannot be locked in.
 * @module
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { Search, X } from 'lucide-react';
import { framesOf, restOf, searchFrames, SMALL_WIDTH, type Aspect, type LookFrame, type LookScene, type Swatch } from '../../../looks/library';
import { findStyleEntry, isArtStyle, STYLE_CATALOG, styleTint, type StyleEntry } from '../../../styles/catalog';
import { useCard } from '../context';
import { artPiece } from '../showcase/libraryTabs';
import { answerOf, type Piece, type ShowcaseTab } from '../showcase/pieces';
import { shapeOf } from '../showcase/rows';
import { Showcase } from '../showcase/Showcase';
import { flag, idOf, text, type UiNode } from '../tree';
import { isLookValue, LOOK_PARTS, type LookPart, type LookValue } from '../values';
import { useInput, type ViewProps } from '../view';
import { LookPicks, type LookPick } from './LookPicks';
import { useOwnStyle } from './OwnStyle';

/**
 * Reads one of a card's lists of identifiers.
 *
 * @param node The picker.
 * @param name The list.
 * @returns Its values, or an empty list where the card leaves it out.
 */
function listOf(node: UiNode, name: string): unknown[] {
  const list: unknown = node.props[name];
  return Array.isArray(list) ? list : [];
}

/**
 * The two colors a frame's card and pick are painted with behind its picture: a lit one and its
 * most common, so a missing picture still shows the palette.
 *
 * @param palette The frame's colors, the most common first.
 * @returns The colors, or `undefined` for a frame with none.
 */
function tintOf(palette: readonly Swatch[]): readonly [string, string] | undefined {
  const [first, second] = palette;
  return first === undefined ? undefined : [(second ?? first).hex, first.hex];
}

/**
 * A frame as a card of the showcase.
 *
 * @param frame The frame.
 * @param aspect What it shows; a palette's card carries its colors.
 * @returns The card.
 */
function framePiece(frame: LookFrame, aspect: Aspect): Piece {
  return {
    key: frame.id,
    name: frame.name,
    hint: frame.scene === 'person' ? 'on a person' : 'in a place',
    line: frame.line,
    sentence: true,
    shape: shapeOf(frame.width / frame.height),
    broad: frame.scene === 'place',
    poster: frame.picture,
    small: { src: frame.small, width: SMALL_WIDTH[frame.scene], whole: frame.width, aspect: frame.width / frame.height },
    clip: null,
    seconds: null,
    tint: tintOf(frame.palette),
    swatches: aspect === 'color' ? frame.palette : undefined,
  };
}

/**
 * The Style tab's cards: the styles offered on the card's scene, then every other art style on that
 * scene and on the other.
 *
 * @param offered The styles the card offers.
 * @param scene The card's scene.
 * @returns The tab's two lots.
 */
function styleCards(offered: readonly StyleEntry[], scene: LookScene): Pick<ShowcaseTab, 'pieces' | 'rest'> {
  const others = STYLE_CATALOG.styles.filter((entry) => isArtStyle(entry) && !offered.includes(entry));
  const scenes: readonly LookScene[] = scene === 'place' ? ['place', 'person'] : ['person', 'place'];
  return {
    pieces: offered.map((entry) => artPiece(entry, scene)),
    rest: scenes.flatMap((shown) => others.map((entry) => artPiece(entry, shown))),
  };
}

/**
 * The tab of kinds of light or of palettes: the frames offered and then the rest, or, while the
 * person searches, the frames their words match.
 *
 * @param aspect What the tab shows.
 * @param offered The frames the card offers.
 * @param scene The card's scene.
 * @param sought What they search for, or an empty string.
 * @returns The tab's cards.
 */
function frameCards(aspect: Aspect, offered: readonly LookFrame[], scene: LookScene, sought: string): Pick<ShowcaseTab, 'pieces' | 'rest'> {
  const rest = restOf(aspect, offered, scene);
  const piece = (frame: LookFrame): Piece => framePiece(frame, aspect);
  return sought === ''
    ? { pieces: offered.map(piece), rest: rest.map(piece) }
    : { pieces: searchFrames([...offered, ...rest], sought).map(piece) };
}

/**
 * Renders the picker.
 *
 * @param props The component's props.
 * @returns The picker.
 */
export function LookPickerBody({ node }: ViewProps) {
  const card = useCard();
  const input = useInput(node);
  const value: LookValue = isLookValue(input.value) ? input.value : {};
  const scene: LookScene = text(node, 'scene') === 'person' ? 'person' : 'place';
  const parts = LOOK_PARTS.filter(({ list }) => listOf(node, list).length > 0);
  const [chosen, setChosen] = useState<LookPart | null>(null);
  const open = parts.find(({ part }) => part === chosen) ?? parts[0];
  const [searching, setSearching] = useState(false);
  const [query, setQuery] = useState('');
  // The example of a style that was pressed, which its pick shows: the place or the person.
  const [pressed, setPressed] = useState<Piece | null>(null);
  const root = useRef<HTMLDivElement>(null);
  const field = useRef<HTMLInputElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  const sought = searching ? query.trim() : '';

  const offered = useMemo(
    () => ({
      style: listOf(node, 'styles').flatMap((id) => findStyleEntry(String(id)) ?? []).filter(isArtStyle),
      light: framesOf('light', listOf(node, 'lights')),
      color: framesOf('color', listOf(node, 'colors')),
    }),
    [node],
  );
  // Built apart, so a pick leaves each tab's cards, and the rows laid out from them, as they were.
  const styles = useMemo(() => styleCards(offered.style, scene), [offered, scene]);
  const lights = useMemo(() => frameCards('light', offered.light, scene, sought), [offered, scene, sought]);
  const colors = useMemo(() => frameCards('color', offered.color, scene, sought), [offered, scene, sought]);
  const cards = { style: styles, light: lights, color: colors };

  /**
   * Answers the card.
   *
   * @param next The picks.
   * @param attached Whether the files being attached go with them.
   */
  function answer(next: LookValue, attached: boolean): void {
    const id = idOf(node);
    if (id !== null) {
      card.set(id, next, attached);
    }
  }

  const mine = useOwnStyle((line, hasPicture) => {
    const next: LookValue = { ...value, own: { line } };
    delete next.style;
    answer(next, hasPicture);
  });

  const waiting = value.own !== undefined && card.attachments !== null && (card.attachments.uploading || card.attachments.failed);
  const holdKey = `look-${node.path}`;
  const { hold } = card;
  useEffect(() => {
    hold(holdKey, waiting ? 'Your picture is not in yet.' : null);
    return () => {
      hold(holdKey, null);
    };
  }, [hold, holdKey, waiting]);

  useEffect(() => {
    if (searching) {
      field.current?.focus({ preventScroll: true });
    }
  }, [searching]);

  const picks = parts.flatMap(({ part, label }): LookPick[] => {
    if (part === 'style' && value.own !== undefined) {
      const { line } = value.own;
      // The open card's picks are names to move by; the locked card's row is what keeps their line.
      const said = line === '' ? 'Your picture' : `“${line}”`;
      return [{ part, label, name: card.locked ? said : 'Your own', picture: null }];
    }
    const picked = value[part];
    if (picked === undefined) {
      return [];
    }
    if (part === 'style') {
      const entry = findStyleEntry(picked.id);
      const shown = entry === undefined ? undefined : pressed?.answer === entry.id ? pressed : artPiece(entry, scene);
      return [
        { part, label, name: picked.name, picture: shown?.poster ?? null, tint: entry === undefined ? undefined : styleTint(entry) },
      ];
    }
    const [frame] = framesOf(part, [picked.id]);
    return [
      {
        part,
        label,
        name: picked.name,
        picture: frame?.small ?? null,
        tint: frame === undefined ? undefined : tintOf(frame.palette),
        swatches: part === 'color' ? frame?.palette : undefined,
      },
    ];
  });

  if (card.locked) {
    return <LookPicks picks={picks} open={null} onOpen={null} />;
  }
  if (open === undefined) {
    return null;
  }

  /**
   * Opens a part's tab, with no search left over from another.
   *
   * @param part The part.
   */
  function turnTo(part: LookPart): void {
    setChosen(part);
    setSearching(false);
    setQuery('');
  }

  /**
   * Opens a part's tab from its pick, and brings the top of the cards into view where it is above it.
   *
   * @param part The part.
   */
  function show(part: LookPart): void {
    turnTo(part);
    const element = root.current;
    if (element !== null && element.getBoundingClientRect().top < 0) {
      const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      element.scrollIntoView({ block: 'start', behavior: still ? 'instant' : 'smooth' });
    }
  }

  const styleOpen = open.part === 'style';
  const own = styleOpen && flag(node, 'own') && !input.frozen;
  const name = open.label.toLowerCase();

  /** Opens the search, or closes it and drops what was typed. */
  const toggleSearch = (): void => {
    setSearching(!searching);
    setQuery('');
  };

  const search = searching ? (
    <div className="sc-lead">
      <input
        ref={field}
        type="search"
        className="ui-field"
        aria-label={`Search ${name}`}
        placeholder={open.part === 'color' ? 'Sunset, muted, green' : 'Noir, soft, sunset'}
        value={query}
        onChange={(event) => {
          setQuery(event.target.value);
        }}
        onKeyDown={(event) => {
          if (event.key === 'Escape') {
            event.preventDefault();
            toggleSearch();
            opener.current?.focus();
          }
        }}
      />
      <p className="sc-none" role="status">
        {sought !== '' && cards[open.part].pieces.length === 0 ? `No ${name} has all of those words.` : null}
      </p>
    </div>
  ) : undefined;

  const tabs = parts.map(({ part, label }): ShowcaseTab => ({ id: part, label, ...cards[part], lead: part === open.part ? search : undefined }));
  const style = value.own === undefined ? value.style?.id : undefined;

  return (
    <div ref={root} className="look">
      <Showcase
        label={input.label}
        tabs={tabs}
        borrow
        few={sought === ''}
        frames
        openTab={open.part}
        onOpenTab={(id) => {
          const next = parts.find(({ part }) => part === id);
          if (next !== undefined) {
            turnTo(next.part);
          }
        }}
        choice={{
          picked: new Set([style, value.light?.id, value.color?.id].filter((id) => id !== undefined)),
          disabled: input.frozen,
          onPick: (piece) => {
            const picked = { id: answerOf(piece), name: piece.name };
            if (open.part === 'style') {
              setPressed(piece);
              const next: LookValue = { ...value, style: picked };
              delete next.own;
              answer(next, false);
            } else {
              answer({ ...value, [open.part]: picked }, value.own !== undefined && mine.hasPicture);
            }
          },
        }}
        aside={
          styleOpen ? (
            own ? (
              mine.button
            ) : null
          ) : (
            <button ref={opener} type="button" className="sc-select" aria-expanded={searching} aria-label={`Search ${name}`} onClick={toggleSearch}>
              {searching ? <X className="size-3.5" aria-hidden="true" /> : <Search className="size-3.5" aria-hidden="true" />}
            </button>
          )
        }
        panel={own ? mine.panel : null}
      />
      <LookPicks picks={picks} open={open.part} onOpen={show} />
    </div>
  );
}
