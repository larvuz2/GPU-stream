/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's secrets: the account's named values, kept as names alone.
 *
 * A value is checked as the control plane checks one and then dropped, so the demo holds nothing
 * a person typed into it. The rules are the control plane's, refused in the same statuses: a name
 * outside `SECRET_NAME` with 422, a value of no bytes or more than `SECRET_VALUE_BYTES` with 422,
 * a name kept for the machine itself with 409, and one secret past `SECRETS_PER_ACCOUNT` with 409.
 * Which names are kept is the control plane's list; the demo keeps a few a machine's shell sets
 * and those under Moody's own prefix. The account starts with one secret, and with none in the
 * `empty` scene.
 * @module
 */
import { ApiError, SECRET_NAME, SECRET_NAME_RULE, SECRET_VALUE_BYTES, SECRETS_PER_ACCOUNT, type Secret } from '../lib/api';

/** Names the demo keeps for the machine itself. */
const RESERVED: ReadonlySet<string> = new Set(['HOME', 'PATH', 'PWD', 'SHELL', 'USER']);

/** The prefix of the names the demo keeps for Moody's own use. */
const RESERVED_PREFIX = 'MOODY_';

/** A day, in milliseconds. */
const DAY_MS = 24 * 60 * 60 * 1000;

/** The demo's secrets and what changes them. */
export interface DemoSecrets {
  /** The secrets, sorted by name. */
  list: () => Secret[];
  /** Keeps a secret or replaces one's value; throws an `ApiError` as the control plane refuses. */
  set: (name: string, value: string) => Secret;
  /** Forgets a secret; one that is not there is already forgotten. */
  remove: (name: string) => void;
}

/**
 * Builds the demo's secrets.
 *
 * @param scene The demo's scene, of which `empty` starts with none.
 * @returns The secrets.
 */
export function demoSecrets(scene: string | null): DemoSecrets {
  let secrets: Secret[] =
    scene === 'empty' ? [] : [{ name: 'OPENWEATHER_API_KEY', updated_at: new Date(Date.now() - 3 * DAY_MS).toISOString() }];

  return {
    list: () => secrets,
    set: (name, value) => {
      if (!SECRET_NAME.test(name)) {
        throw new ApiError(422, SECRET_NAME_RULE);
      }
      const bytes = new TextEncoder().encode(value).length;
      if (bytes === 0 || bytes > SECRET_VALUE_BYTES) {
        throw new ApiError(422, `A value takes 1 to ${SECRET_VALUE_BYTES} bytes.`);
      }
      if (RESERVED.has(name) || name.startsWith(RESERVED_PREFIX)) {
        throw new ApiError(409, `${name} is kept for the machine itself. Choose another name.`);
      }
      const others = secrets.filter((secret) => secret.name !== name);
      if (others.length >= SECRETS_PER_ACCOUNT) {
        throw new ApiError(409, `An account keeps at most ${SECRETS_PER_ACCOUNT} secrets.`);
      }
      const kept: Secret = { name, updated_at: new Date().toISOString() };
      secrets = [...others, kept].sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
      return kept;
    },
    remove: (name) => {
      secrets = secrets.filter((secret) => secret.name !== name);
    },
  };
}
