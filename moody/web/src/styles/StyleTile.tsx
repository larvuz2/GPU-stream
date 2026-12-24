/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * One style of a grid of the style library: its picture (`StyleFrame.tsx`), its name, what kind of
 * look it is (`lookOf`), and the way its example clip is played.
 *
 * A clip plays only for the one tile a mouse rests on ({@link HOVER_MS}), so sweeping across a
 * grid loads nothing, or that a touch screen's preview button plays, since a screen with no mouse
 * has nothing to rest on a tile; which tile plays is its grid's to say, so starting one stops the
 * other. Moving away, or another tile's preview, puts the poster back. Where the visitor asked for
 * less motion or to save data, a mouse plays nothing by resting (`mayAutoplay`).
 *
 * Pressing the tile follows a link to its page's own address for the style, whose plain click the
 * page handles itself ({@link TileAction}). It never opens a file: the poster and the clip are only
 * shown.
 * @module
 */
import { useEffect, useRef, useState, type MouseEvent } from 'react';
import { Pause, Play } from 'lucide-react';
import { mayAutoplay } from '../lib/autoplay';
import { lookOf, type StyleEntry } from './catalog';
import { StyleFrame } from './StyleFrame';

/** How long a mouse rests on a tile before its clip starts, so sweeping across the grid loads nothing. */
const HOVER_MS = 180;

/** What pressing a tile does: follow a link whose plain click the page handles itself. */
export interface TileAction {
  /** The address the tile links to, which a click with a modifier opens as the browser would. */
  href: string;
  /** Called for a plain click, in place of following the link. */
  onOpen: () => void;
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
  /** What pressing it does. */
  action: TileAction;
}

/**
 * Renders one style of a grid: its link, its picture, its name and what kind of look it is, and on
 * a touch screen a button that plays its clip in place.
 *
 * @param props The component's props.
 * @returns The tile.
 */
export function StyleTile({ entry, playing, onPreview, action }: StyleTileProps) {
  const [clipFailed, setClipFailed] = useState(false);
  const timer = useRef<number | null>(null);
  const look = lookOf(entry);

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
        href={action.href}
        onClick={(event) => {
          if (isPlainClick(event)) {
            event.preventDefault();
            onPreview(false);
            action.onOpen();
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
