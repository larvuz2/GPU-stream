/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A picture in the media viewer, which zooms and pans (`zoom.ts` holds the arithmetic).
 *
 * The picture opens fitted to the stage, as large as its shape allows. The wheel, and a trackpad's
 * pinch, zoom about the pointer, anywhere under the viewer's bar; a double click goes to 100% about
 * it and back to the fit; the buttons under it and the `+`, `-`, and `0` keys zoom about the center
 * and fit it again. Zoomed in, the picture follows the mouse with no button held, so the pointer's
 * place shows that place of the picture, and a drag moves it by hand; on a touch screen one finger
 * drags it and two pinch.
 *
 * The stage leaves room on every side of it (`viewer.css`) and clips the picture to itself, so there
 * is dark to press beside a zoomed picture too; a press there, or on the dark the picture's shape
 * leaves in the stage, closes the viewer (`MediaViewer.tsx`). The zoom controls sit in the room
 * under the stage. The pointer over that dark says it closes, and over the picture what it does there.
 *
 * The file can be large (a storyboard of 2354 by 4146 pixels, 13 MB), so its small picture, which a
 * surface has most often loaded already, is drawn at once at the size the file will take, and the
 * file is laid over it once decoded, so the picture sharpens in place without moving. Until the
 * file has loaded the stage measures by the small picture, and once it has, by the file, keeping
 * the size on screen, so a zoom made meanwhile holds. The picture is moved by one CSS transform on
 * its frame, never by laying it out again, so a pan or a zoom costs the compositor a frame and the
 * page nothing. A file that cannot be loaded leaves the small picture, with a line that says so.
 * @module
 */
import { useCallback, useEffect, useLayoutEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from 'react';
import { Minus, Plus, Scan } from 'lucide-react';
import { cx } from '../../lib/cx';
import {
  biasFor,
  dragBy,
  fitScale,
  followPointer,
  overflow,
  pinchTo,
  scaleRange,
  toggledScale,
  wheelFactor,
  zoomAt,
  ZOOM_STEP,
  type Point,
  type Size,
  type View,
} from './zoom';

/** How far, in CSS pixels, a press may move and still be a press rather than a drag. */
const PRESS_SLOP = 5;

/** Props of {@link ImageStage}. */
interface ImageStageProps {
  /** The file's address, kept live; none while it is checked. */
  src: string | undefined;
  /** Its small picture, where one was made. */
  thumb?: string;
  /** Its name, the picture's alternative text. */
  name: string;
}

/** A gesture under way. */
type Gesture =
  | { kind: 'press'; id: number; last: Point; travel: number }
  | { kind: 'pinch'; start: View; distance: number; mid: Point };

/**
 * Says whether a view shows the picture larger than the stage on either axis, so it can be moved.
 *
 * @param view The view.
 * @param content The picture's size.
 * @param box The stage's size.
 * @returns Whether it can.
 */
function movable(view: View, content: Size, box: Size): boolean {
  const room = overflow(view.scale, content, box);
  return room.x > 0 || room.y > 0;
}

/**
 * Renders a picture that zooms and pans, with its zoom controls.
 *
 * @param props The component's props.
 * @returns The stage.
 */
export function ImageStage({ src, thumb, name }: ImageStageProps) {
  const stage = useRef<HTMLDivElement>(null);
  const [box, setBox] = useState<Size>({ width: 0, height: 0 });
  const [thumbSize, setThumbSize] = useState<Size | null>(null);
  const [full, setFull] = useState<Size | null>(null);
  const [failed, setFailed] = useState(false);
  // The view, and whether it is the fit, which a fitted picture keeps as the window changes.
  const [placed, setPlaced] = useState<{ view: View; fitted: boolean } | null>(null);
  const view = placed?.view ?? null;
  const [dragging, setDragging] = useState(false);
  // A press on the picture, whose pointer the stage captures, so the stage keeps the picture's cursor for it.
  const [holding, setHolding] = useState(false);
  const content = full ?? thumbSize;
  const fit = content === null ? 1 : fitScale(content, box);
  const range = scaleRange(fit);

  // The latest of everything, for the handlers the stage keeps across renders.
  const latest = useRef({ view, content, box, range, fit });
  useLayoutEffect(() => {
    latest.current = { view, content, box, range, fit };
  });
  const bias = useRef<Point>({ x: 0, y: 0 });
  const pointer = useRef<Point | null>(null);
  const pointers = useRef(new Map<number, Point>());
  const gesture = useRef<Gesture | null>(null);

  useEffect(() => {
    const element = stage.current;
    if (element === null) {
      return;
    }
    const observer = new ResizeObserver(([entry]) => {
      if (entry !== undefined) {
        setBox({ width: entry.contentRect.width, height: entry.contentRect.height });
      }
    });
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, []);

  // A fitted picture stays fitted as the window changes; a zoomed one is held inside it.
  const [laidFor, setLaidFor] = useState<{ box: Size; content: Size | null }>({ box, content });
  if (laidFor.box !== box || laidFor.content !== content) {
    setLaidFor({ box, content });
    if (content !== null && box.width > 0) {
      if (placed === null || placed.fitted) {
        setPlaced({ view: { scale: fit, x: 0, y: 0 }, fitted: true });
      } else {
        setPlaced({ view: zoomAt(placed.view, placed.view.scale, { x: 0, y: 0 }, content, box, range), fitted: false });
      }
    }
  }

  /**
   * Sets the view after anything but the mouse's own following, keeping the picture where it is under the next move.
   *
   * @param next The view.
   */
  const place = useCallback((next: View) => {
    const { content: size, box: stageBox, fit: fitNow } = latest.current;
    bias.current = pointer.current === null || size === null ? { x: 0, y: 0 } : biasFor(next, pointer.current, size, stageBox);
    setPlaced({ view: next, fitted: Math.abs(next.scale - fitNow) < 1e-6 && next.x === 0 && next.y === 0 });
  }, []);

  /**
   * Zooms by a factor about a point, or the stage's center.
   *
   * @param factor What to scale by.
   * @param at The point, from the stage's center.
   */
  const zoomBy = useCallback(
    (factor: number, at: Point = { x: 0, y: 0 }) => {
      const { view: now, content: size, box: stageBox, range: held } = latest.current;
      if (now !== null && size !== null) {
        place(zoomAt(now, now.scale * factor, at, size, stageBox, held));
      }
    },
    [place],
  );
  const fitAgain = useCallback(() => {
    place({ scale: latest.current.fit, x: 0, y: 0 });
  }, [place]);

  /**
   * Where an event's pointer is, from the stage's center.
   *
   * @param event The event.
   * @returns The point.
   */
  const fromCenter = (event: { clientX: number; clientY: number }): Point => {
    const rect = stage.current?.getBoundingClientRect();
    return rect === undefined
      ? { x: 0, y: 0 }
      : { x: event.clientX - rect.left - rect.width / 2, y: event.clientY - rect.top - rect.height / 2 };
  };

  // The wheel is listened for natively, since React's listener is passive and cannot keep the page from zooming,
  // and on the whole area under the bar, so the room around the stage answers it too.
  useEffect(() => {
    const element = stage.current;
    if (element === null) {
      return;
    }
    const onWheel = (event: WheelEvent): void => {
      event.preventDefault();
      const rect = element.getBoundingClientRect();
      zoomBy(wheelFactor(event.deltaY, event.deltaMode, event.ctrlKey), {
        x: event.clientX - rect.left - rect.width / 2,
        y: event.clientY - rect.top - rect.height / 2,
      });
    };
    const area = element.closest<HTMLElement>('.viewer-main') ?? element;
    area.addEventListener('wheel', onWheel, { passive: false });
    return () => {
      area.removeEventListener('wheel', onWheel);
    };
  }, [zoomBy]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent): void => {
      if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) {
        return;
      }
      if (event.target instanceof HTMLElement && event.target.closest('input, textarea, select') !== null) {
        return;
      }
      if (event.key === '+' || event.key === '=') {
        zoomBy(ZOOM_STEP);
      } else if (event.key === '-' || event.key === '_') {
        zoomBy(1 / ZOOM_STEP);
      } else if (event.key === '0') {
        fitAgain();
      } else {
        return;
      }
      event.preventDefault();
    };
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
    };
  }, [zoomBy, fitAgain]);

  const onPointerDown = (event: ReactPointerEvent<HTMLDivElement>): void => {
    if (event.pointerType === 'mouse' && event.button !== 0) {
      return;
    }
    event.currentTarget.setPointerCapture(event.pointerId);
    const at = fromCenter(event);
    pointers.current.set(event.pointerId, at);
    const { view: now } = latest.current;
    if (pointers.current.size === 2 && now !== null) {
      const [one, two] = [...pointers.current.values()];
      if (one !== undefined && two !== undefined) {
        gesture.current = {
          kind: 'pinch',
          start: now,
          distance: Math.hypot(one.x - two.x, one.y - two.y),
          mid: { x: (one.x + two.x) / 2, y: (one.y + two.y) / 2 },
        };
      }
      return;
    }
    gesture.current = {
      kind: 'press',
      id: event.pointerId,
      last: at,
      travel: 0,
    };
    setHolding(event.target !== event.currentTarget);
  };

  const onPointerMove = (event: ReactPointerEvent<HTMLDivElement>): void => {
    const at = fromCenter(event);
    const { view: now, content: size, box: stageBox, range: held } = latest.current;
    const previous = pointer.current ?? at;
    pointer.current = at;
    if (now === null || size === null) {
      return;
    }
    const going = gesture.current;
    if (pointers.current.has(event.pointerId)) {
      pointers.current.set(event.pointerId, at);
    }
    if (going?.kind === 'pinch') {
      const [one, two] = [...pointers.current.values()];
      if (one !== undefined && two !== undefined) {
        const mid = { x: (one.x + two.x) / 2, y: (one.y + two.y) / 2 };
        place(pinchTo(going.start, going.distance, Math.hypot(one.x - two.x, one.y - two.y), going.mid, mid, size, stageBox, held));
      }
      return;
    }
    if (going?.kind === 'press' && going.id === event.pointerId) {
      const delta = { x: at.x - going.last.x, y: at.y - going.last.y };
      going.last = at;
      going.travel += Math.hypot(delta.x, delta.y);
      if (going.travel > PRESS_SLOP) {
        setDragging(true);
        place(dragBy(now, delta, size, stageBox, held));
      }
      return;
    }
    if (event.pointerType === 'mouse' && movable(now, size, stageBox)) {
      const followed = followPointer(now, bias.current, at, previous, size, stageBox, held);
      bias.current = followed.bias;
      setPlaced({ view: followed.view, fitted: false });
    }
  };

  const onPointerEnd = (event: ReactPointerEvent<HTMLDivElement>): void => {
    pointers.current.delete(event.pointerId);
    const going = gesture.current;
    if (going?.kind === 'pinch') {
      // The finger left behind starts a drag of its own from where it is.
      const [rest] = [...pointers.current.entries()];
      gesture.current = rest === undefined ? null : { kind: 'press', id: rest[0], last: rest[1], travel: PRESS_SLOP + 1 };
      return;
    }
    if (going?.kind === 'press' && going.id === event.pointerId) {
      gesture.current = null;
      setDragging(false);
      setHolding(false);
    }
  };

  const shown = view ?? { scale: fit, x: 0, y: 0 };
  const percent = full === null ? null : Math.round(shown.scale * 100);
  const canMove = content !== null && movable(shown, content, box);
  const loading = src !== undefined && full === null && !failed;
  const over = canMove ? 'cursor-grab' : 'cursor-zoom-in';
  return (
    <div className="viewer-image">
      <div
        ref={stage}
        className={cx('viewer-stage', dragging ? 'cursor-grabbing' : holding ? over : 'cursor-zoom-out')}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={onPointerEnd}
        onPointerCancel={onPointerEnd}
        onPointerLeave={() => {
          pointer.current = null;
        }}
        onDoubleClick={(event) => {
          const { view: now, content: size, box: stageBox, range: held, fit: fitNow } = latest.current;
          if (now !== null && size !== null) {
            place(zoomAt(now, toggledScale(now.scale, fitNow, held), fromCenter(event), size, stageBox, held));
          }
        }}
      >
        <div
          className={cx('viewer-picture', dragging ? 'cursor-grabbing' : over)}
          data-scale={shown.scale}
          data-x={shown.x}
          data-y={shown.y}
          style={
            content === null
              ? { visibility: 'hidden' }
              : {
                  width: content.width,
                  height: content.height,
                  transform: `translate(-50%, -50%) translate(${String(shown.x)}px, ${String(shown.y)}px) scale(${String(shown.scale)})`,
                }
          }
        >
          {thumb === undefined ? null : (
            <img
              src={thumb}
              alt=""
              draggable={false}
              referrerPolicy="no-referrer"
              className="viewer-layer"
              onLoad={(event) => {
                setThumbSize({ width: event.currentTarget.naturalWidth, height: event.currentTarget.naturalHeight });
              }}
            />
          )}
          {src === undefined || failed ? null : (
            <img
              src={src}
              alt={name}
              decoding="async"
              draggable={false}
              referrerPolicy="no-referrer"
              className={cx('viewer-layer viewer-full', full === null && 'opacity-0')}
              onLoad={(event) => {
                const size = { width: event.currentTarget.naturalWidth, height: event.currentTarget.naturalHeight };
                // The same size on screen, now measured by the file's own pixels.
                if (placed !== null && content !== null && size.width > 0 && !placed.fitted) {
                  const { view: now } = placed;
                  setPlaced({ view: { ...now, scale: (now.scale * content.width) / size.width }, fitted: false });
                }
                setFull(size);
              }}
              onError={() => {
                setFailed(true);
              }}
            />
          )}
        </div>
      </div>
      <div className="viewer-zoom" role="toolbar" aria-label="Zoom">
        <button
          type="button"
          className="icon-btn viewer-icon"
          aria-label="Zoom out"
          title="Zoom out (−)"
          disabled={content === null || shown.scale <= range.min + 1e-6}
          onClick={() => {
            zoomBy(1 / ZOOM_STEP);
          }}
        >
          <Minus aria-hidden="true" />
        </button>
        <span className="viewer-percent" aria-live="polite" data-testid="viewer-percent">
          {failed ? 'Small copy' : loading ? 'Loading…' : percent === null ? '' : `${String(percent)}%`}
        </span>
        <button
          type="button"
          className="icon-btn viewer-icon"
          aria-label="Zoom in"
          title="Zoom in (+)"
          disabled={content === null || shown.scale >= range.max - 1e-6}
          onClick={() => {
            zoomBy(ZOOM_STEP);
          }}
        >
          <Plus aria-hidden="true" />
        </button>
        <button type="button" className="icon-btn viewer-icon" aria-label="Fit" title="Fit (0)" onClick={fitAgain}>
          <Scan aria-hidden="true" />
        </button>
      </div>
      {failed ? (
        <p className="viewer-note" role="status">
          The full-size picture could not be loaded; this is its small copy.
        </p>
      ) : null}
    </div>
  );
}
