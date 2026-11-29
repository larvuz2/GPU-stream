/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The admin page's gate: the password screen until the control plane takes a password, then the
 * {@link Dashboard}.
 *
 * The page holds no password of its own: it asks for one and lets the control plane decide, by
 * reading the overview with it. One that opens the page is kept in `sessionStorage` alone, so a
 * reload of the tab keeps it and closing the tab forgets it; it never goes into an address, a
 * cookie, or `localStorage`, and the client sends it to the control plane's address alone
 * (`createAdminClient`). Locking the page, or a refusal of the password later, forgets it. Storage
 * that throws (a private window, blocked site data) only means the password is asked for again.
 * @module
 */
import { useCallback, useEffect, useState } from 'react';
import { AdminError, DEFAULT_PERIOD, type AdminClient, type Overview, type Period } from './api';
import { Dashboard } from './Dashboard';
import { PasswordScreen } from './PasswordScreen';

/** What opened the page: the client with the password, and the overview the check read. */
interface Opened {
  /** Reads the admin routes with the password. */
  client: AdminClient;
  /** The period the check read. */
  period: Period;
  /** The overview it read. */
  overview: Overview;
}

/** Props of {@link Admin}. */
interface AdminProps {
  /** Makes a client for a password, or `null` where this build has no control plane to ask. */
  connect: ((password: string) => AdminClient) | null;
  /** Where the password is kept for the tab's life, a key of `sessionStorage`. */
  storageKey: string;
  /** Whether the client is the demo's. */
  demo: boolean;
  /** A line under the password field, such as the demo's password. */
  hint?: string;
}

/**
 * Reads the password the tab kept.
 *
 * @param key The storage key.
 * @returns The password, or `null` where none is kept or storage cannot be read.
 */
function keptPassword(key: string): string | null {
  try {
    return window.sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

/**
 * Keeps the password for the tab's life, or forgets it.
 *
 * @param key The storage key.
 * @param password The password, or `null` to forget it.
 */
function keepPassword(key: string, password: string | null): void {
  try {
    if (password === null) {
      window.sessionStorage.removeItem(key);
    } else {
      window.sessionStorage.setItem(key, password);
    }
  } catch {
    // Storage that cannot be written leaves the password asked for on the next load
  }
}

/**
 * Words why a password did not open the page.
 *
 * @param error What the check rejected with.
 * @returns The message for the password screen.
 */
function refusalOf(error: unknown): string {
  return error instanceof Error ? error.message : 'The password could not be checked.';
}

/**
 * Renders the password screen or the admin page.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function Admin({ connect, storageKey, demo, hint }: AdminProps) {
  const [opened, setOpened] = useState<Opened | null>(null);
  const [busy, setBusy] = useState(() => connect !== null && keptPassword(storageKey) !== null);
  const [error, setError] = useState<string | null>(null);

  /**
   * Tries a password by reading the overview with it, and opens the page where it is taken.
   *
   * Nothing changes until the control plane answers, so the tab's kept password is tried as the
   * page loads with the screen already saying it is checking.
   *
   * @param password The password.
   * @param kept Whether it is the one the tab kept, which is forgotten where it is refused.
   */
  const attempt = useCallback(
    (password: string, kept: boolean): Promise<void> => {
      if (connect === null) {
        return Promise.resolve();
      }
      const client = connect(password);
      return client.overview(DEFAULT_PERIOD).then(
        (overview) => {
          keepPassword(storageKey, password);
          setOpened({ client, period: DEFAULT_PERIOD, overview });
          setBusy(false);
        },
        (refused: unknown) => {
          if (kept || (refused instanceof AdminError && refused.status === 401)) {
            keepPassword(storageKey, null);
          }
          setError(refusalOf(refused));
          setBusy(false);
        },
      );
    },
    [connect, storageKey],
  );

  useEffect(() => {
    const kept = keptPassword(storageKey);
    if (kept !== null && connect !== null) {
      void attempt(kept, true);
    }
  }, [connect, storageKey, attempt]);

  const lock = useCallback(() => {
    keepPassword(storageKey, null);
    setOpened(null);
    setError(null);
  }, [storageKey]);

  const refused = useCallback(
    (message: string) => {
      keepPassword(storageKey, null);
      setOpened(null);
      setError(message);
    },
    [storageKey],
  );

  if (opened !== null) {
    return (
      <Dashboard
        client={opened.client}
        opened={{ period: opened.period, overview: opened.overview }}
        demo={demo}
        onLock={lock}
        onRefused={refused}
      />
    );
  }
  return (
    <PasswordScreen
      onSubmit={(password) => {
        setBusy(true);
        setError(null);
        void attempt(password, false);
      }}
      busy={busy}
      error={error}
      unavailable={
        connect === null
          ? 'This build of the site has no control plane address (VITE_MOODY_API_URL), so there is nothing to sign in to.'
          : null
      }
      hint={hint}
    />
  );
}
