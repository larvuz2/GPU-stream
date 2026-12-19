/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Draws the page's one media viewer, which anything on the page opens (`context.ts`).
 *
 * It is placed once inside `FileLinks` (`FileLink.tsx`) and `MadeWithViews` (`MadeWith.tsx`), both
 * mounted by `Workspace.tsx`, so the viewer signs a file's address afresh where the one the page
 * holds has lapsed, as every other view of a project's file does, and a caller's controls in its
 * bar (the library's pencil) open what they open elsewhere; and once on the cards' gallery page.
 * @module
 */
import { useEffect } from 'react';
import { closeViewer, hostViewer, useOpened } from './context';
import { MediaViewer } from './MediaViewer';

/**
 * Renders the viewer, which shows while something has opened it.
 *
 * @returns The viewer.
 */
export function ViewerHost() {
  const request = useOpened();
  useEffect(() => hostViewer(), []);
  return <MediaViewer items={request?.items ?? null} start={request?.index ?? 0} actions={request?.actions} onClose={closeViewer} />;
}
