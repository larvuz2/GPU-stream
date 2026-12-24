/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The line under the work on the Screen: what it is, how it stands, and what can be done with it.
 *
 * Its name is a button where the Screen has more than one piece to go back to, whose menu lists
 * them all, the newest first. Under it is where the work stands: what the agent is doing while it is
 * at work on it, and otherwise how long ago it was left there. An earlier piece the person went back
 * to says how old it is instead, since nobody is at work on that one.
 *
 * At its end is the newest look at the work the running turn has shown, a picture small enough to
 * take in at a glance, which opens in the media viewer. The buttons lead to the settings the file
 * was made with, hand the work over to keep, and find it in the conversation. A movie and versions
 * name themselves and carry their own such buttons (`MovieScreen.tsx`, `VersionsScreen.tsx`), so
 * under those this line has only what they lack.
 *
 * The name and the state each keep to one line, cut off where they are too long (`.work-bar` in
 * `studio.css`).
 * @module
 */
import { AppWindow, Check, ChevronDown, Download, Film, Gamepad2, MessageSquare } from 'lucide-react';
import type { Media } from '../lib/api';
import { KindIcon } from './AssetThumb';
import { FileLink } from './FileLink';
import { useLiveSource } from './freshAddress';
import { useNow } from './hooks';
import { filePicture } from './kinds';
import { MadeWithButton } from './MadeWith';
import { Menu } from './Menu';
import { ago, agoText } from './present';
import { pageFile } from './publishedPage';
import { openViewer } from './viewer/context';
import { viewerItems } from './viewer/items';
import type { FileWork, Work } from './work';

/** Props of {@link WorkBar}. */
interface WorkBarProps {
  /** The work on the Screen. */
  shown: Work;
  /** Everything the Screen can go back to, the newest first, the work shown among it. */
  pieces: readonly Work[];
  /** Puts another piece on the Screen. */
  onPick: (work: Work) => void;
  /** What the agent is doing now, in a few words, or `null` while no turn runs. */
  activity: string | null;
  /** The newest look at the work a running turn has shown, or `null`. */
  look: FileWork | null;
  /** Leads to where the work was shown in the conversation, or `null` where it shows it nowhere. */
  onShow: (() => void) | null;
}

/**
 * The file a piece of work is taken away as.
 *
 * @param work The work.
 * @returns The file, or `null` for work that is no one file.
 */
function takenAway(work: Work): Media | null {
  return work.kind === 'file' ? work.media : work.kind === 'page' ? pageFile(work.version.artifact) : null;
}

/**
 * Renders the line.
 *
 * @param props The component's props.
 * @returns The line.
 */
export function WorkBar({ shown, pieces, onPick, activity, look, onShow }: WorkBarProps) {
  const now = useNow(true, 60_000);
  const named = shown.kind === 'movie' || shown.kind === 'versions';
  const file = takenAway(shown);
  const newest = pieces[0]?.key === shown.key;
  return (
    <div className="work-bar">
      <div className="work-bar-name">
        {pieces.length > 1 ? (
          <PieceMenu shown={shown} pieces={pieces} now={now} onPick={onPick} />
        ) : named ? null : (
          <p className="truncate px-1 text-sm" title={shown.name}>
            {shown.name}
          </p>
        )}
      </div>
      <p className="work-bar-state" title={activity === null || !newest ? undefined : activity}>
        {!newest ? (
          `An earlier piece · ${agoText(shown.at, now)}`
        ) : activity === null ? (
          `Where you left off · ${agoText(shown.at, now)}`
        ) : (
          <>
            <span className="dot dot-live mr-2" aria-hidden="true" />
            <span className="min-w-0 truncate">
              Being worked on · <span className="text-lavender">{activity}</span>
            </span>
          </>
        )}
      </p>
      <div className="work-bar-actions">
        {shown.kind === 'file' ? <MadeWithButton media={shown.media} /> : null}
        {file === null ? null : (
          <FileLink download={file} className="icon-btn icon-btn-sm" aria-label="Download" title="Download">
            <Download aria-hidden="true" />
          </FileLink>
        )}
        {onShow === null || named ? null : (
          <button
            type="button"
            className="icon-btn icon-btn-sm"
            aria-label="Show it in the conversation"
            title="Show it in the conversation"
            onClick={onShow}
          >
            <MessageSquare aria-hidden="true" />
          </button>
        )}
      </div>
      {look === null ? null : <Look key={look.key} look={look} />}
    </div>
  );
}

/** Props of {@link PieceIcon}. */
interface PieceIconProps {
  /** The piece. */
  work: Work;
}

/**
 * Renders the icon that says what kind of thing a piece is.
 *
 * @param props The component's props.
 * @returns The icon.
 */
function PieceIcon({ work }: PieceIconProps) {
  switch (work.kind) {
    case 'page':
      return <AppWindow aria-hidden="true" />;
    case 'game':
      return <Gamepad2 aria-hidden="true" />;
    case 'movie':
    case 'versions':
      return <Film aria-hidden="true" />;
    case 'file':
      return <KindIcon kind={work.file} />;
  }
}

/** Props of {@link PieceMenu}. */
interface PieceMenuProps {
  /** The piece on the Screen. */
  shown: Work;
  /** The pieces, the newest first. */
  pieces: readonly Work[];
  /** The time now, in milliseconds since the epoch. */
  now: number;
  /** Puts another piece on the Screen. */
  onPick: (work: Work) => void;
}

/**
 * The menu's place and size: under the line in the column, no wider than the narrowest column, and
 * over the work in focus mode, where the conversation is under the line. A long list scrolls in it.
 */
const MENU_CLASS =
  'w-68 max-w-[calc(100vw-2rem)] max-h-[min(20rem,45dvh)] overflow-y-auto overscroll-contain ' +
  'in-data-[focus=true]:top-auto in-data-[focus=true]:bottom-full in-data-[focus=true]:mt-0 in-data-[focus=true]:mb-1.5';

/**
 * Renders the name of the piece on the Screen as the button of the menu of them all.
 *
 * @param props The component's props.
 * @returns The button and its menu.
 */
function PieceMenu({ shown, pieces, now, onPick }: PieceMenuProps) {
  return (
    <Menu
      label={`${shown.name}, one of ${String(pieces.length)} pieces of this project`}
      trigger={
        <>
          <span className="truncate">{shown.name}</span>
          <ChevronDown className="size-3.5 flex-none text-faint" aria-hidden="true" />
        </>
      }
      triggerClassName="latest-pick"
      placement="below-start"
      menuClassName={MENU_CLASS}
      items={
        <>
          {pieces.map((piece, place) => {
            const current = piece.key === shown.key;
            return (
              <button
                key={piece.key}
                type="button"
                role="menuitem"
                className="menu-item"
                aria-current={current ? 'true' : undefined}
                onClick={() => {
                  onPick(piece);
                }}
              >
                <PieceIcon work={piece} />
                <span className="min-w-0 flex-1 truncate">{piece.name}</span>
                <span className="flex-none text-xs text-faint">{place === 0 ? 'Latest' : ago(piece.at, now)}</span>
                {current ? (
                  <>
                    <Check aria-hidden="true" />
                    <span className="sr-only">, showing</span>
                  </>
                ) : (
                  <span className="size-4 flex-none" />
                )}
              </button>
            );
          })}
        </>
      }
    />
  );
}

/** Props of {@link Look}. */
interface LookProps {
  /** The look. */
  look: FileWork;
}

/**
 * Renders the newest look at the work as a small picture that opens it.
 *
 * @param props The component's props.
 * @returns The button, or nothing for a look that has no picture.
 */
function Look({ look }: LookProps) {
  const { src } = useLiveSource(filePicture(look.media) ?? undefined);
  const items = viewerItems([look.media], look.name);
  if (src === undefined || items.length === 0) {
    return null;
  }
  return (
    <button
      type="button"
      className="work-look"
      aria-label={`Open the newest look: ${look.name}`}
      title={look.name}
      onClick={() => {
        openViewer({ items });
      }}
    >
      <img src={src} alt="" decoding="async" />
    </button>
  );
}
