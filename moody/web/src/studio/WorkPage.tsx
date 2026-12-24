/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A page the agent published, running small on the Screen beside the conversation.
 *
 * It is the page itself, laid out for a desktop's width and drawn at the size of the box, so it
 * looks as it does opened and not as it would on a phone. It is only looked at: it takes no pointer,
 * key, or focus, makes no sound, and draws fewer and smaller frames (`beSmall` in `ui/sandbox.ts`).
 * Where the browser itself moves the focus into it, as for a dialog the page opens, the focus goes
 * straight back to where it was ({@link useFocusKept}).
 * Its frame is given no Web MIDI, which would ask the person for their instruments as a project
 * opens. What a click does is the layer's over it (`WorkScreen.tsx`).
 *
 * The page is shown once it has drawn, over the dark box or over the version before it, which goes
 * on until then: a new version changes the picture in place, and one that cannot be read leaves the
 * last that could.
 * @module
 */
import { useEffect, useEffectEvent, useRef, useState, type RefObject } from 'react';
import { artifactFrameUrl } from '../lib/env';
import { isRecord } from '../lib/narrow';
import { usePublishedPage, type BuiltPage } from './publishedPage';
import type { ArtifactVersion } from './transcript';
import { cardWindow, useShellHandoff } from './ui/frame';
import { useReducedMotion } from './ui/hooks';

/** The width a page is laid out at, in CSS pixels: a laptop's, or the box's own where that is wider. */
const DESKTOP = 1280;

/** How long a page may take to say it has drawn before it is shown as it is, in milliseconds. */
const PATIENCE_MS = 6000;

/** How long a page takes to appear (`.work-page-frame` in `studio.css`), in milliseconds. */
const FADE_MS = 300;

/** How long the box holds a size before the page's canvases are made for it, in milliseconds. */
const SETTLE_MS = 200;

/** How a page is laid out for the box it is shown in. */
interface Layout {
  /** The size it is laid out at, in CSS pixels. */
  width: number;
  height: number;
  /** What it is scaled by to fill the box. */
  scale: number;
}

/**
 * Lays a page out for a box.
 *
 * @param width The box's width, in CSS pixels.
 * @param height The box's height.
 * @returns The layout, or `null` for a box with no size yet.
 */
function layoutFor(width: number, height: number): Layout | null {
  if (width === 0 || height === 0) {
    return null;
  }
  const scale = Math.min(1, width / DESKTOP);
  return { width: width / scale, height: Math.round(height / scale), scale };
}

/**
 * Keeps the focus out of an element whose frames take it by themselves.
 *
 * A frame that takes the focus says nothing of it to the page around it, but that page's window loses
 * the focus to it.
 *
 * @param box The element.
 */
function useFocusKept(box: RefObject<HTMLElement | null>): void {
  useEffect(() => {
    let last = document.activeElement;
    /** Remembers what of the studio has the focus. */
    function onFocus(): void {
      if (box.current?.contains(document.activeElement) !== true) {
        last = document.activeElement;
      }
    }
    /** Gives the focus back where a frame of the element's took it. */
    function giveBack(): void {
      const taker = document.activeElement;
      if (!(taker instanceof HTMLElement) || box.current?.contains(taker) !== true) {
        return;
      }
      if (last instanceof HTMLElement && last !== document.body && last.isConnected) {
        last.focus({ preventScroll: true });
      } else {
        taker.blur();
      }
    }
    let timer = 0;
    /** Waits for the browser to have moved the focus, which it still does as it says so. */
    function onBlur(): void {
      window.clearTimeout(timer);
      timer = window.setTimeout(giveBack);
    }
    document.addEventListener('focusin', onFocus);
    window.addEventListener('blur', onBlur);
    return () => {
      window.clearTimeout(timer);
      document.removeEventListener('focusin', onFocus);
      window.removeEventListener('blur', onBlur);
    };
  }, [box]);
}

/** Props of {@link WorkPage}. */
interface WorkPageProps {
  /** The page, as it stands. */
  version: ArtifactVersion;
}

/**
 * Renders the page.
 *
 * @param props The component's props.
 * @returns The page's frame, the one before it while the newer loads, or a line for a page that cannot be read.
 */
export function WorkPage({ version }: WorkPageProps) {
  const box = useRef<HTMLDivElement>(null);
  const [layout, setLayout] = useState<Layout | null>(null);
  const still = useReducedMotion();
  useFocusKept(box);
  useEffect(() => {
    const element = box.current;
    if (element === null) {
      return;
    }
    const observer = new ResizeObserver(() => {
      setLayout(layoutFor(element.clientWidth, element.clientHeight));
    });
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, []);

  const ratio = (layout?.scale ?? 1) * window.devicePixelRatio;
  const read = usePublishedPage(version, () => ({ ratio, still }));
  const [shown, setShown] = useState<BuiltPage | null>(null);
  const newest = typeof read?.page === 'string' ? read : shown;
  const pages = [shown, newest].filter((page, place, all) => page !== null && all.indexOf(page) === place);

  return (
    <div ref={box} className="work-page" aria-hidden="true" inert>
      {layout === null
        ? null
        : pages.map((page) =>
            page === null ? null : (
              <PageFrame
                key={page.id}
                built={page}
                title={version.artifact.title}
                layout={layout}
                ratio={ratio}
                onShown={() => {
                  setShown(page);
                }}
              />
            ),
          )}
      {read !== null && newest === null ? <p className="work-gone">This page could not be loaded.</p> : null}
    </div>
  );
}

/** Props of {@link PageFrame}. */
interface PageFrameProps {
  /** The page's documents. */
  built: BuiltPage;
  /** What the page is called. */
  title: string;
  /** How it is laid out. */
  layout: Layout;
  /** How many of the screen's pixels one of the page's own takes. */
  ratio: number;
  /** Is told once the page stands in full, so what was under it can go. */
  onShown: () => void;
}

/**
 * Renders one version of the page, which appears once it has drawn.
 *
 * @param props The component's props.
 * @returns The frame.
 */
function PageFrame({ built, title, layout, ratio, onShown }: PageFrameProps) {
  const frame = useRef<HTMLIFrameElement>(null);
  const [drawn, setDrawn] = useState(false);
  useShellHandoff(frame, built.page, title);
  const stand = useEffectEvent(onShown);

  useEffect(() => {
    if (drawn) {
      const timer = window.setTimeout(() => {
        stand();
      }, FADE_MS);
      return () => {
        window.clearTimeout(timer);
      };
    }
    /** Takes the page's word that it has drawn. */
    function onMessage(event: MessageEvent<unknown>): void {
      const from = cardWindow(frame.current);
      if (from !== null && event.source === from && isRecord(event.data) && event.data.moodyPage === 'drawn') {
        setDrawn(true);
      }
    }
    const timer = window.setTimeout(() => {
      setDrawn(true);
    }, PATIENCE_MS);
    window.addEventListener('message', onMessage);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener('message', onMessage);
    };
  }, [drawn]);

  // Told again once the page has drawn, for a box that changed while it was loading.
  useEffect(() => {
    const timer = window.setTimeout(() => {
      cardWindow(frame.current)?.postMessage({ moodyRatio: ratio }, '*');
    }, SETTLE_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [ratio, drawn]);

  return (
    <iframe
      ref={frame}
      className="work-page-frame"
      data-drawn={drawn}
      sandbox="allow-scripts"
      tabIndex={-1}
      src={built.shell === null ? (artifactFrameUrl ?? undefined) : undefined}
      srcDoc={built.shell ?? undefined}
      title={title}
      style={{ width: layout.width, height: layout.height, transform: `scale(${layout.scale})` }}
    />
  );
}
