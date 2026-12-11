/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The ready-made shelf: free pieces a person sees and adds to their project with one press, so a
 * first game starts from something on screen rather than from nothing.
 *
 * The library offers it by one control at its top ({@link ReadyMadeEntry}), drawn with a few of
 * the shelf's own pictures so it says what it holds before it is opened; a control plane with
 * nothing on its shelf offers none (`useReadyMade.ts`). The shelf opens as a page over the studio
 * ({@link ReadyMadeDialog}), the whole screen on a phone: a search that answers as the person types,
 * a chip per pack, and a grid of square pictures with short names that reads its next page as its
 * end nears. Every word here is plain: the pieces are "ready-made" and "free to use", and nothing
 * names a file format, a license, a size in triangles, or a price.
 *
 * Pressing a piece opens it larger over the grid ({@link PieceView}), which stays where it was
 * underneath, with its name, its pack, a line that it is free to use, and the button that adds it:
 * "Add to game" in a Three.js game, which also places it in the game's world, and "Add to library"
 * anywhere else. Once added, the button says so and the library shows the entry
 * (`useProject.ts`, `addFromCatalog`), and the piece's picture in the grid carries a check for as
 * long as the library stays open. Back, or Escape, returns to the grid with focus on the piece. A
 * picture opens the piece and nothing else: no press here follows a link to where a file is kept.
 * @module
 */
import { useEffect, useId, useRef, useState } from 'react';
import { ArrowLeft, Check, ChevronRight, Plus, Search } from 'lucide-react';
import { Dialog } from '../components/Dialog';
import type { ReadyMadeAdded, ReadyMadeItem, ReadyMadePage } from '../lib/api';
import { cx } from '../lib/cx';
import { ErrorNotice } from './Notice';
import { PLACEHOLDER_TONE } from './Placeholder';
import { useShelfResults, type ReadyMadeShelf } from './useReadyMade';

/** How many pictures the library's control shows of the shelf. */
const ENTRY_PICTURES = 3;

/** How many quiet squares stand in for a page of pieces still being read. */
const PLACEHOLDER_TILES = 12;

/** How far below the visible part of the grid its next page is read. */
const READ_AHEAD = '0px 0px 600px 0px';

/**
 * The pieces the library's control shows: the first of each pack where the first page has
 * several, so the control shows the shelf's range, else its first pieces.
 *
 * @param first The shelf's first page.
 * @returns At most {@link ENTRY_PICTURES} pieces.
 */
function entryPieces(first: ReadyMadePage): ReadyMadeItem[] {
  const seen = new Set<string>();
  const firsts = first.items.filter((item) => {
    if (seen.has(item.pack)) {
      return false;
    }
    seen.add(item.pack);
    return true;
  });
  const rest = first.items.filter((item) => !firsts.includes(item));
  return [...firsts, ...rest].slice(0, ENTRY_PICTURES);
}

/** Props of {@link ReadyMadeEntry}. */
interface ReadyMadeEntryProps {
  /** The shelf's first page, whose pictures the control shows. */
  first: ReadyMadePage;
  /** Whether the project is a Three.js game, which the control's line names. */
  inGame: boolean;
  /** Opens the shelf. */
  onOpen: () => void;
}

/**
 * Renders the library's control that opens the shelf: a few of its pictures, its name, and a line
 * on what it is.
 *
 * @param props The component's props.
 * @returns The control.
 */
export function ReadyMadeEntry({ first, inGame, onOpen }: ReadyMadeEntryProps) {
  return (
    <button type="button" className="shelf-entry" aria-haspopup="dialog" onClick={onOpen}>
      <span className="flex flex-none -space-x-2" aria-hidden="true">
        {entryPieces(first).map((item) => (
          <span key={item.id} className="shelf-entry-picture">
            <img src={item.thumb} alt="" decoding="async" draggable={false} />
          </span>
        ))}
      </span>
      <span className="min-w-0 flex-1">
        <span className="block text-sm leading-tight font-semibold text-fg">Ready-made</span>
        <span className="mt-0.5 block truncate text-xs text-faint">
          {inGame ? 'Free pieces for your game' : 'Free pieces to start from'}
        </span>
      </span>
      <ChevronRight className="size-4 flex-none text-faint" aria-hidden="true" />
    </button>
  );
}

/** Props of {@link ReadyMadeDialog}. */
interface ReadyMadeDialogProps {
  /** Whether the shelf is open. */
  open: boolean;
  /** Closes it. */
  onClose: () => void;
  /** The shelf. */
  shelf: ReadyMadeShelf;
  /** Whether the project is a Three.js game, where adding a piece also places it in the world. */
  inGame: boolean;
  /** What each piece added while the library is open became, by the piece's identifier. */
  added: ReadonlyMap<string, ReadyMadeAdded>;
  /** Adds a piece. Rejects with an `ApiError`. */
  onAdd: (item: ReadyMadeItem) => Promise<ReadyMadeAdded>;
}

/**
 * Renders the shelf as a page over the studio, in the studio's dialog, which keeps focus inside
 * and closes on Escape, on its close button, and on a press outside it.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function ReadyMadeDialog({ open, onClose, shelf, inGame, added, onAdd }: ReadyMadeDialogProps) {
  const titleId = useId();
  return (
    <Dialog open={open} onClose={onClose} labelledBy={titleId} page focusTitle>
      <ShelfView titleId={titleId} shelf={shelf} inGame={inGame} added={added} onAdd={onAdd} />
    </Dialog>
  );
}

/** Props of {@link ShelfView}. */
interface ShelfViewProps {
  /** The identifier of the shelf's title. */
  titleId: string;
  /** The shelf. */
  shelf: ReadyMadeShelf;
  /** Whether the project is a Three.js game. */
  inGame: boolean;
  /** What each piece added became, by the piece's identifier. */
  added: ReadonlyMap<string, ReadyMadeAdded>;
  /** Adds a piece. */
  onAdd: (item: ReadyMadeItem) => Promise<ReadyMadeAdded>;
}

/**
 * Renders what the shelf holds: its title, the search, the packs, the grid, and the piece open
 * over it. The dialog mounts it afresh each time it opens, on the whole shelf.
 *
 * @param props The component's props.
 * @returns The shelf.
 */
function ShelfView({ titleId, shelf, inGame, added, onAdd }: ShelfViewProps) {
  const [words, setWords] = useState('');
  const [pack, setPack] = useState<string | null>(null);
  const [piece, setPiece] = useState<ReadyMadeItem | null>(null);
  // The piece whose picture takes focus back once its larger view closes.
  const [returnTo, setReturnTo] = useState<string | null>(null);
  const { results, typing, more, retry } = useShelfResults(shelf, words, pack);
  const scroller = useRef<HTMLDivElement>(null);
  const end = useRef<HTMLDivElement>(null);
  const tiles = useRef(new Map<string, HTMLButtonElement>());
  const gridId = useId();
  const count = results.items.length;

  useEffect(() => {
    const root = scroller.current;
    const target = end.current;
    if (root === null || target === null) {
      return;
    }
    // Made afresh as each page arrives, so an end still in view asks for the page after it.
    const watch = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          more();
        }
      },
      { root, rootMargin: READ_AHEAD },
    );
    watch.observe(target);
    return () => {
      watch.disconnect();
    };
  }, [more, count]);

  useEffect(() => {
    if (piece === null && returnTo !== null) {
      tiles.current.get(returnTo)?.focus();
    }
  }, [piece, returnTo]);

  /**
   * Shows the shelf of one pack, or of every pack.
   *
   * @param id The pack, or `null` for every pack.
   */
  function choosePack(id: string | null): void {
    setPack(id);
    scroller.current?.scrollTo({ top: 0 });
  }

  const asked = words.trim();
  const empty = !results.reading && !results.failed && results.total === 0;
  return (
    <div className="shelf">
      <div className="shelf-head">
        <h2 id={titleId} tabIndex={-1} className="text-lg leading-tight font-semibold outline-none">
          Ready-made
        </h2>
        <p className="mt-1 text-sm text-muted">Free to use. Pick a piece to see it up close.</p>
        <div className="relative mt-4">
          <Search
            className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-faint"
            aria-hidden="true"
          />
          <input
            type="search"
            className="field shelf-search"
            aria-label="Search the ready-made pieces"
            aria-controls={gridId}
            placeholder="Search, like tree or chest"
            enterKeyHint="search"
            autoComplete="off"
            maxLength={80}
            value={words}
            onChange={(event) => {
              setWords(event.target.value);
              scroller.current?.scrollTo({ top: 0 });
            }}
          />
        </div>
        {shelf.first.packs.length < 2 ? null : (
          <div className="shelf-packs" role="group" aria-label="Packs">
            <button
              type="button"
              className="chip"
              aria-pressed={pack === null}
              onClick={() => {
                choosePack(null);
              }}
            >
              All
            </button>
            {shelf.first.packs.map((one) => (
              <button
                key={one.id}
                type="button"
                className="chip"
                aria-pressed={pack === one.id}
                onClick={() => {
                  choosePack(pack === one.id ? null : one.id);
                }}
              >
                {one.name}
              </button>
            ))}
          </div>
        )}
      </div>
      <div ref={scroller} className="shelf-body thin-scroll" inert={piece !== null}>
        <div id={gridId} aria-busy={results.reading || typing} aria-label="Pieces" role="region">
          {empty ? (
            <p className="py-10 text-center text-sm text-muted">
              {asked === '' ? 'Nothing in this pack yet.' : `Nothing matches “${asked}”. Try another word.`}
            </p>
          ) : (
            <ul className="shelf-grid">
              {results.items.map((item) => (
                <li key={item.id}>
                  <button
                    ref={(node) => {
                      if (node === null) {
                        tiles.current.delete(item.id);
                      } else {
                        tiles.current.set(item.id, node);
                      }
                    }}
                    type="button"
                    className="shelf-tile group"
                    aria-haspopup="dialog"
                    onClick={() => {
                      setReturnTo(item.id);
                      setPiece(item);
                    }}
                  >
                    <span className={cx('shelf-picture', PLACEHOLDER_TONE)}>
                      <img src={item.thumb} alt="" loading="lazy" decoding="async" draggable={false} />
                      {added.has(item.id) ? (
                        <span className="shelf-added" aria-label="Added">
                          <Check className="size-3" aria-hidden="true" />
                        </span>
                      ) : null}
                    </span>
                    <span className="mt-1.5 block truncate text-[0.8125rem] leading-tight text-soft group-hover:text-fg">
                      {item.name}
                    </span>
                  </button>
                </li>
              ))}
              {results.reading
                ? Array.from({ length: count === 0 ? PLACEHOLDER_TILES : PLACEHOLDER_TILES / 2 }, (_, at) => (
                    <li key={`waiting-${String(at)}`} aria-hidden="true">
                      <span className={cx('shelf-picture block', PLACEHOLDER_TONE)} />
                      <span className={cx('mt-2 block h-2.5 w-2/3 rounded-sm', PLACEHOLDER_TONE)} />
                    </li>
                  ))
                : null}
            </ul>
          )}
          {results.failed ? (
            <div className="flex flex-col items-center gap-3 py-8 text-center">
              <p className="text-sm text-muted">Could not load the pieces.</p>
              <button type="button" className="btn btn-ghost btn-sm h-8 px-3 text-xs" onClick={retry}>
                Try again
              </button>
            </div>
          ) : null}
          <div ref={end} className="h-px" aria-hidden="true" />
        </div>
      </div>
      {piece === null ? null : (
        <PieceView
          key={piece.id}
          item={piece}
          inGame={inGame}
          added={added.get(piece.id) ?? null}
          onAdd={onAdd}
          onBack={() => {
            setPiece(null);
          }}
        />
      )}
    </div>
  );
}

/** Props of {@link PieceView}. */
interface PieceViewProps {
  /** The piece. */
  item: ReadyMadeItem;
  /** Whether the project is a Three.js game. */
  inGame: boolean;
  /** What the piece became where it was added, or `null` before. */
  added: ReadyMadeAdded | null;
  /** Adds it. */
  onAdd: (item: ReadyMadeItem) => Promise<ReadyMadeAdded>;
  /** Goes back to the grid. */
  onBack: () => void;
}

/**
 * Renders one piece larger, over the grid: its picture, its name and pack, that it is free to use,
 * and the button that adds it, which then says it was added and where it went.
 *
 * It opens with focus on its name, so a stray Enter adds nothing, and Escape goes back to the grid
 * rather than closing the shelf.
 *
 * @param props The component's props.
 * @returns The piece's view.
 */
function PieceView({ item, inGame, added, onAdd, onBack }: PieceViewProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const titleId = useId();

  useEffect(() => {
    heading.current?.focus();
  }, []);

  // Escape goes back to the grid: the dialog's own cancel, which would close the whole shelf, is held.
  useEffect(() => {
    const dialog = heading.current?.closest('dialog');
    if (dialog === null || dialog === undefined) {
      return;
    }
    const back = (event: Event): void => {
      event.preventDefault();
      onBack();
    };
    dialog.addEventListener('cancel', back);
    return () => {
      dialog.removeEventListener('cancel', back);
    };
  }, [onBack]);

  /** Adds the piece. */
  async function add(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onAdd(item);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="shelf-piece thin-scroll" role="group" aria-labelledby={titleId}>
      <button type="button" className="btn btn-quiet btn-sm -ml-2 h-9 px-2.5 text-sm" onClick={onBack}>
        <ArrowLeft className="size-4" aria-hidden="true" />
        All pieces
      </button>
      <div className="shelf-piece-body">
        <div className={cx('shelf-piece-picture', PLACEHOLDER_TONE)}>
          <img src={item.thumb} alt={item.name} decoding="async" draggable={false} />
        </div>
        <div className="flex min-w-0 flex-col">
          <h3 id={titleId} ref={heading} tabIndex={-1} className="text-xl leading-tight font-semibold outline-none">
            {item.name}
          </h3>
          <p className="mt-1 text-sm text-muted">{item.pack_name} pack</p>
          <p className="mt-4 flex items-center gap-2 text-sm text-soft">
            <Check className="size-4 flex-none text-ok" aria-hidden="true" />
            {inGame ? 'Free to use in your game.' : 'Free to use in your work.'}
          </p>
          <div className="shelf-piece-actions">
            <button
              type="button"
              className="btn btn-primary h-11 w-full px-5 text-sm sm:w-auto"
              disabled={busy || added !== null}
              onClick={() => {
                void add();
              }}
            >
              {added !== null ? (
                <Check className="size-4" aria-hidden="true" />
              ) : (
                <Plus className="size-4" aria-hidden="true" />
              )}
              {added !== null ? 'Added' : busy ? 'Adding…' : inGame ? 'Add to game' : 'Add to library'}
            </button>
            <p className="mt-2 min-h-5 text-sm text-muted" role="status">
              {added === null
                ? null
                : added.placed === null
                  ? 'It’s in your library.'
                  : 'It’s in your game and in your library.'}
            </p>
            {error === null ? null : <ErrorNotice error={error} />}
          </div>
        </div>
      </div>
    </div>
  );
}
