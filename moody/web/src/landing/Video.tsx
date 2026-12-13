/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The video section: a wide film still, the steps from an idea to a finished film, a row of short
 * films the agent made, and links to the page about video and to its style library.
 *
 * Each film is its poster, lazy, until a visitor plays it: a click (or the keyboard) plays or
 * pauses it, and a mouse resting on it plays it until the mouse leaves. Only then is its video
 * element mounted, with `preload="none"` until that moment, so the section downloads posters and
 * nothing else. One film plays at a time. Films start muted; the sound button unmutes every film
 * from then on, since a visitor who asked for sound once wants it for the next one too. The row
 * scrolls sideways inside itself on a narrow screen, never widening the page.
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import { ArrowRight, Pause, Play, Volume2, VolumeX } from 'lucide-react';
import { cx } from '../lib/cx';
import { FILM_SIZE, FILMS, filmPoster, filmSource, WIDES, type ExampleFilm } from './media';
import { Picture } from './Picture';
import { SectionHeading } from './SectionHeading';

/** The page about making video, which the section links to. */
export const VIDEO_PAGE = '/ai-video-maker/';

/** The style library on that page (`video-landing/StyleExplorer.tsx`). */
const STYLES_LINK = `${VIDEO_PAGE}#styles`;

/** The steps from an idea to a film, a few words each. */
const STEPS: readonly string[] = [
  'Say your idea',
  'Get a script',
  'See the storyboard',
  'Make every shot',
  'Add voice and music',
  'Cut and export',
];

/**
 * Renders the section.
 *
 * @returns The section.
 */
export function Video() {
  const [active, setActive] = useState<string | null>(null);
  const [muted, setMuted] = useState(true);
  return (
    <section id="video" className="section" aria-labelledby="video-title">
      <div className="shell">
        <SectionHeading
          id="video-title"
          eyebrow="Video"
          title="Make movies like never before"
          lede="Tell it a story. It writes the script, draws the shots, makes the clips, adds voices and music, and cuts it all together. You choose at every step."
        />
        <div className="video-wide mt-12">
          <div className="video-wide-image">
            <Picture
              file={WIDES.cinematic}
              alt="A wide film still: a lit street at night, made with Moody"
             
            />
          </div>
          <ol className="video-steps">
            {STEPS.map((step, index) => (
              <li key={step}>
                <span className="mono text-[0.6875rem] text-faint">{String(index + 1).padStart(2, '0')}</span>
                <span className="mt-1 block text-sm font-semibold text-fg sm:text-[0.9375rem]">{step}</span>
              </li>
            ))}
          </ol>
        </div>

        <div className="mt-16 flex flex-wrap items-end justify-between gap-4">
          <h3 className="text-2xl font-semibold tracking-tight sm:text-3xl">Short films, made by the agent</h3>
          <div className="flex flex-wrap gap-2">
            <a href={STYLES_LINK} className="btn btn-quiet">
              Browse video styles
            </a>
            <a href={VIDEO_PAGE} className="btn btn-ghost">
              See what video can do
              <ArrowRight className="size-4" aria-hidden="true" />
            </a>
          </div>
        </div>
        <ul className="film-row mt-6" aria-label="Short films">
          {FILMS.map((film) => (
            <li key={film.id} className="film-item">
              <FilmCard
                film={film}
                playing={active === film.id}
                muted={muted}
                onPlay={(play) => {
                  setActive((current) => (play ? film.id : current === film.id ? null : current));
                }}
                onMute={setMuted}
              />
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

/** Props of {@link FilmCard}. */
interface FilmCardProps {
  /** The film. */
  film: ExampleFilm;
  /** Whether it is the one playing. */
  playing: boolean;
  /** Whether films play without sound. */
  muted: boolean;
  /**
   * Called when the visitor plays or pauses it.
   *
   * @param play `true` to play it, `false` to pause it.
   */
  onPlay: (play: boolean) => void;
  /**
   * Called when the visitor turns the sound on or off.
   *
   * @param muted Whether films play without sound from now on.
   */
  onMute: (muted: boolean) => void;
}

/**
 * Renders one film: its poster, then its video once played, with a play button over it and a
 * sound button in its corner.
 *
 * @param props The component's props.
 * @returns The card.
 */
function FilmCard({ film, playing, muted, onPlay, onMute }: FilmCardProps) {
  const [started, setStarted] = useState(false);
  const video = useRef<HTMLVideoElement>(null);

  if (playing && !started) {
    setStarted(true);
  }

  useEffect(() => {
    const element = video.current;
    if (element === null) {
      return;
    }
    element.muted = muted;
    if (playing) {
      // A browser that refuses to play leaves the poster and its button, which is all a retry needs.
      element.play().catch(() => undefined);
    } else {
      element.pause();
    }
  }, [playing, muted, started]);

  return (
    <div
      className={cx('film-card', playing && 'film-card-playing')}
      onPointerEnter={(event) => {
        if (event.pointerType === 'mouse') {
          onPlay(true);
        }
      }}
      onPointerLeave={(event) => {
        if (event.pointerType === 'mouse' && playing) {
          onPlay(false);
        }
      }}
    >
      <img
        src={filmPoster(film)}
        alt=""
        width={FILM_SIZE.width}
        height={FILM_SIZE.height}
        loading="lazy"
        decoding="async"
        className="film-media"
      />
      {started ? (
        <video
          ref={video}
          src={filmSource(film)}
          poster={filmPoster(film)}
          preload="none"
          width={FILM_SIZE.width}
          height={FILM_SIZE.height}
          className="film-media"
          muted
          loop
          playsInline
        />
      ) : null}
      <button
        type="button"
        className="film-play"
        aria-label={`${playing ? 'Pause' : 'Play'} "${film.title}"`}
        aria-pressed={playing}
        onClick={() => {
          onPlay(!playing);
        }}
      >
        <span className="film-play-mark" aria-hidden="true">
          {playing ? <Pause className="size-4 fill-current" /> : <Play className="size-4 translate-x-px fill-current" />}
        </span>
      </button>
      <span className="film-caption" aria-hidden="true">
        <span className="block text-sm font-semibold text-white">{film.title}</span>
        <span className="block text-xs text-soft">{film.look}</span>
      </span>
      <button
        type="button"
        className="film-sound"
        aria-label={muted ? 'Turn sound on' : 'Turn sound off'}
        aria-pressed={!muted}
        onClick={() => {
          onMute(!muted);
          onPlay(true);
        }}
      >
        {muted ? <VolumeX className="size-4" aria-hidden="true" /> : <Volume2 className="size-4" aria-hidden="true" />}
      </button>
    </div>
  );
}
