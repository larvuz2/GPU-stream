/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The socials of the open project: the places its agent posts to, and the actions over them.
 *
 * A social belongs to the one project it was connected in, so the list is read for the project
 * open, and read again when another opens. What is held is held with the project it was read for,
 * so the list of the project opened before is never shown while the new one loads: until its own
 * reading lands, the new project's list is empty and loading, and a reading that lands for a
 * project no longer open is dropped. Each action names the project it acts in, and keeps the list
 * as the control plane answered it only while that project's list is the one held.
 *
 * Connecting through Discord's page comes back to the address it left from, as connecting GitHub
 * does (`returnAddress`), so the project it was connected in is the one open on return; the
 * studio is loaded afresh then, and reads that project's list with the new social in it.
 * @module
 */
import { useCallback, useEffect, useState } from 'react';
import { isMissing, type ControlPlane, type Social, type SocialTest } from '../lib/api';
import { connected, returnAddress, type Availability } from './useAccount';

/** The places a project's agent posts to, and the actions over them. */
export interface Socials {
  /** The project's socials, oldest first. */
  list: Social[];
  /** How far they have come. */
  availability: Availability;
  /** Connects the Discord channel of a webhook the person pasted, and lists it. Rejects with an `ApiError`. */
  connectWebhook: (url: string, name?: string) => Promise<Social>;
  /**
   * Sends the browser to Discord's page to pick a server and a channel, returning to the address it
   * left from. Rejects with an `ApiError`.
   */
  connectDiscord: () => Promise<void>;
  /** Renames a social. Rejects with an `ApiError`. */
  rename: (id: string, name: string) => Promise<Social>;
  /** Posts a line to a social's channel saying it is connected. Rejects with an `ApiError`. */
  test: (id: string) => Promise<SocialTest>;
  /** Disconnects a social. Rejects with an `ApiError`. */
  disconnect: (id: string) => Promise<void>;
}

/** A project's socials as read, by the project they were read for. */
interface Held {
  /** The project. */
  projectId: string;
  /** Its socials. */
  list: Social[];
  /** How far they have come. */
  availability: Availability;
}

/**
 * Loads a project's socials.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param projectId The open project.
 * @returns The socials.
 */
export function useSocials(client: ControlPlane | null, projectId: string): Socials {
  const [held, setHeld] = useState<Held>(() => ({
    projectId,
    list: [],
    availability: client === null ? 'offline' : 'loading',
  }));

  useEffect(() => {
    if (client === null) {
      return;
    }
    let current = true;
    client
      .socials(projectId)
      .then((next) => {
        if (current) {
          setHeld({ projectId, list: next, availability: 'ready' });
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setHeld({ projectId, list: [], availability: isMissing(failure) ? 'missing' : 'failed' });
        }
      });
    return () => {
      current = false;
    };
  }, [client, projectId]);

  /**
   * Changes the list of a project, where it is still the one shown.
   *
   * @param of The project the change is for.
   * @param change What becomes of its list.
   */
  const amend = useCallback((of: string, change: (list: Social[]) => Social[]): void => {
    setHeld((previous) => (previous.projectId === of ? { ...previous, list: change(previous.list) } : previous));
  }, []);

  /**
   * Takes a social as the control plane answered it, in place of the one held, or last.
   *
   * @param of The project it was answered for.
   * @param social The social.
   */
  const keep = useCallback(
    (of: string, social: Social): void => {
      amend(of, (list) =>
        list.some((other) => other.id === social.id)
          ? list.map((other) => (other.id === social.id ? social : other))
          : [...list, social],
      );
    },
    [amend],
  );

  const connectWebhook = useCallback(
    async (url: string, name?: string): Promise<Social> => {
      const social = await connected(client).connectDiscordWebhook(projectId, url, name);
      keep(projectId, social);
      return social;
    },
    [client, projectId, keep],
  );

  const connectDiscord = useCallback(async (): Promise<void> => {
    window.location.assign(await connected(client).connectDiscord(projectId, returnAddress()));
  }, [client, projectId]);

  const rename = useCallback(
    async (id: string, name: string): Promise<Social> => {
      const social = await connected(client).renameSocial(projectId, id, name);
      keep(projectId, social);
      return social;
    },
    [client, projectId, keep],
  );

  const test = useCallback(
    async (id: string): Promise<SocialTest> => {
      const tested = await connected(client).testSocial(projectId, id);
      keep(projectId, tested.social);
      return tested;
    },
    [client, projectId, keep],
  );

  const disconnect = useCallback(
    async (id: string): Promise<void> => {
      await connected(client).disconnectSocial(projectId, id);
      amend(projectId, (list) => list.filter((social) => social.id !== id));
    },
    [client, projectId, amend],
  );

  const mine = held.projectId === projectId;
  return {
    list: mine ? held.list : [],
    availability: mine ? held.availability : client === null ? 'offline' : 'loading',
    connectWebhook,
    connectDiscord,
    rename,
    test,
    disconnect,
  };
}
