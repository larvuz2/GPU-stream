/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What an app in the tab asks of the project's library (`lib/engineHost.ts`): the files it may
 * choose from, the one it brings in, and the finished sound it delivers to go under a film.
 *
 * An entry is brought in by its newest file, as `engine_import` brings one, so the project's
 * manifest and the control plane mean the same file by it. A delivered sound is kept in the
 * library's Music section under a title that names its film; delivering for the same film again
 * adds a newer file to that entry, so its tag stays the one the conversation knows.
 * @module
 */
import { ApiError, type Asset, type ControlPlane } from '../lib/api';
import type { Choice } from '../lib/engineHost';

/** The library section a delivered sound goes in. */
export const MUSIC_SECTION = 'Music';
/** The tag a delivered sound gets, numbered where it is taken. */
const SCORE_TAG = 'score';
/** How many numbered tags are tried. */
const TAG_TRIES = 40;

/** A library file as an app imports it, with the entry it is of. */
export interface LibraryFile {
  /** The entry. */
  asset: Asset;
  /** What the app is told it is: its tag, or the entry's identifier. */
  tag: string;
  /** The file's name. */
  name: string;
  /** Where it is served. */
  url: string;
}

/**
 * The media a saved project still needs, of those kept for its app.
 *
 * @param media What is kept, each by its name in the app.
 * @param uses The names the app said its saved project uses, or `null` for an app that does not say.
 * @returns Those to go on keeping: all of them where the app does not say.
 */
export function stillUsed<T extends { name: string }>(media: T[], uses: readonly string[] | null): T[] {
  return uses === null ? media : media.filter((one) => uses.includes(one.name));
}

/**
 * Sorts an app's media by what its saved project uses now. What it used earlier is still in the app, where
 * a person or the agent may use it again, so it is held on to while the app is open.
 *
 * @param media What is kept, each by its name in the app.
 * @param left What was kept before and is no longer.
 * @param uses The names the app said its saved project uses, or `null` for an app that does not say.
 * @returns What to keep now, with what was left and is used again, and what is left.
 */
export function sortedByUse<T extends { name: string }>(media: T[], left: readonly T[], uses: readonly string[] | null): { media: T[]; left: T[] } {
  const earlier = left.filter((one) => !media.some(({ name }) => name === one.name));
  const again = uses === null ? [] : earlier.filter((one) => uses.includes(one.name));
  const used = stillUsed(media, uses);
  return {
    media: again.length === 0 ? used : [...used, ...again],
    left: [...earlier.filter((one) => !again.includes(one)), ...media.filter((one) => !used.includes(one))],
  };
}

/** A name without its ending. */
function stem(name: string): string {
  return name.replace(/\.[^.]*$/, '') || name;
}

/**
 * The newest file of an entry, as an app imports it.
 *
 * @param asset The entry.
 * @returns It, or `null` for an entry with no file.
 */
export function libraryFile(asset: Asset): LibraryFile | null {
  const media = asset.media[0];
  if (media === undefined) {
    return null;
  }
  const ending = /\.[a-z0-9]{2,5}(?=$|\?)/i.exec(media.url)?.[0] ?? (media.kind === 'video' ? '.mp4' : '');
  return { asset, tag: asset.tag ?? asset.id, name: media.name ?? `${asset.name}${ending}`, url: media.url };
}

/**
 * The entries an app may bring in: those whose newest file is of one of the kinds, newest first.
 *
 * @param assets The library's entries.
 * @param kinds The kinds of media asked for.
 * @returns The choices.
 */
export function choicesOf(assets: readonly Asset[], kinds: readonly string[]): Choice[] {
  return [...assets]
    .sort((one, other) => other.updated_at.localeCompare(one.updated_at))
    .flatMap((asset) => {
      const media = asset.media[0];
      const file = libraryFile(asset);
      return media === undefined || file === null || !kinds.includes(media.kind)
        ? []
        : [{ tag: file.tag, title: asset.name, kind: media.kind, picture: media.thumb_url ?? asset.thumbnail_url, url: file.url }];
    });
}

/**
 * The entry a tag, or an identifier, names.
 *
 * @param assets The entries.
 * @param tag What names it.
 * @returns The entry, or `null`.
 */
export function assetNamed(assets: readonly Asset[], tag: string): Asset | null {
  return assets.find((asset) => asset.tag === tag || asset.id === tag) ?? null;
}

/**
 * Keeps a finished sound in the library.
 *
 * @param client The control plane.
 * @param projectId The project.
 * @param assets The library's entries as they are.
 * @param sound The sound, as a WAV.
 * @param film The film it is for, or `null`.
 * @returns The entry it is the newest file of.
 * @throws ApiError where the library does not take it.
 */
export async function keepScore(
  client: Pick<ControlPlane, 'createAsset' | 'uploadMedia'>,
  projectId: string,
  assets: readonly Asset[],
  sound: Blob,
  film: Asset | null,
): Promise<Asset> {
  const title = film === null ? 'Score' : `Score for ${stem(film.name)}`;
  const file = new File([sound], `${title.replace(/[^\p{L}\p{N} ._-]+/gu, ' ').trim() || 'Score'}.wav`, { type: 'audio/wav' });
  const there = assets.find((asset) => asset.section === MUSIC_SECTION && asset.name === title);
  if (there !== undefined) {
    return client.uploadMedia(projectId, there.id, file);
  }
  const taken = new Set(assets.map((asset) => asset.tag));
  let made: Asset | null = null;
  for (let number = 1; made === null; number += 1) {
    const tag = number === 1 ? SCORE_TAG : `${SCORE_TAG}-${number}`;
    if (taken.has(`@${tag}`) && number < TAG_TRIES) {
      continue;
    }
    try {
      made = await client.createAsset(projectId, { section: MUSIC_SECTION, name: title, tag });
    } catch (failure) {
      // Another entry took the tag meanwhile.
      if (!(failure instanceof ApiError && failure.status === 409 && number < TAG_TRIES)) {
        throw failure;
      }
    }
  }
  return client.uploadMedia(projectId, made.id, file);
}

/**
 * The person's request to have a delivered sound laid under its film.
 *
 * @param score The sound's entry.
 * @param film The film's entry.
 * @returns The message, in the person's voice.
 */
export function layMessage(score: Asset, film: Asset): string {
  return `Lay the music ${score.tag ?? score.name} under ${film.tag ?? film.name}, keep the film’s own sound, and show me the result.`;
}
