/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The landing page's pictures and videos: every file the page shows, with the size it was made at.
 *
 * The files live under `public/` and are delivered apart from the code, so each is named once here
 * with its proportions, which every `<img>` carries as `width` and `height` so that nothing moves
 * as it loads. A picture that fails is taken out of the page (`Picture.tsx`), so a file that has not
 * arrived leaves its frame's gradient instead of a broken image.
 * @module
 */

/** A picture file and the size it was made at. */
export interface PictureFile {
  /** The address it is served from. */
  src: string;
  /** Its width in pixels. */
  width: number;
  /** Its height in pixels. */
  height: number;
  /** The same picture at more than one width, as an `<img>`'s `srcset`, where smaller copies exist. */
  srcSet?: string;
}

/**
 * A picture of the landing page's own folder.
 *
 * @param name The file's stem under `public/media/landing`.
 * @param width Its width in pixels.
 * @param height Its height in pixels.
 * @returns The file.
 */
function landing(name: string, width: number, height: number): PictureFile {
  return { src: `/media/landing/${name}.webp`, width, height };
}

/** Panoramas shared by the hero and its scene switcher. */
export const WORLDS = {
  frontier: landing('world-frontier', 1837, 856),
  islands: landing('world-islands', 1836, 856),
  reef: landing('world-reef', 1836, 856),
};

/** The width of the smaller copy each art-style portrait has beside its full size. */
const ART_SMALL_WIDTH = 480;

/**
 * The `srcset` of an art-style portrait: its 480-wide copy (`<stem>-480.webp`, made from the full
 * file, the pixel art by whole art pixels so that it stays crisp) and its full 1200-wide file, so
 * a portrait shown a few hundred pixels wide never loads the full one.
 *
 * @param name The portrait's stem under `public/media/landing`.
 * @returns The `srcset`.
 */
export function artSrcSet(name: string): string {
  return `/media/landing/${name}-${String(ART_SMALL_WIDTH)}.webp ${String(ART_SMALL_WIDTH)}w, /media/landing/${name}.webp 1200w`;
}

/**
 * An art-style portrait, 4:5, with its smaller copy.
 *
 * @param name The portrait's stem under `public/media/landing`.
 * @returns The file.
 */
function art(name: string): PictureFile {
  return { ...landing(name, 1200, 1500), srcSet: artSrcSet(name) };
}

/**
 * A screenshot with its two smaller copies, `<stem>-480.webp` for the panels around the prompt box and
 * `<stem>-1200.webp` for a phone's full width, each made from the full file with
 * `ffmpeg -i <stem>.webp -vf scale=<width>:-2:flags=lanczos -quality 80 -compression_level 6`.
 *
 * @param name The file's stem under `public/media/landing`.
 * @param width The full file's width in pixels.
 * @param height The full file's height in pixels.
 * @returns The file.
 */
function shot(name: string, width: number, height: number): PictureFile & { srcSet: string } {
  const file = landing(name, width, height);
  const copies = [480, 1200].map((small) => `/media/landing/${name}-${String(small)}.webp ${String(small)}w`);
  return { ...file, srcSet: [...copies, `${file.src} ${String(width)}w`].join(', ') };
}

/** The real screenshots of the product and of the studios running on a Moody machine. */
export const SHOTS = {
  studio: shot('shot-studio', 2880, 1800),
  chat: shot('shot-chat', 1530, 1800),
  library: shot('shot-library', 2880, 1800),
  filmcraft: shot('shot-filmcraft', 2880, 1800),
  audio: shot('shot-audio', 1920, 1050),
  blender: landing('shot-blender', 1280, 720),
  unreal: landing('shot-unreal', 1080, 608),
} as const satisfies Record<string, PictureFile>;

/** The wide film stills, 16:9. */
export const WIDES = {
  cinematic: landing('wide-cinematic', 1920, 1080),
  toon3d: landing('wide-toon3d', 1920, 1080),
  anime: landing('wide-anime', 1920, 1080),
} as const satisfies Record<string, PictureFile>;

/** One picture of the art-styles gallery: the style's name and its portrait, 4:5. */
export interface ArtStyle {
  /** The style, as a visitor would name it. */
  name: string;
  /** What the picture shows, for its `alt`. */
  alt: string;
  /** The portrait. */
  picture: PictureFile;
}

/** The art styles, in the gallery's reading order. */
export const ART_STYLES: readonly ArtStyle[] = [
  { name: 'Anime', alt: 'A scene drawn in an anime style', picture: art('art-anime') },
  { name: 'Photoreal', alt: 'A scene that looks like a photograph', picture: art('art-photoreal') },
  { name: 'Cinematic', alt: 'A scene lit like a film still', picture: art('art-cinematic') },
  { name: '3D cartoon', alt: 'A scene in a 3D family-animation look', picture: art('art-toon3d') },
  { name: 'Clay', alt: 'A scene made of modeling clay', picture: art('art-clay') },
  { name: 'Watercolor', alt: 'A scene painted in watercolor', picture: art('art-watercolor') },
  { name: 'Pixel art', alt: 'A scene drawn in pixel art', picture: art('art-pixel') },
  { name: 'Film noir', alt: 'A black-and-white scene in a film noir look', picture: art('art-noir') },
];

/** Art the site already carries, used where the landing folder has no screenshot of its own. */
export const ENGINE_ART = {
  blender: { src: '/media/engine-blender.webp', width: 1280, height: 720 },
  unreal: { src: '/media/app-unreal.webp', width: 1200, height: 800 },
  filmcraft: { src: '/media/engine-filmcraft.webp', width: 1200, height: 675 },
  images: { src: '/media/engine-photocraft.webp', width: 1280, height: 720 },
  video: { src: '/media/engine-hyperframes.webp', width: 1280, height: 720 },
  object: { src: '/media/discipline-animation.webp', width: 1200, height: 800 },
  games: { src: '/media/discipline-games.webp', width: 1200, height: 800 },
  music: { src: '/media/discipline-music.webp', width: 1200, height: 800 },
} as const satisfies Record<string, PictureFile>;

/**
 * The folder under `public/media` that holds an example film, named for the skill that made it:
 * `motion` for the narrated motion styles, `minifilm` for the photoreal mini film, and
 * `animated-short` for the generated animated short.
 */
export type FilmFolder = 'motion' | 'minifilm' | 'animated-short';

/** A short film of the video section: its file, its poster, and what it is. */
export interface ExampleFilm {
  /** The file's stem under its folder. */
  id: string;
  /** The folder its file and poster are in. */
  folder: FilmFolder;
  /** What it is, in a few words. */
  title: string;
  /** Its look, in a word or two. */
  look: string;
}

/** The example films, each 720 by 1280 with sound. */
export const FILMS: readonly ExampleFilm[] = [
  { id: 'the-brass-token', folder: 'minifilm', title: 'The brass token', look: 'Photoreal' },
  { id: 'xray-shark', folder: 'animated-short', title: 'A shark, inside and out', look: '3D x-ray' },
  { id: 'theater-cat-mayor', folder: 'motion', title: 'The cat who was mayor', look: 'Paper theater' },
  { id: 'board-mary-celeste', folder: 'motion', title: 'The ship found empty', look: 'Mystery board' },
  { id: 'shadow-hachiko', folder: 'motion', title: 'The dog who waited', look: 'Shadow play' },
  { id: 'map-around-the-world', folder: 'motion', title: 'The first trip around the world', look: 'Old map' },
  { id: 'sketch-blue-sky', folder: 'motion', title: 'Why is the sky blue?', look: 'Hand drawn' },
  { id: 'chart-deadliest-animal', folder: 'motion', title: 'The deadliest animal', look: 'Moving chart' },
  { id: 'words-half-of-you', folder: 'motion', title: "Half of you isn't you", look: 'Bold type' },
];

/** The size every example film was made at. */
export const FILM_SIZE = { width: 720, height: 1280 } as const;

/**
 * The address of an example film.
 *
 * @param film The film.
 * @returns Its video file.
 */
export function filmSource(film: ExampleFilm): string {
  return `/media/${film.folder}/${film.id}.mp4`;
}

/**
 * The address of an example film's poster.
 *
 * @param film The film.
 * @returns Its still.
 */
export function filmPoster(film: ExampleFilm): string {
  return `/media/${film.folder}/${film.id}-poster.webp`;
}

/** The marks of the models the agent runs on, each drawn in one color by its shape alone. */
export const MODEL_MARKS = [
  { name: 'Claude', src: '/logos/claude.svg' },
  { name: 'Gemini', src: '/logos/gemini.svg' },
  { name: 'ChatGPT', src: '/logos/chatgpt.svg' },
] as const;
