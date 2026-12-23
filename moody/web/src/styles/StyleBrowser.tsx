/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The whole style library to browse: every style Moody can start from (`catalog.ts`), with its
 * filters always on screen and a grid of styles that follows them at once. The AI video maker
 * page's explorer shows it as a section of the page and says what a tile does ({@link TileAction});
 * the studio shows the library as a showcase of its own (`studio/ui/showcase/libraryTabs.ts`).
 *
 * The filters are chips with counts, one row per group (visual style, subject, mood, color), and a
 * Simple switch beside the number of styles shown. Choices combine as `filterStyles` says (AND
 * across groups, OR within one), each count is what its chip would show next, and Clear drops
 * every choice. The grid shows {@link PAGE} styles and a button adds as many again, so a few
 * hundred styles never mount at once; changing the filters starts it over, and "Show more" hands
 * the focus to the first tile it added. One tile's clip plays at a time (`StyleTile.tsx`).
 * @module
 */
import { useEffect, useId, useMemo, useRef, useState } from 'react';
import {
  facetCounts,
  FILTER_GROUPS,
  filterStyles,
  isFiltered,
  NO_SELECTION,
  STYLE_CATALOG,
  styleCount,
  type FilterKey,
  type StyleEntry,
  type StyleSelection,
} from './catalog';
import { StyleTile, type TileAction } from './StyleTile';

/** How many styles the grid shows at first, and adds with each "Show more". */
const PAGE = 24;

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

/** Props of {@link StyleBrowser}. */
interface StyleBrowserProps {
  /**
   * What pressing a style's tile does.
   *
   * @param entry The style.
   * @returns The tile's action.
   */
  action: (entry: StyleEntry) => TileAction;
}

/**
 * Renders the filters, the number of styles they leave, and the grid of those styles.
 *
 * @param props The component's props.
 * @returns The filters and the grid.
 */
export function StyleBrowser({ action }: StyleBrowserProps) {
  const [selection, setSelection] = useState<StyleSelection>(NO_SELECTION);
  const [shown, setShown] = useState(PAGE);
  const [previewing, setPreviewing] = useState<string | null>(null);
  const [status, setStatus] = useState('');
  const firstAdded = useRef<number | null>(null);
  const grid = useRef<HTMLUListElement>(null);
  const total = STYLE_CATALOG.styles.length;

  const matches = useMemo(() => filterStyles(STYLE_CATALOG.styles, selection), [selection]);
  const counts = useMemo(() => facetCounts(STYLE_CATALOG.styles, selection), [selection]);
  const visible = matches.slice(0, shown);
  const filtered = isFiltered(selection);

  useEffect(() => {
    const index = firstAdded.current;
    if (index === null) {
      return;
    }
    firstAdded.current = null;
    grid.current?.querySelectorAll<HTMLElement>('.sx-open')[index]?.focus();
  }, [shown]);

  const choose = (next: StyleSelection): void => {
    setSelection(next);
    setShown(PAGE);
    setPreviewing(null);
    setStatus(`${styleCount(filterStyles(STYLE_CATALOG.styles, next).length)} shown`);
  };

  return (
    <>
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
              action={action(entry)}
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
    </>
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
