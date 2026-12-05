/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Signing one of the open project's files' addresses afresh, which `FileLinks` (`FileLink.tsx`)
 * offers what is drawn inside an open project: a link the person follows signs its address as it
 * is followed, and a view that reads a file itself signs it with {@link useFreshAddress}.
 * @module
 */
import { createContext, useCallback, useContext } from 'react';
import { isFullAddress } from '../lib/api';

/** Signs an address to one of the open project's files afresh; `null` outside an open project. */
export const MintContext = createContext<((url: string) => Promise<string>) | null>(null);

/**
 * Gives a way to sign one of the open project's files' addresses afresh, for a view that reads the file.
 *
 * @returns A function that resolves to an address signed now, or to the address held where none
 *   can be signed: one the page holds itself, one outside an open project, or one the control plane
 *   would not sign again, which then fails where it is read.
 */
export function useFreshAddress(): (url: string) => Promise<string> {
  const mint = useContext(MintContext);
  return useCallback(
    (url: string) => (mint === null || !isFullAddress(url) ? Promise.resolve(url) : mint(url).catch(() => url)),
    [mint],
  );
}
