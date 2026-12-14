/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The AI video maker page's style library: every style Moody can start from
 * (`styles/catalog.ts`), browsed with the library's own filters and grid (`styles/StyleBrowser.tsx`),
 * which the studio's style picker card shows too. The server renders the first page unfiltered,
 * which is what the browser hydrates.
 *
 * A tile (`styles/StyleTile.tsx`) is a link to the page's own address for that style
 * (`?style=<id>`): a plain click opens the style's detail in a dialog on the page instead, and that
 * address, shared or reloaded, opens the same dialog once the page is hydrated, so every style has
 * an address without a page of its own. The dialog (`components/Dialog.tsx`) closes on Escape and
 * gives the focus back to the tile. It plays the clip larger, says what the style is and what it
 * is made with, lists its filters, and offers "Build with Moody": the studio's address for a new
 * project of the style's kind with the style chosen (`newProjectUrl`), where Moody first asks what
 * the video is about and the sign-in comes with the visitor's answer (`studio/GuestStudio.tsx`).
 * No media is a link: a click on a picture or a clip never opens its file.
 * @module
 */
import { useCallback, useEffect, useId, useState, useSyncExternalStore } from 'react';
import { ArrowRight, Link2, Pause, Play } from 'lucide-react';
import { Dialog } from '../components/Dialog';
import { mayAutoplay } from '../lib/autoplay';
import { brand } from '../lib/catalog';
import { wakeControlPlane } from '../lib/wake';
import { newProjectUrl } from '../landing/studio';
import { FILTER_GROUPS, findStyleEntry, labelsOf, STYLE_CATALOG, styleCount, styleKind, type StyleEntry } from '../styles/catalog';
import { StyleBrowser } from '../styles/StyleBrowser';
import { StyleFrame } from '../styles/StyleFrame';
import { VIDEO_PATH } from './page';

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
 * Renders the style library.
 *
 * @returns The section.
 */
export function StyleExplorer() {
  // The style whose detail is open is the one the address names: none on the server and while hydrating.
  const openId = useSyncExternalStore(subscribeAddress, styleInAddress, () => null);
  const titleId = useId();
  const total = STYLE_CATALOG.styles.length;
  const open = openId === null ? undefined : findStyleEntry(openId);

  // An open detail offers to start a project, so the control plane is woken while the visitor looks.
  const opened = open !== undefined;
  useEffect(() => {
    if (opened) {
      wakeControlPlane();
    }
  }, [opened]);

  const openStyle = useCallback((id: string): void => {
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

        <StyleBrowser
          action={(entry) => ({
            href: `${VIDEO_PATH}?${STYLE_PARAMETER}=${encodeURIComponent(entry.id)}`,
            onOpen: () => {
              openStyle(entry.id);
            },
          })}
        />
      </div>

      <Dialog open={open !== undefined} onClose={closeStyle} labelledBy={`${titleId}-detail`} wide focusTitle>
        {open === undefined ? null : <StyleDetail entry={open} titleId={`${titleId}-detail`} />}
      </Dialog>
    </section>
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
