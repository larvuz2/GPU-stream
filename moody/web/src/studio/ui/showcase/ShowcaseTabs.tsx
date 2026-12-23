/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The row of tabs above a showcase's cards: one pill per tab, with a solid pill of chalk behind the
 * open one that slides to the next.
 *
 * The row is one line that scrolls sideways where it is wider than the card, fading at its edges,
 * and brings the open tab to its middle by scrolling itself alone, so the conversation around it
 * never moves. The pill behind the open tab is measured from the tab and placed on the element, not
 * through a render, and placed without sliding the first time and whenever the row changes size.
 * The arrow keys, Home, and End move between tabs and open them, as a tab list's do, and only the
 * open tab is a stop of the Tab key.
 * @module
 */
import { useEffect, useLayoutEffect, useRef, type KeyboardEvent } from 'react';
import type { ShowcaseTab } from './pieces';

/** Props of {@link ShowcaseTabs}. */
interface ShowcaseTabsProps {
  /** What the tabs are of, for assistive technology. */
  label: string;
  /** The tabs. */
  tabs: readonly ShowcaseTab[];
  /** The open tab's identifier. */
  open: string;
  /** What the tabs' own identifiers in the document start with; the panel's is this and `-panel`. */
  base: string;
  /** Opens a tab. */
  onOpen: (id: string) => void;
}

/**
 * Renders the tabs.
 *
 * @param props The component's props.
 * @returns The tab list.
 */
export function ShowcaseTabs({ label, tabs, open, base, onOpen }: ShowcaseTabsProps) {
  const list = useRef<HTMLDivElement>(null);
  const pill = useRef<HTMLSpanElement>(null);
  const placed = useRef(false);

  useLayoutEffect(() => {
    const row = list.current;
    const tab = row?.querySelector<HTMLElement>('[aria-selected="true"]');
    if (row === null || tab === null || tab === undefined || pill.current === null) {
      return;
    }
    const slides = placed.current && !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    pill.current.toggleAttribute('data-slides', slides);
    pill.current.style.transform = `translateX(${tab.offsetLeft}px)`;
    pill.current.style.width = `${tab.offsetWidth}px`;
    row.scrollTo({ left: tab.offsetLeft - (row.clientWidth - tab.offsetWidth) / 2, behavior: slides ? 'smooth' : 'instant' });
    placed.current = true;
  }, [open]);

  // A font that arrives late, or a card that changes width, moves the open tab under its pill.
  useEffect(() => {
    const row = list.current;
    if (row === null) {
      return;
    }
    const observer = new ResizeObserver(() => {
      const tab = row.querySelector<HTMLElement>('[aria-selected="true"]');
      if (tab !== null && pill.current !== null) {
        pill.current.style.transform = `translateX(${tab.offsetLeft}px)`;
        pill.current.style.width = `${tab.offsetWidth}px`;
      }
    });
    observer.observe(row);
    for (const tab of row.querySelectorAll('[role="tab"]')) {
      observer.observe(tab);
    }
    return () => {
      observer.disconnect();
    };
  }, []);

  /**
   * Opens a tab by its place and moves the focus to it.
   *
   * @param index The tab's place, which wraps around at either end.
   */
  function show(index: number): void {
    const tab = tabs[(index + tabs.length) % tabs.length];
    if (tab !== undefined) {
      onOpen(tab.id);
      document.getElementById(`${base}-${tab.id}`)?.focus({ preventScroll: true });
    }
  }

  /**
   * Moves between tabs by the keyboard.
   *
   * @param event The key press on a tab.
   */
  function onKeyDown(event: KeyboardEvent): void {
    const at = tabs.findIndex((tab) => tab.id === open);
    const moves: Record<string, number> = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: tabs.length - 1 };
    const target = moves[event.key];
    if (target !== undefined) {
      event.preventDefault();
      show(target);
    }
  }

  return (
    <div ref={list} className="sc-tabs" role="tablist" aria-label={label}>
      <span ref={pill} className="sc-pill" aria-hidden="true" />
      {tabs.map((tab) => (
        <button
          key={tab.id}
          id={`${base}-${tab.id}`}
          type="button"
          role="tab"
          className="sc-tab"
          aria-selected={tab.id === open}
          aria-controls={`${base}-panel`}
          tabIndex={tab.id === open ? 0 : -1}
          onClick={() => {
            onOpen(tab.id);
          }}
          onKeyDown={onKeyDown}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
}
