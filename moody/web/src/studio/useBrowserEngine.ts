/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The engines of a project that run in the person's own tab, as the workspace holds them.
 *
 * Every app of the catalog with a build for the browser has one such engine in a project,
 * closed until the person or the agent opens it (`browserEngine.ts`). This hook makes them for
 * the project on screen, lets them go when the page leaves it, and gives each with what the page
 * shows of it now, among which the session it is to everything that lists the project's engines.
 * @module
 */
import { useEffect, useMemo, useReducer } from 'react';
import type { ControlPlane, Project, Session } from '../lib/api';
import { catalog } from '../lib/catalog';
import { browserApps } from '../lib/engineHost';
import { BrowserEngine, type BrowserApp, type EngineSnapshot } from './browserEngine';

/** An engine in the tab with what the page shows of it now. */
export interface LocalEngine {
  /** The engine. */
  engine: BrowserEngine;
  /** What the page shows of it. */
  snapshot: EngineSnapshot;
  /** The engine as one of the project's engines, or `null` while it is not open. */
  session: Session | null;
}

/**
 * Whether a catalog app has a build for the browser.
 *
 * @param app The app.
 * @returns Whether it does.
 */
function hasBuild(app: (typeof catalog.apps)[number]): app is BrowserApp {
  return app.browser !== undefined;
}

/**
 * Holds a project's engines in the tab.
 *
 * @param project The project.
 * @param client The control plane, or `null` while there is none to talk to.
 * @param takeOver The app whose engine this tab was opened to have, from the tab that had it, or `null`.
 * @returns One entry for each app that can run in the browser; none without a control plane.
 */
export function useBrowserEngines(
  project: Project,
  client: ControlPlane | null,
  takeOver: string | null,
): LocalEngine[] {
  const engines = useMemo(
    () =>
      client === null
        ? []
        : browserApps(catalog.apps)
            .filter(hasBuild)
            .map((app) => new BrowserEngine(app, project.id, client)),
    [client, project.id],
  );
  // A first save is named by the project's name as it is then, not as it was when the engine was made.
  useEffect(() => {
    for (const engine of engines) {
      engine.rename(project.name);
    }
  }, [engines, project.name]);
  const [, changed] = useReducer((count: number) => count + 1, 0);
  useEffect(() => {
    const stops = engines.map((engine) => engine.subscribe(changed));
    for (const engine of engines) {
      engine.connect(engine.app.id === takeOver);
    }
    return () => {
      for (const stop of stops) {
        stop();
      }
      for (const engine of engines) {
        engine.dispose();
      }
    };
  }, [engines, takeOver]);
  return engines.map((engine) => ({ engine, snapshot: engine.snapshot(), session: engine.session() }));
}
