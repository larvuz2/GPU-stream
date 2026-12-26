/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A sketch on paper (`lib/sketch.ts`), in the conversation and on a Screen with nothing made yet.
 *
 * The frame has the picture's shape from the first event, so nothing moves when the picture comes.
 * While the sketch is `drawing`, a pencil draws loose construction lines (`sketchStrokes.ts`), one
 * composition after another. A picture that arrives while the drawing is watched is drawn in: its
 * lines first, in high-contrast gray on the paper, shaded in by the pencil through a mask, then its
 * color washing over them; where the person asks for reduced motion it fades in, and the lines of
 * the drawing stand still. A picture already there when the page opens is shown as it is, small.
 * Once it stands, a click opens it larger (`PictureDialog.tsx`). A sketch that is `gone`, whose
 * picture does not load, or that was watched {@link PATIENCE_MS} with nothing after it closes
 * without a word, and is not shown at all where it was never seen.
 * @module
 */
import { useEffect, useId, useRef, useState, type CSSProperties, type ReactNode, type RefObject } from 'react';
import { cx } from '../lib/cx';
import type { Sketch, SketchState } from '../lib/sketch';
import { useMediaQuery } from './hooks';
import { PictureDialog } from './PictureDialog';
import { BOARD, compose } from './sketchStrokes';
import './sketch.css';

/** How long a drawing is watched with nothing after it before it counts as gone. */
const PATIENCE_MS = 45_000;
/** A drawing written this long ago is one nothing more will be said of, however the clocks differ. */
const STALE_MS = 10 * 60_000;
/** A picture written this recently is still news, and is drawn in though its drawing was not seen. */
const NEWS_MS = 20_000;
/** How long the lines of an arriving picture take to be shaded in. */
const LINES_MS = 1200;
/** How long its color then takes to wash in, as `sketch.css` sets it. */
const COLOR_MS = 800;
/** How long a closing frame takes, as `sketch.css` sets it. */
const CLOSE_MS = 400;
/** How long the pencil takes over a line of the board's width. */
const STROKE_MS = 750;
/** How long a finished composition stands, and how long it takes to fade for the next. */
const STAND_MS = 900;
const FADE_MS = 500;

/** When each drawing was first watched, by its identifier, so a view made again waits no longer. */
const watched = new Map<string, number>();
/** The pictures already drawn in, by where they were shown, so a view made again does not repeat it. */
const revealed = new Set<string>();

/**
 * How far along a sketch is to this page: as reported, but `gone` for a drawing waited on too long.
 *
 * @param sketch The sketch.
 * @param at When its first event was written, as an ISO 8601 timestamp.
 * @returns Its state.
 */
function useSketchState(sketch: Sketch, at: string): SketchState {
  const [overdue, setOverdue] = useState<string | null>(() =>
    sketch.state === 'drawing' && Date.now() - Date.parse(at) > STALE_MS ? sketch.id : null,
  );
  const drawing = sketch.state === 'drawing';
  useEffect(() => {
    if (!drawing) {
      return;
    }
    const since = watched.get(sketch.id) ?? Date.now();
    watched.set(sketch.id, since);
    const timer = window.setTimeout(
      () => {
        setOverdue(sketch.id);
      },
      Math.max(0, since + PATIENCE_MS - Date.now()),
    );
    return () => {
      window.clearTimeout(timer);
    };
  }, [drawing, sketch.id]);
  return drawing && overdue === sketch.id ? 'gone' : sketch.state;
}

/**
 * Puts the pencil's tip at a point a way along a path.
 *
 * @param pencil The pencil.
 * @param path The path.
 * @param along How far along, from 0 to 1.
 * @param scale The pencil's size.
 */
function follow(pencil: SVGGElement | null, path: SVGPathElement, along: number, scale: number): void {
  const point = path.getPointAtLength(path.getTotalLength() * along);
  pencil?.setAttribute('transform', `translate(${String(point.x)} ${String(point.y)}) scale(${String(scale)})`);
}

/**
 * The pencil, its tip at the origin.
 *
 * @param props The component's props.
 * @param props.pencil Set to the element {@link follow} moves.
 * @returns The group.
 */
function Pencil({ pencil }: { pencil: RefObject<SVGGElement | null> }) {
  return (
    <g ref={pencil} className="sketch-pencil">
      <path d="M0 0 L12 -30 L30 -12 Z" fill="#e3bd8b" />
      <path d="M0 0 L4.6 -11.5 L11.5 -4.6 Z" fill="#33312c" />
      <path d="M12 -30 L68 -86 L86 -68 L30 -12 Z" fill="#efb52f" />
      <path d="M68 -86 L76 -94 Q82 -98 90 -90 Q98 -82 94 -76 L86 -68 Z" fill="#d97f72" />
    </g>
  );
}

/**
 * Draws construction lines on the paper, one composition after another.
 *
 * @param props The component's props.
 * @param props.height The board's height.
 * @param props.still Whether the lines stand drawn, for a person who asks for reduced motion.
 * @returns The drawing.
 */
function Scribble({ height, still }: { height: number; still: boolean }) {
  const [composition, setComposition] = useState(() => compose(height, []));
  const board = useRef<SVGGElement>(null);
  const pencil = useRef<SVGGElement>(null);
  const size = Math.min(height / 560, 1.1);

  useEffect(() => {
    const paths = Array.from(board.current?.querySelectorAll('path') ?? []);
    if (still) {
      return;
    }
    const spans = paths.map((path) => 180 + (path.getTotalLength() / BOARD) * STROKE_MS);
    const drawn = spans.reduce((total, span) => total + span, 0);
    let start: number | null = null;
    let frame = 0;
    const step = (now: number): void => {
      start ??= now;
      let left = now - start;
      paths.forEach((path, index) => {
        const span = spans[index] ?? 1;
        const along = Math.min(Math.max(left / span, 0), 1);
        const eased = along * along * (3 - 2 * along);
        path.style.strokeDashoffset = String(1 - eased);
        path.style.opacity = along === 0 ? '0' : '';
        if (left > 0 && left <= span) {
          follow(pencil.current, path, eased, size);
        }
        left -= span;
      });
      const past = now - start - drawn - STAND_MS;
      board.current?.setAttribute('opacity', String(past > 0 ? Math.max(0, 1 - past / FADE_MS) : 1));
      if (past > FADE_MS) {
        setComposition((before) => compose(height, before.figures));
      } else {
        frame = window.requestAnimationFrame(step);
      }
    };
    step(performance.now());
    return () => {
      window.cancelAnimationFrame(frame);
    };
  }, [composition, height, size, still]);

  return (
    <svg className="sketch-art" viewBox={`0 0 ${String(BOARD)} ${String(height)}`} aria-hidden="true">
      <g ref={board} className="sketch-lines">
        {composition.strokes.map((stroke, index) => (
          <path
            key={`${String(index)}:${stroke}`}
            d={stroke}
            pathLength={1}
            style={still ? undefined : { opacity: 0 }}
            strokeDasharray={still ? undefined : '1 2'}
          />
        ))}
      </g>
      {still ? null : <Pencil pencil={pencil} />}
    </svg>
  );
}

/**
 * The shading a hand makes over a sheet: back and forth, stepping down.
 *
 * @param height The board's height.
 * @returns The path data, and the width of stroke that leaves no gap.
 */
function shading(height: number): { path: string; width: number } {
  const rows = 7;
  const step = height / rows;
  const points = Array.from({ length: rows + 2 }, (_, row) => {
    const x = row % 2 === 0 ? -60 : BOARD + 60;
    return `${String(x)} ${String(Math.round((row - 0.4) * step))}`;
  });
  return { path: `M${points.join(' L')}`, width: step * 2.1 };
}

/**
 * Draws an arriving picture in: its lines shaded in by the pencil, then its color.
 *
 * @param props The component's props.
 * @param props.url The picture's address, already loaded.
 * @param props.height The board's height.
 * @param props.onDone Called once the color has washed in.
 * @returns The drawing.
 */
function Reveal({ url, height, onDone }: { url: string; height: number; onDone: () => void }) {
  const id = useId();
  const mask = useRef<SVGPathElement>(null);
  const pencil = useRef<SVGGElement>(null);
  const [colored, setColored] = useState(false);
  const { path, width } = shading(height);
  const size = Math.min(height / 560, 1.1);
  const done = useRef(onDone);

  useEffect(() => {
    done.current = onDone;
  }, [onDone]);

  useEffect(() => {
    let start: number | null = null;
    let frame = 0;
    const step = (now: number): void => {
      start ??= now;
      const along = Math.min((now - start) / LINES_MS, 1);
      if (mask.current !== null) {
        mask.current.style.strokeDashoffset = String(1 - along);
        follow(pencil.current, mask.current, along, size);
      }
      if (along < 1) {
        frame = window.requestAnimationFrame(step);
      } else {
        setColored(true);
      }
    };
    step(performance.now());
    return () => {
      window.cancelAnimationFrame(frame);
    };
  }, [size]);

  useEffect(() => {
    if (!colored) {
      return;
    }
    const timer = window.setTimeout(() => {
      done.current();
    }, COLOR_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [colored]);

  return (
    <>
      <svg className="sketch-art sketch-ink" viewBox={`0 0 ${String(BOARD)} ${String(height)}`} aria-hidden="true">
        <defs>
          <mask id={`${id}mask`} maskUnits="userSpaceOnUse" x="0" y="0" width={BOARD} height={height}>
            <path
              ref={mask}
              d={path}
              pathLength={1}
              fill="none"
              stroke="#fff"
              strokeWidth={width}
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeDasharray="1 2"
              style={{ strokeDashoffset: 1 }}
            />
          </mask>
          <filter id={`${id}gray`} x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
            <feColorMatrix type="saturate" values="0" />
            <feComponentTransfer>
              <feFuncR type="linear" slope="1.7" intercept="-0.25" />
              <feFuncG type="linear" slope="1.7" intercept="-0.25" />
              <feFuncB type="linear" slope="1.7" intercept="-0.25" />
            </feComponentTransfer>
          </filter>
        </defs>
        <g mask={`url(#${id}mask)`}>
          <image href={url} width={BOARD} height={height} preserveAspectRatio="xMidYMid slice" filter={`url(#${id}gray)`} />
        </g>
      </svg>
      <img className="sketch-art sketch-color" src={url} alt="" data-shown={colored} />
      {colored ? null : (
        <svg className="sketch-art" viewBox={`0 0 ${String(BOARD)} ${String(height)}`} aria-hidden="true">
          <Pencil pencil={pencil} />
        </svg>
      )}
    </>
  );
}

/** Props of {@link SketchFigure}. */
interface SketchFigureProps {
  /** The sketch. */
  sketch: Sketch;
  /** When its first event was written, as an ISO 8601 timestamp. */
  at: string;
  /** Where it stands: in the conversation, or filling a Screen that has nothing else to show. */
  place: 'chat' | 'screen';
  /**
   * Puts the frame in what holds it there, so a sketch that is not shown leaves no holder behind.
   *
   * @param frame The frame.
   */
  children?: (frame: ReactNode) => ReactNode;
  /** What shows in the sketch's stead once it is gone. */
  instead?: ReactNode;
}

/**
 * Renders a sketch.
 *
 * @param props The component's props.
 * @returns The frame and its caption, or `instead` for a sketch that is not shown.
 */
export function SketchFigure({ sketch, at, place, children, instead = null }: SketchFigureProps) {
  const reported = useSketchState(sketch, at);
  const still = useMediaQuery('(prefers-reduced-motion: reduce)');
  const key = `${place}:${sketch.id}`;
  // Whether it was watched as it came, which decides whether its picture is drawn in and how large it stands.
  const [live] = useState(
    () => reported === 'drawing' || revealed.has(key) || (reported === 'ready' && Date.now() - Date.parse(at) < NEWS_MS),
  );
  const [shownOnce] = useState(reported !== 'gone');
  const [loaded, setLoaded] = useState<string | null>(null);
  const [broken, setBroken] = useState<string | null>(null);
  const [done, setDone] = useState(() => revealed.has(key));
  const [closed, setClosed] = useState(false);
  const [open, setOpen] = useState(false);
  const url = sketch.url;
  const gone = reported === 'gone' || (url !== undefined && broken === url);

  useEffect(() => {
    if (!live || url === undefined) {
      return;
    }
    const picture = new Image();
    picture.onload = () => {
      setLoaded(url);
    };
    picture.onerror = () => {
      setBroken(url);
    };
    picture.src = url;
    return () => {
      picture.onload = null;
      picture.onerror = null;
    };
  }, [live, url]);

  useEffect(() => {
    if (!gone) {
      return;
    }
    const timer = window.setTimeout(() => {
      setClosed(true);
    }, CLOSE_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [gone]);

  if (closed || (gone && !shownOnce)) {
    return instead;
  }
  const arrived = url !== undefined && (!live || loaded === url);
  const stage = !arrived ? 'drawing' : live && !done && !still ? 'revealing' : 'still';
  const ratio = sketch.width / sketch.height;
  const height = Math.round(BOARD / ratio);
  const words =
    stage === 'drawing'
      ? sketch.caption === ''
        ? 'Sketching…'
        : `Sketching: ${sketch.caption}`
      : null;
  const style: CSSProperties & Record<'--sketch-ratio', number> = { '--sketch-ratio': ratio };
  const frame = (
    <div className="sketch" data-place={place} data-closing={gone || undefined}>
      <figure className="sketch-figure" data-size={live ? 'full' : 'small'} data-fade={(live && still) || undefined} style={style}>
        <button
          type="button"
          className="sketch-paper"
          data-stage={stage}
          disabled={stage !== 'still'}
          aria-label={stage === 'still' ? `Open the sketch larger: ${sketch.caption}` : (words ?? 'Sketch')}
          onClick={() => {
            setOpen(true);
          }}
        >
          {stage === 'drawing' ? (
            <Scribble height={height} still={still} />
          ) : stage === 'revealing' && url !== undefined ? (
            <Reveal
              url={url}
              height={height}
              onDone={() => {
                revealed.add(key);
                setDone(true);
              }}
            />
          ) : (
            <img
              className="sketch-art sketch-picture"
              src={url}
              alt={sketch.caption}
              onError={() => {
                setBroken(url ?? null);
              }}
            />
          )}
        </button>
        <figcaption className={cx('sketch-caption', stage === 'drawing' && 'sketch-caption-live')}>
          {words ?? (
            <>
              <span className="sketch-label">Sketch</span>
              {sketch.caption}
            </>
          )}
        </figcaption>
      </figure>
      {url === undefined ? null : (
        <PictureDialog
          open={open}
          onClose={() => {
            setOpen(false);
          }}
          url={url}
          name={sketch.caption === '' ? 'Sketch' : sketch.caption}
          detail="Sketch"
        />
      )}
    </div>
  );
  return children === undefined ? frame : children(frame);
}
