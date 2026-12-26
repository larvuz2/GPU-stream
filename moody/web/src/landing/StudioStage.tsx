/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A preview of the creative tools and finished work around the landing page composer.
 * All the portrait panels share a decoder. Each samples its own rectangle from the film
 * built by scripts/hero-reels.sh. The matching first frame is also the view of a visitor who
 * asked for less motion or to save data (`mayAutoplay`), who never fetches the film.
 *
 * The film has two sizes. On a narrow screen the panels stand in arcs above and below the form,
 * about 75 pixels wide at most on a phone, so it fetches the small film: a quarter of the bytes.
 * Its first frame has a small copy too (studio-stage.css), and the windows name the copies of their screenshots.
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import { Pause, Play, SkipForward } from 'lucide-react';
import { mayAutoplay } from '../lib/autoplay';
import { ENGINE_ART, SHOTS } from './media';
import './studio-stage.css';

/** The width at which studio-stage.css arranges the panels in two arcs of small ones. */
const NARROW = '(max-width: 960px)';

/** Center and width as percentages of the stage, roll in degrees, and depth animation offset. */
type Placement = [x: number, y: number, width: number, roll: number, offset: number];

/** Portrait positions follow the order of the film, across each row and then down. */
const REELS: readonly Placement[] = [
  [15, 22, 10, -7, 4],
  [82, 67, 8.5, 6, 8],
  [27, 91, 6, 6, 3],
  [68, 92, 7.2, -4, 8],
  [34, 5, 5.8, -5, 1],
  [94, 79, 7, -9, 9],
  [61, 3, 5, 4, 2],
  [87, 20, 9.4, 7, 8],
  [4, 74, 10.2, 7, 7],
  [96, 19, 8, -5, 2],
  [73, 10, 6.5, 3, 3],
  [20, 67, 6.3, 4, 9],
  [5, 19, 8, -5, 8],
  [24, 11, 6.4, -4, 1],
  [99, 56, 8, 6, 0],
  [1, 55, 8, -8, 0],
  [42, 94, 6.5, 4, 6],
  [93, 66, 10, -8, 4],
  [15, 93, 8, 6, 2],
  [78, 95, 8, -4, 6],
  [51, 94, 6, 3, 3],
  [60, 91, 5.4, -6, 9],
  [46, 4, 5.7, -5, 7],
  [53, 1, 5.5, 5, 4],
];

/** A window that passes in front of the reels. */
interface StageWindow {
  /** Its name in studio-stage.css. */
  id: string;
  /** The picture in it. */
  src: string;
  /** The picture's smaller copies, where it has them. */
  srcSet?: string;
  /** Where it stands. */
  at: Placement;
}

/** Editors and completed pieces that pass in front of the reels. */
const WINDOWS: readonly StageWindow[] = [
  { id: 'edit', src: SHOTS.filmcraft.src, srcSet: SHOTS.filmcraft.srcSet, at: [10.5, 48, 22.8, -4, 2.5] },
  { id: 'audio', src: SHOTS.audio.src, srcSet: SHOTS.audio.srcSet, at: [89.5, 46, 22.6, 4, 5] },
  { id: 'model', src: ENGINE_ART.blender.src, at: [16, 83, 18, 6, 1] },
  { id: 'paint', src: ENGINE_ART.images.src, at: [84, 82, 18, -6, 9] },
  { id: 'project', src: SHOTS.studio.src, srcSet: SHOTS.studio.srcSet, at: [65, 3, 13, 5, 7] },
  { id: 'timeline', src: ENGINE_ART.filmcraft.src, at: [34, 96, 15, 5, 9] },
  { id: 'anime', src: '/media/landing/art-anime-480.webp', at: [83, 24, 8.5, 7, 3] },
  { id: 'cinema', src: '/media/landing/art-cinematic-480.webp', at: [11, 23, 8, -9, 10] },
];

/**
 * How wide a window is shown, as an `<img>`'s `sizes`: at most 40 of studio-stage.css's units on a narrow
 * screen, a unit being a hundredth of its width up to 6 pixels, and its own share of a wide one.
 */
function windowSizes([, , width]: Placement): string {
  return `(max-width: 600px) 40vw, (max-width: 960px) 15rem, ${String(width)}vw`;
}

/** The central gap stays clear even at the nearest point of each pass. */
function placement([x, y, width, roll, offset]: Placement) {
  return {
    '--x': `${x}%`,
    '--y': `${y}%`,
    '--w': `${width}%`,
    '--tilt': `${roll}deg`,
    '--turn': `${(50 - x) * 0.75}deg`,
    '--delay': `${-offset}s`,
    '--dur': `${9 + (Math.round(x) % 5)}s`,
  };
}

/**
 * Copies only new decoded frames to the visible canvases. On browsers that refuse autoplay,
 * the film's poster already fills each panel. The hidden source is never fetched for stills.
 *
 * @param stage The group of movie screens.
 * @returns Cleanup for the shared decoder.
 */
function createReels(stage: HTMLElement) {
  const monitor = stage.querySelector('video');
  const video = document.createElement('video');
  video.muted = true;
  video.playsInline = true;
  video.loop = true;
  video.preload = 'none';
  const screens = Array.from(stage.querySelectorAll('canvas'), (screen, i) => ({
    context: screen.getContext('2d'), column: i % 6, row: Math.floor(i / 6),
  }));
  let frame = 0;
  const paint = () => {
    const w = video.videoWidth / 6;
    const h = video.videoHeight / 4;
    for (const { context, column, row } of screens) {
      if (context) context.drawImage(video, column * w, row * h, w, h, 0, 0, 162, 288);
    }
    frame = video.requestVideoFrameCallback(paint);
  };
  const stop = () => {
    video.cancelVideoFrameCallback(frame);
    video.pause();
    monitor?.pause();
  };
  return {
    play() {
      if (!video.src) {
        video.src = `/media/landing/studio-reels${window.matchMedia(NARROW).matches ? '-small' : ''}.mp4`;
      }
      frame = video.requestVideoFrameCallback(paint);
      void monitor?.play().catch(() => { /* Keep the editor screenshot. */ });
      void video.play().catch(() => { /* The first frame remains visible when autoplay is disabled. */ });
    },
    stop,
    release() {
      stop();
      video.removeAttribute('src');
      video.load();
    },
  };
}

const TRACKS = [
  { name: 'Harbor at dusk', file: '/media/card-cue-harbor.m4a', art: '/media/landing/art-watercolor-480.webp' },
  { name: 'The Keeper’s Theme', file: '/media/preview-theme.m4a', art: '/media/landing/art-noir-480.webp' },
  { name: 'Night market', file: '/media/card-cue-market.m4a', art: '/media/landing/art-pixel-480.webp' },
] as const;

/** The only sound on the stage comes from an explicit press of the player's play button. */
function Soundtrack({ visible }: { visible: boolean }) {
  const player = useRef<HTMLAudioElement>(null);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const track = TRACKS[index] ?? TRACKS[0];
  useEffect(() => {
    if (!visible) player.current?.pause();
  }, [visible]);

  const play = (next: number) => {
    const audio = player.current;
    const song = TRACKS[next];
    if (!audio || !song) return;
    if (next !== index || !audio.src) {
      setIndex(next);
      audio.src = song.file;
    }
    void audio.play().catch(() => { setPlaying(false); });
  };

  return (
    <div className="studio-track" data-playing={playing}>
      <audio
        ref={player}
        onPlaying={() => { setPlaying(true); }}
        onPause={() => { setPlaying(false); }}
        onEnded={() => { setPlaying(false); }}
      />
      <button type="button" aria-label={playing ? 'Pause music' : 'Play ' + track.name}
        onClick={() => { if (playing) player.current?.pause(); else play(index); }}>
        <img alt="" src={track.art} />
        {playing ? <Pause size={17} fill="currentColor" /> : <Play size={17} fill="currentColor" />}
      </button>
      <div className="studio-song">
        <span>{track.name}</span>
        <div className="studio-wave" aria-hidden="true">
          {Array.from({ length: 44 }, (_, i) => (
            <i key={i} style={{ height: `${(20 + 75 * Math.abs(Math.sin(i * 1.64) * Math.cos(i / 4)))}%`,
              animationDelay: `${-i * 0.21}s` }} />
          ))}
        </div>
      </div>
      <button type="button" aria-label="Next song" onClick={() => { play((index + 1) % TRACKS.length); }}>
        <SkipForward size={15} fill="currentColor" />
      </button>
    </div>
  );
}

/** Rays of light carry the eye from the working windows to the prompt. */
function Connections() {
  return (
    <svg className="studio-lines" viewBox="0 0 1440 760" preserveAspectRatio="none" aria-hidden="true">
      <g className="studio-sparks" fill="#e4dcff">
        {Array.from({ length: 126 }, (_, i) => (
          <circle key={i} cx={i * 347 % 1440} cy={(i * 211 + i * i) % 760}
            r={0.5 + (i % 4) * 0.32} opacity={0.16 + (i % 5) * 0.13} />
        ))}
      </g>
      {['M-20 156 C351 34 242 433 583 433', 'M-40 480 C320 601 216 416 623 416',
        'M118 814 C438 729 172 452 554 452', 'M1435 14 C1145 19 1171 392 866 392',
        'M1519 529 C1141 661 1214 409 893 409', 'M1118 838 C1002 717 1254 451 910 451'].map((d, i) => (
        <g key={d} stroke={i % 2 ? '#a8a1ff' : '#ceff9b'}>
          <path d={d} opacity=".2" />
          <path d={d} pathLength="100" className="studio-signal" style={{ animationDelay: `${-i * 0.71}s` }} />
        </g>
      ))}
    </svg>
  );
}

/** The studio stage shares the main hero's pause and pointer controls. */
export default function StudioStage({ paused }: { paused: boolean }) {
  const stage = useRef<HTMLDivElement>(null);
  const decoder = useRef<ReturnType<typeof createReels> | null>(null);
  const [visible, setVisible] = useState(false);
  const stopped = paused || !visible;
  useEffect(() => {
    const element = stage.current;
    if (!element) return;
    if ('requestVideoFrameCallback' in HTMLVideoElement.prototype) decoder.current = createReels(element);
    let onscreen = false;
    const sync = () => { setVisible(onscreen && !document.hidden); };
    const observer = new IntersectionObserver(([entry]) => {
      onscreen = entry?.isIntersecting ?? false;
      sync();
    });
    observer.observe(element);
    document.addEventListener('visibilitychange', sync);
    return () => {
      decoder.current?.release();
      decoder.current = null;
      observer.disconnect();
      document.removeEventListener('visibilitychange', sync);
    };
  }, []);

  useEffect(() => {
    const reels = decoder.current;
    if (!reels) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
    const sync = () => {
      if (stopped || !mayAutoplay()) reels.stop();
      else reels.play();
    };
    sync();
    reduced.addEventListener('change', sync);
    return () => {
      reduced.removeEventListener('change', sync);
      reels.stop();
    };
  }, [stopped]);

  return (
    <div className="studio-stage" ref={stage} data-paused={stopped}>
      <Connections />
      <div className="studio-space" aria-hidden="true">
        {REELS.map((at, i) => (
          <div key={i} className="studio-panel studio-reel" style={placement(at)} data-tile={i}>
            <canvas width={162} height={288} style={{ backgroundPosition: `${(i % 6) * 20}% ${Math.floor(i / 6) * 100 / 3}%` }} />
          </div>
        ))}
        {WINDOWS.map(({ id, at, src, srcSet }) => (
          <div key={id} className="studio-panel studio-window" style={placement(at)} data-tool={id}>
            <img alt="" srcSet={srcSet} sizes={srcSet === undefined ? undefined : windowSizes(at)} src={src} />
            {id === 'edit' && <video src="/media/preview-cut.mp4" muted playsInline loop preload="none" />}
            {(id === 'audio' || id === 'edit' || id === 'timeline') && <span className="studio-playhead" />}
          </div>
        ))}
      </div>
      <Soundtrack visible={visible} />
    </div>
  );
}
