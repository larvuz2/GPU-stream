/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a track hands over: every file its card carries, by a name a person knows it by.
 *
 * A file is listed as what it is and what kind of file it is, `Mix, WAV` or `Notes, MIDI`, and saved
 * under the piece's title, `Low Tide - Mix.wav`, so that the files of one piece stand together
 * among a person's downloads. What it is comes from the card where the card says it, and from the
 * file's ending otherwise: a sound that is not a part is the mix in another format.
 * @module
 */
import { fileAddress, type Media } from '../../../lib/api';
import { endingOf, savedName } from '../savedName';
import type { UiMedia } from '../tree';

/** One file to take away. */
export interface TakeFile {
  /** What the person reads: what it is, and what kind of file. */
  label: string;
  /** The file, under the name it is saved as. */
  media: Media;
}

/** A file and what the card calls it. */
export interface NamedFile {
  /** The card's word for it, or `null` where it has none. */
  name: string | null;
  /** The file. */
  file: UiMedia;
}

/** What the files that are not a mix are, by their ending. */
const CALLED: Readonly<Record<string, string>> = {
  mid: 'Notes',
  midi: 'Notes',
  scraft: 'Project',
  zip: 'All files',
  pdf: 'Score',
  musicxml: 'Score',
  mxl: 'Score',
};

/** The endings whose capitals are not what a person calls the format. */
const FORMATS: Readonly<Record<string, string>> = {
  mid: 'MIDI',
  scraft: 'SoundCraft',
  musicxml: 'MusicXML',
  mxl: 'MusicXML',
  aif: 'AIFF',
};

/**
 * Names a file by what it is and what kind of file it is.
 *
 * @param name What it is.
 * @param ending Its ending.
 * @returns The two together, such as `Piano, WAV`; the name alone where it says the format already.
 */
function labelOf(name: string, ending: string): string {
  const format = FORMATS[ending] ?? ending.toUpperCase();
  return format === '' || new RegExp(`\\b${format}\\W*$`, 'i').test(name) ? name : `${name}, ${format}`;
}

/**
 * Writes the short name a card knows a file by as words.
 *
 * @param name The name, such as `club-mix`.
 * @returns The words, such as `Club mix`.
 */
function wordsOf(name: string): string {
  const words = name.replace(/[-_]+/g, ' ').trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/**
 * Lists the files a track hands over: the mix in every format it comes in, the parts, and the rest.
 *
 * @param title The piece's title.
 * @param mix The mix that plays.
 * @param stems The parts.
 * @param files What else the card carries.
 * @returns Each file once, however many places of the card name it.
 */
export function takeAway(title: string, mix: UiMedia, stems: readonly NamedFile[], files: readonly NamedFile[]): TakeFile[] {
  const isSound = ({ file }: NamedFile): boolean => file.kind === 'audio' || /^(wav|mp3|m4a|flac|ogg|aiff?)$/.test(endingOf(file.url));
  const listed: NamedFile[] = [
    { name: 'Mix', file: mix },
    ...files.filter(isSound).map(({ name, file }) => ({ name: name ?? 'Mix', file })),
    ...stems,
    ...files.filter((one) => !isSound(one)),
  ];
  const seen = new Set<string>();
  const labels = new Set<string>();
  return listed.flatMap(({ name, file }) => {
    const address = fileAddress(file.url);
    if (seen.has(address)) {
      return [];
    }
    seen.add(address);
    const ending = endingOf(file.url);
    const words = name ?? CALLED[ending] ?? wordsOf(file.name);
    // Two files of one label are told apart by the names the card knows them by.
    const told = labels.has(labelOf(words, ending)) ? wordsOf(file.name) : words;
    const label = labelOf(told, ending);
    labels.add(label);
    return [{ label, media: { kind: 'file' as const, url: file.url, name: savedName(`${title} - ${told}`, file.url) } }];
  });
}

/**
 * Whether the card already carries a file that holds all the others.
 *
 * @param files What the track hands over.
 * @returns `true` where the agent made a zip and calls it all the files.
 */
export function carriesAll(files: readonly TakeFile[]): boolean {
  return files.some((file) => file.label.startsWith(CALLED.zip ?? ''));
}
