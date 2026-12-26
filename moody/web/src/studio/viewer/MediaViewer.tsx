/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studio's one media viewer: a picture, a video, or a PDF over the whole window.
 *
 * It is a modal `<dialog>` opened with `showModal()`, as the studio's dialogs are
 * (`components/Dialog.tsx`), so the page under it is inert, the focus stays inside it, and Escape
 * closes it; it fills the window rather than sitting in a card, since what it is for is seeing a
 * file as large as the window allows. The focus goes back to what opened it as it closes.
 *
 * The file has room on all four sides of it, fitted or zoomed (the sizes are in `viewer.css`, and
 * a zoomed file is clipped to its stage), and a press anywhere outside it closes the viewer too,
 * the way a click outside any dialog does: the room, the dark its shape leaves in the stage, and
 * the bar but for its controls. One rule on the viewer's body says which press that is
 * ({@link useOutsidePress}), so no stage answers it on its own.
 *
 * Its bar names the file and, for a set, where in it the file is ("3 of 7"), and holds the caller's
 * own controls for the file (`actions`, such as the library's Details), "Open in new tab",
 * Download, and Close; both of the file's links sign its address as they are followed
 * (`FileLink.tsx`). The left and right arrow keys, and the two buttons at the sides, move through a
 * set, in the side room on a wide screen and the bottom room on a narrow one. The file is drawn by
 * its stage, which takes the keys and the gestures of its kind: a picture zooms and pans
 * ({@link ImageStage}), a video plays with the studio's own controls and starts as it opens, since
 * opening it is the press that asks for it, in a frame of its own shape (`videoShape.ts`), and a
 * PDF scrolls through its pages and zooms ({@link PdfStage}, which loads its reader only when a PDF
 * opens).
 *
 * Each file is the file itself, at full size, never the small picture a surface showed of it; its
 * address is signed afresh where the one held is about to lapse ({@link useLiveSource}).
 * @module
 */
import {
  lazy,
  Suspense,
  useEffect,
  useId,
  useRef,
  useState,
  type MouseEvent as ReactMouseEvent,
  type PointerEvent as ReactPointerEvent,
  type ReactNode,
} from 'react';
import { ChevronLeft, ChevronRight, Download, ExternalLink, X } from 'lucide-react';
import { FileLink } from '../FileLink';
import { playAsItOpens, useLiveSource } from '../freshAddress';
import { VideoPlayer } from '../VideoPlayer';
import { useVideoShape } from '../videoShape';
import { ImageStage } from './ImageStage';
import type { ViewerItem } from './items';
import './viewer.css';

/** The PDF stage, a chunk of its own with the PDF reader it brings, fetched the first time a PDF opens. */
const PdfStage = lazy(() => import('./PdfStage'));

/**
 * What a press in the viewer leaves it open on: the file itself, a control, and what the bar or a
 * stage lays out as one, such as the zoom pill's whole width and a video's frame with its controls.
 */
const KEEPS_OPEN =
  'button, a, input, select, textarea, label, summary, .viewer-zoom, .viewer-note, .video-player, .viewer-picture, .viewer-pdf-page';

/** How far, in CSS pixels, a press may move and still be a press rather than a drag. */
const CLICK_SLOP = 8;

/**
 * Says whether a point of an element is on one of its scroll bars.
 *
 * @param element The element.
 * @param x The point's horizontal place in the window.
 * @param y Its vertical place.
 * @returns Whether it is.
 */
function onScrollBar(element: Element, x: number, y: number): boolean {
  if (!element.matches('.viewer-pdf-scroller')) {
    return false;
  }
  const rect = element.getBoundingClientRect();
  return x - rect.left >= element.clientWidth || y - rect.top >= element.clientHeight;
}

/**
 * Says whether a press was on the file or a control, which leaves the viewer open.
 *
 * A browser may hand a tap just beside a video to the video, as the nearest thing that takes one,
 * so a video's frame counts only where the point itself is in it.
 *
 * @param target What the press was handed to.
 * @param x The point's horizontal place in the window.
 * @param y Its vertical place.
 * @returns Whether it was.
 */
function keepsOpen(target: Element, x: number, y: number): boolean {
  const kept = target.closest(KEEPS_OPEN);
  if (kept?.matches('.video-player') !== true) {
    return kept !== null || onScrollBar(target, x, y);
  }
  const rect = kept.getBoundingClientRect();
  return x >= rect.left && x <= rect.right && y >= rect.top && y <= rect.bottom;
}

/**
 * Closes the viewer on a press outside its file, for the body's handlers.
 *
 * It closes on the `click`, never on `pointerup`: a touch screen sends its `click` after the
 * pointer is up, to whatever is under the finger by then, so closing earlier would press the page
 * beneath. Where the press began says what was pressed, since a stage that captures the pointer
 * takes the `click` for itself. A drag, measured between the pointer's own down and up since a
 * tap's `click` may be moved, a pinch, and the second click of a double click, which opened the
 * viewer with its first, leave it open.
 *
 * @param onClose Closes the viewer.
 * @returns The handlers of the body's `pointerdown` and `pointerup`, in the capture phase, and `click`.
 */
function useOutsidePress(onClose: () => void) {
  const press = useRef<{ target: EventTarget; x: number; y: number } | null>(null);
  return {
    onPointerDownCapture: (event: ReactPointerEvent): void => {
      // A second finger makes a pinch of the press.
      press.current = event.isPrimary && event.button === 0 ? { target: event.target, x: event.clientX, y: event.clientY } : null;
    },
    onPointerUpCapture: (event: ReactPointerEvent): void => {
      const began = press.current;
      if (began !== null && Math.hypot(event.clientX - began.x, event.clientY - began.y) > CLICK_SLOP) {
        press.current = null;
      }
    },
    onClick: (event: ReactMouseEvent): void => {
      const began = press.current;
      press.current = null;
      if (began === null || event.detail > 1 || !(began.target instanceof Element)) {
        return;
      }
      const { target, x, y } = began;
      const body = event.currentTarget;
      // A dialog or a portal a caller's control opens is not the viewer's outside.
      if (!body.contains(target) || target.closest('dialog') !== body.closest('dialog')) {
        return;
      }
      if (!keepsOpen(target, x, y)) {
        onClose();
      }
    },
  };
}

/** Props of {@link MediaViewer}. */
interface MediaViewerProps {
  /** The files it moves through, or `null` while it is closed. */
  items: readonly ViewerItem[] | null;
  /** The one it opens on. */
  start: number;
  /** Controls of the caller's own for the bar, for the file shown. */
  actions?: (item: ViewerItem, index: number) => ReactNode;
  /** Called as it closes, by Escape, its Close button, or a press outside the file. */
  onClose: () => void;
}

/**
 * Renders the viewer, open while it has files.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function MediaViewer({ items, start, actions, onClose }: MediaViewerProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const opener = useRef<HTMLElement | null>(null);
  const titleId = useId();
  const open = items !== null && items.length > 0;

  useEffect(() => {
    const dialog = ref.current;
    if (dialog === null) {
      return;
    }
    if (open && !dialog.open) {
      opener.current = document.activeElement instanceof HTMLElement ? document.activeElement : null;
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  return (
    <dialog
      ref={ref}
      className="viewer"
      aria-labelledby={titleId}
      onClose={(event) => {
        if (event.target !== event.currentTarget) {
          return;
        }
        const back = opener.current;
        opener.current = null;
        onClose();
        if (back?.isConnected === true) {
          back.focus({ preventScroll: true });
        }
      }}
    >
      {open ? (
        <ViewerBody
          // A new set opens on its own file, with its stage fresh.
          key={`${String(start)}:${items.map((item) => item.url).join('|')}`}
          items={items}
          start={start}
          titleId={titleId}
          actions={actions}
          onClose={() => {
            ref.current?.close();
          }}
        />
      ) : null}
    </dialog>
  );
}

/** Props of {@link ViewerBody}. */
interface ViewerBodyProps {
  /** The files. */
  items: readonly ViewerItem[];
  /** The one it opens on. */
  start: number;
  /** The identifier of its title, which names the dialog. */
  titleId: string;
  /** Controls of the caller's own for the bar. */
  actions?: (item: ViewerItem, index: number) => ReactNode;
  /** Closes the viewer. */
  onClose: () => void;
}

/**
 * Says whether a key press belongs to a control that reads keys itself, such as a video's scrubber.
 *
 * @param target Where the key was pressed.
 * @returns Whether it does.
 */
function ownsKeys(target: EventTarget | null): boolean {
  return target instanceof HTMLElement && (target.isContentEditable || target.closest('input, textarea, select') !== null);
}

/**
 * Renders what the open viewer holds: its bar, the file's stage, and the ways through a set.
 *
 * @param props The component's props.
 * @returns The viewer's content.
 */
function ViewerBody({ items, start, titleId, actions, onClose }: ViewerBodyProps) {
  const [shown, setShown] = useState(Math.min(Math.max(0, start), items.length - 1));
  const item = items[shown] ?? items[0];
  const many = items.length > 1;
  const outside = useOutsidePress(onClose);

  const step = useRef<(by: number) => void>(() => undefined);
  useEffect(() => {
    step.current = (by: number) => {
      setShown((at) => (at + by + items.length) % items.length);
    };
  });
  useEffect(() => {
    const onKey = (event: KeyboardEvent): void => {
      if (event.defaultPrevented || ownsKeys(event.target) || event.altKey || event.ctrlKey || event.metaKey) {
        return;
      }
      if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') {
        event.preventDefault();
        step.current(event.key === 'ArrowRight' ? 1 : -1);
      }
    };
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
    };
  }, []);

  if (item === undefined) {
    return null;
  }
  return (
    <div className="viewer-body" {...outside}>
      <header className="viewer-bar">
        <p id={titleId} className="viewer-title">
          <span className="truncate">{item.name}</span>
          {item.detail === undefined ? null : <span className="viewer-detail">{item.detail}</span>}
          {many ? (
            <span className="viewer-detail" aria-label={`${String(shown + 1)} of ${String(items.length)}`}>
              {shown + 1} / {items.length}
            </span>
          ) : null}
        </p>
        {actions?.(item, shown)}
        <FileLink
          href={item.media.url}
          name={item.name}
          target="_blank"
          rel="noopener noreferrer"
          className="icon-btn viewer-icon"
          aria-label="Open in new tab"
          title="Open in new tab"
        >
          <ExternalLink aria-hidden="true" />
        </FileLink>
        <FileLink download={item.media} className="icon-btn viewer-icon" aria-label="Download" title="Download">
          <Download aria-hidden="true" />
        </FileLink>
        <button type="button" className="icon-btn viewer-icon" aria-label="Close" title="Close (Esc)" onClick={onClose}>
          <X aria-hidden="true" />
        </button>
      </header>
      <div className="viewer-main">
        <Stage key={`${String(shown)}:${item.url}`} item={item} />
        {many ? (
          <>
            <button
              type="button"
              className="viewer-step viewer-step-back"
              aria-label="Previous"
              title="Previous (←)"
              onClick={() => {
                step.current(-1);
              }}
            >
              <ChevronLeft aria-hidden="true" />
            </button>
            <button
              type="button"
              className="viewer-step viewer-step-next"
              aria-label="Next"
              title="Next (→)"
              onClick={() => {
                step.current(1);
              }}
            >
              <ChevronRight aria-hidden="true" />
            </button>
          </>
        ) : null}
      </div>
    </div>
  );
}

/** Props of {@link Stage}. */
interface StageProps {
  /** The file. */
  item: ViewerItem;
}

/**
 * Renders one file by its kind, from an address kept live.
 *
 * @param props The component's props.
 * @returns The stage.
 */
function Stage({ item }: StageProps) {
  const live = useLiveSource(item.kind === 'video' ? undefined : item.url);
  switch (item.kind) {
    case 'image':
      return <ImageStage src={live.src} thumb={item.thumb} name={item.name} />;
    case 'video':
      return <VideoStage item={item} />;
    case 'pdf':
      return (
        <Suspense fallback={<p className="viewer-note">Opening the PDF…</p>}>
          {live.src === undefined ? null : <PdfStage src={live.src} name={item.name} />}
        </Suspense>
      );
  }
}

/**
 * Renders a video in a frame of its own shape, as large as the stage allows, so the dark around the
 * picture is outside the frame. It starts as it opens.
 *
 * @param props The component's props.
 * @returns The stage.
 */
function VideoStage({ item }: StageProps) {
  const shape = useVideoShape(item.url);
  return (
    <div className="viewer-video">
      <VideoPlayer
        src={item.url}
        poster={item.thumb}
        label={item.name}
        className="viewer-video-player"
        pictureClassName="viewer-video-picture"
        style={shape.style}
        onShape={shape.onShape}
        onPlayer={playAsItOpens}
      />
    </div>
  );
}
