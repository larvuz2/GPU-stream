/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the Screen knows of an Unreal project beyond its engines: the pictures its Game view shows,
 * and the hand-over that opens or closes the Unreal Editor.
 *
 * An Unreal engine on a machine without a GPU builds the game with no editor picture
 * (`Session.picture` `board`), so the person sees the work through the agent's previews instead: the
 * open level from above and each asset rendered on its own, which the agent posts as ordinary
 * `preview` events marked `board`. {@link boardPictures} reads the newest of them from the project's
 * log, so the Game view needs no read of the machine and shows the same pictures after a reload.
 *
 * Opening the Unreal Editor hands the project from that machine to one with a GPU, and closing it
 * hands it back: the work is saved, the machine stopped, the other started, and the project opened
 * there, one machine at a time (`UnrealHandover`). Where it stands arrives three ways: the answer
 * to the person's own request, the `unreal_handover` events the control plane writes at each step,
 * and the project's row as it was last read. {@link useHandover} keeps the newest of them by when
 * the hand-over started, and among the same hand-over the one furthest along, so a step that has
 * arrived is never shown going back.
 * @module
 */
import { useCallback, useMemo, useState } from 'react';
import {
  HANDOVER_STATES,
  type Project,
  type Session,
  type StudioEvent,
  type UnrealEditorAnswer,
  type UnrealHandover,
} from '../lib/api';
import { findTier } from '../lib/catalog';

/** One picture of the Game view, taken from a preview the agent showed. */
export interface BoardShot {
  /** The picture's address, signed for the reading of the log that held it. */
  url: string;
  /** A smaller picture of it, where the control plane made one. */
  thumb: string | null;
  /** Its file name. */
  name: string;
  /** What it shows, in the agent's words. */
  caption: string;
  /** When the agent showed it, as an ISO 8601 timestamp. */
  at: string;
}

/** The Game view's pictures. */
export interface BoardPictures {
  /** The newest view of the level from above, or `null` before the agent drew one. */
  overview: BoardShot | null;
  /** The newest picture of each asset, the newest first, at most {@link BOARD_ASSETS}. */
  assets: BoardShot[];
}

/** How many assets the Game view shows at most. */
const BOARD_ASSETS = 8;

/**
 * Reads the Game view's pictures from a project's log: the newest overview, and the newest picture
 * of each asset by its file's name, so an asset drawn again replaces its older picture.
 *
 * @param events The project's events, in order.
 * @returns The pictures.
 */
export function boardPictures(events: readonly StudioEvent[]): BoardPictures {
  let overview: BoardShot | null = null;
  const assets: BoardShot[] = [];
  const seen = new Set<string>();
  for (let index = events.length - 1; index >= 0; index -= 1) {
    const event = events[index];
    if (event?.kind !== 'preview' || event.data.board === undefined) {
      continue;
    }
    for (const item of event.data.items) {
      if (item.kind !== 'image') {
        continue;
      }
      const shot: BoardShot = {
        url: item.url,
        thumb: item.thumb_url ?? null,
        name: item.name,
        caption: event.data.caption,
        at: event.created_at,
      };
      if (event.data.board === 'overview') {
        overview ??= shot;
      } else if (!seen.has(item.name) && assets.length < BOARD_ASSETS) {
        seen.add(item.name);
        assets.push(shot);
      }
    }
    if (overview !== null && assets.length >= BOARD_ASSETS) {
      break;
    }
  }
  return { overview, assets };
}

/**
 * Whether a hand-over is still under way.
 *
 * @param handover The hand-over, or `null`.
 * @returns `true` until it is done or failed.
 */
export function handoverUnderway(handover: UnrealHandover | null): handover is UnrealHandover {
  return handover !== null && handover.state !== 'done' && handover.state !== 'failed';
}

/**
 * Picks the newer of two readings of the project's hand-over: the one that started later, and of
 * the same hand-over the one further along.
 *
 * @param a One reading, or `null`.
 * @param b Another, or `null`.
 * @returns The newer, or `null` where both are.
 */
function newer(a: UnrealHandover | null, b: UnrealHandover | null): UnrealHandover | null {
  if (a === null || b === null) {
    return a ?? b;
  }
  const started = Date.parse(a.started) - Date.parse(b.started);
  if (started !== 0) {
    return started > 0 ? a : b;
  }
  return HANDOVER_STATES.indexOf(a.state) >= HANDOVER_STATES.indexOf(b.state) ? a : b;
}

/** One step of a hand-over, as the Screen lists it. */
export interface HandoverStep {
  /** The state it is. */
  state: (typeof HANDOVER_STATES)[number];
  /** What happens in it, as the person reads it. */
  label: string;
}

/**
 * The steps of a hand-over, in the person's words, in order.
 *
 * @param handover The hand-over.
 * @param from The engine it leaves, where the page still lists it.
 * @returns The four steps before it is done.
 */
export function handoverSteps(handover: UnrealHandover, from: Session | undefined): HandoverStep[] {
  const target = findTier(handover.tier)?.name ?? handover.tier;
  const left = from === undefined ? undefined : findTier(from.tier)?.name;
  return handover.to === 'stream'
    ? [
        { state: 'saving', label: 'Saving your work' },
        { state: 'stopping', label: left === undefined ? 'Stopping this machine' : `Stopping ${left}` },
        { state: 'starting', label: `Starting ${target}` },
        { state: 'opening', label: 'Opening the Unreal Editor' },
      ]
    : [
        { state: 'saving', label: 'Saving your work' },
        { state: 'stopping', label: 'Closing the Unreal Editor' },
        { state: 'starting', label: `Starting ${target}` },
        { state: 'opening', label: 'Opening your game' },
      ];
}

/**
 * Words a failed hand-over, for the line under the Screen's header.
 *
 * @param handover The hand-over.
 * @returns The sentence.
 */
export function handoverFailure(handover: UnrealHandover): string {
  const what = handover.to === 'stream' ? 'The Unreal Editor did not open.' : 'The Unreal Editor did not close.';
  return `${what} ${handover.error ?? 'Your work is saved; try again in a minute.'}`;
}

/** What the Screen holds of the project's hand-over, and how it starts one. */
export interface Handover {
  /** The newest hand-over, under way or ended, or `null` for none. */
  current: UnrealHandover | null;
  /**
   * Opens the Unreal Editor on a tier with a GPU.
   *
   * @throws What the control plane refused it with.
   */
  open: (tier: string) => Promise<void>;
  /**
   * Closes the Unreal Editor, going back to the default machine.
   *
   * @throws What the control plane refused it with.
   */
  close: () => Promise<void>;
}

/** The control plane's calls of the hand-over, for the open project. */
export interface HandoverCalls {
  /** Opens the Unreal Editor on the tier named. */
  open: (tier: string) => Promise<UnrealEditorAnswer>;
  /** Closes it. */
  close: () => Promise<UnrealEditorAnswer>;
}

/**
 * Follows the project's hand-over, and starts one.
 *
 * @param events The project's events, in order.
 * @param project The project, as last read.
 * @param calls The control plane's calls for it.
 * @returns The newest hand-over and the calls that start one.
 */
export function useHandover(events: readonly StudioEvent[], project: Project, calls: HandoverCalls): Handover {
  const [asked, setAsked] = useState<UnrealHandover | null>(null);
  const logged = useMemo(() => {
    const last = events.findLast((event) => event.kind === 'unreal_handover');
    return last?.kind === 'unreal_handover' ? last.data : null;
  }, [events]);
  const current = newer(newer(logged, project.unreal_handover ?? null), asked);
  const open = useCallback(
    async (tier: string): Promise<void> => {
      setAsked((await calls.open(tier)).handover);
    },
    [calls],
  );
  const close = useCallback(async (): Promise<void> => {
    setAsked((await calls.close()).handover);
  }, [calls]);
  return { current, open, close };
}
