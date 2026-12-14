/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The AI video maker page's videos, each in a phone-shaped frame: the hero's, which loops muted
 * by itself, and the example cards, which play with sound on a tap.
 *
 * Every video is written with `preload="none"`, so the markup downloads nothing but the pictures,
 * and none plays before the page's script has run. The hero's carries its poster; an example's
 * poster is a lazy image under its video instead, since a `poster` attribute is fetched at once
 * wherever the video is, and the examples sit below the first screen. An example played to its end
 * is loaded again, which draws nothing, so its poster shows under it rather than its last frame. The
 * hero's then starts muted where
 * the visitor welcomes motion (`mayAutoplay`), which is set on the element rather than written as
 * attributes, since React does not write `muted` into server markup and a browser only lets a muted
 * video start by itself. One video plays at a time (`playback.ts`). The captions are drawn into the
 * videos, and each has a text description its button points at, for a reader who cannot see it.
 *
 * The frames lean toward the pointer and settle back when it leaves (`useTilt`), unless the
 * visitor asked for less motion.
 * @module
 */
import { useEffect, useId, useRef, useState, type CSSProperties, type PointerEvent, type RefObject } from 'react';
import { Pause, Play, Volume2, VolumeX, WandSparkles } from 'lucide-react';
import { mayAutoplay } from '../lib/autoplay';
import { playOnly, REEL_ATTRIBUTE } from './playback';
import { clock, findStyle, posterSrc, videoSrc, type ExampleVideo } from './page';

/** What a video element is doing, as its button shows it. */
interface VideoState {
  /** Whether it is playing. */
  playing: boolean;
  /** Whether its sound is off. */
  muted: boolean;
  /** How far it has played, from 0 to 1. */
  progress: number;
}

/**
 * Follows a video element's playing, sound, and progress.
 *
 * @param video The element.
 * @returns Its state, which starts paused with sound on, as the server renders it.
 */
function useVideoState(video: RefObject<HTMLVideoElement | null>): VideoState {
  const [state, setState] = useState<VideoState>({ playing: false, muted: false, progress: 0 });
  useEffect(() => {
    const element = video.current;
    if (element === null) {
      return undefined;
    }
    const update = (): void => {
      setState({
        playing: !element.paused && !element.ended,
        muted: element.muted,
        progress: element.duration > 0 ? element.currentTime / element.duration : 0,
      });
    };
    const events = ['play', 'pause', 'ended', 'volumechange', 'timeupdate'] as const;
    for (const name of events) {
      element.addEventListener(name, update);
    }
    update();
    return () => {
      for (const name of events) {
        element.removeEventListener(name, update);
      }
    };
  }, [video]);
  return state;
}

/** What {@link useTilt} gives a frame. */
interface Tilt {
  /** The custom properties that lean the frame. */
  style: CSSProperties;
  /**
   * Leans the frame toward the pointer.
   *
   * @param event The pointer's move.
   */
  onPointerMove: (event: PointerEvent<HTMLElement>) => void;
  /** Settles the frame back. */
  onPointerLeave: () => void;
}

/**
 * Leans a frame a few degrees toward a mouse pointer over it.
 *
 * Touch and a pen leave it still, since a finger on a card is a tap or a swipe, and so does a
 * visitor's request for less motion, which the stylesheet honors by ignoring the angles.
 *
 * @param strength The largest lean, in degrees.
 * @returns The frame's style and handlers.
 */
function useTilt(strength: number): Tilt {
  const [angles, setAngles] = useState({ x: 0, y: 0 });
  return {
    style: { '--vl-rx': `${angles.x.toFixed(2)}deg`, '--vl-ry': `${angles.y.toFixed(2)}deg` },
    onPointerMove: (event) => {
      if (event.pointerType !== 'mouse') {
        return;
      }
      const box = event.currentTarget.getBoundingClientRect();
      const x = (event.clientX - box.left) / box.width - 0.5;
      const y = (event.clientY - box.top) / box.height - 0.5;
      setAngles({ x: -y * strength, y: x * strength });
    },
    onPointerLeave: () => {
      setAngles({ x: 0, y: 0 });
    },
  };
}

/**
 * Renders the hero's phone: the example looping muted, with a button that turns its sound on.
 *
 * @param props The component's props.
 * @param props.example The example it plays.
 * @returns The phone.
 */
export function HeroPhone({ example }: { example: ExampleVideo }) {
  const video = useRef<HTMLVideoElement>(null);
  const state = useVideoState(video);
  const tilt = useTilt(8);
  const descriptionId = useId();
  const style = findStyle(example.style)?.name ?? '';

  useEffect(() => {
    const element = video.current;
    if (element === null || !mayAutoplay()) {
      return;
    }
    element.muted = true;
    element.loop = true;
    element.play().catch(() => {
      // Refused: the poster stays, and the button offers to play.
    });
  }, []);

  const withSound = state.playing && !state.muted;
  const toggle = (): void => {
    const element = video.current;
    if (element === null) {
      return;
    }
    if (withSound) {
      element.muted = true;
      return;
    }
    element.muted = false;
    playOnly(element);
  };

  return (
    <div className="vl-phone-stage" onPointerMove={tilt.onPointerMove} onPointerLeave={tilt.onPointerLeave}>
      <div className="vl-phone vl-phone-hero" style={{ ...tilt.style, '--vl-tint': example.tint }}>
        <video
          ref={video}
          className="vl-video"
          src={videoSrc(example)}
          poster={posterSrc(example)}
          preload="none"
          playsInline
          width={720}
          height={1280}
          aria-describedby={descriptionId}
          {...{ [REEL_ATTRIBUTE]: '' }}
        />
        <button type="button" className="vl-sound" onClick={toggle} aria-pressed={withSound}>
          {withSound ? <Volume2 className="size-4" aria-hidden="true" /> : <VolumeX className="size-4" aria-hidden="true" />}
          {withSound ? 'Sound on' : 'Play with sound'}
        </button>
      </div>
      <p id={descriptionId} className="sr-only">
        Example video, {style}: {example.description}
      </p>
    </div>
  );
}

/** Props of {@link ExampleCard}. */
interface ExampleCardProps {
  /** The example. */
  example: ExampleVideo;
  /**
   * Called when the visitor asks for a video in this example's style.
   *
   * @param styleId The style's identifier.
   */
  onMake: (styleId: string) => void;
}

/**
 * Renders an example as a phone that plays it with sound on a tap, with its style, its topic, and
 * the button that starts a video in its style.
 *
 * @param props The component's props.
 * @returns The card.
 */
export function ExampleCard({ example, onMake }: ExampleCardProps) {
  const video = useRef<HTMLVideoElement>(null);
  const state = useVideoState(video);
  const tilt = useTilt(6);
  const descriptionId = useId();
  const style = findStyle(example.style)?.name ?? example.style;

  const toggle = (): void => {
    const element = video.current;
    if (element === null) {
      return;
    }
    if (state.playing) {
      element.pause();
      return;
    }
    element.muted = false;
    playOnly(element);
  };

  return (
    <li className="vl-card">
      <div
        className="vl-phone"
        data-playing={state.playing}
        style={{ ...tilt.style, '--vl-tint': example.tint }}
        onPointerMove={tilt.onPointerMove}
        onPointerLeave={tilt.onPointerLeave}
      >
        <img
          className="vl-poster"
          src={posterSrc(example)}
          alt=""
          width={720}
          height={1280}
          loading="lazy"
          decoding="async"
        />
        <video
          ref={video}
          className="vl-video vl-video-over"
          src={videoSrc(example)}
          preload="none"
          playsInline
          onEnded={(event) => {
            event.currentTarget.load();
          }}
          width={720}
          height={1280}
          {...{ [REEL_ATTRIBUTE]: '' }}
        />
        <button
          type="button"
          className="vl-play"
          onClick={toggle}
          aria-label={`${state.playing ? 'Pause' : 'Play'} the ${style} example, ${example.topic}, with sound`}
          aria-describedby={descriptionId}
        >
          <span className="vl-play-icon" aria-hidden="true">
            {state.playing ? <Pause className="size-5" /> : <Play className="size-5 translate-x-px" />}
          </span>
          <span className="vl-length" aria-hidden="true">
            {clock(example.seconds)}
          </span>
        </button>
        <span className="vl-progress" aria-hidden="true" style={{ transform: `scaleX(${state.progress.toFixed(4)})` }} />
      </div>
      <p id={descriptionId} className="sr-only">
        {example.description}
      </p>
      <div className="mt-3 flex flex-1 flex-col px-1">
        <h3 className="text-[0.9375rem] font-semibold text-fg">{style}</h3>
        <p className="mt-0.5 mb-3 text-sm text-muted">{example.topic}</p>
        <button
          type="button"
          className="btn btn-ghost btn-sm mt-auto w-full"
          onClick={() => {
            onMake(example.style);
          }}
        >
          <WandSparkles className="size-3.5" aria-hidden="true" />
          Make one like this
        </button>
      </div>
    </li>
  );
}
