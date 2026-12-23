/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Which clips of the page's showcases play: a few at a time, the ones the person is looking at.
 *
 * Every clip in view joins one stage, shared by every showcase of the conversation, so a second
 * showcase does not double what the browser decodes. Of the clips at least half in view, the
 * {@link MOST_PLAYING} nearest the middle of the window play, and the one the person rests on, has
 * the focus on, or pressed to play comes before them ({@link hold}). Which those are is worked out
 * again as the page scrolls or the window comes back, a moment after it moves rather than on each
 * of its frames.
 *
 * Where a clip may not start by itself (`mayAutoplay`, or a browser that refused one, as a phone
 * saving its battery does), the stage plays the held clip alone, and each card is told so, which is
 * when it offers a button of its own.
 * @module
 */
import { useEffect, useState, type RefObject } from 'react';
import { mayAutoplay } from '../../../lib/autoplay';

/** How many clips play at once. */
export const MOST_PLAYING = 4;

/** How much of a card has to be in view for its clip to play by itself. */
const IN_VIEW = 0.5;

/** How long after the page moves the stage is set again, in milliseconds. */
const SETTLE_MS = 120;

/** What the stage tells a card. */
export interface Cue {
  /** Whether its clip plays. */
  plays: boolean;
  /** Whether clips start by themselves here; where they do not, a card offers a way to play its own. */
  auto: boolean;
}

/** A clip as the stage chooses among them. */
export interface Candidate {
  /** How much of it is in view, from 0 to 1. */
  seen: number;
  /** How far its middle is from the middle of the window, in pixels. */
  distance: number;
  /** Whether the person rests on it, has the focus on it, or pressed to play it. */
  held: boolean;
}

/**
 * Chooses which clips play.
 *
 * @param candidates The clips.
 * @param auto Whether clips may start by themselves.
 * @returns The places of the ones that play: the held one, then the nearest the middle of the window.
 */
export function castOf(candidates: readonly Candidate[], auto: boolean): Set<number> {
  const ready = candidates
    .map((candidate, at) => ({ ...candidate, at }))
    .filter(({ seen, held }) => (held ? seen > 0 : auto && seen >= IN_VIEW))
    .sort((one, other) => Number(other.held) - Number(one.held) || one.distance - other.distance);
  return new Set(ready.slice(0, MOST_PLAYING).map(({ at }) => at));
}

/** A card on the stage. */
interface Seat {
  /** How much of it is in view, as the observer last said. */
  seen: number;
  /** Tells the card what it does. */
  tell: (cue: Cue) => void;
}

/** The cards on the stage. */
const seats = new Map<Element, Seat>();
/** The card held, if any. */
let held: Element | null = null;
/** Whether the browser refused to start a clip by itself. */
let refused = false;
/** The pending setting of the stage. */
let settling: number | null = null;
/** Follows how much of each card is in view, while any is on the stage. */
let observer: IntersectionObserver | null = null;

/** Works out which clips play, and tells every card. */
function set(): void {
  settling = null;
  const auto = !refused && mayAutoplay();
  const x = window.innerWidth / 2;
  const y = window.innerHeight / 2;
  const cards = [...seats].map(([element, seat]) => {
    const box = seat.seen > 0 ? element.getBoundingClientRect() : null;
    const distance = box === null ? Infinity : Math.hypot(box.left + box.width / 2 - x, box.top + box.height / 2 - y);
    return { seat, seen: document.hidden ? 0 : seat.seen, distance, held: element === held };
  });
  const cast = castOf(cards, auto);
  cards.forEach(({ seat }, at) => {
    seat.tell({ plays: cast.has(at), auto });
  });
}

/** Sets the stage a moment from now, once however often it is asked for. */
function settle(): void {
  settling ??= window.setTimeout(set, SETTLE_MS);
}

/**
 * Puts a card on the stage, which follows the page while it has any.
 *
 * @param element The card.
 * @param tell Tells the card what it does, whenever that is worked out again.
 * @returns What takes it off again.
 */
function join(element: Element, tell: (cue: Cue) => void): () => void {
  if (observer === null) {
    observer = new IntersectionObserver(
      (entries) => {
        for (const { target, intersectionRatio } of entries) {
          const seat = seats.get(target);
          if (seat !== undefined) {
            seat.seen = intersectionRatio;
          }
        }
        settle();
      },
      { threshold: [0, IN_VIEW, 1] },
    );
    // Captured, since the conversation scrolls in an element of its own and a scroll does not bubble.
    document.addEventListener('scroll', settle, { capture: true, passive: true });
    document.addEventListener('visibilitychange', set);
  }
  seats.set(element, { seen: 0, tell });
  observer.observe(element);
  return () => {
    seats.delete(element);
    observer?.unobserve(element);
    if (held === element) {
      held = null;
    }
    if (seats.size === 0) {
      observer?.disconnect();
      observer = null;
      document.removeEventListener('scroll', settle, { capture: true });
      document.removeEventListener('visibilitychange', set);
      if (settling !== null) {
        window.clearTimeout(settling);
        settling = null;
      }
    } else {
      settle();
    }
  };
}

/** What a card does with its place on the stage ({@link useStage}). */
export interface Place extends Cue {
  /**
   * Holds the card, so its clip plays before any other, or lets it go.
   *
   * @param on Whether it is held.
   * @param atOnce Whether the stage is set in the same moment, as a press needs: a browser that
   *   starts no clip by itself starts one only while it is handling the press.
   */
  hold: (on: boolean, atOnce?: boolean) => void;
  /** Says that the browser refused to start its clip by itself. */
  refuse: () => void;
}

/**
 * Gives a card a place on the stage while it has a clip to play.
 *
 * @param card The card's element.
 * @param joins Whether it has a clip, in a row the person can see.
 * @returns Whether its clip plays, and how it asks to be first.
 */
export function useStage(card: RefObject<Element | null>, joins: boolean): Place {
  const [cue, setCue] = useState<Cue>({ plays: false, auto: true });
  useEffect(() => {
    const element = card.current;
    if (!joins || element === null) {
      return;
    }
    const leave = join(element, (next) => {
      setCue((now) => (now.plays === next.plays && now.auto === next.auto ? now : next));
    });
    return () => {
      leave();
      setCue({ plays: false, auto: true });
    };
  }, [card, joins]);
  const hold = (on: boolean, atOnce = false): void => {
    if (on || held === card.current) {
      held = on ? card.current : null;
      if (atOnce) {
        set();
      } else {
        settle();
      }
    }
  };
  const refuse = (): void => {
    refused = true;
    held = null;
    set();
  };
  return { ...cue, hold, refuse };
}
