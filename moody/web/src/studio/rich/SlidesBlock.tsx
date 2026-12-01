/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A deck written in a reply: a `slides` block of Markdown whose slides a line of `---` divides.
 *
 * Each slide is drawn by the same renderer as the reply around it, on a 16:9 page, one at a
 * time: the arrows below it, or the arrow keys while the deck has the focus, step through, and
 * the count says where the reader is. A rule inside a fenced block of a slide divides nothing.
 * @module
 */
import { useMemo, useState, type KeyboardEvent, type ReactNode } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { BlockFrame } from './BlockFrame';
import { CodeBody } from './CodeBlock';

/** How many slides a deck keeps. */
const MAX_SLIDES = 100;

/**
 * Divides a deck into its slides.
 *
 * @param text The deck's Markdown.
 * @returns Its slides' Markdown, the empty ones left out.
 */
function splitSlides(text: string): string[] {
  const slides: string[] = [];
  let current: string[] = [];
  let fence: string | null = null;
  for (const line of text.split('\n')) {
    const marker = /^\s*(`{3,}|~{3,})/.exec(line)?.[1];
    if (marker !== undefined) {
      fence = fence === null ? marker.charAt(0) : marker.startsWith(fence) ? null : fence;
    }
    if (fence === null && /^\s*---+\s*$/.test(line)) {
      slides.push(current.join('\n'));
      current = [];
      continue;
    }
    current.push(line);
  }
  slides.push(current.join('\n'));
  return slides.filter((slide) => slide.trim() !== '').slice(0, MAX_SLIDES);
}

/** Props of {@link SlidesBlock}. */
interface SlidesBlockProps {
  /** The deck's Markdown. */
  text: string;
  /** Renders a slide's Markdown. */
  prose: (text: string) => ReactNode;
}

/** The two ways a deck is seen. */
const VIEWS = [
  { id: 'slides', label: 'Slides' },
  { id: 'code', label: 'Markdown' },
] as const;

/**
 * Renders a deck.
 *
 * @param props The component's props.
 * @returns The deck in its frame.
 */
export function SlidesBlock({ text, prose }: SlidesBlockProps) {
  const slides = useMemo(() => splitSlides(text), [text]);
  const [view, setView] = useState<string>('slides');
  const [shown, setShown] = useState(0);
  const at = Math.min(shown, Math.max(0, slides.length - 1));
  const step = (by: number): void => {
    setShown(Math.min(Math.max(0, at + by), slides.length - 1));
  };
  const onKey = (event: KeyboardEvent<HTMLDivElement>): void => {
    if (event.key === 'ArrowRight' || event.key === 'PageDown') {
      event.preventDefault();
      step(1);
    } else if (event.key === 'ArrowLeft' || event.key === 'PageUp') {
      event.preventDefault();
      step(-1);
    }
  };
  return (
    <BlockFrame
      label={`Slides · ${String(slides.length)}`}
      views={VIEWS}
      view={view}
      onView={setView}
      copy={text}
      flush
    >
      {view === 'code' ? (
        <CodeBody language="markdown" text={text} />
      ) : (
        <div className="rich-deck" tabIndex={0} role="group" aria-roledescription="slides" aria-label={`Slide ${String(at + 1)} of ${String(slides.length)}`} onKeyDown={onKey}>
          <div className="rich-slide">
            <div className="rich-slide-content">{prose(slides[at] ?? '')}</div>
          </div>
          <div className="rich-deck-bar">
            <button
              type="button"
              className="rich-icon-button"
              aria-label="Previous slide"
              disabled={at === 0}
              onClick={() => {
                step(-1);
              }}
            >
              <ChevronLeft className="size-4" aria-hidden="true" />
            </button>
            <span className="rich-deck-count" aria-live="polite">
              {at + 1} / {slides.length}
            </span>
            <button
              type="button"
              className="rich-icon-button"
              aria-label="Next slide"
              disabled={at >= slides.length - 1}
              onClick={() => {
                step(1);
              }}
            >
              <ChevronRight className="size-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      )}
    </BlockFrame>
  );
}
