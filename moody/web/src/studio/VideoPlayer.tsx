/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studio's one video player, quiet controls drawn over the picture in place of the browser's,
 * and the still a video is drawn by where it does not play ({@link VideoStill}).
 *
 * The browser's own controls cover a third of a small video in the conversation, so the player
 * draws its own and shows them only when they are wanted:
 *
 * - Before the first play there is the picture and one play button in its center; a press
 *   anywhere on the picture plays it. The picture is the video's poster, its opening frame as the
 *   control plane drew it ({@link usePoster}: the caller's `poster`, or the one looked up by the
 *   video's address where the caller holds none); with no poster, the frame a tenth of a second in
 *   (`videoAddress`), which is a real one where the first frame is black. Until either is drawn the
 *   frame is a quiet shape on the theme's surface, never a black box, and the same surface fills
 *   the frame around a picture of another shape, as it does around a still.
 * - Played to its end (and not looping), the video is loaded again from its start, so it shows
 *   its poster and the play button as it did before it played, not a last frame that may be
 *   black. Paused part way, it keeps the frame it is on.
 * - While it plays there is only a small speaker in the bottom right corner that mutes and
 *   unmutes it, drawn small with a larger hit area around it for a thumb.
 * - A mouse moving over the picture brings up a slim bar along the bottom: play and pause, the
 *   time played and the length (left out where the caller shows the time itself, `timed`), a
 *   scrubber, and full screen, with the speaker at its end. The
 *   bar goes when the pointer leaves the video, or 2.5 seconds after it last moved, and stays
 *   while the pointer is on the bar and while the scrubber is held. A click on the picture plays
 *   or pauses.
 * - A tap on a paused picture plays it and hides everything but the speaker; a tap on a playing
 *   one shows the bar for 2.5 seconds without pausing, and the bar's own button pauses.
 * - A key pressed in the player, or keyboard focus arriving in it (`:focus-visible`, so not the
 *   focus a mouse click leaves on a button), brings the bar up for the same 2.5 seconds. Focus
 *   alone does not hold it there: a video someone plays with the keyboard clears as any other.
 * - Paused after it has played, the bar and the center play button both show, to scrub or resume.
 *
 * The center button stays in place while the video plays, unseen, as a pause button, so a
 * keyboard that pressed it keeps its focus there, and sees it whenever the bar is up.
 *
 * What the controls show is read from the element's own events (`play`, `pause`, `timeupdate`,
 * `volumechange`), so a caller that plays, pauses, or seeks the element itself, such as the
 * Versions screen following its clock, is shown as it is, and a player given another file
 * (`emptied`) starts over as one that has not played. A caller is handed the element through
 * `onPlayer`. The 2.5 seconds are one timer re-armed by each move of the pointer (at most every
 * quarter of a second, so a moving mouse does not render the player on every event).
 *
 * Full screen puts the player's own frame in full screen, so the same controls apply there; in a
 * frame that is already there, such as the Latest panel's, the button leaves it instead. Where an
 * element cannot go full screen (iPhone Safari) the video goes into the system's player instead
 * (`webkitEnterFullscreen`, declared in `video-env.d.ts`), and where neither is offered there is
 * no button. Nothing autoplays, a video starts with its sound on, and there is no loading
 * animation while it buffers.
 *
 * A caller that sizes the box to the clip's shape is told it (`onShape`, `videoShape.ts`): first
 * from the poster's own size, read from the picture as soon as it has loaded and before the film's
 * metadata, then from the video's own size once that has loaded.
 *
 * The file plays from an address kept live ({@link useLiveSource}): one about to lapse is signed
 * afresh before the element is given it, as the pointer or keyboard focus reaches the player, and
 * when a play starts or waits for data on one, so a press of play on a conversation open for hours
 * plays as it does on one just read. While the fresh address loads, the controls stay as the press
 * left them.
 * @module
 */
import { useCallback, useEffect, useEffectEvent, useRef, useState, type CSSProperties, type PointerEvent, type ReactNode } from 'react';
import { Maximize, Minimize, Pause, Play, Volume2, VolumeX } from 'lucide-react';
import { clock } from '../lib/format';
import { cx } from '../lib/cx';
import { useLiveSource, usePoster } from './freshAddress';
import { videoAddress } from './present';
import { aspectOf } from './videoShape';
import './video-player.css';

/** How long the bar stays up after the pointer last moved or the picture was tapped, in milliseconds. */
const AWAKE_MS = 2500;

/** How often a moving pointer re-arms the bar's timer at most, in milliseconds. */
const REARM_MS = 250;

/**
 * Says whether an element is on the full screen: itself, or inside the element that is.
 *
 * @param element The element, or `null` before it is rendered.
 * @returns Whether it is shown on the full screen.
 */
function isOnFullScreen(element: Element | null): boolean {
  return document.fullscreenElement?.contains(element) === true;
}

/** Props of {@link VideoPlayer}. */
interface VideoPlayerProps {
  /** The file's address; none while the caller holds it back, such as until the video is near the viewport. */
  src?: string;
  /** The picture shown before it plays and after it ends: the file's `thumb_url`, where the caller holds one. */
  poster?: string;
  /** What the video is, for someone who cannot see it. */
  label: string;
  /** Classes for the frame, which sizes and places the player. */
  className?: string;
  /** Style for the frame, such as the clip's shape its box takes (`videoShape.ts`). */
  style?: CSSProperties;
  /** Classes for the picture: its size within the frame and its fit. */
  pictureClassName?: string;
  /** Style for the picture, such as a look's filter. */
  pictureStyle?: CSSProperties;
  /** Whether it starts over when it ends. */
  loop?: boolean;
  /** Whether the bar shows the time played and the length; off where the caller shows the time itself. */
  timed?: boolean;
  /** Is handed the video element, and `null` when it goes, for a caller that follows its clock. */
  onPlayer?: (player: HTMLVideoElement | null) => void;
  /** Is told when the file fails to load. */
  onError?: () => void;
  /** Is told the clip's shape, width over height: the poster's once it has loaded, then the video's own. */
  onShape?: (aspect: number) => void;
  /** Drawn over the picture until it first plays, such as a badge with its length. */
  badge?: ReactNode;
  /** Layers drawn over the picture at all times, under the controls, such as a look's grain. */
  children?: ReactNode;
}

/**
 * Renders a video with the player's quiet controls.
 *
 * @param props The component's props.
 * @returns The player.
 */
export function VideoPlayer({
  src,
  poster,
  label,
  className,
  style,
  pictureClassName,
  pictureStyle,
  loop = false,
  timed = true,
  onPlayer,
  onError,
  onShape,
  badge,
  children,
}: VideoPlayerProps) {
  const frame = useRef<HTMLDivElement>(null);
  const element = useRef<HTMLVideoElement | null>(null);
  const pointer = useRef('mouse');
  const [started, setStarted] = useState(false);
  const [paused, setPaused] = useState(true);
  const [muted, setMuted] = useState(false);
  const [time, setTime] = useState(0);
  const [length, setLength] = useState(0);
  const [wokeAt, setWokeAt] = useState(0);
  const [onBar, setOnBar] = useState(false);
  const [scrubbing, setScrubbing] = useState(false);
  const [full, setFull] = useState(false);
  const picture = usePoster(src, poster);
  const live = useLiveSource(src === undefined ? undefined : videoAddress(src, poster));
  const shaped = onShape !== undefined;
  // Set once the video's own size is known, so a poster that loads after it does not overrule it.
  const sized = useRef(false);
  const reportShape = useEffectEvent((aspect: number): void => {
    onShape?.(aspect);
  });

  useEffect(() => {
    if (picture === undefined || !shaped) {
      return;
    }
    const still = new Image();
    still.onload = () => {
      const aspect = aspectOf(still.naturalWidth, still.naturalHeight);
      if (aspect !== undefined && !sized.current) {
        reportShape(aspect);
      }
    };
    still.src = picture;
    return () => {
      still.onload = null;
    };
  }, [picture, shaped]);

  const attach = useCallback(
    (video: HTMLVideoElement | null): void => {
      element.current = video;
      onPlayer?.(video);
    },
    [onPlayer],
  );

  useEffect(() => {
    if (wokeAt === 0) {
      return;
    }
    const timer = window.setTimeout(() => {
      setWokeAt(0);
    }, AWAKE_MS);
    return () => {
      window.clearTimeout(timer);
    };
  }, [wokeAt]);

  useEffect(() => {
    const changed = (): void => {
      setFull(isOnFullScreen(frame.current));
    };
    document.addEventListener('fullscreenchange', changed);
    return () => {
      document.removeEventListener('fullscreenchange', changed);
    };
  }, []);

  useEffect(() => {
    if (!scrubbing) {
      return;
    }
    const released = (): void => {
      setScrubbing(false);
      if (pointer.current === 'touch') {
        setWokeAt(performance.now());
      }
    };
    window.addEventListener('pointerup', released);
    window.addEventListener('pointercancel', released);
    return () => {
      window.removeEventListener('pointerup', released);
      window.removeEventListener('pointercancel', released);
    };
  }, [scrubbing]);

  /** Shows the bar and starts its timer over, re-arming it at most every {@link REARM_MS}. */
  const wake = (): void => {
    const now = performance.now();
    if (now - wokeAt > REARM_MS) {
      setWokeAt(now);
    }
  };

  /** Plays the video; a touch that plays it hides the bar, so the picture is left clear. */
  const play = (): void => {
    const video = element.current;
    if (video === null) {
      return;
    }
    if (pointer.current === 'touch') {
      setWokeAt(0);
    }
    video.play().catch(() => {
      setPaused(video.paused);
    });
  };

  const pause = (): void => {
    element.current?.pause();
  };

  /** Answers a press on the picture: plays a paused video, and pauses a playing one under a mouse or shows the bar under a finger. */
  const pressPicture = (): void => {
    if (paused) {
      play();
    } else if (pointer.current === 'touch') {
      setWokeAt(performance.now());
    } else {
      pause();
    }
  };

  /** Puts the frame in full screen, or the video in the system's player where the frame cannot go; leaves full screen when it is there. */
  const toggleFull = (): void => {
    if (isOnFullScreen(frame.current)) {
      void document.exitFullscreen();
    } else if (document.fullscreenEnabled) {
      void frame.current?.requestFullscreen();
    } else {
      element.current?.webkitEnterFullscreen?.();
    }
  };

  const toggleMute = (): void => {
    const video = element.current;
    if (video !== null) {
      video.muted = !video.muted;
    }
  };

  const fullscreen = document.fullscreenEnabled || 'webkitEnterFullscreen' in HTMLVideoElement.prototype;
  const barShown = started && (paused || wokeAt !== 0 || onBar || scrubbing);
  const played = length > 0 ? Math.min(100, (time / length) * 100) : 0;

  return (
    <div
      ref={frame}
      className={cx('video-player', className)}
      style={style}
      data-playing={!paused || undefined}
      data-bar={barShown ? 'shown' : 'hidden'}
      onPointerDownCapture={(event: PointerEvent) => {
        pointer.current = event.pointerType;
      }}
      onPointerMove={(event: PointerEvent) => {
        if (event.pointerType !== 'touch') {
          wake();
        }
      }}
      onPointerEnter={() => {
        live.warm(element.current);
      }}
      onPointerLeave={(event: PointerEvent) => {
        if (event.pointerType !== 'touch') {
          setWokeAt(0);
          setOnBar(false);
        }
      }}
      onKeyDown={wake}
      onFocus={(event) => {
        live.warm(element.current);
        if (event.target.matches(':focus-visible')) {
          wake();
        }
      }}
    >
      <video
        ref={attach}
        src={live.src}
        poster={picture}
        loop={loop}
        playsInline
        preload="metadata"
        aria-label={label}
        className={cx('video-player-picture', pictureClassName)}
        style={pictureStyle}
        onClick={pressPicture}
        onPlay={(event) => {
          live.renewIfLapsing(event.currentTarget);
          setStarted(true);
          setPaused(false);
        }}
        onWaiting={(event) => {
          live.renewIfLapsing(event.currentTarget);
        }}
        onLoadedMetadata={(event) => {
          const video = event.currentTarget;
          const aspect = aspectOf(video.videoWidth, video.videoHeight);
          if (aspect !== undefined) {
            sized.current = true;
            onShape?.(aspect);
          }
          live.resume(video)?.catch(() => {
            setPaused(video.paused);
          });
        }}
        onPause={() => {
          setPaused(true);
        }}
        onEnded={(event) => {
          setPaused(true);
          live.rewind(event.currentTarget);
        }}
        onEmptied={() => {
          if (live.renewing()) {
            return;
          }
          sized.current = false;
          setStarted(false);
          setPaused(true);
          setTime(0);
          setLength(0);
        }}
        onVolumeChange={(event) => {
          setMuted(event.currentTarget.muted);
        }}
        onTimeUpdate={(event) => {
          setTime(event.currentTarget.currentTime);
        }}
        onDurationChange={(event) => {
          const seconds = event.currentTarget.duration;
          setLength(Number.isFinite(seconds) ? seconds : 0);
        }}
        onError={() => {
          if (!live.renewing()) {
            onError?.();
          }
        }}
      />
      {children}
      {started ? null : badge}
      <button type="button" className="video-player-play" aria-label={paused ? 'Play' : 'Pause'} onClick={paused ? play : pause}>
        {paused ? <Play aria-hidden="true" /> : <Pause aria-hidden="true" />}
      </button>
      {started ? (
        <>
          <div
            className="video-player-bar"
            onPointerEnter={(event: PointerEvent) => {
              if (event.pointerType !== 'touch') {
                setOnBar(true);
              }
            }}
            onPointerLeave={(event: PointerEvent) => {
              if (event.pointerType !== 'touch') {
                setOnBar(false);
              }
            }}
          >
            <button
              type="button"
              className="video-player-button"
              aria-label={paused ? 'Play' : 'Pause'}
              onClick={paused ? play : pause}
            >
              {paused ? <Play aria-hidden="true" /> : <Pause aria-hidden="true" />}
            </button>
            {timed ? (
              <span className="video-player-time">
                {clock(time * 1000)} / {clock(length * 1000)}
              </span>
            ) : null}
            <input
              type="range"
              className="video-player-seek"
              min={0}
              max={length}
              step="any"
              value={Math.min(time, length)}
              aria-label="Seek"
              aria-valuetext={`${clock(time * 1000)} of ${clock(length * 1000)}`}
              style={{ '--video-played': `${played}%` }}
              onPointerDown={() => {
                setScrubbing(true);
              }}
              onChange={(event) => {
                const seconds = event.currentTarget.valueAsNumber;
                if (element.current !== null && Number.isFinite(seconds)) {
                  element.current.currentTime = seconds;
                  setTime(seconds);
                }
              }}
            />
            {fullscreen ? (
              <button
                type="button"
                className="video-player-button"
                aria-label={full ? 'Exit full screen' : 'Full screen'}
                onClick={toggleFull}
              >
                {full ? <Minimize aria-hidden="true" /> : <Maximize aria-hidden="true" />}
              </button>
            ) : null}
          </div>
          <button type="button" className="video-player-speaker" aria-label={muted ? 'Unmute' : 'Mute'} onClick={toggleMute}>
            {muted ? <VolumeX aria-hidden="true" /> : <Volume2 aria-hidden="true" />}
          </button>
        </>
      ) : null}
    </div>
  );
}

/** Props of {@link VideoStill}. */
interface VideoStillProps {
  /** The file's address. */
  src: string;
  /** The file's small picture, where the caller holds one. */
  poster?: string;
  /** Classes for the picture: its size and its fit. */
  className?: string;
  /** Is told when the file, or its picture, fails to load. */
  onError?: () => void;
}

/**
 * Renders a video where it does not play, such as a tile that opens it: its picture alone.
 *
 * It keeps the player's rule: the poster where there is one ({@link usePoster}), drawn as a
 * picture, which costs no read of the film; else the frame a tenth of a second in
 * (`videoAddress`), on the theme's surface until it is drawn.
 *
 * @param props The component's props.
 * @returns The picture, or the video that draws its frame.
 */
export function VideoStill({ src, poster, className, onError }: VideoStillProps) {
  const picture = usePoster(src, poster);
  const live = useLiveSource(picture === undefined ? videoAddress(src) : undefined);
  if (picture !== undefined) {
    return <img src={picture} alt="" loading="lazy" decoding="async" className={cx('video-still', className)} onError={onError} />;
  }
  return (
    <video
      src={live.src}
      muted
      playsInline
      preload="metadata"
      aria-hidden="true"
      className={cx('video-still', className)}
      onError={() => {
        if (!live.renewing()) {
          onError?.();
        }
      }}
    />
  );
}
