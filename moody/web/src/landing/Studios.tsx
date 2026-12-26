/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studios: the ready-made sandboxes the agent opens on a cloud machine, each a card with a
 * picture of it at work and one line, laid out as a mosaic.
 *
 * Blender, Unreal Engine, the edit room, and audio are pictured by real screenshots taken on a
 * Moody machine where they exist, with the engine's art in their place where they do not
 * (`Picture`'s fallback). The mosaic opens on the two fullest captures, the edit room's timeline
 * and the audio studio's tracks, at the largest size. Blender and Unreal Engine are compact cards
 * whose official mark and line carry them, their capture a small framed window inside: the
 * captures show an empty scene each, true but quiet, so they are shown as proof rather than as
 * the picture. Those two are named by their marks, shown as their owners drew them, a mark
 * without words beside the name; every other studio by its icon and name.
 * @module
 */
import { ArrowRight, AudioLines, Clapperboard, Cuboid, Gamepad2, Image, Scissors, type LucideIcon } from 'lucide-react';
import { cx } from '../lib/cx';
import { appLogo } from '../lib/media';
import { ENGINE_ART, SHOTS, WIDES, type PictureFile } from './media';
import { Picture } from './Picture';
import { SectionHeading } from './SectionHeading';
import { CREATE_HASH } from './studio';

/** A studio's card. */
interface Studio {
  /** Its name. */
  name: string;
  /** The catalog identifier whose official mark names it, where it has one. */
  logo?: string;
  /** Its icon, where it is named in text. */
  icon?: LucideIcon;
  /** Its one line. */
  line: string;
  /** Its picture. */
  picture: PictureFile;
  /** The picture shown when the first is missing. */
  fallback?: PictureFile;
  /** What the picture shows. */
  alt: string;
  /** The classes that size the card in the mosaic. */
  span: string;
  /** Whether the mark and line carry the card, with the picture a small framed window. */
  compact?: boolean;
  /** Its pastel. */
  tint: string;
}

/** How wide the two cards with a screenshot that has smaller copies are shown: half the page. */
const SHOT_SIZES = '(min-width: 1280px) 35.5rem, (min-width: 640px) 47vw, 90vw';

/** The studios, in reading order. */
const STUDIOS: readonly Studio[] = [
  {
    name: 'Edit room',
    icon: Scissors,
    line: 'Cut, color, and mix your film in a full editor.',
    picture: SHOTS.filmcraft,
    fallback: ENGINE_ART.filmcraft,
    alt: 'The edit room with a film on its timeline',
    span: 'lg:col-span-3',
    tint: '#9fe3c4',
  },
  {
    name: 'Audio',
    icon: AudioLines,
    line: 'Voices, music, and sound effects, each on its own track.',
    picture: SHOTS.audio,
    fallback: ENGINE_ART.music,
    alt: 'The audio studio with voice, music, and effects tracks',
    span: 'lg:col-span-3',
    tint: '#f3e29a',
  },
  {
    name: 'Blender',
    logo: 'blender',
    line: 'Model, sculpt, animate, and render on a cloud machine.',
    picture: SHOTS.blender,
    fallback: ENGINE_ART.blender,
    alt: 'Blender running on a Moody machine',
    span: 'lg:col-span-2',
    tint: '#f7c59f',
    compact: true,
  },
  {
    name: 'Unreal Engine',
    logo: 'unreal',
    line: 'Build real-time worlds, with Blender beside the editor.',
    picture: SHOTS.unreal,
    fallback: ENGINE_ART.unreal,
    alt: 'Unreal Engine running on a Moody machine',
    span: 'lg:col-span-2',
    tint: '#c6c0f5',
    compact: true,
  },
  {
    name: 'AI video',
    icon: Clapperboard,
    line: 'Turn words or pictures into moving shots.',
    picture: WIDES.anime,
    fallback: ENGINE_ART.video,
    alt: 'A still from an anime-style clip',
    span: 'lg:col-span-2',
    tint: '#f4a0bc',
  },
  {
    name: 'Images',
    icon: Image,
    line: 'Posters, key art, and photos, then retouch them.',
    picture: ENGINE_ART.images,
    alt: 'An image being retouched',
    span: 'lg:col-span-2',
    tint: '#88c2f8',
  },
  {
    name: '3D',
    icon: Cuboid,
    line: 'Turn a sketch or a sentence into a 3D model.',
    picture: ENGINE_ART.object,
    alt: 'A 3D character in a diving helmet, holding a lantern',
    span: 'lg:col-span-2',
    tint: '#d6fa72',
  },
  {
    name: 'Games',
    icon: Gamepad2,
    line: 'A game that plays in your browser, with you as the hero.',
    picture: ENGINE_ART.games,
    alt: 'Game artwork',
    span: 'lg:col-span-2',
    tint: '#88c2f8',
  },
];

/**
 * Renders the section.
 *
 * @returns The section.
 */
export function Studios() {
  return (
    <section id="studios" className="section" aria-labelledby="studios-title">
      <div className="shell">
        <div className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <SectionHeading
            id="studios-title"
            eyebrow="Studios"
            title="Ready when you are. Nothing to install."
            lede="Every studio runs on a powerful cloud machine and opens in your browser tab. The agent works in it, and so can you."
          />
          <a href={CREATE_HASH} className="btn btn-ghost flex-none">
            Open a studio
            <ArrowRight className="size-4" aria-hidden="true" />
          </a>
        </div>
        <ul className="mt-12 grid grid-cols-[minmax(0,1fr)] gap-4 sm:grid-cols-2 lg:grid-cols-6 lg:gap-5">
          {STUDIOS.map((studio) => (
            <li key={studio.name} className={cx('flex', studio.span)}>
              <StudioCard studio={studio} />
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

/** Props of {@link StudioCard}. */
interface StudioCardProps {
  /** The studio. */
  studio: Studio;
}

/**
 * Renders one studio: its picture, its mark or name, and its line; a compact studio puts its mark
 * and line first and its picture in a small framed window under them.
 *
 * @param props The component's props.
 * @returns The card.
 */
function StudioCard({ studio }: StudioCardProps) {
  const picture = (
    <Picture file={studio.picture} fallback={studio.fallback} alt={studio.alt} sizes={SHOT_SIZES} className="studio-image" />
  );
  if (studio.compact === true) {
    return (
      <article className="studio-card studio-card-compact" style={{ '--tint': studio.tint }}>
        <div className="studio-compact-text">
          <StudioName studio={studio} />
          <p className="lede mt-2 text-[0.9375rem]">{studio.line}</p>
        </div>
        <div className="studio-inset">{picture}</div>
      </article>
    );
  }
  return (
    <article className="studio-card" style={{ '--tint': studio.tint }}>
      <div className="studio-picture">{picture}</div>
      <div className="flex flex-col p-5 sm:p-6">
        <StudioName studio={studio} />
        <p className="lede mt-2 text-[0.9375rem]">{studio.line}</p>
      </div>
    </article>
  );
}

/**
 * Renders a studio's heading: its official mark, beside its name where the mark has no words, or
 * its icon and name.
 *
 * @param props The component's props.
 * @returns The heading.
 */
function StudioName({ studio }: StudioCardProps) {
  const logo = studio.logo === undefined ? undefined : appLogo(studio.logo);
  const Icon = studio.icon;
  return (
    <h3 className="flex h-7 items-center gap-2.5 text-lg font-semibold tracking-tight">
      {logo === undefined ? (
        <>
          <span className="studio-icon">{Icon === undefined ? null : <Icon className="size-4" aria-hidden="true" />}</span>
          {studio.name}
        </>
      ) : logo.width / logo.height < 2 ? (
        <>
          <img
            src={logo.src}
            alt=""
            width={logo.width}
            height={logo.height}
            loading="lazy"
            decoding="async"
            className="h-7 w-auto"
          />
          {studio.name}
        </>
      ) : (
        <img
          src={logo.src}
          alt={studio.name}
          width={logo.width}
          height={logo.height}
          loading="lazy"
          decoding="async"
          className="h-6 w-auto max-w-none"
        />
      )}
    </h3>
  );
}
