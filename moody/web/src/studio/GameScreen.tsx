/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Screen of a Three.js game: the game itself in its frame, with its builds over it.
 *
 * The frame is the control plane's game document (`lib/env.ts`), sandboxed to scripts and pointer
 * lock alone and delegated gamepads and Web MIDI; fullscreen is the Screen's own, on the element that holds the
 * frame, so the game is not given it. This component draws it and hands it to the
 * game (`gameEngine.ts`), whose host boots the program in it and gives it the project's game. The
 * game's own first frame is what shows while it loads: nothing is drawn over the dark frame before
 * it. The frame stays drawn whatever else has the screen, hidden while something does, since
 * taking it away would end the game; it is paused while it is not seen. A new frame is drawn in
 * its place only when the host asks for one (`HostSnapshot.frame`): to try again after one that
 * did not load, and to start over without a script that stopped the game or took it to another
 * page; for a moment before such a frame none is drawn (`HostSnapshot.drawn`).
 *
 * Over the game, kept small in a corner so the game's own controls stay clear: while the
 * character's model, or a model of the world, is being made, a quiet pill with the time the build
 * has taken, ticking; once the model is in the game, the time it took, which fades after a few
 * seconds; and where a build failed, the game could not show what it was given, or a script was
 * turned off for stopping the game, that in a sentence, in the same quiet style, which the person
 * can put away; and where a file of the game could not be downloaded, that, with a way to try
 * again. The game stays playable under it either way.
 *
 * A program the site no longer has (a deploy under an open page) asks for a reload rather than
 * offering to try again, which would fetch the same missing file.
 * @module
 */
import { useCallback, useEffect, useState, type ReactNode, type RefObject } from 'react';
import { X } from 'lucide-react';
import { gameFrameUrl } from '../lib/env';
import { clock } from '../lib/format';
import type { MissingFile } from '../games/host';
import type { GameSnapshot } from './gameEngine';
import { useNow } from './hooks';
import type { GameView } from './useGameEngine';

/** How long the time a finished build took stays over the game before it fades. */
const READY_SHOWN_MS = 4000;

/** How long it takes to fade. */
const READY_FADE_MS = 600;

/** Props of {@link GameScreen}. */
interface GameScreenProps {
  /** The game. */
  game: GameView;
  /** Whether the game is the picture on screen; one that is not stays loaded beneath, hidden. */
  shown: boolean;
  /** Whether the person can see it now (on screen, unfolded, uncovered), which it plays only while. */
  seen: boolean;
  /** The element the fullscreen button puts in fullscreen: the game with what is drawn over it. */
  box: RefObject<HTMLDivElement | null>;
  /** Drawn over the frame while it does not take input: the layer that turns a click into play. */
  children?: ReactNode;
}

/**
 * Renders the game's picture.
 *
 * @param props The component's props.
 * @returns The game's layer of the stream box.
 */
export function GameScreen({ game, shown, seen, box, children }: GameScreenProps) {
  const { engine, snapshot } = game;
  const attach = useCallback(
    (frame: HTMLIFrameElement | null): void => {
      engine.attach(frame);
    },
    [engine],
  );
  useEffect(() => {
    engine.setShown(seen);
  }, [engine, seen]);
  return (
    <div ref={box} className="stream-picture game-screen" data-shown={shown} inert={!shown} aria-hidden={!shown}>
      {gameFrameUrl === null ? (
        <p className="absolute inset-0 grid place-items-center p-4 text-center text-xs text-muted">
          The game plays here once the studio is connected.
        </p>
      ) : snapshot.drawn ? (
        <iframe
          // A new key draws a new frame: "Try again", and a game a script stopped, start over in one.
          key={snapshot.frame}
          ref={attach}
          src={gameFrameUrl}
          title={`${engine.app.name} game`}
          sandbox="allow-scripts allow-pointer-lock"
          allow="gamepad; midi"
        />
      ) : null}
      {snapshot.phase === 'failed' ? (
        <div className="absolute inset-0 grid place-items-center p-5 text-center" role="status">
          {snapshot.stale ? (
            <div className="max-w-xs">
              <p className="text-sm font-medium">{snapshot.error}</p>
              <button
                type="button"
                className="btn btn-ghost btn-sm mt-3 h-8 px-3 text-xs"
                onClick={() => {
                  window.location.reload();
                }}
              >
                Reload
              </button>
            </div>
          ) : (
            <div className="max-w-xs">
              <p className="text-sm font-medium">The game did not load</p>
              <p className="mt-1.5 text-xs text-muted">{snapshot.error}</p>
              <button
                type="button"
                className="btn btn-ghost btn-sm mt-3 h-8 px-3 text-xs"
                onClick={() => {
                  engine.reload();
                }}
              >
                Try again
              </button>
            </div>
          )}
        </div>
      ) : null}
      {/* A game that did not load has nothing to play, and its way to try again takes the clicks. */}
      {snapshot.phase === 'failed' ? null : children}
      <BuildOverlay
        snapshot={snapshot}
        onRetry={() => {
          engine.retry();
        }}
      />
    </div>
  );
}

/** What the Screen says of a file of the game that could not be fetched, by which file it was. */
const MISSING: Readonly<Record<MissingFile, string>> = {
  image: 'Your character’s picture could not be downloaded.',
  model: 'Your character’s model could not be downloaded.',
  file: 'A file of your game could not be downloaded.',
};

/** Props of {@link BuildOverlay}. */
interface BuildOverlayProps {
  /** What the page shows of the game. */
  snapshot: GameSnapshot;
  /** Fetches the game's files again, after one could not be fetched. */
  onRetry: () => void;
}

/**
 * Renders what is drawn over the game of its builds: the clocks of the character's model and of
 * the world's models while they are made, the time a finished one took, and why one failed, a
 * file could not be fetched, or a script was turned off for stopping the game.
 *
 * A clock is a timer, which assistive technology reads when asked rather than at every tick; only
 * the time a finished build took and a failure are announced as they appear.
 *
 * @param props The component's props.
 * @returns The overlay, or nothing while there is nothing to say.
 */
function BuildOverlay({ snapshot, onRetry }: BuildOverlayProps) {
  const { manifest, applied, buildFrom, watched, missing, things, dropped } = snapshot;
  const character = manifest?.character ?? null;
  // What the game shows is the newest revision once it answered that revision.
  const current = applied !== null && applied.rev === manifest?.rev;
  // The model is in the game once the game answered its revision with a model's tier.
  const inGame = character?.stage === 'model' && current && (applied.tier === 'toy' || applied.tier === 'rigged');
  const building = character !== null && buildFrom !== null && character.failed === null && !inGame;
  const making = things.filter((thing) => thing.from !== null);
  const makingFrom = making.reduce<number | null>(
    (earliest, thing) => (thing.from === null || (earliest !== null && earliest <= thing.from) ? earliest : thing.from),
    null,
  );
  const now = useNow(building || makingFrom !== null);
  const took =
    inGame && watched && character.finished !== null ? (character.finished - character.started) * 1000 : null;
  const ready = useFlash(took === null ? null : `${manifest?.rev ?? ''}`);
  const finished = took !== null && ready !== 'gone' ? took : null;
  // The last model of the world this page watched being made, once the game shows its revision.
  const made = current ? things.findLast((thing) => thing.took !== null && thing.failed === null) : undefined;
  const madeShown = useFlash(made === undefined ? null : made.key);
  const notes = [
    character?.failed ?? (current && applied.error !== null ? applied.error : null),
    ...things.flatMap((thing) => (thing.failed === null ? [] : [thing.failed])),
    ...dropped.map((problem) => `“${problem.where}”: ${problem.message}`),
  ].filter((note) => note !== null);
  const [dismissed, setDismissed] = useState<readonly string[]>([]);
  const said = notes.filter((note) => !dismissed.includes(note));
  return (
    <div className="game-overlay">
      {building ? (
        <span className="game-pill" role="timer">
          <span className="dot dot-live dot-busy" aria-hidden="true" />
          Making your character · <span className="tabular-nums">{clock(now - buildFrom)}</span>
        </span>
      ) : null}
      {makingFrom === null ? null : (
        <span className="game-pill" role="timer">
          <span className="dot dot-live dot-busy" aria-hidden="true" />
          {making.length === 1 ? 'Making a model' : `Making ${String(making.length)} models`} ·{' '}
          <span className="tabular-nums">{clock(now - makingFrom)}</span>
        </span>
      )}
      <span className="contents" aria-live="polite">
        {building || finished === null ? null : (
          <span className="game-pill" data-fading={ready === 'fading'}>
            Ready in <span className="tabular-nums">{clock(finished)}</span>
          </span>
        )}
        {made === undefined || made.took === null || makingFrom !== null || madeShown === 'gone' ? null : (
          <span className="game-pill" data-fading={madeShown === 'fading'}>
            Model ready in <span className="tabular-nums">{clock(made.took)}</span>
          </span>
        )}
      </span>
      <span className="contents" aria-live="polite">
        {missing === null ? null : (
          <span className="game-pill game-note">
            <span className="min-w-0">{MISSING[missing]}</span>
            <button type="button" className="game-note-action" onClick={onRetry}>
              Try again
            </button>
          </span>
        )}
      </span>
      <span className="contents" aria-live="polite">
        {said.map((note) => (
          <span key={note} className="game-pill game-note">
            <span className="min-w-0">{note}</span>
            <button
              type="button"
              className="game-note-close"
              aria-label="Dismiss"
              title="Dismiss"
              onClick={() => {
                setDismissed([...dismissed, note]);
              }}
            >
              <X aria-hidden="true" />
            </button>
          </span>
        ))}
      </span>
    </div>
  );
}

/**
 * Follows a moment shown for a few seconds and then faded out, such as a finished build's time.
 *
 * @param key What is shown, or `null` for nothing; a new key shows anew.
 * @returns `shown`, then `fading`, then `gone`; `gone` for no key.
 */
function useFlash(key: string | null): 'shown' | 'fading' | 'gone' {
  const [phase, setPhase] = useState<{ key: string | null; phase: 'shown' | 'fading' | 'gone' }>({
    key: null,
    phase: 'gone',
  });
  useEffect(() => {
    if (key === null) {
      return;
    }
    const fade = window.setTimeout(() => {
      setPhase({ key, phase: 'fading' });
    }, READY_SHOWN_MS);
    const gone = window.setTimeout(() => {
      setPhase({ key, phase: 'gone' });
    }, READY_SHOWN_MS + READY_FADE_MS);
    return () => {
      window.clearTimeout(fade);
      window.clearTimeout(gone);
    };
  }, [key]);
  return key !== null && phase.key === key ? phase.phase : key === null ? 'gone' : 'shown';
}
