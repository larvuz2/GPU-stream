/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the media viewer opens: a picture, a video, or a PDF, as one shape whatever drew it.
 *
 * Files reach the page in two shapes, a library or tool file (`Media`) and a card's file
 * (`UiMedia`), and both carry the file itself (`url`) and, where the control plane made one, its
 * small picture (`thumb_url`). The viewer always shows the file itself, never the small picture,
 * which it only draws while the file loads and as a video's poster; a surface that shows the small
 * picture still opens the viewer on the file. A sound has no picture to enlarge and any other
 * document no page the browser draws, so neither becomes an item, and what draws them keeps its
 * own player or link.
 * @module
 */
import { MEDIA_KINDS, type Media, type UiMedia } from '../../lib/api';

/** One file the viewer can show. */
export interface ViewerItem {
  /** How it is shown. */
  kind: 'image' | 'video' | 'pdf';
  /** The file itself, at full size. */
  url: string;
  /** Its small picture, where one was made: drawn while the file loads, and a video's poster. */
  thumb?: string;
  /** Its name, the viewer's title. */
  name: string;
  /** What follows the name, such as the picture's size. */
  detail?: string;
  /** The file as Download and "Open in new tab" hand it over. */
  media: Media;
}

/**
 * Says whether a file is a PDF, by its name or else the path of its address.
 *
 * @param media The file.
 * @returns Whether it is.
 */
export function isPdf(media: Pick<Media, 'url' | 'name'>): boolean {
  if (media.name !== undefined && /\.pdf$/i.test(media.name)) {
    return true;
  }
  try {
    return /\.pdf$/i.test(new URL(media.url, 'https://moody.invalid/').pathname);
  } catch {
    return false;
  }
}

/**
 * The item a file opens as in the viewer.
 *
 * @param media The file, as a library, a tool, or a card holds it.
 * @param name A name where the file carries none, such as its asset's.
 * @param detail What follows the name, such as the picture's size.
 * @returns The item, or `null` for a file the viewer does not show: a sound, a document that is no PDF.
 */
export function viewerItem(media: Media | UiMedia, name?: string, detail?: string): ViewerItem | null {
  const kind = media.kind === 'image' || media.kind === 'video' ? media.kind : isPdf(media) ? 'pdf' : null;
  if (kind === null) {
    return null;
  }
  const shown = media.name ?? name ?? kind;
  const held: Media = { kind: MEDIA_KINDS.find((one) => one === media.kind) ?? 'file', url: media.url, name: shown };
  return { kind, url: media.url, thumb: media.thumb_url, name: shown, detail, media: held };
}

/**
 * The items a list of files opens as, for a viewer that moves through them.
 *
 * @param list The files.
 * @param name A name for a file that carries none.
 * @returns The items, leaving out what the viewer does not show.
 */
export function viewerItems(list: readonly (Media | UiMedia)[], name?: string): ViewerItem[] {
  return list.flatMap((media) => viewerItem(media, name) ?? []);
}

/**
 * Where a file is among the items a list opens as.
 *
 * @param list The files.
 * @param media The file.
 * @returns Its place among {@link viewerItems}, or `0` where it is not among them.
 */
export function viewerIndex(list: readonly (Media | UiMedia)[], media: Media | UiMedia): number {
  const at = viewerItems(list).findIndex((item) => item.url === media.url);
  return Math.max(0, at);
}
