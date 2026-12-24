/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a click on the work on the Screen opens: the full view its kind has when it is opened from
 * the conversation.
 *
 * A page opens in its viewer beside the conversation (`ArtifactViewer.tsx`), and a picture, a video,
 * and a PDF in the studio's media viewer (`viewer/`). A sound, a 3D model, a movie, and a game have
 * no viewer of their own, so the Screen itself grows to the center for them (focus mode).
 * @module
 */
import { openViewer } from './viewer/context';
import { viewerItem } from './viewer/items';
import type { Work } from './work';

/** The ways the work can be opened, each the workspace's own. */
interface Openers {
  /** Opens a page in its viewer, by its name. */
  onOpenPage: (name: string) => void;
  /** Enters focus mode. */
  onFocus: () => void;
}

/**
 * Whether a piece's full view is the Screen itself, grown to the center.
 *
 * @param work The work.
 * @returns Whether focus mode is what opens it.
 */
export function opensOnScreen(work: Work): boolean {
  return work.kind !== 'page' && (work.kind !== 'file' || viewerItem(work.media, work.name) === null);
}

/**
 * Opens a piece of work in its full view.
 *
 * @param work The work.
 * @param openers The workspace's ways to open it.
 */
export function openWork(work: Work, { onOpenPage, onFocus }: Openers): void {
  if (work.kind === 'page') {
    onOpenPage(work.version.artifact.name);
    return;
  }
  const item = work.kind === 'file' ? viewerItem(work.media, work.name) : null;
  if (item === null) {
    onFocus();
  } else {
    openViewer({ items: [item] });
  }
}
