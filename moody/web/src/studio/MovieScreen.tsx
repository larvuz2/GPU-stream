/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A movie on the Screen: its newest render playing over a minimal timeline of its shots and its
 * sound, with the time always in view.
 *
 * It is drawn by the page from the conversation's log alone, as the versions are
 * (`VersionsScreen.tsx`): the render plays from storage, and the timeline it was made from
 * (`MovieTimeline`, carried on the render's file) is laid out in the browser (`movie.ts`). The
 * timeline is four quiet lanes under a ruler: Picture, a block for each shot with its number, a
 * small mark on a shot made more than once, and a shade where one dissolves into the next; then
 * Dialogue, Effects, and Music, whose blocks draw their own sound where the timeline carries its
 * bars and their part of the file's sound otherwise ({@link blockWave}), and Sound, a shot's own
 * sound, where the movie has some. A playhead follows the player's clock ({@link usePlayerClock}).
 *
 * The time is what the person reads to point at a moment ("the scene at 0:43"), so it stands in
 * the top right corner of the movie, the time now and the movie's length, in a line that says the
 * shot there (and which of its takes plays) once, at its left, and stays in view however far the
 * Screen is scrolled. In focus mode the picture takes only the height the time and the lanes
 * leave, so all of them are in view together whatever the movie's shape.
 *
 * Pressing a shot moves the player to its first frame; the ruler moves the player where it is
 * pressed or dragged, a touch as well. The arrow keys step shot by shot, on the ruler and on the
 * Picture lane, whose shots are one stop of the Tab key between them. The mark is always on the
 * shot under the playhead, so the time and the shot the person is on never disagree, also where
 * the file runs shorter than its timeline ({@link pointerAt}). That place goes to the Composer
 * through the page's pointer store (`pointing.ts`), which a message reads as it is sent. The
 * player's own controls show no time: the time is said once, in the line over the ruler.
 *
 * A movie upright (9:16) plays beside what is said of it, so the column keeps its width for the
 * lanes; a wide one plays over them. A render older than the edit (`current` false) plays as it
 * is, and the time line says, quietly, that the newest change is not rendered yet.
 *
 * A render that made a shot again (`retaken`, found by comparing its timeline with the one shown
 * before it) opens at that shot: once its player knows the file's length, the playhead goes to the
 * shot's first frame, which marks it and shows that frame rather than the movie's opening. The
 * player's clock starts every new render at 0, so the opening is applied to the player itself,
 * once per render, and never where the person has already played or moved it, nor where the
 * render arrived while they were playing the one before.
 * @module
 */
import { useCallback, useEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react';
import { Download, MessageSquare } from 'lucide-react';
import type { MovieShot } from '../lib/api';
import { FileLink } from './FileLink';
import { MadeWithButton } from './MadeWith';
import { MediaView } from './MediaView';
import { blockWave, pictureBlocks, pointerAt, shotStart, soundLanes, stepShot, type ShotBlock, type SoundLane } from './movie';
import { stamp, timecode, usePlayerClock } from './playerClock';
import type { PointerStore } from './pointing';
import { Ruler, Waveform } from './TimelineParts';
import type { MovieShown } from './transcript';

/** How far the page keys move the playhead, in seconds. */
const PAGE_STEP = 10;

/** How wide a shot's block must be to carry its number, in pixels: a margin, and so much a digit. */
const NUMBERED = [4, 6] as const;

/** The narrowest and widest shapes the player takes, as width over height. */
const SHAPES = [0.45, 2.4] as const;

/** How far into a file a player may stand and still count as unmoved, in seconds: its poster's tenth. */
const UNMOVED = 0.15;

/**
 * Follows the width of an element.
 *
 * @returns A ref for the element, and its width in pixels, 0 until it is measured.
 */
function useWidth(): [(element: HTMLElement | null) => void, number] {
  const [width, setWidth] = useState(0);
  const watch = useCallback((element: HTMLElement | null): (() => void) | undefined => {
    if (element === null) {
      return undefined;
    }
    const observer = new ResizeObserver(([entry]) => {
      setWidth(entry?.contentRect.width ?? 0);
    });
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, []);
  return [watch, width];
}

/** Props of {@link MovieScreen}. */
interface MovieScreenProps {
  /** The movie's newest render with its timeline. */
  movie: MovieShown;
  /** Where the place the person is on goes, for the Composer. */
  pointer: PointerStore;
  /** Leads to where the render was shown in the conversation. */
  onShow: () => void;
}

/**
 * Renders the movie: its player, the time, and its timeline.
 *
 * @param props The component's props.
 * @returns The Screen's body.
 */
export function MovieScreen({ movie, pointer, onShow }: MovieScreenProps) {
  const { timeline } = movie;
  // The player is held twice: as state, whose change subscribes the clock to a new element, and
  // in a ref, through which the page moves it and a message reads its time as it is sent.
  const [player, setPlayer] = useState<HTMLMediaElement | null>(null);
  const playerRef = useRef<HTMLMediaElement | null>(null);
  const takePlayer = useCallback((element: HTMLMediaElement | null): void => {
    playerRef.current = element;
    setPlayer(element);
  }, []);
  const clock = usePlayerClock(player);
  // The render the opening was settled for, applied or given up, so that it happens once.
  const opened = useRef<string | null>(null);
  // Whether the player was playing at its last reading, which a new render's opening reads as the one before left.
  const wasPlaying = useRef(false);
  const shots = useMemo(() => pictureBlocks(timeline), [timeline]);
  const lanes = useMemo(() => soundLanes(timeline), [timeline]);
  const { seconds } = timeline;
  const time = Math.min(Math.max(0, clock.time), seconds);
  const place = pointerAt(timeline, time);
  const marked = place.shot === null ? null : (timeline.shots.find((shot) => shot.id === place.shot) ?? null);
  const markedNumber = marked?.n ?? null;

  useEffect(() => {
    pointer.show({ timeline: timeline.edit, at: place.at, shot: markedNumber });
  }, [pointer, timeline.edit, place.at, markedNumber]);

  useEffect(() => {
    pointer.reader(() => pointerAt(timeline, playerRef.current?.currentTime ?? 0));
  }, [pointer, timeline]);

  useEffect(() => {
    // The render that brings a new file still holds the player before it, which the ref has already left.
    const element = playerRef.current;
    if (element === null || element !== player || opened.current === movie.key) {
      return;
    }
    const shot = timeline.shots.find((one) => one.id === movie.retaken);
    if (shot === undefined || wasPlaying.current) {
      opened.current = movie.key;
      return;
    }
    const open = (): void => {
      if (opened.current === movie.key) {
        return;
      }
      opened.current = movie.key;
      if (element.paused && element.currentTime < UNMOVED) {
        element.currentTime = shotStart(timeline, shot);
      }
    };
    if (element.readyState >= HTMLMediaElement.HAVE_METADATA) {
      open();
      return;
    }
    element.addEventListener('loadedmetadata', open);
    return () => {
      element.removeEventListener('loadedmetadata', open);
    };
  }, [player, movie.key, movie.retaken, timeline]);

  // Read after the opening above, which sees how the render before was left.
  useEffect(() => {
    if (player !== null) {
      wasPlaying.current = clock.playing;
    }
  }, [player, clock.playing]);

  // The store holds nothing once the movie leaves the Screen.
  useEffect(
    () => () => {
      pointer.show(null);
      pointer.reader(null);
    },
    [pointer],
  );

  /** Moves the player to a time; a move of the person's own gives up the render's opening. */
  const seek = (to: number): void => {
    opened.current = movie.key;
    if (playerRef.current !== null) {
      playerRef.current.currentTime = Math.min(Math.max(0, to), seconds);
    }
  };
  /** Moves the player to a shot's first frame. */
  const choose = (shot: MovieShot): void => {
    seek(shotStart(timeline, shot));
  };
  /**
   * Steps to the shot after or before the one marked.
   *
   * @param by `1` for the next shot, `-1` for the one before.
   * @returns The shot stepped to, or `null` where there is none that way.
   */
  const step = (by: 1 | -1): MovieShot | null => {
    const next = stepShot(timeline, marked, playerRef.current?.currentTime ?? time, by);
    if (next !== null) {
      choose(next);
    }
    return next;
  };
  /** Answers the keys pressed on the ruler: a shot with an arrow, ten seconds with a page key. */
  const rulerKey = (event: KeyboardEvent<HTMLDivElement>): void => {
    const now = playerRef.current?.currentTime ?? time;
    const moves: Readonly<Record<string, () => void>> = {
      ArrowLeft: () => step(-1),
      ArrowDown: () => step(-1),
      ArrowRight: () => step(1),
      ArrowUp: () => step(1),
      PageDown: () => {
        seek(now - PAGE_STEP);
      },
      PageUp: () => {
        seek(now + PAGE_STEP);
      },
      Home: () => {
        seek(0);
      },
      End: () => {
        seek(seconds);
      },
    };
    const move = moves[event.key];
    if (move !== undefined) {
      event.preventDefault();
      move();
    }
  };

  const aspect = timeline.aspect ?? 16 / 9;
  const upright = aspect < 1;
  const name = movie.label ?? 'Movie';
  const take = marked === null ? undefined : marked.takes.find((one) => one.k === marked.active);
  const detail = marked === null ? [] : [marked.text, marked.note, take?.note ?? ''].filter((words) => words !== '');

  return (
    <div className="versions-screen movie-screen thin-scroll" data-upright={upright}>
      <div className="movie-time">
        <span className="movie-where">
          {marked === null ? null : (
            <span className="font-medium text-fg">
              Shot {marked.n}
              {marked.takes.length > 1 ? (
                <span className="font-normal text-faint">
                  {' '}
                  · take {marked.takes.findIndex((one) => one.k === marked.active) + 1} of {marked.takes.length}
                </span>
              ) : null}
            </span>
          )}
          {timeline.current ? null : <span className="text-faint">Not rendered yet</span>}
        </span>
        <span className="movie-clock">
          <span className="movie-now">{timecode(place.at)}</span>
          <span className="text-faint">/ {timecode(seconds)}</span>
        </span>
      </div>

      <div className="movie-top" style={{ '--movie-shape': Math.min(SHAPES[1], Math.max(SHAPES[0], aspect)) }}>
        <div className="movie-frame">
          <div className="movie-view">
            <MediaView key={movie.key} media={movie.media} label={name} className="size-full" timed={false} onPlayer={takePlayer} />
          </div>
        </div>
        <div className="movie-about">
          <div className="flex items-start gap-1">
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold tracking-tight">{name}</p>
              {movie.caption === '' ? null : (
                <p className="mt-0.5 text-xs leading-relaxed text-muted">{movie.caption}</p>
              )}
            </div>
            <button
              type="button"
              className="icon-btn icon-btn-sm"
              aria-label="Show it in the conversation"
              title="Show it in the conversation"
              onClick={onShow}
            >
              <MessageSquare aria-hidden="true" />
            </button>
            <MadeWithButton media={movie.media} />
            <FileLink download={movie.media} className="icon-btn icon-btn-sm" aria-label="Download" title="Download">
              <Download aria-hidden="true" />
            </FileLink>
          </div>
          {detail.length === 0 ? null : <p className="movie-shot text-muted">{detail.join(' · ')}</p>}
        </div>
      </div>

      <MovieTracks
        shots={shots}
        lanes={lanes}
        sound={movie.sound}
        seconds={seconds}
        time={time}
        playing={clock.playing}
        marked={marked}
        onChoose={choose}
        onSeek={seek}
        onStep={step}
        onRulerKey={rulerKey}
      />
    </div>
  );
}

/** Props of {@link MovieTracks}. */
interface MovieTracksProps {
  /** The shots, in the order they play. */
  shots: readonly ShotBlock[];
  /** The lanes of sound, top to bottom. */
  lanes: readonly SoundLane[];
  /** The bars of the file's sound, from 0 to 100, or `null` where none were kept. */
  sound: readonly number[] | null;
  /** How long the movie runs, in seconds; more than 0. */
  seconds: number;
  /** Where the player is, in seconds. */
  time: number;
  /** Whether the player is playing. */
  playing: boolean;
  /** The shot marked: the one under the playhead. */
  marked: MovieShot | null;
  /** Moves the player to a shot's first frame. */
  onChoose: (shot: MovieShot) => void;
  /** Moves the player to a time, in seconds. */
  onSeek: (time: number) => void;
  /** Steps a shot on, returning the shot stepped to. */
  onStep: (by: 1 | -1) => MovieShot | null;
  /** Answers the keys pressed on the ruler. */
  onRulerKey: (event: KeyboardEvent<HTMLDivElement>) => void;
}

/**
 * Renders the timeline: the ruler, the Picture lane, the lanes of sound, and the playhead over them.
 *
 * @param props The component's props.
 * @returns The timeline.
 */
function MovieTracks({ shots, lanes, sound, seconds, time, playing, marked, onChoose, onSeek, onStep, onRulerKey }: MovieTracksProps) {
  const [watch, width] = useWidth();
  const share = (at: number): number => Math.min(1, Math.max(0, at / seconds));
  // The one shot the Tab key stops at: the one marked, else the first.
  const stop = marked?.id ?? shots[0]?.shot.id;

  /** Steps shot by shot with the arrow keys on the Picture lane, the focus going along. */
  const pictureKey = (event: KeyboardEvent<HTMLDivElement>): void => {
    const by = event.key === 'ArrowLeft' ? -1 : event.key === 'ArrowRight' ? 1 : 0;
    const edge = event.key === 'Home' ? shots[0] : event.key === 'End' ? shots.at(-1) : undefined;
    if (by === 0 && edge === undefined) {
      return;
    }
    event.preventDefault();
    const next = edge === undefined ? (by === 0 ? null : onStep(by)) : edge.shot;
    if (edge !== undefined) {
      onChoose(edge.shot);
    }
    if (next !== null) {
      event.currentTarget.querySelector<HTMLElement>(`[data-shot="${CSS.escape(next.id)}"]`)?.focus();
    }
  };

  return (
    <div className="tracks movie-tracks" data-playing={playing}>
      <span className="tracks-name" aria-hidden="true" />
      <Ruler
        seconds={seconds}
        time={time}
        label="Position in the movie"
        ticks={width > 0 && width < 260 ? 4 : 6}
        onSeek={onSeek}
        onKeyDown={onRulerKey}
      />
      <span className="tracks-name">Picture</span>
      <div ref={watch} className="tracks-lane" data-lane="picture" role="group" aria-label="Shots" onKeyDown={pictureKey}>
        {shots.map(({ shot, from, to, dissolve }) => {
          const left = share(from);
          const span = share(to) - left;
          const takes = shot.takes.length;
          return (
            <button
              key={shot.id}
              type="button"
              className="tracks-block movie-shot-block"
              data-shot={shot.id}
              data-marked={shot === marked}
              tabIndex={shot.id === stop ? 0 : -1}
              style={{ left: `${left * 100}%`, width: `${span * 100}%` }}
              aria-label={`Shot ${shot.n}, ${stamp(from)} to ${stamp(to)}${takes > 1 ? `, ${takes} takes` : ''}`}
              aria-current={shot === marked ? 'true' : undefined}
              title={`Shot ${shot.n} · ${stamp(from)}${takes > 1 ? ` · ${takes} takes` : ''}`}
              onClick={() => {
                onChoose(shot);
              }}
            >
              {dissolve > 0 ? (
                <span className="movie-dissolve" style={{ width: `${(dissolve / (to - from)) * 100}%` }} aria-hidden="true" />
              ) : null}
              {span * width >= NUMBERED[0] + NUMBERED[1] * String(shot.n).length ? <span className="movie-number">{shot.n}</span> : null}
              {takes > 1 ? <span className="movie-takes" aria-hidden="true" /> : null}
            </button>
          );
        })}
      </div>
      {lanes.map((lane) => (
        <SoundRow key={lane.id} lane={lane} sound={sound} seconds={seconds} shots={shots} onChoose={onChoose} onSeek={onSeek} />
      ))}
      <div className="tracks-over" aria-hidden="true">
        <span className="tracks-playhead" style={{ left: `${share(time) * 100}%` }} />
      </div>
    </div>
  );
}

/** Props of {@link SoundRow}. */
interface SoundRowProps {
  /** The lane. */
  lane: SoundLane;
  /** The bars of the file's sound, drawn where a stretch has none of its own, or `null` where none were kept. */
  sound: readonly number[] | null;
  /** How long the movie runs, in seconds. */
  seconds: number;
  /** The shots, which a stretch of a shot's sound chooses. */
  shots: readonly ShotBlock[];
  /** Moves the player to a shot's first frame. */
  onChoose: (shot: MovieShot) => void;
  /** Moves the player to a time, in seconds. */
  onSeek: (time: number) => void;
}

/**
 * Renders one lane of sound: its name and its stretches, each of which plays from its start when
 * pressed. They are left out of the Tab order: the Picture lane and the ruler reach every place.
 *
 * @param props The component's props.
 * @returns The lane's two cells of the timeline's grid.
 */
function SoundRow({ lane, sound, seconds, shots, onChoose, onSeek }: SoundRowProps) {
  return (
    <>
      <span className="tracks-name" data-muted={lane.muted} title={lane.muted ? `${lane.name}, muted` : undefined}>
        {lane.name}
      </span>
      <div className="tracks-lane" data-lane={lane.id} data-muted={lane.muted}>
        {lane.blocks.map((block) => {
          const from = Math.min(1, block.from / seconds);
          const to = Math.min(1, block.to / seconds);
          const owner = block.shot === null ? undefined : shots.find(({ shot }) => shot.id === block.shot)?.shot;
          const wave = blockWave(block, sound, seconds);
          const words = `${lane.name}, ${stamp(block.from)} to ${stamp(block.to)}${owner === undefined ? '' : `, shot ${owner.n}`}`;
          return (
            <button
              key={block.key}
              type="button"
              tabIndex={-1}
              className="tracks-block movie-sound-block"
              style={{ left: `${from * 100}%`, width: `${Math.max(0, to - from) * 100}%` }}
              title={words}
              aria-label={words}
              onClick={() => {
                if (owner === undefined) {
                  onSeek(block.from);
                } else {
                  onChoose(owner);
                }
              }}
            >
              {wave === null ? null : <Waveform bars={wave.bars} from={wave.from} to={wave.to} />}
            </button>
          );
        })}
      </div>
    </>
  );
}
