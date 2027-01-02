/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A PDF in the media viewer: every page in one column that scrolls, fitted to the window's width,
 * zooming in and out.
 *
 * The page draws the PDF itself, with Mozilla's PDF.js (`pdfjs-dist`), rather than handing it to
 * the browser in a frame: a phone's browser shows a PDF in a frame as its first page or as a
 * download, never as pages to scroll, and a frame's viewer takes the keys and the pinch the
 * studio's viewer answers everywhere else. The site's content policy embeds no plugin
 * (`object-src 'none'`), which a frame's viewer is in some browsers. PDF.js is a chunk of its own
 * with this stage (`MediaViewer.tsx` imports it lazily), and its worker another, so a session
 * that opens no PDF loads neither.
 *
 * Each page is a canvas drawn only once it comes near the view, and again a moment after the zoom
 * settles, at the screen's pixel density and never past {@link MAX_CANVAS_PIXELS}; meanwhile the
 * one drawn before stretches to the new size, so a zoom is seen at once. The zoom is a share of the
 * fit to the width (`zoom.ts`, {@link DOCUMENT_ZOOM}): the buttons under the pages, the `+`, `-`,
 * and `0` keys, Control or Command with the wheel, a trackpad's pinch, and two fingers on a touch
 * screen, which zoom about the pointer, keeping the line under it in place. The wheel works in the
 * room around the box too, where a plain turn scrolls the pages. The pages scroll in a box with
 * room on every side of it (`viewer.css`), the buttons in the room under it, and a press on the
 * dark beside the pages or around the box closes the viewer (`MediaViewer.tsx`).
 * @module
 */
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type PointerEvent as ReactPointerEvent, type RefObject } from 'react';
import { Minus, MoveHorizontal, Plus } from 'lucide-react';
import { getDocument, GlobalWorkerOptions, type PDFDocumentProxy } from 'pdfjs-dist';
import workerAddress from 'pdfjs-dist/build/pdf.worker.min.mjs?url';
import { documentZoom, DOCUMENT_ZOOM, scrollAfterZoom, wheelFactor, wheelPixels, ZOOM_STEP, type Size } from './zoom';

/** The most pixels one page's canvas holds, so a page zoomed far does not take the device's memory. */
const MAX_CANVAS_PIXELS = 16_000_000;

/** The room around the column and between its pages, in CSS pixels. */
const GAP = 16;

/** How long after the zoom last changed the pages are drawn again at it, in milliseconds. */
const REDRAW_MS = 150;

/** The document as it opened: the reader's handle and each page's size at 100%, in CSS pixels. */
interface Opened {
  /** The reader's handle on the document. */
  pdf: PDFDocumentProxy;
  /** Each page's size at 100%. */
  pages: Size[];
}

/** Props of {@link PdfStage}. */
interface PdfStageProps {
  /** The file's address, kept live. */
  src: string;
  /** Its name. */
  name: string;
}

/**
 * Renders a PDF's pages to scroll and zoom.
 *
 * @param props The component's props.
 * @returns The stage.
 */
export default function PdfStage({ src, name }: PdfStageProps) {
  const scroller = useRef<HTMLDivElement>(null);
  const [opened, setOpened] = useState<Opened | 'failed' | null>(null);
  const [width, setWidth] = useState(0);
  const [zoom, setZoom] = useState(1);
  const [page, setPage] = useState(1);
  // Where the scroll goes once the pages have taken a new zoom's size.
  const pending = useRef<{ left: number; top: number } | null>(null);

  useEffect(() => {
    GlobalWorkerOptions.workerSrc = workerAddress;
    const task = getDocument({ url: src });
    let current = true;
    task.promise
      .then(async (pdf) => {
        const pages = await Promise.all(
          Array.from({ length: pdf.numPages }, async (_, index) => {
            const viewport = (await pdf.getPage(index + 1)).getViewport({ scale: 1 });
            return { width: viewport.width, height: viewport.height };
          }),
        );
        if (current) {
          setOpened({ pdf, pages });
        }
      })
      .catch(() => {
        if (current) {
          setOpened('failed');
        }
      });
    return () => {
      current = false;
      void task.destroy();
    };
  }, [src]);

  useEffect(() => {
    const element = scroller.current;
    if (element === null) {
      return;
    }
    const observer = new ResizeObserver(() => {
      setWidth(element.clientWidth);
    });
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, []);

  const pages = opened === null || opened === 'failed' ? [] : opened.pages;
  const widest = pages.reduce((most, size) => Math.max(most, size.width), 0);
  const fit = widest === 0 || width === 0 ? 1 : Math.max(0.1, (width - 2 * GAP) / widest);
  const scale = fit * zoom;

  const latest = useRef({ zoom, scale });
  useLayoutEffect(() => {
    latest.current = { zoom, scale };
  });

  /**
   * Zooms to a share of the fit, keeping the point of the pages under `at` where it is.
   *
   * @param next The zoom wanted, held in its range.
   * @param at The point, from the scrolling box's top left, or its center where left out.
   */
  const zoomTo = useCallback((next: number, at?: { x: number; y: number }) => {
    const element = scroller.current;
    const held = documentZoom(next, 1);
    const { zoom: now } = latest.current;
    if (element === null || held === now) {
      return;
    }
    const point = at ?? { x: element.clientWidth / 2, y: element.clientHeight / 2 };
    const ratio = held / now;
    pending.current = {
      left: scrollAfterZoom(element.scrollLeft, point.x, ratio),
      top: scrollAfterZoom(element.scrollTop, point.y, ratio),
    };
    setZoom(held);
  }, []);

  useLayoutEffect(() => {
    const element = scroller.current;
    if (element !== null && pending.current !== null) {
      element.scrollLeft = pending.current.left;
      element.scrollTop = pending.current.top;
      pending.current = null;
    }
  }, [zoom]);

  // The wheel is listened for natively: React's listener is passive, and a pinch would zoom the page. It is
  // listened for on the whole area under the bar, so the room around the box zooms and scrolls it too.
  useEffect(() => {
    const element = scroller.current;
    if (element === null) {
      return;
    }
    const onWheel = (event: WheelEvent): void => {
      if (!event.ctrlKey && !event.metaKey) {
        // Over the box the browser scrolls it by itself.
        if (event.target instanceof Node && !element.contains(event.target)) {
          event.preventDefault();
          element.scrollBy(wheelPixels(event.deltaX, event.deltaMode), wheelPixels(event.deltaY, event.deltaMode));
        }
        return;
      }
      event.preventDefault();
      const rect = element.getBoundingClientRect();
      zoomTo(latest.current.zoom * wheelFactor(event.deltaY, event.deltaMode, event.ctrlKey), {
        x: event.clientX - rect.left,
        y: event.clientY - rect.top,
      });
    };
    const area = element.closest<HTMLElement>('.viewer-main') ?? element;
    area.addEventListener('wheel', onWheel, { passive: false });
    return () => {
      area.removeEventListener('wheel', onWheel);
    };
  }, [zoomTo]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent): void => {
      if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) {
        return;
      }
      const { zoom: now } = latest.current;
      if (event.key === '+' || event.key === '=') {
        zoomTo(now * ZOOM_STEP);
      } else if (event.key === '-' || event.key === '_') {
        zoomTo(now / ZOOM_STEP);
      } else if (event.key === '0') {
        zoomTo(1);
      } else {
        return;
      }
      event.preventDefault();
    };
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
    };
  }, [zoomTo]);

  // Two fingers zoom; one scrolls, which the browser does itself.
  const touches = useRef(new Map<number, { x: number; y: number }>());
  const pinch = useRef<{ distance: number; zoom: number } | null>(null);
  const spread = (): number => {
    const [one, two] = [...touches.current.values()];
    return one === undefined || two === undefined ? 0 : Math.hypot(one.x - two.x, one.y - two.y);
  };
  const onPointerDown = (event: ReactPointerEvent<HTMLDivElement>): void => {
    if (event.pointerType !== 'touch') {
      return;
    }
    touches.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
    if (touches.current.size === 2) {
      pinch.current = { distance: spread(), zoom: latest.current.zoom };
    }
  };
  const onPointerMove = (event: ReactPointerEvent<HTMLDivElement>): void => {
    if (!touches.current.has(event.pointerId)) {
      return;
    }
    touches.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
    const started = pinch.current;
    const element = scroller.current;
    if (started !== null && started.distance > 0 && element !== null) {
      const [one, two] = [...touches.current.values()];
      const rect = element.getBoundingClientRect();
      const mid = one === undefined || two === undefined ? undefined : { x: (one.x + two.x) / 2 - rect.left, y: (one.y + two.y) / 2 - rect.top };
      zoomTo((started.zoom * spread()) / started.distance, mid);
    }
  };
  const onPointerEnd = (event: ReactPointerEvent<HTMLDivElement>): void => {
    touches.current.delete(event.pointerId);
    if (touches.current.size < 2) {
      pinch.current = null;
    }
  };

  // Which page the view is on: the last whose top is above a third of the view.
  const tops: number[] = [];
  pages.reduce((top, size) => {
    tops.push(top);
    return top + size.height * scale + GAP;
  }, GAP);
  const onScroll = (): void => {
    const element = scroller.current;
    if (element === null) {
      return;
    }
    const line = element.scrollTop + element.clientHeight / 3;
    const at = tops.findLastIndex((top) => top <= line);
    setPage(Math.max(1, at + 1));
  };

  if (opened === 'failed') {
    return (
      <p className="viewer-note" role="status">
        {name} could not be opened here. Open it in a new tab or download it from the bar above.
      </p>
    );
  }
  return (
    <div className="viewer-pdf">
      <div
        ref={scroller}
        className="viewer-pdf-scroller"
        data-testid="viewer-pdf"
        data-zoom={zoom}
        data-pages={pages.length}
        tabIndex={0}
        aria-label={`${name}, page ${String(page)} of ${String(pages.length)}`}
        onScroll={onScroll}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerEnd}
        onPointerCancel={onPointerEnd}
      >
        <div className="viewer-pdf-column" style={{ padding: GAP, gap: GAP }}>
          {opened === null ? (
            <p className="viewer-note">Opening {name}…</p>
          ) : (
            opened.pages.map((size, index) => (
              <PdfPage
                // A document's pages never reorder.
                key={index}
                pdf={opened.pdf}
                number={index + 1}
                size={{ width: size.width * scale, height: size.height * scale }}
                scale={scale}
                root={scroller}
              />
            ))
          )}
        </div>
      </div>
      <div className="viewer-zoom" role="toolbar" aria-label="Zoom">
        <button
          type="button"
          className="icon-btn viewer-icon"
          aria-label="Zoom out"
          title="Zoom out (−)"
          disabled={zoom <= DOCUMENT_ZOOM.min}
          onClick={() => {
            zoomTo(zoom / ZOOM_STEP);
          }}
        >
          <Minus aria-hidden="true" />
        </button>
        <span className="viewer-percent" aria-live="polite" data-testid="viewer-percent">
          {Math.round(zoom * 100)}%
        </span>
        <button
          type="button"
          className="icon-btn viewer-icon"
          aria-label="Zoom in"
          title="Zoom in (+)"
          disabled={zoom >= DOCUMENT_ZOOM.max}
          onClick={() => {
            zoomTo(zoom * ZOOM_STEP);
          }}
        >
          <Plus aria-hidden="true" />
        </button>
        <button
          type="button"
          className="icon-btn viewer-icon"
          aria-label="Fit width"
          title="Fit width (0)"
          onClick={() => {
            zoomTo(1);
          }}
        >
          <MoveHorizontal aria-hidden="true" />
        </button>
        {pages.length > 0 ? (
          <span className="viewer-percent">
            Page {page} of {pages.length}
          </span>
        ) : null}
      </div>
    </div>
  );
}

/** Props of {@link PdfPage}. */
interface PdfPageProps {
  /** The document. */
  pdf: PDFDocumentProxy;
  /** The page's number, from 1. */
  number: number;
  /** Its size on screen, in CSS pixels. */
  size: Size;
  /** Its size on screen over its size at 100%. */
  scale: number;
  /** The box the pages scroll in, by which the page tells it is near the view. */
  root: RefObject<HTMLDivElement | null>;
}

/**
 * Renders one page: a canvas drawn once it is near the view, and again once a zoom settles.
 *
 * @param props The component's props.
 * @returns The page.
 */
function PdfPage({ pdf, number, size, scale, root }: PdfPageProps) {
  const frame = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [near, setNear] = useState(false);

  useEffect(() => {
    const element = frame.current;
    if (element === null) {
      return;
    }
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry?.isIntersecting === true) {
          setNear(true);
          observer.disconnect();
        }
      },
      { root: root.current, rootMargin: '100% 0px' },
    );
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, [root]);

  useEffect(() => {
    const element = canvas.current;
    if (!near || element === null) {
      return;
    }
    let task: { cancel: () => void } | null = null;
    let current = true;
    const timer = window.setTimeout(() => {
      void pdf.getPage(number).then((proxy) => {
        if (!current) {
          return;
        }
        const base = proxy.getViewport({ scale: 1 });
        const density = Math.min(
          window.devicePixelRatio * scale,
          Math.sqrt(MAX_CANVAS_PIXELS / Math.max(1, base.width * base.height)),
        );
        const viewport = proxy.getViewport({ scale: density });
        // Drawn on a canvas of its own and swapped in, so the page shows what it had until the new one is whole.
        const drawn = document.createElement('canvas');
        drawn.width = Math.floor(viewport.width);
        drawn.height = Math.floor(viewport.height);
        const render = proxy.render({ canvas: drawn, viewport });
        task = render;
        render.promise.then(
          () => {
            if (!current) {
              return;
            }
            element.width = drawn.width;
            element.height = drawn.height;
            element.getContext('2d')?.drawImage(drawn, 0, 0);
            element.dataset.drawn = 'true';
          },
          () => {
            // Cancelled by a newer zoom, or the viewer closing.
          },
        );
      });
    }, element.dataset.drawn === undefined ? 0 : REDRAW_MS);
    return () => {
      current = false;
      window.clearTimeout(timer);
      task?.cancel();
    };
  }, [near, pdf, number, scale]);

  return (
    <div ref={frame} className="viewer-pdf-page" style={{ width: size.width, height: size.height }}>
      <canvas ref={canvas} className="size-full" aria-label={`Page ${String(number)}`} role="img" />
    </div>
  );
}
