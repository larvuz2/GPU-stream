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

/** The real screenshots of the product and of the studios running on a Moody machine. */
export const SHOTS = {
  studio: landing('shot-studio', 2880, 1800),
  chat: landing('shot-chat', 1530, 1800),
  library: landing('shot-library', 2880, 1800),
  filmcraft: landing('shot-filmcraft', 2880, 1800),
  audio: landing('shot-audio', 1920, 1050),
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

/** A short film of the video section: its file, its poster, and what it is. */
export interface ExampleFilm {
  /** The file's stem under `public/media/motion`. */
  id: string;
  /** What it is, in a few words. */
  title: string;
  /** Its look, in a word or two. */
  look: string;
}

/** The example films, each 720 by 1280 with sound. */
export const FILMS: readonly ExampleFilm[] = [
  { id: 'theater-cat-mayor', title: 'The cat who was mayor', look: 'Paper theater' },
  { id: 'board-mary-celeste', title: 'The ship found empty', look: 'Mystery board' },
  { id: 'shadow-hachiko', title: 'The dog who waited', look: 'Shadow play' },
  { id: 'map-around-the-world', title: 'The first trip around the world', look: 'Old map' },
  { id: 'sketch-blue-sky', title: 'Why is the sky blue?', look: 'Hand drawn' },
  { id: 'chart-deadliest-animal', title: 'The deadliest animal', look: 'Moving chart' },
  { id: 'words-half-of-you', title: "Half of you isn't you", look: 'Bold type' },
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
  return `/media/motion/${film.id}.mp4`;
}

/**
 * The address of an example film's poster.
 *
 * @param film The film.
 * @returns Its still.
 */
export function filmPoster(film: ExampleFilm): string {
  return `/media/motion/${film.id}-poster.webp`;
}

/** The marks of the models the agent runs on, each drawn in one color by its shape alone. */
export const MODEL_MARKS = [
  { name: 'Claude', src: '/logos/claude.svg' },
  { name: 'Gemini', src: '/logos/gemini.svg' },
  { name: 'ChatGPT', src: '/logos/chatgpt.svg' },
] as const;
