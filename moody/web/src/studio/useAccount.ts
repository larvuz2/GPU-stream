/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studio's account-wide data: the account and its balance, what the control plane can do, the
 * projects, the GitHub connection, the Epic connection, and the loops and models the agent can run
 * on. The socials a project's agent posts to are the project's own (`useSocials.ts`).
 *
 * Each is read once when the studio opens. The account, its health, the projects, and the agent's
 * offer can start from what the last visit showed (`lastKnown.ts`), which counts as loaded, so the
 * studio draws at once; the reading replaces it when it lands, and one that fails leaves it. The
 * balance is re-read when something spends it (an engine changes state, a turn ends), so the
 * sidebar follows the meter without a poll of its own.
 * The account also carries the person's name, the limits of their turns, and their settings,
 * which they change through it.
 * A control plane from before the studio answers the project and GitHub routes with 404;
 * that is reported as `missing`, which the studio shows as a calm "not here yet" rather than an
 * error, while the account, credits, and keys keep working.
 * @module
 */
import { useCallback, useEffect, useState } from 'react';
import {
  ApiError,
  isMissing,
  type AgentModels,
  type ControlPlane,
  type EpicStatus,
  type GitHubRepo,
  type GitHubStatus,
  type Health,
  type AccountChanges,
  type Me,
  type MediaModels,
  type NewProject,
  type Project,
  type ProjectChanges,
} from '../lib/api';
import { NOT_CONFIGURED } from './messages';

/**
 * How far a piece of data has come: still loading, loaded, not served by this control plane,
 * failed, or not asked for because no control plane is connected.
 */
export type Availability = 'loading' | 'ready' | 'missing' | 'failed' | 'offline';

/**
 * Returns the control plane, for an action to call.
 *
 * @param client The control plane, or `null`.
 * @returns The control plane.
 * @throws ApiError When none is connected.
 */
export function connected(client: ControlPlane | null): ControlPlane {
  if (client === null) {
    throw new ApiError(NOT_CONFIGURED, 'The control plane is not connected.');
  }
  return client;
}

/** The account and what the control plane can do. */
export interface Account {
  /** The signed-in account, or `null` until it has loaded. */
  me: Me | null;
  /** What the control plane reports about itself, or `null` until it answers. */
  health: Health | null;
  /** Re-reads the account, quietly. */
  refreshMe: () => void;
  /** Takes the account as another call returned it, such as the settling of a payment. */
  accept: (me: Me) => void;
  /**
   * Changes fields of the account as it is when the change lands, for a call that answers with
   * only what it changed, so a balance read while the call was under way stays as read.
   */
  amend: (changes: Partial<Me>) => void;
  /**
   * Changes the person's name, the limits of their turns, or their settings. Rejects with an
   * `ApiError`, 400 for a value the control plane refuses, in which case nothing changed.
   */
  change: (changes: AccountChanges) => Promise<void>;
}

/** What the account starts from: what the last visit showed of it. */
export interface AccountSeed {
  /** The account, or `null` where it had not loaded. */
  me: Me | null;
  /** The control plane's health, or `null` where it had not answered. */
  health: Health | null;
}

/**
 * Loads the account and the control plane's health.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param seed What to show until they are read, or `null` for nothing.
 * @returns The account.
 */
export function useAccount(client: ControlPlane | null, seed: AccountSeed | null = null): Account {
  const [me, setMe] = useState<Me | null>(seed?.me ?? null);
  const [health, setHealth] = useState<Health | null>(seed?.health ?? null);

  const refreshMe = useCallback((): void => {
    client
      ?.me()
      .then(setMe)
      .catch(() => {
        // A failure leaves what is shown: a balance a moment old is still worth showing.
      });
  }, [client]);

  useEffect(() => {
    if (client === null) {
      return;
    }
    let current = true;
    client
      .me()
      .then((next) => {
        if (current) {
          setMe(next);
        }
      })
      .catch(() => {
        // A failure leaves the sidebar a dash for the balance until a refresh succeeds.
      });
    client
      .health()
      .then((next) => {
        if (current) {
          setHealth(next);
        }
      })
      .catch(() => {
        // Unknown health leaves every feature offered for the control plane itself to refuse.
      });
    return () => {
      current = false;
    };
  }, [client]);

  const change = useCallback(
    async (changes: AccountChanges): Promise<void> => {
      setMe(await connected(client).updateMe(changes));
    },
    [client],
  );

  const amend = useCallback((changes: Partial<Me>): void => {
    setMe((current) => (current === null ? null : { ...current, ...changes }));
  }, []);

  return { me, health, refreshMe, accept: setMe, amend, change };
}

/** The account's projects and the actions over them. */
export interface Projects {
  /** The projects, most recently updated first. */
  list: Project[];
  /** How far the list has come. */
  status: Availability;
  /**
   * Whether the first reading of the list on this page has settled, whichever way: until then a
   * list the last visit showed may stand in for it.
   */
  settled: boolean;
  /** Why the list failed to load, while it has. */
  error: unknown;
  /** Creates a project and puts it at the top. Rejects with an `ApiError`. */
  create: (project: NewProject) => Promise<Project>;
  /** Changes a project. Rejects with an `ApiError`. */
  update: (id: string, changes: ProjectChanges) => Promise<Project>;
  /** Deletes a project. Rejects with an `ApiError`. */
  remove: (id: string) => Promise<void>;
  /** Takes a project as another call returned it, in place of the one held. */
  accept: (project: Project) => void;
  /** Marks a project as just changed, which moves it to the top of the recent ones. */
  touch: (id: string) => void;
  /** Marks a project seen, which clears what it asked of the person; a failure leaves it for the next look. */
  seen: (id: string) => Promise<void>;
  /** Reads the list again, quietly. */
  refresh: () => void;
}

/** How often the list is read again while the tab is in view, for what changed in other sessions. */
const LIST_POLL_MS = 20_000;

/**
 * Orders projects most recently updated first.
 *
 * @param projects The projects.
 * @returns A new, sorted list.
 */
function byRecency(projects: Project[]): Project[] {
  return [...projects].sort((a, b) => Date.parse(b.updated_at) - Date.parse(a.updated_at));
}

/**
 * Loads the account's projects.
 *
 * The list is read again every {@link LIST_POLL_MS} while the tab is in view, and when it comes back
 * into view, so what another session asks of the person (`attention`) shows in the sidebar without a
 * reload; a read that fails leaves the list as it was. A list the last visit showed stands in,
 * as loaded, until the first read lands, and a first read that fails leaves it standing.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param seed The list the last visit showed, or `null` for none.
 * @returns The projects and the actions over them.
 */
export function useProjects(client: ControlPlane | null, seed: Project[] | null = null): Projects {
  const [list, setList] = useState<Project[]>(() => byRecency(seed ?? []));
  const [status, setStatus] = useState<Availability>(client === null ? 'offline' : seed === null ? 'loading' : 'ready');
  const [settled, setSettled] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const seeded = seed !== null;

  useEffect(() => {
    if (client === null) {
      return;
    }
    let current = true;
    client
      .listProjects()
      .then((projects) => {
        if (current) {
          setList(byRecency(projects));
          setStatus('ready');
          setSettled(true);
        }
      })
      .catch((failure: unknown) => {
        if (!current) {
          return;
        }
        setSettled(true);
        if (isMissing(failure) || !seeded) {
          setStatus(isMissing(failure) ? 'missing' : 'failed');
          setError(failure);
        }
      });
    return () => {
      current = false;
    };
  }, [client, seeded]);

  const refresh = useCallback((): void => {
    client
      ?.listProjects()
      .then((projects) => {
        setList(byRecency(projects));
      })
      .catch(() => {
        // The list shown stays; the next tick reads it again.
      });
  }, [client]);

  useEffect(() => {
    const interval = window.setInterval(() => {
      if (document.visibilityState === 'visible') {
        refresh();
      }
    }, LIST_POLL_MS);
    const onVisibility = (): void => {
      if (document.visibilityState === 'visible') {
        refresh();
      }
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => {
      window.clearInterval(interval);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, [refresh]);

  const accept = useCallback((project: Project): void => {
    setList((previous) =>
      byRecency(
        previous.some((other) => other.id === project.id)
          ? previous.map((other) => (other.id === project.id ? project : other))
          : [project, ...previous],
      ),
    );
  }, []);

  const create = useCallback(
    async (project: NewProject): Promise<Project> => {
      const made = await connected(client).createProject(project);
      accept(made);
      return made;
    },
    [client, accept],
  );

  const update = useCallback(
    async (id: string, changes: ProjectChanges): Promise<Project> => {
      const changed = await connected(client).updateProject(id, changes);
      accept(changed);
      return changed;
    },
    [client, accept],
  );

  const remove = useCallback(
    async (id: string): Promise<void> => {
      await connected(client).deleteProject(id);
      setList((previous) => previous.filter((project) => project.id !== id));
    },
    [client],
  );

  const touch = useCallback((id: string): void => {
    const now = new Date().toISOString();
    setList((previous) =>
      byRecency(previous.map((project) => (project.id === id ? { ...project, updated_at: now } : project))),
    );
  }, []);

  const seen = useCallback(
    async (id: string): Promise<void> => {
      try {
        accept(await connected(client).markSeen(id));
      } catch {
        // Still asking; the next look marks it again.
      }
    },
    [client, accept],
  );

  return { list, status, settled, error, create, update, remove, accept, touch, seen, refresh };
}

/** The person's GitHub connection and the actions over it. */
export interface GitHub {
  /** The connection, or `null` until it has loaded. */
  status: GitHubStatus | null;
  /** How far it has come. */
  availability: Availability;
  /**
   * Sends the browser to GitHub to connect, returning to `back` or to the address it left from.
   * Rejects with an `ApiError`.
   */
  connect: (back?: URL) => Promise<void>;
  /**
   * Sends the browser to the GitHub App's installation page, for a repository it is not on yet,
   * returning to `back` or to the address it left from. Rejects with an `ApiError`.
   */
  install: (back?: URL) => Promise<void>;
  /** Disconnects. Rejects with an `ApiError`. */
  disconnect: () => Promise<void>;
  /** Lists the repositories of the GitHub App's installations the person reaches. Rejects with an `ApiError`. */
  repos: () => Promise<GitHubRepo[]>;
}

/** The query parameter that names the open project, which a return from GitHub or Discord comes back to. */
export const PROJECT_PARAMETER = 'project';

/** The query parameter GitHub's callback reports the outcome in, which the studio reads once. */
export const GITHUB_RESULT_PARAMETER = 'github';

/** The query parameter the Epic connection's callback reports its outcome in, read once the same way. */
export const EPIC_RESULT_PARAMETER = 'epic';

/** The query parameter Discord's callback reports connecting a social in, read once the same way. */
export const SOCIAL_RESULT_PARAMETER = 'social';

/** The query parameter that names the social Discord's callback connected, beside its outcome. */
export const SOCIAL_ID_PARAMETER = 'social_id';

/** The query parameter that names the network a return from a hosted sign-in page came back from, beside `social=returned`. */
export const SOCIAL_NETWORK_PARAMETER = 'network';

/** The query parameter a return from the ads service's hosted page says it came back in, as `ads=returned`. */
export const ADS_RESULT_PARAMETER = 'ads';

/** The query parameter that names the ad platform such a return came back from. */
export const AD_PLATFORM_PARAMETER = 'platform';

/**
 * The address to come back to from GitHub, Discord, or a hosted sign-in page (a social network's or
 * an ad platform's): the one given, or this page's, without
 * the outcome parameters of an earlier attempt.
 *
 * @param back The address to come back to, where not this page's.
 * @returns The address.
 */
export function returnAddress(back?: URL): string {
  const address = new URL(back ?? window.location.href);
  for (const parameter of [
    GITHUB_RESULT_PARAMETER,
    EPIC_RESULT_PARAMETER,
    SOCIAL_RESULT_PARAMETER,
    SOCIAL_ID_PARAMETER,
    SOCIAL_NETWORK_PARAMETER,
    ADS_RESULT_PARAMETER,
    AD_PLATFORM_PARAMETER,
  ]) {
    address.searchParams.delete(parameter);
  }
  return address.href;
}

/**
 * Loads the GitHub connection.
 *
 * Connecting leaves the page for GitHub and comes back to the address it left from, without the
 * outcome parameter of an earlier attempt, so the same project is open on return. Installing the
 * GitHub App goes the same way, through its installation page.
 *
 * @param client The control plane, or `null` when none is connected.
 * @returns The connection.
 */
export function useGitHub(client: ControlPlane | null): GitHub {
  const [status, setStatus] = useState<GitHubStatus | null>(null);
  const [availability, setAvailability] = useState<Availability>(client === null ? 'offline' : 'loading');

  useEffect(() => {
    if (client === null) {
      return;
    }
    let current = true;
    client
      .github()
      .then((next) => {
        if (current) {
          setStatus(next);
          setAvailability('ready');
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setAvailability(isMissing(failure) ? 'missing' : 'failed');
        }
      });
    return () => {
      current = false;
    };
  }, [client]);

  const connect = useCallback(
    async (back?: URL): Promise<void> => {
      window.location.assign(await connected(client).connectGitHub(returnAddress(back)));
    },
    [client],
  );

  const install = useCallback(
    async (back?: URL): Promise<void> => {
      window.location.assign(await connected(client).installGitHub(returnAddress(back)));
    },
    [client],
  );

  const disconnect = useCallback(async (): Promise<void> => {
    await connected(client).disconnectGitHub();
    setStatus((previous) => (previous === null ? null : { ...previous, connected: false, login: null, avatar_url: null }));
  }, [client]);

  const repos = useCallback(async (): Promise<GitHubRepo[]> => connected(client).githubRepos(), [client]);

  return { status, availability, connect, install, disconnect, repos };
}

/** The person's Epic connection and the actions over it. */
export interface Epic {
  /** The connection, or `null` until it has loaded. */
  status: EpicStatus | null;
  /** How far it has come. */
  availability: Availability;
  /** Sends the browser to GitHub to connect the account linked to Epic, returning here. Rejects with an `ApiError`. */
  connect: () => Promise<void>;
  /** Asks again whether Epic's registry lets the account pull the editor, as after linking it on Epic's site. */
  refresh: () => void;
  /** Disconnects. Rejects with an `ApiError`. */
  disconnect: () => Promise<void>;
}

/**
 * Loads the Epic connection.
 *
 * It is read once when the studio opens and again when the person asks, never on a timer: each
 * read asks Epic's registry, and the link it reports changes only when the person links their
 * accounts on Epic's site.
 *
 * @param client The control plane, or `null` when none is connected.
 * @returns The connection.
 */
export function useEpic(client: ControlPlane | null): Epic {
  const [status, setStatus] = useState<EpicStatus | null>(null);
  const [availability, setAvailability] = useState<Availability>(client === null ? 'offline' : 'loading');
  const [reading, setReading] = useState(0);

  useEffect(() => {
    if (client === null) {
      return;
    }
    let current = true;
    client
      .epic()
      .then((next) => {
        if (current) {
          setStatus(next);
          setAvailability('ready');
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setAvailability(isMissing(failure) ? 'missing' : 'failed');
        }
      });
    return () => {
      current = false;
    };
  }, [client, reading]);

  const connect = useCallback(async (): Promise<void> => {
    window.location.assign(await connected(client).connectEpic(returnAddress()));
  }, [client]);

  const refresh = useCallback((): void => {
    setReading((previous) => previous + 1);
  }, []);

  const disconnect = useCallback(async (): Promise<void> => {
    await connected(client).disconnectEpic();
    setStatus((previous) =>
      previous === null ? null : { ...previous, connected: false, login: null, linked: null, detail: null },
    );
  }, [client]);

  return { status, availability, connect, refresh, disconnect };
}

/** The loops and models the person may run the agent on, as the control plane offers them. */
export interface AgentChoices {
  /** The offer, or `null` until it has loaded. */
  offer: AgentModels | null;
  /** How far it has come. */
  availability: Availability;
  /** Why it failed to load, while it has. */
  error: unknown;
  /** Reads it again, as after a failure. */
  reload: () => void;
}

/**
 * Loads the loops and models the agent can run on.
 *
 * It is read once when the studio opens, as the account is, since the conversation names each
 * turn's engine and model by it as well as Settings offering them, and again when the person asks
 * after a failure. The models of a provider whose list is read live change by the hour at most,
 * and the control plane keeps that list, so nothing here reads it on a timer. The offer the last
 * visit showed stands in until it is read, and stays where the reading fails.
 *
 * @param client The control plane, or `null` when none is connected.
 * @param seed The offer the last visit showed, or `null` for none.
 * @returns The offer.
 */
export function useAgentChoices(client: ControlPlane | null, seed: AgentModels | null = null): AgentChoices {
  const [offer, setOffer] = useState<AgentModels | null>(seed);
  const [availability, setAvailability] = useState<Availability>(
    client === null ? 'offline' : seed === null ? 'loading' : 'ready',
  );
  const [error, setError] = useState<unknown>(null);
  const [reading, setReading] = useState(0);

  useEffect(() => {
    if (client === null) {
      return;
    }
    let current = true;
    client
      .agentModels()
      .then((next) => {
        if (current) {
          setOffer(next);
          setAvailability('ready');
          setError(null);
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          // An offer already shown stays; only one asked for again (`reload`) says it failed.
          setAvailability((previous) => (isMissing(failure) ? 'missing' : previous === 'ready' ? previous : 'failed'));
          setError(failure);
        }
      });
    return () => {
      current = false;
    };
  }, [client, reading]);

  const reload = useCallback((): void => {
    setAvailability('loading');
    setError(null);
    setReading((previous) => previous + 1);
  }, []);

  return { offer, availability, error, reload };
}

/** The models videos and pictures can be made with, as Settings reads them. */
export interface MediaChoices {
  /** The lists, or `null` until they have loaded. */
  offer: MediaModels | null;
  /** How far the reading has come. */
  availability: Availability;
  /** Why it failed to load, while it has. */
  error: unknown;
  /** Reads them, unless they have been asked for already. */
  load: () => void;
  /** Reads them again, as after a failure. */
  reload: () => void;
}

/**
 * Holds the models videos and pictures can be made with, read the first time they are asked for.
 *
 * The list is long and only Settings shows it, so it is not read at sign-in as the agent's is:
 * the Models tab asks for it as it first shows, and it is kept for the rest of the visit.
 *
 * @param client The control plane, or `null` when none is connected.
 * @returns The lists.
 */
export function useMediaModels(client: ControlPlane | null): MediaChoices {
  const [offer, setOffer] = useState<MediaModels | null>(null);
  const [availability, setAvailability] = useState<Availability>(client === null ? 'offline' : 'loading');
  const [error, setError] = useState<unknown>(null);
  // How many times they were asked for; none until the first.
  const [reading, setReading] = useState(0);

  useEffect(() => {
    if (client === null || reading === 0) {
      return;
    }
    let current = true;
    client
      .mediaModels()
      .then((next) => {
        if (current) {
          setOffer(next);
          setAvailability('ready');
          setError(null);
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setAvailability(isMissing(failure) ? 'missing' : 'failed');
          setError(failure);
        }
      });
    return () => {
      current = false;
    };
  }, [client, reading]);

  const load = useCallback((): void => {
    setReading((previous) => Math.max(previous, 1));
  }, []);

  const reload = useCallback((): void => {
    setAvailability('loading');
    setError(null);
    setReading((previous) => previous + 1);
  }, []);

  return { offer, availability, error, load, reload };
}
