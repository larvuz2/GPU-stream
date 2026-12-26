/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A project's Three.js game, as the workspace holds it.
 *
 * A project whose kind names a game app (`projectGame` in `lib/catalog.ts`) has its game from the
 * start (`gameEngine.ts`). This hook makes it for the project on screen, once its kind names one,
 * hands it the project's events as they arrive, lets it go when the page leaves the project, and
 * returns it together with what the page shows of it now. A project that made a browser game and
 * then became a cloud kind keeps that game too (`former`), so there is something to play until the
 * new one has something to show.
 * @module
 */
import { useEffect, useMemo, useReducer } from 'react';
import type { ControlPlane, Project, Session, StudioEvent } from '../lib/api';
import { findApp, formerGame, projectGame } from '../lib/catalog';
import { GameEngine, type GameSnapshot } from './gameEngine';

/** A project's game with what the page shows of it now. */
export interface GameView {
  /** The game. */
  engine: GameEngine;
  /** What the page shows of it. */
  snapshot: GameSnapshot;
  /** The game as one of the project's engines. */
  session: Session;
  /** Whether it is the browser game of a project that has since become a cloud kind. */
  former: boolean;
}

/**
 * Holds a project's game.
 *
 * @param project The project.
 * @param client The control plane, or `null` while there is none to talk to.
 * @param events The project's log as the page holds it, in order.
 * @returns The game, or `null` for a project that has and had none, or with no control plane.
 */
export function useGameEngine(
  project: Project,
  client: ControlPlane | null,
  events: readonly StudioEvent[],
): GameView | null {
  // By the app's identifier, so the game lives as long as the kind names the same one.
  const own = projectGame(project)?.id;
  const made = own === undefined && events.some((event) => event.kind === 'game') ? formerGame(project)?.id : undefined;
  const appId = own ?? made ?? null;
  const engine = useMemo(() => {
    const app = appId === null ? undefined : findApp(appId);
    return client === null || app === undefined ? null : new GameEngine(app, project.id, client);
  }, [client, project.id, appId]);
  const [, changed] = useReducer((count: number) => count + 1, 0);
  useEffect(() => {
    if (engine === null) {
      return;
    }
    const stop = engine.subscribe(changed);
    engine.connect();
    return () => {
      stop();
      engine.dispose();
    };
  }, [engine]);
  useEffect(() => {
    engine?.takeEvents(events);
  }, [engine, events]);
  return engine === null ? null : { engine, snapshot: engine.snapshot(), session: engine.session(), former: own === undefined };
}
