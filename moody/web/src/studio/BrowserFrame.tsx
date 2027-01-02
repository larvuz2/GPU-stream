/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The frame of an engine that runs in the person's own tab: the app itself, where an engine in
 * the cloud has its stream.
 *
 * The frame holds the site's own page for the app (`engines/<id>/index.html`), which loads the
 * program and draws it; this component only draws the frame and hands it to the engine
 * (`browserEngine.ts`), which gives the app the project's files and carries out what the agent
 * asks of it. While the program loads and the project's files go in, a line over the frame says
 * so; while the engine closes, a line says that the project is being saved. The app takes neither the
 * pointer nor the keyboard then (`inert`): what it was given before its project is there, or after it
 * was last saved, would be lost. In the column, a layer over the frame turns a click into focus mode, as it does for a
 * stream: an editor is not worked in at the column's width.
 *
 * The frame is drawn for as long as the engine is open, whatever else has the screen, and is only
 * hidden while it does not: taking the frame away would end the program and lose what it holds,
 * where a stream taken away only connects again.
 * @module
 */
import { useCallback, type ReactNode } from 'react';
import { enginePage } from '../lib/engineHost';
import type { LocalEngine } from './useBrowserEngine';

/** Props of {@link BrowserFrame}. */
interface BrowserFrameProps {
  /** The engine. */
  local: LocalEngine;
  /** Whether the frame is the one on screen; one that is not stays loaded beneath, hidden. */
  shown: boolean;
  /** Drawn over the frame while it does not take input: the layer that turns a click into focus mode. */
  children?: ReactNode;
}

/**
 * Renders the frame.
 *
 * @param props The component's props.
 * @returns The frame, with what covers it.
 */
export function BrowserFrame({ local, shown, children }: BrowserFrameProps) {
  const { engine, snapshot } = local;
  const attach = useCallback(
    (frame: HTMLIFrameElement | null): void => {
      engine.attach(frame);
    },
    [engine],
  );
  const covered =
    snapshot.phase === 'loading' ? `Starting ${engine.app.name} in this tab…` : snapshot.closing === 'saving' ? 'Saving to the project before it closes…' : null;
  return (
    <div className="stream-picture" data-shown={shown}>
      <iframe
        ref={attach}
        inert={covered !== null}
        src={enginePage(engine.app.id, engine.app.browser)}
        title={`${engine.app.name}, running in this tab`}
        allow="autoplay; fullscreen; clipboard-read; clipboard-write"
        allowFullScreen
      />
      {covered !== null ? (
        <div className="absolute inset-0 grid place-items-center bg-ink-950/70">
          <p className="flex items-center gap-2 text-xs text-muted" role="status">
            <span className="spinner size-3.5" aria-hidden="true" />
            {covered}
          </p>
        </div>
      ) : null}
      {children}
    </div>
  );
}
