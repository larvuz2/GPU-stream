/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The AI video maker page's style library: every style Moody can start from
 * (`styles/catalog.ts`), with its filters always on screen and a grid of styles that follows them
 * at once.
 *
 * The filters are chips with counts, one row per group (visual style, subject, mood, color), and a
 * Simple switch beside the number of styles shown. Choices combine as `filterStyles` says (AND
 * across groups, OR within one), each count is what its chip would show next, and Clear drops
 * every choice. The grid shows {@link PAGE} styles and a button adds as many again, so a few
 * hundred styles never mount at once; changing the filters starts it over. The server renders the
 * first page unfiltered, which is what the browser hydrates.
 *
 * A tile is always its poster, lazy and sized from the catalog so nothing moves as it loads, over
 * a frame painted in the style's colors (`styleTint`), which is what shows where a file is slow or
 * missing; a poster that fails is taken out rather than shown broken. Every tile keeps one wide
 * shape so the grid stays even: a tall poster (Moody's own films are vertical) is shown whole in
 * it, centered over the same picture blurred and dimmed to fill the frame, a backdrop painted
 * once the poster has loaded, from the image already fetched, so the colors never show beside a
 * picture. Its clip plays over that backdrop the same way. A clip plays only for the one
 * tile a mouse rests on ({@link HOVER_MS}), or that a touch screen's preview button plays, muted
 * and looping, mounted only then and shown only once it is playing, so a tile never goes black.
 * Moving away, or another tile's preview, puts the poster back.
 *
 * A tile is a link to the page's own address for that style (`?style=<id>`): a plain click opens
 * the style's detail in a dialog on the page instead, and that address, shared or reloaded, opens
 * the same dialog once the page is hydrated, so every style has an address without a page of its
 * own. The dialog (`components/Dialog.tsx`) closes on Escape and gives the focus back to the tile.
 * It plays the clip larger, says what the style is and what it is made with, lists its filters,
 * and offers "Build with Moody": the studio's address for a new project of the style's kind with
 * the style chosen (`newProjectUrl`), where Moody first asks what the video is about and the
 * sign-in comes with the visitor's answer (`studio/GuestStudio.tsx`). No media is a link: a click
 * on a picture or a clip never opens its file.
 * @module
 */
import { useCallback, useEffect, useId, useMemo, useRef, useState, useSyncExternalStore, type MouseEvent } from 'react';
import { ArrowRight, Link2, Pause, Play } from 'lucide-react';
import { Dialog } from '../components/Dialog';
import { cx } from '../lib/cx';
import { brand } from '../lib/catalog';
import { wakeControlPlane } from '../lib/wake';
import { newProjectUrl } from '../landing/studio';
import {
  facetCounts,
  FILTER_GROUPS,
  filterStyles,
  findStyleEntry,
  isFiltered,
  labelsOf,
  mediaImage,
  mediaUrl,
  NO_SELECTION,
  STYLE_CATALOG,
  styleKind,
  styleTint,
  type FilterKey,
  type StyleEntry,
  type StyleSelection,
} from '../styles/catalog';
import { mayAutoplay } from './playback';
import { VIDEO_PATH } from './page';

/** How many styles the grid shows at first, and adds with each "Show more". */
const PAGE = 24;

/** How long a mouse rests on a tile before its clip starts, so sweeping across the grid loads nothing. */
const HOVER_MS = 180;

/** The query parameter that names the style whose detail is open. */
const STYLE_PARAMETER = 'style';

/** The page's own anchor for the library, which other pages link to. */
const SECTION_ID = 'styles';

/**
 * The page's address for a style, or for none.
 *
 * @param id The style's identifier, or `null` to drop it from the address.
 * @returns The address, with the rest of the query and the fragment kept.
 */
function addressFor(id: string | null): string {
  const address = new URL(window.location.href);
  if (id === null) {
    address.searchParams.delete(STYLE_PARAMETER);
  } else {
    address.searchParams.set(STYLE_PARAMETER, id);
  }
  return `${address.pathname}${address.search}${address.hash}`;
}

/** The subscribers to tell when the page changes the style in its address, which fires no event. */
const addressListeners = new Set<() => void>();

/**
 * Subscribes a listener to changes of the address, the browser's and the page's.
 *
 * @param listener Called after the address changes.
 * @returns The function that unsubscribes it.
 */
function subscribeAddress(listener: () => void): () => void {
  addressListeners.add(listener);
  window.addEventListener('popstate', listener);
  return () => {
    addressListeners.delete(listener);
    window.removeEventListener('popstate', listener);
  };
}

/**
 * Reads the style the address names.
 *
 * @returns Its identifier, or `null` where the address names none.
 */
function styleInAddress(): string | null {
  return new URLSearchParams(window.location.search).get(STYLE_PARAMETER);
}

/**
 * Names a style in the address, or drops it, in place and without a history entry.
 *
 * @param id The style's identifier, or `null` to drop it.
 */
function setStyleInAddress(id: string | null): void {
  window.history.replaceState(window.history.state, '', addressFor(id));
  for (const listener of addressListeners) {
    listener();
  }
}

/**
 * Whether a click is a plain one, which the page handles; one with a modifier or another button
 * opens the link as the browser would.
 *
 * @param event The click.
 * @returns `true` for a plain left click.
 */
function isPlainClick(event: MouseEvent<HTMLAnchorElement>): boolean {
  return event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey;
}

/**
 * The selection with one choice of a group turned on or off.
 *
 * @param selection The selection.
 * @param key The group.
 * @param id The choice.
 * @param on Whether it is chosen.
 * @returns The new selection.
 */
function toggled(selection: StyleSelection, key: FilterKey, id: string, on: boolean): StyleSelection {
  const next = new Set(selection.groups[key]);
  if (on) {
    next.add(id);
  } else {
    next.delete(id);
  }
  return { ...selection, groups: { ...selection.groups, [key]: next } };
}

/**
 * How many styles show, in words.
 *
 * @param count The number.
 * @returns "1 style", "312 styles".
 */
function styleCount(count: number): string {
  return `${count.toLocaleString('en-US')} ${count === 1 ? 'style' : 'styles'}`;
}

/**
 * Renders the style library.
 *
 * @returns The section.
 */
export function StyleExplorer() {
  const [selection, setSelection] = useState<StyleSelection>(NO_SELECTION);
  const [shown, setShown] = useState(PAGE);
  const [previewing, setPreviewing] = useState<string | null>(null);
  // The style whose detail is open is the one the address names: none on the server and while hydrating.
  const openId = useSyncExternalStore(subscribeAddress, styleInAddress, () => null);
  const [status, setStatus] = useState('');
  const firstAdded = useRef<number | null>(null);
  const grid = useRef<HTMLUListElement>(null);
  const titleId = useId();
  const total = STYLE_CATALOG.styles.length;

  const matches = useMemo(() => filterStyles(STYLE_CATALOG.styles, selection), [selection]);
  const counts = useMemo(() => facetCounts(STYLE_CATALOG.styles, selection), [selection]);
  const visible = matches.slice(0, shown);
  const filtered = isFiltered(selection);
  const open = openId === null ? undefined : findStyleEntry(openId);

  // An open detail offers to start a project, so the control plane is woken while the visitor looks.
  const opened = open !== undefined;
  useEffect(() => {
    if (opened) {
      wakeControlPlane();
    }
  }, [opened]);

  // "Show more" hands the focus to the first tile it added.
  useEffect(() => {
    const index = firstAdded.current;
    if (index === null) {
      return;
    }
    firstAdded.current = null;
    grid.current?.querySelectorAll<HTMLAnchorElement>('.sx-open')[index]?.focus();
  }, [shown]);

  const choose = (next: StyleSelection): void => {
    setSelection(next);
    setShown(PAGE);
    setPreviewing(null);
    setStatus(`${styleCount(filterStyles(STYLE_CATALOG.styles, next).length)} shown`);
  };

  const openStyle = useCallback((id: string): void => {
    setPreviewing(null);
    setStyleInAddress(id);
  }, []);

  const closeStyle = (): void => {
    setStyleInAddress(null);
  };

  return (
    <section className="vl-section" id={SECTION_ID} aria-labelledby={titleId}>
      <div className="shell">
        <div className="vl-heading">
          <p className="eyebrow">
            <span className="size-2 bg-fg" aria-hidden="true" />
            Style library
          </p>
          <h2 id={titleId} className="display vl-h2">
            Find your style.
          </h2>
          <p className="lede vl-lede">
            {styleCount(total)}, each with a short example. Pick one, and {brand} asks what your video is about.
          </p>
        </div>

        <div className="sx-filters">
          {FILTER_GROUPS.map((group) => (
            <FilterRow
              key={group.key}
              group={group.key}
              label={group.label}
              chosen={selection.groups[group.key]}
              counts={counts.groups[group.key]}
              onToggle={(id, on) => {
                choose(toggled(selection, group.key, id, on));
              }}
            />
          ))}
        </div>

        <div className="sx-bar">
          <label className="chip chip-sm">
            <input
              type="checkbox"
              className="sr-only"
              checked={selection.simple}
              disabled={!selection.simple && counts.simple === 0}
              onChange={(event) => {
                choose({ ...selection, simple: event.target.checked });
              }}
            />
            Simple
            <span className="sx-count">{counts.simple}</span>
          </label>
          <p className="sx-shown">
            <strong className="text-fg">{styleCount(matches.length)}</strong>
            {filtered ? <span className="text-muted"> of {total.toLocaleString('en-US')}</span> : null}
          </p>
          <button
            type="button"
            className="btn btn-quiet btn-sm ml-auto"
            aria-disabled={!filtered}
            onClick={() => {
              if (filtered) {
                choose(NO_SELECTION);
              }
            }}
          >
            Clear
          </button>
          <p className="sr-only" aria-live="polite">
            {status}
          </p>
        </div>

        {visible.length === 0 ? (
          <p className="sx-empty">No style has all of these. Clear a filter to see more.</p>
        ) : (
          <ul ref={grid} className="sx-grid" aria-label="Styles">
            {visible.map((entry) => (
              <StyleTile
                key={entry.id}
                entry={entry}
                playing={previewing === entry.id}
                onPreview={(play) => {
                  setPreviewing((current) => (play ? entry.id : current === entry.id ? null : current));
                }}
                onOpen={openStyle}
              />
            ))}
          </ul>
        )}

        {matches.length > visible.length ? (
          <div className="mt-8 flex justify-center">
            <button
              type="button"
              className="btn btn-ghost"
              onClick={() => {
                firstAdded.current = visible.length;
                setShown((count) => count + PAGE);
              }}
            >
              Show more
              <span className="text-muted">
                ({visible.length.toLocaleString('en-US')} of {matches.length.toLocaleString('en-US')})
              </span>
            </button>
          </div>
        ) : null}
      </div>

      <Dialog open={open !== undefined} onClose={closeStyle} labelledBy={`${titleId}-detail`} wide focusTitle>
        {open === undefined ? null : <StyleDetail entry={open} titleId={`${titleId}-detail`} />}
      </Dialog>
    </section>
  );
}

/** Props of {@link FilterRow}. */
interface FilterRowProps {
  /** The group. */
  group: FilterKey;
  /** Its name. */
  label: string;
  /** The choices picked in it. */
  chosen: ReadonlySet<string>;
  /** How many styles each choice would show. */
  counts: ReadonlyMap<string, number>;
  /**
   * Called when a choice is turned on or off.
   *
   * @param id The choice.
   * @param on Whether it is now chosen.
   */
  onToggle: (id: string, on: boolean) => void;
}

/**
 * Renders one filter group: its name and a chip per choice with what it would show. A choice that
 * would show nothing is dimmed and cannot be picked, unless it is picked already.
 *
 * @param props The component's props.
 * @returns The group.
 */
function FilterRow({ group, label, chosen, counts, onToggle }: FilterRowProps) {
  const labelId = useId();
  return (
    <div className="sx-group" role="group" aria-labelledby={labelId}>
      <p id={labelId} className="sx-legend">
        {label}
      </p>
      <ul className="chip-row sx-chips">
        {STYLE_CATALOG.filters[group].map((filter) => {
          const on = chosen.has(filter.id);
          const count = counts.get(filter.id) ?? 0;
          return (
            <li key={filter.id} className="flex-none">
              <label className="chip chip-sm">
                <input
                  type="checkbox"
                  className="sr-only"
                  checked={on}
                  disabled={!on && count === 0}
                  onChange={(event) => {
                    onToggle(filter.id, event.target.checked);
                  }}
                />
                {filter.label}
                <span className="sx-count">{count}</span>
              </label>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

/** Props of {@link StyleFrame}. */
interface StyleFrameProps {
  /** The style. */
  entry: StyleEntry;
  /** Whether its clip plays. */
  playing: boolean;
  /** Whether the frame is the detail's, which is shown at the clip's own proportions. */
  large?: boolean;
  /** Whether the poster is fetched at once rather than as it nears the screen. */
  eager?: boolean;
  /** Called when its clip cannot be played, so it is not offered again. */
  onClipFailed?: () => void;
}

/**
 * Renders a style's picture: its colors, its poster over them, and its clip over the poster while
 * it plays, shown once its first frame is drawn. Once the poster has loaded the frame is marked
 * `data-loaded`, which hides the colors and, for a tall picture, paints the blurred backdrop.
 *
 * @param props The component's props.
 * @returns The frame.
 */
function StyleFrame({ entry, playing, large = false, eager = false, onClipFailed }: StyleFrameProps) {
  const [posterFailed, setPosterFailed] = useState(false);
  const [posterLoaded, setPosterLoaded] = useState(false);
  const [drawn, setDrawn] = useState(false);
  const video = useRef<HTMLVideoElement>(null);
  const [first, second] = styleTint(entry);
  const tall = entry.height > entry.width;

  if (!playing && drawn) {
    setDrawn(false);
  }

  useEffect(() => {
    const element = video.current;
    if (element === null || !playing) {
      return;
    }
    // Set on the element, since React does not write `muted` as an attribute and only a muted clip may start by itself.
    element.muted = true;
    element.play().catch(() => undefined);
  }, [playing]);

  return (
    <span
      className={cx('sx-frame', large && 'sx-frame-large')}
      data-tall={tall ? '' : undefined}
      data-loaded={posterLoaded ? '' : undefined}
      style={{
        '--sx-a': first,
        '--sx-b': second,
        '--sx-ratio': String(entry.width / entry.height),
        '--sx-poster': tall ? mediaImage(entry.poster) : undefined,
      }}
    >
      {posterFailed ? null : (
        <img
          ref={(image) => {
            // A poster that settled before the page was hydrated fired its events with no one listening.
            if (image?.complete === true) {
              if (image.naturalWidth === 0) {
                setPosterFailed(true);
              } else {
                setPosterLoaded(true);
              }
            }
          }}
          src={mediaUrl(entry.poster)}
          alt=""
          width={entry.width}
          height={entry.height}
          loading={eager ? 'eager' : 'lazy'}
          decoding="async"
          draggable={false}
          onLoad={() => {
            setPosterLoaded(true);
          }}
          onError={() => {
            setPosterFailed(true);
          }}
        />
      )}
      {playing ? (
        <video
          ref={video}
          className={cx(drawn && 'sx-video-on')}
          src={mediaUrl(entry.clip)}
          width={entry.width}
          height={entry.height}
          preload="auto"
          muted
          loop
          playsInline
          disablePictureInPicture
          disableRemotePlayback
          controlsList="nodownload noplaybackrate"
          onPlaying={() => {
            setDrawn(true);
          }}
          onError={() => {
            onClipFailed?.();
          }}
          onContextMenu={(event) => {
            event.preventDefault();
          }}
        />
      ) : null}
    </span>
  );
}

/** Props of {@link StyleTile}. */
interface StyleTileProps {
  /** The style. */
  entry: StyleEntry;
  /** Whether its clip is the one playing. */
  playing: boolean;
  /**
   * Called to play or stop its clip.
   *
   * @param play Whether it plays.
   */
  onPreview: (play: boolean) => void;
  /**
   * Called to open its detail.
   *
   * @param id The style's identifier.
   */
  onOpen: (id: string) => void;
}

/**
 * Renders one style of the grid: a link to its detail, its picture, its name and first visual
 * style, and on a touch screen a button that plays its clip in place.
 *
 * @param props The component's props.
 * @returns The tile.
 */
function StyleTile({ entry, playing, onPreview, onOpen }: StyleTileProps) {
  const [clipFailed, setClipFailed] = useState(false);
  const timer = useRef<number | null>(null);
  const look = labelsOf(entry, 'visual')[0];

  const stopTimer = (): void => {
    if (timer.current !== null) {
      window.clearTimeout(timer.current);
      timer.current = null;
    }
  };
  useEffect(() => stopTimer, []);

  return (
    <li
      className="sx-tile"
      onPointerEnter={(event) => {
        if (event.pointerType === 'mouse' && !clipFailed && mayAutoplay()) {
          stopTimer();
          timer.current = window.setTimeout(() => {
            onPreview(true);
          }, HOVER_MS);
        }
      }}
      onPointerLeave={(event) => {
        if (event.pointerType === 'mouse') {
          stopTimer();
          onPreview(false);
        }
      }}
    >
      <a
        className="sx-open"
        href={`${VIDEO_PATH}?${STYLE_PARAMETER}=${encodeURIComponent(entry.id)}`}
        onClick={(event) => {
          if (isPlainClick(event)) {
            event.preventDefault();
            onOpen(entry.id);
          }
        }}
      >
        <StyleFrame
          entry={entry}
          playing={playing && !clipFailed}
          onClipFailed={() => {
            setClipFailed(true);
            onPreview(false);
          }}
        />
        <span className="sx-name">{entry.name}</span>
        {look === undefined ? null : <span className="sx-meta">{look}</span>}
      </a>
      {clipFailed ? null : (
        <button
          type="button"
          className="sx-preview"
          aria-pressed={playing}
          aria-label={`${playing ? 'Stop' : 'Play'} the example of ${entry.name}`}
          onClick={() => {
            onPreview(!playing);
          }}
        >
          {playing ? <Pause className="size-3.5 fill-current" aria-hidden="true" /> : <Play className="size-3.5 translate-x-px fill-current" aria-hidden="true" />}
        </button>
      )}
    </li>
  );
}

/** Props of {@link StyleDetail}. */
interface StyleDetailProps {
  /** The style. */
  entry: StyleEntry;
  /** The `id` of its name, which titles the dialog. */
  titleId: string;
}

/**
 * Renders a style's detail, inside the dialog: its name and line, its clip, what it is made with,
 * its filters, and the button that starts a video in it.
 *
 * The clip starts by itself where the visitor welcomes motion, since they opened it; elsewhere its
 * poster waits for the play button. There are no browser controls, which would offer the file.
 *
 * @param props The component's props.
 * @returns The detail.
 */
function StyleDetail({ entry, titleId }: StyleDetailProps) {
  const [playing, setPlaying] = useState(mayAutoplay);
  const [clipFailed, setClipFailed] = useState(false);
  const [copied, setCopied] = useState('');
  const kind = styleKind(entry);
  const tags = FILTER_GROUPS.flatMap((group) => labelsOf(entry, group.key));
  const start = newProjectUrl({ discipline: kind.discipline, format: kind.format, style: entry.id });

  const copyLink = (): void => {
    const address = new URL(addressFor(entry.id), window.location.origin).href;
    navigator.clipboard
      .writeText(address)
      .then(() => {
        setCopied('Link copied.');
      })
      .catch(() => {
        setCopied(`Copy this link: ${address}`);
      });
  };

  return (
    <div className="sx-detail">
      <h2 id={titleId} tabIndex={-1} className="pr-10 text-xl outline-none font-semibold tracking-tight text-fg sm:text-2xl">
        {entry.name}
      </h2>
      <p className="mt-1 text-muted">{entry.line}</p>
      <div className="sx-detail-media" style={{ '--sx-ratio': String(entry.width / entry.height) }}>
        <StyleFrame
          entry={entry}
          playing={playing && !clipFailed}
          large
          eager
          onClipFailed={() => {
            setClipFailed(true);
          }}
        />
        {clipFailed ? null : (
          <button
            type="button"
            className="sx-detail-play"
            aria-pressed={playing}
            onClick={() => {
              setPlaying(!playing);
            }}
          >
            {playing ? <Pause className="size-4 fill-current" aria-hidden="true" /> : <Play className="size-4 translate-x-px fill-current" aria-hidden="true" />}
            {playing ? 'Pause' : 'Play'}
          </button>
        )}
      </div>
      <p className="mt-4 text-sm text-muted">
        Made with: <span className="text-fg">{entry.made_with}</span>
      </p>
      {tags.length === 0 ? null : (
        <ul className="mt-3 flex flex-wrap gap-1.5" aria-label="Filters">
          {tags.map((tag) => (
            <li key={tag} className="sx-tag">
              {tag}
            </li>
          ))}
        </ul>
      )}
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <a href={start} className="btn btn-primary">
          Build with {brand}
          <ArrowRight className="size-4" aria-hidden="true" />
        </a>
        <button type="button" className="btn btn-quiet btn-sm" onClick={copyLink}>
          <Link2 className="size-4" aria-hidden="true" />
          Copy link
        </button>
      </div>
      <p className="mt-3 text-sm text-faint">
        {brand} asks what your video is about, then makes it in this style.
      </p>
      <p className="mt-1 text-sm break-all text-muted" aria-live="polite">
        {copied}
      </p>
    </div>
  );
}
