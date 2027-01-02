/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Screen: what the project is working on, always in view. It is the live stream of an engine
 * while one is on it, and the work itself the rest of the time.
 *
 * The work is what the log says the project was left at, or what a running turn is making
 * (`work.ts`): a page the agent published running small (`WorkScreen.tsx`), a picture, a video, a
 * sound, a 3D model, or a document, the versions of a video over their tracks
 * (`VersionsScreen.tsx`), a movie over its timeline (`MovieScreen.tsx`), or the project's game. A
 * line under it names it, says whether the agent is on it or when it was left, and leads to the
 * earlier pieces (`WorkBar.tsx`). A click on it opens the full view its kind has when it is opened
 * from the conversation (`workOpen.ts`). None of it costs an engine: the page draws it from the log.
 * A project with nothing made yet shows what the agent is doing instead (`WorkWaiting.tsx`), with
 * the conversation's sketch where it has one.
 *
 * The stage is one element for the life of the project, which the layout moves between the top
 * of the right column and the top of the center (`studio.css`), so the stream's iframe is never
 * remounted and its connection survives the move. In the column, a layer over the stream turns a
 * click into focus mode, since a click inside the iframe never reaches this page; in focus mode
 * the layer is gone and the stream takes input.
 *
 * The stream is served from the engine's own origin under a link minted for each load. Some
 * browsers refuse that origin its cookie inside another site's frame, and a frame the stream's
 * server will not be framed by loads empty; neither is visible from this page, since a frame of
 * another origin cannot be read. So the stage says what it can: a frame that has not loaded in
 * twenty seconds is reported as stalled, and the way to open the stream in a tab of its own is
 * always one click away, with a note under a loaded frame for the case this page cannot see.
 *
 * An engine that streams more than its desktop (`Session.streams`: an Unreal engine's Desktop,
 * where the files, the GitHub client, and Blender are, and Unreal, the editor's own stream) gets a
 * toggle between them in the header, in the column and in focus mode alike, with Alt+1, Alt+2,
 * and so on as its keys while this page, rather than the stream, has the keyboard. An Unreal engine
 * on a machine without a GPU has no editor stream (`Session.picture` `board`): its toggle is Game,
 * first and shown unless another is chosen, and Desktop. Game is a view the page draws itself from
 * what the agent showed and where the game's link stands (`UnrealBoard.tsx`), so looking at it costs
 * the machine nothing, and its Desktop is loaded only once it is first shown, then kept like any
 * other picture, rather than encoded unseen on a machine whose processor builds the game. Outside focus
 * mode the toggle takes the place of the engine's name, which only focus mode has room for. Every picture
 * of the engine on screen is loaded at once and kept loaded, the ones not shown hidden rather than
 * removed, so a switch is instant and the stream switched away from keeps its connection: both
 * pictures are streamed for as long as the engine is on screen, which the switching is worth. A
 * picture opens first at the link its listing reported, and a retry mints a fresh one; a later
 * listing's links never reload a frame that is up. Which picture is shown is the workspace's,
 * since the agent switches it too (a `screen` event).
 *
 * The Screen's header is its fold, and says at its right whether anything is on it, by the color of
 * the screen mark there and, for assistive technology, in the fold's name. It is unfolded unless the
 * person folded it (`folds.ts`), and putting an engine on screen unfolds it. Folded, the header is
 * the title, the arrow, and the mark; the engine's name and the controls show while it is unfolded.
 * On a narrow screen it heads the right column's view the same way; with no focus mode there, the
 * stream takes the person's input wherever it is shown.
 *
 * An engine put on screen takes the work's place, and a switch in the header brings the work back
 * over it. While the work is shown over a running engine the stream is not loaded, so the engine
 * encodes no picture nobody watches; going back to it connects again. The engine itself runs on,
 * which the stage says.
 *
 * A running engine's machine stops once nobody uses it for a while and restarts at the longest it
 * runs at a stretch, its work kept either way; one quiet line under the header says so shortly
 * before either (`MachineNotice.tsx`), from a clock read that is not use of the machine.
 *
 * An engine that runs in the person's own tab (`browserEngine.ts`) has the app itself in the
 * stage where another has its stream (`BrowserFrame.tsx`). Its frame is drawn for as long as the
 * engine is open and only hidden while something else has the screen or the panel is folded,
 * since taking it away would end the program; so the stage's body stays in the page, hidden,
 * while such an engine is open. Opening it in a new tab opens the studio there on this project
 * with the engine taken over, which ends it here.
 *
 * A project whose kind is a game played in the tab (`gameEngine.ts`) has the game in the stage
 * from the start (`GameScreen.tsx`): it stands among the project's engines, and the workspace puts
 * it on screen while it is the project's work. Its frame is drawn for as long as the project is
 * open, hidden rather than removed while something else has the screen or the panel is folded, and
 * the game is told whether it is seen so it pauses while it is not. In the column a click on it
 * enters focus mode and hands the game the keyboard at once, as one click on a stream enters focus
 * mode, so the person clicks once and plays; on a narrow screen it takes touches directly. Its
 * header has a button that puts the game, with what is drawn over it, in fullscreen where the
 * browser allows it, and none where it does not (an iPhone's Safari), and beside it Share, which
 * makes a link that plays the game for anyone (`ShareGame.tsx`). An Unreal engine's header has the
 * same Share, running or not, whose link plays the project's newest publish for the browser; outside
 * focus mode it is its icon alone, since the column has no room for its word beside the picture toggle.
 * An Unreal engine that streams the editor has Close Unreal Editor beside it, which hands the project
 * back to the machine without the editor's picture; while that hand-over, or the one Open Unreal
 * Editor starts from the Game view, is under way, the Screen follows its steps in the place of the
 * engine leaving and the one starting (`HandoverScreen`), and a hand-over that failed or was refused
 * says so in a line under the header. While a narrow screen's
 * conversation has the window, the stage of a game is laid out out of sight rather than removed
 * (`studio.css`), so the paused game keeps a size to draw the agent's screenshots at.
 * @module
 */
import { useCallback, useEffect, useRef, useState, type ComponentType, type ReactNode } from 'react';
import {
  Box,
  ChevronDown,
  Gamepad2,
  ExternalLink,
  Fullscreen,
  Layers,
  Maximize2,
  Minimize2,
  Monitor,
  MonitorPlay,
  RefreshCw,
  type LucideIcon,
} from 'lucide-react';
import {
  DESKTOP_STREAM,
  GAME_STREAM,
  isActive,
  type EngineClock,
  type EngineStream,
  type Session,
} from '../lib/api';
import { BrowserFrame } from './BrowserFrame';
import { GameScreen } from './GameScreen';
import { ShareGame, ShareUnreal } from './ShareGame';
import { CloseEditor, HandoverNote, HandoverScreen, UnrealBoard } from './UnrealBoard';
import { handoverFailure, handoverUnderway, type BoardPictures, type Handover } from './unrealEditor';
import type { WebLinkCalls } from './webLink';
import { UNREAL_APP } from '../lib/unreal';
import { findApp, findTier, type CatalogApp } from '../lib/catalog';
import { cx } from '../lib/cx';
import { clock, timestamp } from '../lib/format';
import { useNow } from './hooks';
import { MachineNotice } from './MachineNotice';
import { describeEndReason, describeError, endedAtTimeLimit } from './messages';
import { GPU_STARTING, GPU_STARTING_TIME, openMintedTab, startingOnGpu } from './present';
import { MovieScreen } from './MovieScreen';
import type { PointerStore } from './pointing';
import type { MovieShown, Version } from './transcript';
import type { LocalEngine } from './useBrowserEngine';
import type { GameView } from './useGameEngine';
import { VersionsScreen } from './VersionsScreen';
import type { FileKind } from './kinds';
import type { FileWork, Work } from './work';
import { WorkBar } from './WorkBar';
import { opensOnScreen, openWork } from './workOpen';
import { WorkScreen } from './WorkScreen';
import type { Sketch } from '../lib/sketch';
import { WorkWaiting } from './WorkWaiting';

/** How long a frame may take to load before the stage calls it stalled. */
const STALL_MS = 20_000;

/** The keys that pick a picture, by its place in the toggle: Alt with the digit's key. */
const PICTURE_KEYS = ['Digit1', 'Digit2', 'Digit3', 'Digit4', 'Digit5', 'Digit6', 'Digit7', 'Digit8', 'Digit9'];

/**
 * What stands in for the stream where there is none to show, as the demo has: drawn for the app,
 * and for the picture of it on screen (`null` for an engine that streams its desktop alone).
 */
export type StreamStandIn = ComponentType<{ app: CatalogApp | undefined; stream: string | null }>;

/** What the project is working on, as the Screen shows it, and where it leads. */
export interface StageWork {
  /** The piece the Screen is on: the newest, or the one the person went back to; `null` before there is any. */
  piece: Work | null;
  /** Every piece it can go back to, the newest first. */
  pieces: readonly Work[];
  /** The newest look at the work the running turn has shown, or `null`. */
  look: FileWork | null;
  /** The piece in the engine's place, or `null` while an engine, the game among them, has the screen. */
  shown: Exclude<Work, { kind: 'game' }> | null;
  /** Whether the log is still being read, so what is not in it may yet be. */
  reading: boolean;
  /** What the agent is doing now, in a few words, or `null` while no turn runs. */
  activity: string | null;
  /** The versions of a video over their tracks, the newest whose edit is known first. */
  versions: readonly Version[];
  /** The newest render of a movie with its timeline, or `null`. */
  movie: MovieShown | null;
  /** Where the person is on that movie, for the message box. */
  pointer: PointerStore;
  /** The newest sketch of the conversation, shown while there is nothing made, or `null`. */
  sketch: { sketch: Sketch; at: string } | null;
  /** Puts another piece on the Screen. */
  onPick: (piece: Work) => void;
  /** Puts the work on screen over the engine, or gives the screen back to it. */
  onOver: (over: boolean) => void;
  /** Opens a page in its viewer, by its name. */
  onOpenPage: (name: string) => void;
  /** Finds where in the conversation a piece was shown, by its entry's key, or `null` for nowhere. */
  placeOf: (piece: Work) => string | null;
  /** Leads to an entry of the conversation. */
  onShow: (entry: { itemKey: string }) => void;
  /** Puts the project's starter game on the Screen to play, or `null` for a project that has none. */
  onPlay: (() => void) | null;
}

/** Props of {@link Stage}. */
interface StageProps {
  /** The project's engines. */
  engines: Session[];
  /** The engine on screen, or `null` for none. */
  engine: Session | null;
  /** Puts an engine on screen. */
  onSelect: (id: string) => void;
  /** The picture of the engine on screen that is shown, by name, or `null` for its first. */
  stream: string | null;
  /** Shows another picture of the engine on screen. */
  onStream: (name: string) => void;
  /** Whether focus mode is on. */
  focus: boolean;
  /** Turns focus mode on or off. */
  onFocus: (focus: boolean) => void;
  /** Whether the panel is unfolded while something is on screen, as the person left it. */
  open: boolean;
  /** Folds or unfolds it while something is on screen. */
  onToggle: () => void;
  /** Mints a link to a running engine's desktop, or to the picture named. */
  link: (id: string, stream?: string) => Promise<string>;
  /** Goes to the Environment panel, to start an engine. */
  onStartEngine: () => void;
  /** Whether the screen is narrow, where there is no focus mode. */
  narrow: boolean;
  /** Drawn instead of the stream, where there is none to show. */
  standIn?: StreamStandIn;
  /** Whether something stands over the stage (a published page's viewer), which leaves it running but out of reach. */
  covered?: boolean;
  /** What the project is working on. */
  work: StageWork;
  /** The project's engines that run in this tab, open or not. */
  locals: readonly LocalEngine[];
  /** Reads when a running engine's machine stops for want of use or restarts at its limit. */
  readClock: (engineId: string) => Promise<EngineClock>;
  /** Counts as use of a running engine's machine, so its idle stop starts over. */
  keepEngine: (engineId: string) => Promise<EngineClock>;
  /** Lists the engines again, once the one on screen is found to be no longer running. */
  onEngineGone: () => void;
  /** The project's game, for a project whose kind is one, or `null`. */
  game: GameView | null;
  /** The calls of the project's link for the browser, which an Unreal engine on screen offers to share. */
  webLink: WebLinkCalls;
  /** Whether the stage is out of sight in the layout (a narrow screen showing the conversation). */
  away: boolean;
  /** The pictures the agent showed of an Unreal game, which its Game view shows. */
  board: BoardPictures;
  /** The project's hand-over to and from the Unreal Editor. */
  handover: Handover;
  /** The credits an hour of each tier, or `null` before they are read. */
  rates: Readonly<Record<string, number>> | null;
  /** The tiers that can start now, or `null` where the control plane lists none. */
  openTiers: readonly string[] | null;
}

/**
 * The icon of a picture in the toggle.
 *
 * @param name The picture's name.
 * @returns A monitor for the desktop, a gamepad for the Game view, a cube for the editor.
 */
function pictureIcon(name: string): LucideIcon {
  return name === DESKTOP_STREAM ? Monitor : name === GAME_STREAM ? Gamepad2 : Box;
}

/** What each kind of file is called in the header, beside an engine. */
const FILE_NAMES: Readonly<Record<FileKind, string>> = {
  image: 'Picture',
  video: 'Video',
  audio: 'Sound',
  model: 'Model',
  document: 'Document',
  archive: 'File',
  file: 'File',
};

/**
 * What a piece of work is called in the header, by its kind.
 *
 * @param piece The piece.
 * @returns One word.
 */
function workName(piece: Exclude<Work, { kind: 'game' }>): string {
  switch (piece.kind) {
    case 'page':
      return 'Page';
    case 'movie':
      return 'Movie';
    case 'versions':
      return 'Versions';
    case 'file':
      return FILE_NAMES[piece.file];
  }
}

/**
 * Renders the stage.
 *
 * @param props The component's props.
 * @returns The stage.
 */
export function Stage({
  covered = false,
  engines,
  engine,
  onSelect,
  stream,
  onStream,
  focus,
  onFocus,
  open,
  onToggle,
  link,
  onStartEngine,
  narrow,
  standIn,
  work,
  locals,
  readClock,
  keepEngine,
  onEngineGone,
  game,
  webLink,
  away,
  board,
  handover,
  rates,
  openTiers,
}: StageProps) {
  const [opening, setOpening] = useState(false);
  const shownWork = work.shown;
  const workShown = shownWork !== null;
  // The work a switch in the header brings back over an engine; the game is an engine itself.
  const drawnName = work.piece === null || work.piece.kind === 'game' ? null : workName(work.piece);
  const [tabError, setTabError] = useState<string | null>(null);
  const [blockedLink, setBlockedLink] = useState<string | null>(null);
  // The Desktop of the board engine shown so far, loaded from its first showing on.
  const [desktopOf, setDesktopOf] = useState<string | null>(null);
  // The hand-over whose failure the person dismissed, by when it started, and a refusal to close.
  const [dismissed, setDismissed] = useState<string | null>(null);
  const [closeError, setCloseError] = useState<string | null>(null);
  const app = engine === null ? undefined : findApp(engine.app);
  const running = engine?.status === 'running';
  const unreal = engine?.app === UNREAL_APP;
  const boardEngine = unreal && engine.picture === 'board';
  const pictures: EngineStream[] =
    running && !boardEngine && engine.streams !== undefined && engine.streams.length > 1 ? engine.streams : [];
  const pictureNames = running && boardEngine ? [GAME_STREAM, DESKTOP_STREAM] : pictures.map((picture) => picture.name);
  const shownName = pictureNames.find((name) => name === stream) ?? pictureNames[0] ?? null;
  const shown = pictures.find((picture) => picture.name === shownName) ?? null;
  const appName = app?.name ?? engine?.app ?? 'Engine';
  const pictureName = shownName ?? appName;
  const handing = handoverUnderway(handover.current) && (engine === null || unreal) ? handover.current : null;
  const gameView = boardEngine && running && shownName === GAME_STREAM && !workShown && handing === null;
  const desktopShown = boardEngine && running && shownName === DESKTOP_STREAM;
  if (desktopShown && desktopOf !== engine.id) {
    setDesktopOf(engine.id);
  }
  const failedHandover =
    handover.current?.state === 'failed' && handover.current.started !== dismissed ? handover.current : null;
  // A failure the Game view says itself is not said again under the header.
  const handoverNote =
    closeError ??
    (failedHandover === null || !unreal || (gameView && failedHandover.to === 'stream')
      ? null
      : handoverFailure(failedHandover));
  const elsewhere = locals.filter((one) => one.snapshot.phase === 'elsewhere');
  // With no work and no engine there is nothing to show yet.
  const waiting = engine === null && !workShown && handing === null && elsewhere.length === 0;
  // The picture box is out of sight, still loaded, under the work, the Game view, or a hand-over.
  const boxCovered = workShown || waiting || gameView || handing !== null;
  const choices = engines.filter(isActive);
  // The engines in this tab whose frames are drawn, and the one of them on screen.
  const framed = locals.filter((one) => one.snapshot.phase === 'loading' || one.snapshot.phase === 'ready');
  const local = engine === null ? null : (framed.find((one) => one.engine.id === engine.id) ?? null);
  // One that broke or was refused while the project's storage did not take what it saved here.
  const holding = engine === null || local !== null ? null : (locals.find((one) => one.engine.id === engine.id && one.snapshot.held !== null) ?? null);
  const gameShown = game !== null && engine !== null && engine.id === game.engine.id && !workShown;
  const gameBox = useRef<HTMLDivElement>(null);
  const unfolded = focus || open;
  // In the column, a folded Screen is its header alone: the title, the arrow, and whether anything is on it.
  const headerOnly = !focus && !unfolded;
  const state = focus ? null : (
    <Monitor className={cx('size-3.5 flex-none', waiting ? 'text-faint' : 'text-led')} aria-hidden="true" />
  );
  // By the names alone: the engine list is read again with fresh links, which must not count as
  // new pictures.
  const names = pictureNames.join('\n');

  useEffect(() => {
    const order = names === '' ? [] : names.split('\n');
    if (order.length < 2) {
      return;
    }
    const onKey = (event: KeyboardEvent): void => {
      if (!event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) {
        return;
      }
      const target = order[PICTURE_KEYS.indexOf(event.code)];
      if (target !== undefined) {
        event.preventDefault();
        onStream(target);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
    };
  }, [names, onStream]);

  /** Opens the picture on screen in a tab of its own. */
  async function openTab(): Promise<void> {
    if (engine === null) {
      return;
    }
    setOpening(true);
    setTabError(null);
    setBlockedLink(null);
    try {
      setBlockedLink(await openMintedTab(() => link(engine.id, shown?.name), pictureName));
    } catch (failure) {
      setTabError(describeError(failure));
    } finally {
      setOpening(false);
    }
  }

  /** Enters focus mode. */
  const enterFocus = (): void => {
    onFocus(true);
  };

  /** Opens the work on the Screen in its full view. */
  const openShown = (): void => {
    if (shownWork !== null) {
      openWork(shownWork, { onOpenPage: work.onOpenPage, onFocus: enterFocus });
    }
  };

  /** Leads to where the work on the Screen was shown in the conversation. */
  const showPlace = (): void => {
    const place = work.piece === null ? null : work.placeOf(work.piece);
    if (place !== null) {
      work.onShow({ itemKey: place });
    }
  };

  /**
   * Draws the line under the work.
   *
   * @param piece The piece on the Screen.
   * @returns The line.
   */
  const bar = (piece: Work): ReactNode => (
    <WorkBar
      shown={piece}
      pieces={work.pieces}
      onPick={work.onPick}
      activity={work.activity}
      look={work.look}
      onShow={work.placeOf(piece) === null ? null : showPlace}
    />
  );

  return (
    <section className="studio-stage" aria-label="Screen" inert={covered} data-game={game !== null}>
      <div className={cx('flex min-h-[2.75rem] items-center gap-2 py-1 pr-2', focus ? 'pl-4 sm:pl-6' : 'pl-4')}>
        <button
          type="button"
          className={cx('panel-toggle min-w-0', headerOnly ? 'flex-1' : 'flex-none')}
          aria-expanded={unfolded}
          aria-label={waiting ? 'Screen, nothing on it yet' : 'Screen'}
          disabled={focus}
          onClick={onToggle}
        >
          <span>Screen</span>
          {focus ? null : (
            <ChevronDown className={cx('panel-chevron', !unfolded && '-rotate-90')} aria-hidden="true" />
          )}
          {headerOnly ? <span className="ml-auto flex pr-1.5">{state}</span> : null}
        </button>
        {headerOnly ? null : (
          <>
            {engine === null || !isActive(engine) ? (
              workShown ? (
                <span className="min-w-0 truncate text-xs text-muted">{drawnName}</span>
              ) : null
            ) : drawnName !== null ? (
              <div className="segmented min-w-0 flex-none" role="group" aria-label="On screen">
                <button
                  type="button"
                  className="segment"
                  aria-pressed={workShown}
                  onClick={() => {
                    work.onOver(true);
                  }}
                >
                  <Layers aria-hidden="true" />
                  {drawnName}
                </button>
                <button
                  type="button"
                  className="segment"
                  aria-pressed={!workShown}
                  onClick={() => {
                    work.onOver(false);
                  }}
                >
                  <span className={cx('dot', engineDot(engine))} aria-hidden="true" />
                  <span className="truncate">{appName}</span>
                </button>
              </div>
            ) : null}
            {engine === null || workShown ? null : choices.length > 1 ? (
              <select
                className="field field-sm h-7 w-auto min-w-0 truncate py-0 pr-7 pl-2 text-xs"
                aria-label="Engine on screen"
                value={engine.id}
                onChange={(event) => {
                  onSelect(event.target.value);
                }}
              >
                {choices.map((choice) => (
                  <option key={choice.id} value={choice.id}>
                    {findApp(choice.app)?.name ?? choice.app} · {findTier(choice.tier)?.name ?? choice.tier}
                  </option>
                ))}
              </select>
            ) : drawnName !== null || (pictureNames.length > 0 && !focus) ? null : (
              <span className="flex min-w-0 items-center gap-1.5 truncate text-xs text-muted">
                <span className={cx('dot', engineDot(engine))} aria-hidden="true" />
                <span className="truncate">{appName}</span>
              </span>
            )}
            {pictureNames.length > 0 && shownName !== null && !workShown && handing === null ? (
              <PictureToggle names={pictureNames} shown={shownName} onStream={onStream} />
            ) : null}
            <div className="ml-auto flex flex-none items-center gap-0.5">
              {gameShown ? <ShareGame engine={game.engine} sharing={game.snapshot.sharing} narrow={narrow} /> : null}
              {unreal && !workShown ? <ShareUnreal calls={webLink} narrow={narrow || !focus} /> : null}
              {unreal && running && engine.picture === 'stream' && !workShown && handing === null ? (
                <CloseEditor
                  handover={handover}
                  rates={rates}
                  openTiers={openTiers}
                  wide={focus && !narrow}
                  onError={setCloseError}
                />
              ) : null}
              {gameShown && document.fullscreenEnabled ? (
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Play in fullscreen"
                  title="Fullscreen"
                  onClick={() => {
                    gameBox.current
                      ?.requestFullscreen()
                      .then(() => {
                        game.engine.focus();
                      })
                      .catch(() => {
                        // The browser refused it (no gesture it counts, say): the game stays where it is.
                      });
                  }}
                >
                  <Fullscreen aria-hidden="true" />
                </button>
              ) : null}
              {running && !workShown && !gameShown && !gameView && handing === null ? (
                <button
                  type="button"
                  className="icon-btn"
                  aria-label={`Open ${pictureName} in a new tab`}
                  title="Open in a new tab"
                  disabled={opening}
                  onClick={() => {
                    void openTab();
                  }}
                >
                  {opening ? <span className="spinner size-3.5" aria-hidden="true" /> : <ExternalLink aria-hidden="true" />}
                </button>
              ) : null}
              {narrow || (waiting && !focus) ? null : focus ? (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm h-8 px-3 text-[0.8125rem]"
                  onClick={() => {
                    onFocus(false);
                  }}
                >
                  <Minimize2 className="size-3.5" aria-hidden="true" />
                  Back to conversation
                </button>
              ) : (
                <button
                  type="button"
                  className="icon-btn"
                  aria-label={shownWork === null ? 'Focus on the screen' : `Open ${shownWork.name}`}
                  title={shownWork === null ? 'Focus on the screen' : 'Open it full size'}
                  onClick={shownWork === null ? enterFocus : openShown}
                >
                  <Maximize2 aria-hidden="true" />
                </button>
              )}
              {state === null ? null : <span className="flex px-1.5">{state}</span>}
            </div>
          </>
        )}
      </div>

      {headerOnly || handoverNote === null ? null : (
        <HandoverNote
          message={handoverNote}
          onDismiss={() => {
            setCloseError(null);
            setDismissed(handover.current?.started ?? null);
          }}
        />
      )}

      {running && local === null && !gameShown ? (
        <MachineNotice
          key={engine.id}
          engine={engine}
          read={readClock}
          keep={keepEngine}
          onGone={onEngineGone}
        />
      ) : null}

      {!unfolded && framed.length === 0 && game === null ? null : (
        <div
          className={cx('relative flex min-h-0 flex-1 flex-col pb-3', focus ? 'px-4 sm:px-6' : 'px-3')}
          hidden={!unfolded}
        >
          {shownWork === null ? null : (
            <>
              {shownWork.kind === 'movie' && work.movie !== null ? (
                <MovieScreen movie={work.movie} pointer={work.pointer} onShow={showPlace} />
              ) : shownWork.kind === 'versions' ? (
                <VersionsScreen versions={work.versions} onShow={work.onShow} />
              ) : shownWork.kind === 'page' || shownWork.kind === 'file' ? (
                <WorkScreen
                  work={shownWork}
                  wide={focus}
                  live={unfolded && !covered && !away}
                  onOpen={(focus || narrow) && opensOnScreen(shownWork) ? null : openShown}
                />
              ) : null}
              {bar(shownWork)}
              {engine !== null && isActive(engine) ? (
                <p className="mt-1 px-1 text-[0.6875rem] text-faint">
                  {appName} is {running ? 'still running' : 'starting'}.{' '}
                  <button
                    type="button"
                    className="link"
                    onClick={() => {
                      work.onOver(false);
                    }}
                  >
                    Show {appName}
                  </button>
                </p>
              ) : null}
            </>
          )}
          {waiting ? (
            <WorkWaiting
              loading={work.reading}
              activity={work.activity}
              onPlay={work.onPlay}
              onStartEngine={onStartEngine}
              sketch={work.sketch}
            />
          ) : null}
          {handing === null ? null : <HandoverScreen handover={handing} engines={engines} />}
          {gameView ? (
            <UnrealBoard
              engine={engine}
              pictures={board}
              webLink={webLink}
              handover={handover}
              rates={rates}
              openTiers={openTiers}
              playable={standIn === undefined}
              wide={focus}
            />
          ) : null}
          {boxCovered && framed.length === 0 && game === null && !(gameView && desktopOf === engine.id) ? null : (
            <div className="stream-box" data-covered={boxCovered} data-game={gameShown}>
              {game === null ? null : (
                <GameScreen
                  game={game}
                  shown={gameShown}
                  seen={gameShown && unfolded && !covered && !away}
                  box={gameBox}
                >
                  {focus || narrow ? null : (
                    <FocusLayer
                      label={game.engine.app.name}
                      action="Play"
                      onFocus={() => {
                        onFocus(true);
                        game.engine.focus();
                      }}
                    />
                  )}
                </GameScreen>
              )}
              {framed.map((one) => (
                <BrowserFrame key={one.engine.id} local={one} shown={!workShown && one === local}>
                  {focus || narrow ? null : (
                    <FocusLayer
                      label={one.engine.app.name}
                      onFocus={() => {
                        onFocus(true);
                      }}
                    />
                  )}
                </BrowserFrame>
              ))}
              {workShown || local !== null || gameShown ? null : engine === null ? (
                elsewhere[0] === undefined ? null : (
                  <Elsewhere
                    local={elsewhere[0]}
                    onTakeOver={(one) => {
                      one.engine.takeOver();
                      onSelect(one.engine.id);
                    }}
                  />
                )
              ) : !running ? (
                <Waiting engine={engine} appName={appName} />
              ) : boardEngine ? (
                desktopOf === engine.id ? (
                  <Stream
                    key={`${engine.id} ${DESKTOP_STREAM}`}
                    engine={engine}
                    picture={null}
                    label={DESKTOP_STREAM}
                    app={app}
                    shown={desktopShown}
                    link={link}
                    standIn={standIn}
                    interactive={focus || narrow}
                    onFocus={() => {
                      onFocus(true);
                    }}
                    onOpenTab={() => {
                      void openTab();
                    }}
                  />
                ) : null
              ) : pictures.length === 0 ? (
                <Stream
                  key={engine.id}
                  engine={engine}
                  picture={null}
                  label={appName}
                  app={app}
                  shown
                  link={link}
                  standIn={standIn}
                  interactive={focus || narrow}
                  onFocus={() => {
                    onFocus(true);
                  }}
                  onOpenTab={() => {
                    void openTab();
                  }}
                />
              ) : (
                pictures.map((picture) => (
                  <Stream
                    key={`${engine.id} ${picture.name}`}
                    engine={engine}
                    picture={picture}
                    label={picture.name}
                    app={app}
                    shown={picture.name === shown?.name}
                    link={link}
                    standIn={standIn}
                    interactive={focus || narrow}
                    onFocus={() => {
                      onFocus(true);
                    }}
                    onOpenTab={() => {
                      void openTab();
                    }}
                  />
                ))
              )}
            </div>
          )}
          {gameShown && work.piece?.kind === 'game' ? bar(work.piece) : null}
          {boxCovered ? null : gameShown ? (
            game.snapshot.phase === 'failed' || (work.piece?.kind === 'game' && !focus && !narrow) ? null : (
              <p className={cx('text-[0.6875rem] text-faint', work.piece?.kind === 'game' ? 'mt-1 px-1' : 'mt-2')}>
                {narrow
                  ? 'Plays in this tab, at no credits. Touch it to play.'
                  : focus
                    ? 'Plays in this tab, at no credits. Click it, then move with W A S D.'
                    : 'Plays in this tab, at no credits. Click it to play.'}
              </p>
            )
          ) : local !== null ? (
            <LocalNote local={local} />
          ) : holding !== null ? (
            <Unsaved local={holding} />
          ) : running && standIn === undefined ? (
            <p className="mt-2 text-[0.6875rem] text-faint">
              Blank, or asking you to sign in? Your browser may keep the stream out of this page.{' '}
              <button
                type="button"
                className="link"
                onClick={() => {
                  void openTab();
                }}
              >
                Open it in a new tab
              </button>
            </p>
          ) : null}
          {tabError === null ? null : <p className="mt-2 text-xs text-bad">{tabError}</p>}
          {blockedLink === null ? null : (
            <p className="mt-2 text-xs text-muted">
              Your browser blocked the new tab.{' '}
              <a className="link" href={blockedLink} target="_blank" rel="noopener noreferrer">
                Open {pictureName}
              </a>
            </p>
          )}
        </div>
      )}
    </section>
  );
}

/** Props of {@link PictureToggle}. */
interface PictureToggleProps {
  /** The names of the engine's pictures, in order. */
  names: readonly string[];
  /** The name of the one shown. */
  shown: string;
  /** Shows another. */
  onStream: (name: string) => void;
}

/**
 * Renders the switch between an engine's pictures, each with its key in its tooltip.
 *
 * @param props The component's props.
 * @returns The toggle.
 */
function PictureToggle({ names, shown, onStream }: PictureToggleProps) {
  return (
    <div className="segmented flex-none" role="group" aria-label="View on screen">
      {names.map((name, index) => {
        const Icon = pictureIcon(name);
        const keys = `Alt+${index + 1}`;
        const chosen = name === shown;
        return (
          <button
            key={name}
            type="button"
            className="segment"
            aria-pressed={chosen}
            aria-keyshortcuts={keys}
            title={`${name} (${keys})`}
            onClick={() => {
              onStream(name);
            }}
          >
            <Icon aria-hidden="true" />
            {name}
          </button>
        );
      })}
    </div>
  );
}

/**
 * The status dot of an engine.
 *
 * @param engine The engine.
 * @returns The dot's classes.
 */
function engineDot(engine: Session): string {
  switch (engine.status) {
    case 'running':
      return 'dot-live';
    case 'starting':
      return 'dot-busy dot-live';
    case 'queued':
      return 'dot-warn dot-live';
    case 'failed':
      return 'dot-bad';
    case 'ended':
      return 'dot-idle';
  }
}

/** Props of {@link LocalNote}. */
interface LocalNoteProps {
  /** The engine in this tab that is on screen. */
  local: LocalEngine;
}

/**
 * Renders the line under an engine that runs in this tab: that it is saving before it closes, what it is
 * doing for the agent, whether the person's changes have reached the project, and otherwise what running here means.
 *
 * @param props The component's props.
 * @returns The line.
 */
function LocalNote({ local }: LocalNoteProps) {
  const { snapshot } = local;
  if (snapshot.saveError !== null || snapshot.lost !== null) {
    return <Unsaved local={local} />;
  }
  return (
    <p className="mt-2 flex items-center gap-1.5 text-[0.6875rem] text-faint" role="status">
      {snapshot.closing === 'saving' ? (
        'Saving to the project before it closes…'
      ) : snapshot.busy !== null ? (
        <>
          <span className="dot dot-live dot-busy" aria-hidden="true" />
          <span className="truncate text-lavender">The agent is at work here: {snapshot.busy}</span>
        </>
      ) : snapshot.dirty || snapshot.storing ? (
        'Saving your changes to the project…'
      ) : (
        'Runs in this tab on your own computer, at no credits, while the tab is in front.'
      )}
    </p>
  );
}

/**
 * Renders what of the person's work in an engine in this tab is not in the project, and what they can do about it:
 * try again, take the saved project as a file where there is one, or close the engine without it; and where the project
 * was changed somewhere else, which of the two is kept.
 *
 * @param props The component's props.
 * @returns The line, with its buttons.
 */
function Unsaved({ local }: LocalNoteProps) {
  const { snapshot, engine } = local;
  const { name } = engine.app;
  const open = snapshot.phase === 'ready';
  const elsewhere = snapshot.phase === 'elsewhere';
  const button = 'btn btn-ghost btn-sm h-7 px-2.5 text-xs';
  return (
    <div className="mt-2 text-xs" role="status">
      {snapshot.lost === null ? null : (
        <p className="text-bad">
          {snapshot.lost}{' '}
          <button
            type="button"
            className="link"
            onClick={() => {
              engine.noted();
            }}
          >
            OK
          </button>
        </p>
      )}
      {snapshot.saveError === null ? null : (
        <>
          <p className="text-bad">
            {snapshot.changed ? snapshot.saveError : `Could not save to the project: ${snapshot.saveError}`}{' '}
            {snapshot.changed
              ? `Your version is still in ${open ? name : 'this tab'}, and is not put over the other one unless you say so.`
              : snapshot.closing === 'kept'
                ? `${name} was kept open, because closing it would lose your changes.`
                : open
                  ? `Your changes are still in ${name}; they are tried again by themselves.`
                  : `The last version saved in ${name} here is still in this tab.`}
          </p>
          <p className="mt-1.5 flex flex-wrap justify-center gap-1.5 sm:justify-start">
            {snapshot.changed ? null : (
              <button
                type="button"
                className={button}
                onClick={() => {
                  if (snapshot.closing === 'kept') {
                    void engine.stop().catch(() => {
                      // Why is said here again.
                    });
                  } else {
                    engine.retry();
                  }
                }}
              >
                Try again
              </button>
            )}
            {snapshot.held === null ? null : (
              <button
                type="button"
                className={button}
                title={snapshot.held}
                onClick={() => {
                  engine.takeHeld();
                }}
              >
                Download the file
              </button>
            )}
            {snapshot.changed && !elsewhere ? (
              <>
                <button
                  type="button"
                  className={button}
                  title="Gives up your version"
                  onClick={() => {
                    void engine.openNewer();
                  }}
                >
                  Open the newer one
                </button>
                {snapshot.held === null ? null : (
                  <button
                    type="button"
                    className={button}
                    title="Replaces the one saved somewhere else"
                    onClick={() => {
                      engine.keepMine();
                    }}
                  >
                    Keep mine instead
                  </button>
                )}
              </>
            ) : null}
            {snapshot.closing === 'kept' || !open ? (
              <button
                type="button"
                className={button}
                onClick={() => {
                  void engine.discard();
                }}
              >
                {open ? 'Close without saving' : 'Discard it'}
              </button>
            ) : null}
          </p>
        </>
      )}
    </div>
  );
}

/** Props of {@link Elsewhere}. */
interface ElsewhereProps {
  /** An engine that runs in this browser and is open in another of its tabs. */
  local: LocalEngine;
  /** Takes it over from the tab that has it. */
  onTakeOver: (local: LocalEngine) => void;
}

/**
 * Renders the screen of an engine another tab of this browser has.
 *
 * @param props The component's props.
 * @returns The placeholder.
 */
function Elsewhere({ local, onTakeOver }: ElsewhereProps) {
  return (
    <div className="absolute inset-0 grid place-items-center p-4 text-center">
      <div>
        <MonitorPlay className="mx-auto size-6 text-faint" aria-hidden="true" />
        <p className="mt-2 text-sm font-medium">{local.engine.app.name} is open in another tab</p>
        <p className="mt-1 text-xs text-muted">It runs in one tab of this browser at a time.</p>
        <button
          type="button"
          className="btn btn-ghost btn-sm mt-3 h-8 px-3 text-xs"
          onClick={() => {
            onTakeOver(local);
          }}
        >
          Use it here
        </button>
        {local.snapshot.saveError === null && local.snapshot.lost === null ? null : <Unsaved local={local} />}
      </div>
    </div>
  );
}

/**
 * How an engine that is over ended, in the words after its name.
 *
 * Only an engine that never ran "did not start"; one that ran and failed stopped unexpectedly,
 * and one that reached its time limit simply stopped, as the reason under it says.
 *
 * @param engine The engine, ended or failed.
 * @returns The words, such as `did not start`.
 */
function endedHow(engine: Session): string {
  if (engine.status !== 'failed' || endedAtTimeLimit(engine.end_reason)) {
    return 'has stopped';
  }
  return engine.started_at === null ? 'did not start' : 'stopped unexpectedly';
}

/** Props of {@link Waiting}. */
interface WaitingProps {
  /** The engine, queued, starting, or ended. */
  engine: Session;
  /** Its app's name. */
  appName: string;
}

/**
 * Renders the screen of an engine that is not streaming: coming up, or ended.
 *
 * One starting on a GPU says only that its machine is being made ready, and roughly how long that
 * takes (`startingOnGpu`).
 *
 * @param props The component's props.
 * @returns The placeholder.
 */
function Waiting({ engine, appName }: WaitingProps) {
  const coming = engine.status === 'queued' || engine.status === 'starting';
  const now = useNow(coming);
  const since = timestamp(engine.created_at);
  return (
    <div className="absolute inset-0 grid place-items-center p-6 text-center">
      <div className="w-full max-w-xs">
        {startingOnGpu(engine) ? (
          <>
            <p className="text-sm font-medium">
              {GPU_STARTING} <span className="text-xs font-normal text-faint">{GPU_STARTING_TIME}</span>
            </p>
            <div className="progress mx-auto mt-3 w-40" aria-hidden="true" />
          </>
        ) : coming ? (
          <>
            <p className="text-sm font-medium">
              {engine.status === 'queued' ? `${appName} is waiting for a workstation` : `${appName} is starting`}
            </p>
            <div className="progress mx-auto mt-3 w-40" aria-hidden="true" />
            <p className="mt-2.5 text-xs text-muted">
              {engine.status === 'queued' && engine.queue_position !== null
                ? `Number ${engine.queue_position} in line`
                : 'Usually about a minute'}
              {since === null ? '' : ` · ${clock(now - since)}`}
            </p>
          </>
        ) : (
          <>
            <p className="text-sm font-medium">
              {appName} {endedHow(engine)}
            </p>
            <p className="mt-1.5 text-xs text-muted">
              {describeEndReason(engine.end_reason) ?? 'Start it again from Environment.'}
            </p>
          </>
        )}
      </div>
    </div>
  );
}

/** Props of {@link Stream}. */
interface StreamProps {
  /** The running engine. */
  engine: Session;
  /** Its catalog app. */
  app: CatalogApp | undefined;
  /** The picture of it this frame loads, or `null` for an engine that streams its desktop alone. */
  picture: EngineStream | null;
  /** What the frame shows, as the person reads it: the picture's name, or the app's. */
  label: string;
  /** Whether it is the picture on screen; the others stay loaded, hidden. */
  shown: boolean;
  /** Mints a link to the engine's desktop, or to the picture named. */
  link: (id: string, stream?: string) => Promise<string>;
  /** Drawn instead of the stream, where there is none to show. */
  standIn: StreamStandIn | undefined;
  /** Whether the stream takes input, rather than a click entering focus mode. */
  interactive: boolean;
  /** Enters focus mode. */
  onFocus: () => void;
  /** Opens the stream in a tab of its own. */
  onOpenTab: () => void;
}

/**
 * Renders one picture of a running engine, and what became of loading it.
 *
 * Its first load takes the link the engine's listing reported, where there is one, and a retry
 * mints a fresh one. A hidden picture keeps its frame and connection and takes no input.
 *
 * @param props The component's props.
 * @returns The picture's layer of the stream box.
 */
function Stream({
  engine,
  app,
  picture,
  label,
  shown,
  link,
  standIn: StandIn,
  interactive,
  onFocus,
  onOpenTab,
}: StreamProps) {
  const listed = picture?.url ?? null;
  const [src, setSrc] = useState<string | null>(listed);
  const [phase, setPhase] = useState<'minting' | 'loading' | 'loaded' | 'stalled' | 'failed'>(
    listed === null ? 'minting' : 'loading',
  );
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const name = picture?.name;
  const mint = useCallback(() => link(engine.id, name), [link, engine.id, name]);

  useEffect(() => {
    if (StandIn !== undefined || phase !== 'minting') {
      return;
    }
    let current = true;
    mint()
      .then((url) => {
        if (current) {
          setSrc(url);
          setPhase('loading');
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setError(describeError(failure));
          setPhase('failed');
        }
      });
    return () => {
      current = false;
    };
  }, [mint, attempt, phase, StandIn]);

  useEffect(() => {
    if (phase !== 'loading') {
      return;
    }
    const timer = window.setTimeout(() => {
      setPhase('stalled');
    }, STALL_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [phase]);

  /** Mints a fresh link and loads the frame again. */
  function retry(): void {
    setSrc(null);
    setError(null);
    setPhase('minting');
    setAttempt(attempt + 1);
  }

  let content;
  if (StandIn !== undefined) {
    content = (
      <>
        <StandIn app={app} stream={name ?? null} />
        {interactive ? null : <FocusLayer label={label} onFocus={onFocus} />}
      </>
    );
  } else {
    content = (
      <>
        {src === null ? null : (
          <iframe
            key={src}
            src={src}
            title={`${label} stream`}
            allow="autoplay; fullscreen; clipboard-read; clipboard-write; microphone; camera; gamepad"
            allowFullScreen
            onLoad={() => {
              setPhase((previous) => (previous === 'loading' || previous === 'stalled' ? 'loaded' : previous));
            }}
          />
        )}
        {phase === 'minting' || phase === 'loading' ? (
          <div className="pointer-events-none absolute inset-0 grid place-items-center">
            <p className="flex items-center gap-2 text-xs text-muted">
              <span className="spinner size-3.5" aria-hidden="true" />
              Connecting to {label}…
            </p>
          </div>
        ) : null}
        {phase === 'stalled' || phase === 'failed' ? (
          <div className="absolute inset-0 grid place-items-center bg-ink-950/85 p-5 text-center backdrop-blur-sm">
            <div className="max-w-xs">
              <p className="text-sm font-medium">
                {phase === 'failed' ? `Could not open ${label}` : `${label} is not loading here`}
              </p>
              <p className="mt-1.5 text-xs leading-relaxed text-muted">
                {error ?? 'Some browsers block the stream inside another page. It opens in a tab of its own.'}
              </p>
              <div className="mt-3.5 flex justify-center gap-2">
                <button type="button" className="btn btn-primary btn-sm h-8 px-3 text-xs" onClick={onOpenTab}>
                  <ExternalLink className="size-3.5" aria-hidden="true" />
                  Open in a new tab
                </button>
                <button type="button" className="btn btn-ghost btn-sm h-8 px-3 text-xs" onClick={retry}>
                  <RefreshCw className="size-3.5" aria-hidden="true" />
                  Retry
                </button>
              </div>
            </div>
          </div>
        ) : null}
        {interactive || phase !== 'loaded' ? null : <FocusLayer label={label} onFocus={onFocus} />}
      </>
    );
  }
  return (
    <div className="stream-picture" data-shown={shown} inert={!shown} aria-hidden={!shown}>
      {content}
    </div>
  );
}

/** Props of {@link FocusLayer}. */
interface FocusLayerProps {
  /** What the stream shows. */
  label: string;
  /** What a click does, as the layer says it; working in what it shows where left out. */
  action?: string;
  /** Enters focus mode. */
  onFocus: () => void;
}

/**
 * Renders the layer over the small stream that a click turns into focus mode.
 *
 * @param props The component's props.
 * @returns The layer.
 */
function FocusLayer({ label, action, onFocus }: FocusLayerProps) {
  return (
    <button
      type="button"
      className="stream-focus-layer"
      aria-label={action === undefined ? `Focus on ${label}` : `${action} ${label}`}
      onClick={onFocus}
    >
      <span className="flex items-center gap-2 rounded-full border border-white/20 bg-ink-950/70 px-3.5 py-1.5 text-xs font-semibold backdrop-blur">
        <Maximize2 className="size-3.5" aria-hidden="true" />
        {action ?? `Work in ${label}`}
      </span>
    </button>
  );
}
