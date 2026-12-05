/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The last known screen: what the studio showed of an account when its tab was last hidden or
 * closed, kept in this browser so that a return to a tab the browser discarded, or a new visit,
 * draws it at once while the control plane is read afresh behind it.
 *
 * It holds the account, the control plane's health, the project list, and the agent's offer, and,
 * for the {@link LOGS_KEPT} projects open last, the end of their log and their library where it is
 * small, all as the hooks that load them hold them in memory (`useAccount.ts`, `useProject.ts`),
 * and nothing the screen did not draw. The kept events and libraries carry the signed links the
 * control plane gave for the files they show, so anyone who can read this browser's storage can
 * fetch those files with them until they expire, an hour at most after they were signed. It is
 * one entry under the studio's prefix in `localStorage`, written and read through `hooks.ts`, so
 * storage that is refused or full costs the visit nothing but the head start. This module is the
 * only one that reads or writes it.
 *
 * It is written when the tab is hidden and when the page is left (`visibilitychange`, `pagehide`),
 * the last moments a browser gives a page before it freezes or discards it; never on the events
 * of a turn as they stream. Storage that turns it down for its size gets it again
 * without the log open longest ago, down to none.
 *
 * What is read back is checked by the guards the HTTP client reads the control plane's answers
 * with (`lib/api.ts`), and an entry of another {@link VERSION}, or one that fails a check, is
 * dropped whole. It belongs to one account ({@link Owner}): signing out forgets it and stops this
 * page writing it again ({@link stopKeepingLastKnown}), and it is forgotten unread where the
 * browser holds no session of that account, and as soon as a session turns out to be another
 * account's ({@link forgetLastKnown}, `main.tsx`). The demo neither reads nor writes it.
 * @module
 */
import { useEffect, useRef } from 'react';
import {
  isHealthReport,
  isLibrary,
  isMe,
  isProjectReport,
  parseAgentModels,
  parseEvent,
  toHealth,
  toProject,
  type AgentModels,
  type ControlPlane,
  type Health,
  type Library,
  type Me,
  type Project,
  type StudioEvent,
} from '../lib/api';
import { arrayOf, isNumber, isRecord, isString, nullable } from '../lib/narrow';
import { storedSessionUser } from '../lib/supabase';
import { readPreference, writePreference } from './hooks';
import { keptBy, librariesOf, type KeptLog } from './useProject';

/** The key it is stored under, below the studio's prefix. */
const KEY = 'last-known';

/** The shape of what is stored; an entry of any other is dropped rather than read. */
const VERSION = 1;

/**
 * How many projects' logs are kept: the open one and the two before it, which is where a person
 * returns to. A project further back is read from the control plane as it opens.
 */
const LOGS_KEPT = 3;

/**
 * The most characters of JSON one project's log is kept in. The demo's sessions run from 145
 * characters an event (a long session of short steps) to 260 (one of messages and cards), so the
 * newest 200 events take 16 000 to 30 000 and this holds some 400 to 700: several turns, the
 * screen a person comes back to and the scrolling above it. A longer log keeps its newest events
 * and fills in the rest from the control plane as any open does. With {@link LOGS_KEPT} logs and a
 * library each, the whole entry stays under half a million characters, a tenth of what browsers
 * allow a site's storage, which the sign-in's session and the studio's preferences share; and
 * writing it as a tab is hidden, the moment a browser gives a page least time, stays a matter of
 * milliseconds.
 */
const LOG_CHARS = 100_000;

/**
 * The most characters of JSON a project's library is kept in. A library is read afresh as the
 * project opens, so keeping it saves only the wait for that read: worth it for a library of up to
 * some 80 entries (the demo's run to about 460 characters each), not for one that would crowd out
 * the logs.
 */
const LIBRARY_CHARS = 40_000;

/** Whether this page may still write it: not once the person signed out. */
let keeping = true;

/** The account the last known screen belongs to. */
export interface Owner {
  /** The account's identifier, as the sign-in's session names it. */
  id: string;
  /** The account's email address, which the studio shows. */
  email: string;
}

/** What the studio shows of the account, as its hooks hold it. */
export interface Shown {
  /** The account, or `null` where it has not loaded. */
  me: Me | null;
  /** The control plane's health, or `null` where it has not answered. */
  health: Health | null;
  /** The projects, most recently updated first. */
  projects: Project[];
  /** The loops and models the agent can run on, or `null` where they have not loaded. */
  offer: AgentModels | null;
}

/** One project's kept log, and its library where it was small enough to keep. */
interface KeptProject {
  /** The project's identifier. */
  project: string;
  /** The end of its log. */
  log: KeptLog;
  /** Its library, or `null` where none was kept. */
  library: Library | null;
}

/** The last known screen, as it is read back. */
export interface LastKnown extends Shown {
  /** The account it belongs to. */
  owner: Owner;
  /** The kept logs, the project open last first. */
  logs: KeptProject[];
}

/** What the studio keeps the last known screen for: whose it is, and what it starts from. */
export interface Keeping {
  /** The account whose screen is kept. */
  owner: Owner;
  /** The screen the last visit left, which the studio starts from, or `null` for none. */
  restored: LastKnown | null;
}

/**
 * Reads one kept log back.
 *
 * @param value The log as stored.
 * @returns The log, or `null` where it, or any of its events, is not of the shape written.
 */
function readKept(value: unknown): KeptProject | null {
  if (
    !isRecord(value) ||
    !isString(value.project) ||
    !isNumber(value.cursor) ||
    !nullable(isNumber)(value.before) ||
    !Array.isArray(value.events) ||
    !nullable(isLibrary)(value.library)
  ) {
    return null;
  }
  const events: StudioEvent[] = [];
  for (const raw of value.events) {
    const event = parseEvent(raw);
    if (event === null) {
      return null;
    }
    events.push(event);
  }
  return {
    project: value.project,
    log: { events, cursor: value.cursor, before: value.before },
    library: value.library,
  };
}

/**
 * Reads the stored entry back.
 *
 * @param stored The entry as stored.
 * @returns The last known screen, or `null` where any part of it fails its check.
 */
function readEntry(stored: Record<string, unknown>): LastKnown | null {
  const { owner, me, health, projects, offer, logs } = stored;
  if (
    stored.version !== VERSION ||
    !isRecord(owner) ||
    !isString(owner.id) ||
    !isString(owner.email) ||
    !nullable(isMe)(me) ||
    !nullable(isHealthReport)(health) ||
    !arrayOf(isProjectReport)(projects) ||
    !Array.isArray(logs)
  ) {
    return null;
  }
  const kept: KeptProject[] = [];
  for (const entry of logs) {
    const read = readKept(entry);
    if (read === null) {
      return null;
    }
    kept.push(read);
  }
  let models: AgentModels | null = null;
  if (offer !== null) {
    try {
      models = parseAgentModels(offer);
    } catch {
      return null;
    }
  }
  return {
    owner: { id: owner.id, email: owner.email },
    me,
    health: health === null ? null : toHealth(health),
    projects: projects.map(toProject),
    offer: models,
    logs: kept,
  };
}

/**
 * Reads the last known screen, dropping a stored one that cannot be read.
 *
 * @returns It, or `null` where none is kept, it fails its check, or storage is refused.
 */
export function readLastKnown(): LastKnown | null {
  const stored = readPreference(KEY, isRecord);
  if (stored === undefined) {
    return null;
  }
  const known = readEntry(stored);
  if (known === null) {
    writePreference(KEY, undefined);
  }
  return known;
}

/**
 * Puts the kept logs and libraries in memory for a control plane, where `useProject` looks for
 * them as it opens a project, the one open last put last as it was. A log or library already
 * there is newer and stays.
 *
 * @param client The control plane the studio opens with.
 * @param known The last known screen.
 */
export function holdLastKnown(client: ControlPlane, known: LastKnown): void {
  const logs = keptBy(client);
  const libraries = librariesOf(client);
  for (const { project, log, library } of [...known.logs].reverse()) {
    if (!logs.has(project)) {
      logs.set(project, log);
    }
    if (library !== null && !libraries.has(project)) {
      libraries.set(project, library);
    }
  }
}

/** Forgets the last known screen, as when the session turns out to be another account's. */
export function forgetLastKnown(): void {
  writePreference(KEY, undefined);
}

/** Forgets the last known screen and stops this page writing it, as the person signs out. */
export function stopKeepingLastKnown(): void {
  keeping = false;
  forgetLastKnown();
}

/**
 * Cuts a log to its newest events that fit in {@link LOG_CHARS}.
 *
 * The cut is moved forward to where a turn starts, so the conversation is not drawn from the
 * middle of a turn, except where the newest turn alone is larger than the cap; what is cut off is
 * read back from the control plane as the project opens, from the first event kept (`before`).
 *
 * @param log The log as held.
 * @returns The log to keep, or `null` where not even its newest event fits.
 */
function tail(log: KeptLog): KeptLog | null {
  const { events } = log;
  let start = events.length;
  let chars = 0;
  for (let at = events.length - 1; at >= 0; at -= 1) {
    chars += JSON.stringify(events[at]).length + 1;
    if (chars > LOG_CHARS) {
      break;
    }
    start = at;
  }
  if (start === 0) {
    return log;
  }
  let cut = start;
  const turnAt = (at: number): StudioEvent['turn_id'] | undefined => events[at]?.turn_id;
  while (cut < events.length && turnAt(cut) !== null && turnAt(cut) === turnAt(cut - 1)) {
    cut += 1;
  }
  const kept = events.slice(cut < events.length ? cut : start);
  const oldest = kept[0];
  return oldest === undefined ? null : { events: kept, cursor: log.cursor, before: oldest.id };
}

/**
 * Writes the last known screen, unless the person signed out or the session this browser keeps is
 * not the account's any more, as after a sign-out or another sign-in in a tab this one did not
 * hear of.
 *
 * @param client The control plane whose logs are kept in memory.
 * @param owner The account it belongs to.
 * @param shown What the studio shows of the account.
 */
function write(client: ControlPlane, owner: Owner, shown: Shown): void {
  if (!keeping || storedSessionUser() !== owner.id) {
    return;
  }
  const listed = new Set(shown.projects.map((project) => project.id));
  const libraries = librariesOf(client);
  const logs = [];
  for (const [project, log] of [...keptBy(client)].reverse()) {
    const end = listed.has(project) ? tail(log) : null;
    if (end === null) {
      continue;
    }
    const library = libraries.get(project) ?? null;
    logs.push({
      project,
      ...end,
      library: library !== null && JSON.stringify(library).length <= LIBRARY_CHARS ? library : null,
    });
    if (logs.length === LOGS_KEPT) {
      break;
    }
  }
  for (let count = logs.length; count >= 0; count -= 1) {
    if (writePreference(KEY, { version: VERSION, owner, ...shown, logs: logs.slice(0, count) })) {
      return;
    }
  }
  forgetLastKnown();
}

/**
 * Keeps the last known screen while the studio is open: when the tab is hidden and when the page
 * is left.
 *
 * @param client The control plane, or `null`, when nothing is kept.
 * @param owner The account whose screen is kept, or `null` for none, as in the demo.
 * @param shown What the studio shows, or `null` while the project list is not known, when nothing
 *   is written: a list that failed to load would be kept as an account with no projects.
 */
export function useKeepLastKnown(client: ControlPlane | null, owner: Owner | null, shown: Shown | null): void {
  const latest = useRef(shown);
  useEffect(() => {
    latest.current = shown;
  });

  useEffect(() => {
    if (client === null || owner === null) {
      return;
    }
    const keep = (): void => {
      if (latest.current !== null) {
        write(client, owner, latest.current);
      }
    };
    const onVisibility = (): void => {
      if (document.visibilityState === 'hidden') {
        keep();
      }
    };
    document.addEventListener('visibilitychange', onVisibility);
    window.addEventListener('pagehide', keep);
    return () => {
      document.removeEventListener('visibilitychange', onVisibility);
      window.removeEventListener('pagehide', keep);
    };
  }, [client, owner]);
}
