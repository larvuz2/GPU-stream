/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The showcase: pictures and clips as large cards under a row of tabs, one shape to a row, for
 * anything a person judges by looking at it.
 *
 * It is one view for whatever a card of the conversation puts side by side, the styles of the
 * library, the kinds of light, or the files of a project, so each of those is only the tabs it
 * hands over (`pieces.ts`). From the top it is a line with the open tab's name and how many cards it
 * has, and a menu that frames every card in one shape; the tabs; and the cards, laid out in rows by
 * `rows.ts` for the width the showcase has. It opens folded: the cards run under a fade with Show
 * more on it, which is cut into the cards themselves (a mask), so what shows through is the card
 * behind them whatever its color. A row under the fade takes no focus and no press of its own;
 * pressing anywhere on it shows more.
 *
 * A tab's cards may come in two lots, the ones offered and then the rest ({@link ShowcaseTab.rest}),
 * each laid out in rows of its own, so the offered ones open the tab whatever their shapes. Which
 * tab is open may be the caller's to say, for a card that opens one from outside the showcase.
 *
 * Opening a tab or changing the shape keeps the showcase where it is on the screen: the
 * conversation is scrolled by however much its top moved, and where the new cards are too short for
 * that, the showcase keeps the height it needs ({@link keepTop}).
 *
 * Once its card is locked the showcase is one short row: the picked card first, then a few of the
 * others, stepped back.
 * @module
 */
import { useId, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import { ChevronDown } from 'lucide-react';
import { Menu } from '../../Menu';
import { useWidth } from '../hooks';
import type { Piece, ShowcaseTab } from './pieces';
import { cardWidth, fold, GAP, RATIOS, rowsOf, type Framing, type Shape } from './rows';
import { ShowcaseCard, type Choice } from './ShowcaseCard';
import { ShowcaseTabs } from './ShowcaseTabs';
import './showcase.css';

/** The width a showcase is laid out for until its own is measured: a card's, in the conversation's column. */
const USUAL_WIDTH = 520;

/** The ways to frame the cards, as the menu lists them. */
const FRAMINGS: readonly { framing: Framing; label: string }[] = [
  { framing: 'mixed', label: 'Mixed' },
  { framing: 'vertical', label: 'Vertical' },
  { framing: 'horizontal', label: 'Horizontal' },
  { framing: 'ultrawide', label: 'Ultra-wide' },
];

/** How many cards the row of a locked showcase has room for, by the picked card's shape, in a usual and in a narrow card. */
const KEPT: Readonly<Record<Shape, readonly [number, number]>> = { vertical: [4, 3], horizontal: [3, 2], ultrawide: [2, 1] };
/** The width under which a locked showcase is the narrow one. */
const NARROW = 432;

/** The pixels of a card around the showcase, and the least height its cards are cut at. */
const CARD_REST = 320;
const LEAST_TALL = 170;

/** Props of {@link Showcase}. */
export interface ShowcaseProps {
  /** What it shows, for assistive technology. */
  label: string;
  /** Its tabs, at least one; the first is open to start with. */
  tabs: readonly ShowcaseTab[];
  /** Whether a horizontal card may fill an ultra-wide row, cropped to it (`rows.ts`). */
  borrow: boolean;
  /** Whether each tab holds a few cards, the best first, so its first card leads and every row is full (`rows.ts`). */
  few?: boolean;
  /** Whether the person may frame every card in one shape. */
  frames: boolean;
  /** How its cards answer, or `null` where it only shows. */
  choice: Choice | null;
  /** The card that was picked, for a showcase whose card is locked, or `null` where it holds no answer; absent while open. */
  kept?: Piece | null;
  /** What stands beside the menu, such as a way to answer with something of one's own. */
  aside?: ReactNode;
  /** What stands under the first line, such as what the aside opens. */
  panel?: ReactNode;
  /** The open tab's identifier, where the caller keeps it; absent where the showcase keeps its own. */
  openTab?: string;
  /** Says which tab the person opened. */
  onOpenTab?: (id: string) => void;
}

/**
 * Finds what scrolls an element.
 *
 * @param element The element.
 * @returns Its nearest ancestor that scrolls, or the page.
 */
function scrollerOf(element: Element): Element {
  for (let parent = element.parentElement; parent !== null; parent = parent.parentElement) {
    if (/auto|scroll/.test(getComputedStyle(parent).overflowY)) {
      return parent;
    }
  }
  return document.documentElement;
}

/**
 * Puts a showcase back where it stood on the screen after its cards changed.
 *
 * @param root The showcase.
 * @param panel The part whose height changed, which is made as tall as the scroll needs where the
 *   conversation has become too short to hold its place.
 * @param top Where the showcase's top was, in pixels from the window's.
 */
function keepTop(root: Element, panel: HTMLElement, top: number): void {
  panel.style.minHeight = '';
  const scroller = scrollerOf(root);
  scroller.scrollTop += root.getBoundingClientRect().top - top;
  const short = root.getBoundingClientRect().top - top;
  if (short >= 1) {
    panel.style.minHeight = `${Math.ceil(panel.offsetHeight + short)}px`;
    scroller.scrollTop += short;
  }
}

/**
 * The style of a row: how many cards share it, their shape, and the space between them.
 *
 * @param across How many cards share the row.
 * @param shape Their shape.
 * @returns The custom properties `showcase.css` lays the row out by.
 */
function rowStyle(across: number, shape: Shape): CSSProperties {
  return { '--sc-across': across, '--sc-ratio': String(RATIOS[shape]), '--sc-gap': `${GAP}px` };
}

/**
 * Renders a showcase, open or as its locked card keeps it.
 *
 * @param props The component's props.
 * @returns The showcase.
 */
export function Showcase({
  label,
  tabs,
  borrow,
  few = false,
  frames,
  choice,
  kept,
  aside,
  panel,
  openTab,
  onOpenTab,
}: ShowcaseProps) {
  const base = useId();
  const [root, measured] = useWidth<HTMLDivElement>();
  const width = measured === 0 ? USUAL_WIDTH : measured;
  const [ownId, setOwnId] = useState<string | null>(null);
  const openId = openTab ?? ownId;
  const [framing, setFraming] = useState<Framing>('mixed');
  const [pages, setPages] = useState(0);
  // The first row the last press brought into view, from which its cards arrive one after another.
  const [from, setFrom] = useState(0);
  const cards = useRef<HTMLDivElement>(null);
  const top = useRef<number | null>(null);
  const firstNew = useRef<number | null>(null);
  const [seen, setSeen] = useState(openTab);
  // A tab the caller opened opens folded, as one opened by its pill does.
  if (seen !== openTab) {
    setSeen(openTab);
    setPages(0);
    setFrom(0);
  }

  const open = tabs.find((tab) => tab.id === openId) ?? tabs[0];
  const pieces = open?.pieces;
  const rest = open?.rest;
  const rows = useMemo(
    () => [...rowsOf(pieces ?? [], { width, framing, borrow, few }), ...rowsOf(rest ?? [], { width, framing, borrow })],
    [pieces, rest, width, framing, borrow, few],
  );
  // A card of a look or a pick is no taller than about 60% of the screen; the rest of it (its
  // head, tabs, picks, and button) takes about CARD_REST of that.
  const cut = fold(rows, width, pages, Math.max(LEAST_TALL, window.innerHeight * 0.6 - CARD_REST));

  useLayoutEffect(() => {
    if (top.current !== null && root.current !== null && cards.current !== null) {
      keepTop(root.current, cards.current, top.current);
    }
    top.current = null;
  }, [root, openId, framing]);

  useLayoutEffect(() => {
    if (firstNew.current !== null) {
      const row = cards.current?.querySelector(`[data-row="${firstNew.current}"]`);
      row?.querySelector<HTMLElement>('.sc-open')?.focus({ preventScroll: true });
    }
    firstNew.current = null;
  }, [pages]);

  if (open === undefined) {
    return null;
  }

  if (kept !== undefined) {
    const shape = kept?.shape ?? open.pieces[0]?.shape ?? 'horizontal';
    const [usual, narrow] = KEPT[shape];
    const across = width < NARROW ? narrow : usual;
    const others = open.pieces.filter((piece) => piece.key !== kept?.key);
    const row = [...(kept === null ? [] : [kept]), ...others].slice(0, across);
    return (
      <div ref={root} className="sc" data-kept="">
        <ul className="sc-row" data-shape={shape} aria-label={label} style={rowStyle(across, shape)}>
          {row.map((piece, index) => (
            <ShowcaseCard
              key={piece.key}
              piece={piece}
              shape={shape}
              width={cardWidth({ across, tall: false }, index, width)}
              order={index}
              live={piece === kept}
              choice={choice}
            />
          ))}
        </ul>
      </div>
    );
  }

  /** Notes where the showcase stands, so what changes next leaves it there, and folds it again. */
  const change = (): void => {
    top.current = root.current?.getBoundingClientRect().top ?? null;
    setPages(0);
    setFrom(0);
  };
  const framed = FRAMINGS.find((one) => one.framing === framing)?.label ?? '';
  const shown = rows.slice(0, cut.glimpse > 0 ? cut.whole + 1 : cut.whole);
  const before = shown.map((_, index) => shown.slice(from, index).reduce((sum, row) => sum + row.pieces.length, 0));

  return (
    <div ref={root} className="sc">
      <div className="sc-head">
        <h4 className="sc-title">
          <span>{open.label}</span>{' '}
          <span className="sc-count">{(open.pieces.length + (open.rest?.length ?? 0)).toLocaleString('en-US')}</span>
        </h4>
        {aside}
        {frames ? (
          <Menu
            label={`Card shape: ${framed}`}
            triggerClassName="sc-select"
            trigger={
              <>
                <span className="sc-glyph sc-short" data-framing={framing} aria-hidden="true" />
                <span className="sc-spare">{framed}</span>
                <ChevronDown className="size-3.5" aria-hidden="true" />
              </>
            }
            items={FRAMINGS.map((one) => ({
              label: one.label,
              icon: <span className="sc-glyph" data-framing={one.framing} aria-hidden="true" />,
              checked: one.framing === framing,
              onSelect: () => {
                if (one.framing !== framing) {
                  change();
                  setFraming(one.framing);
                }
              },
            }))}
          />
        ) : null}
      </div>
      {panel}
      {tabs.length > 1 ? (
        <ShowcaseTabs
          label={label}
          tabs={tabs}
          open={open.id}
          base={base}
          onOpen={(id) => {
            if (id !== open.id) {
              change();
              setOwnId(id);
              onOpenTab?.(id);
            }
          }}
        />
      ) : null}
      <div
        ref={cards}
        id={`${base}-panel`}
        role={tabs.length > 1 ? 'tabpanel' : 'group'}
        aria-labelledby={tabs.length > 1 ? `${base}-${open.id}` : undefined}
        aria-label={tabs.length > 1 ? undefined : label}
      >
        {open.lead}
        <div className="sc-cards" data-folded={cut.glimpse > 0 ? '' : undefined} style={{ '--sc-glimpse': `${cut.glimpse}px`, '--sc-gap': `${GAP}px` }}>
          <div key={`${open.id} ${framing}`} className="sc-rows">
            {shown.map((row, index) => {
              const whole = index < cut.whole;
              return (
                <ul
                  key={row.pieces[0]?.key}
                  className="sc-row"
                  data-row={index}
                  data-shape={row.shape}
                  data-tall={row.tall ? '' : undefined}
                  data-glimpse={whole ? undefined : ''}
                  inert={!whole}
                  style={rowStyle(row.across, row.shape)}
                >
                  {row.pieces.map((piece, place) => (
                    <ShowcaseCard
                      key={piece.key}
                      piece={piece}
                      shape={row.shape}
                      width={cardWidth(row, place, width)}
                      order={(before[index] ?? 0) + place}
                      live={whole}
                      choice={choice}
                    />
                  ))}
                </ul>
              );
            })}
          </div>
          {cut.glimpse > 0 ? (
            <div className="sc-foot">
              <button
                type="button"
                className="sc-more"
                onClick={(event) => {
                  // A press of the keyboard goes on to the first card it brought; a pointer stays where it is.
                  firstNew.current = event.detail === 0 ? cut.whole : null;
                  setFrom(cut.whole);
                  setPages(pages + 1);
                }}
              >
                Show more
              </button>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
