/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Reading a page the agent published into the documents its frame runs, for the viewer that opens
 * it (`ArtifactViewer.tsx`) and for the small one on the Screen (`WorkPage.tsx`).
 *
 * A page is read afresh each time a version of it is shown: its address and its files' are signed
 * again at that moment (`useFreshAddress`), since what the log returned expires, and the page's HTML
 * is fetched as text and written into the sandbox an `html` card runs in (`ui/sandbox.ts`), under
 * the policy of a published page and as a browser would show it (`pageDocument`).
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import type { ArtifactData, Media } from '../lib/api';
import { artifactFrameUrl } from '../lib/env';
import { useFreshAddress } from './freshAddress';
import type { ArtifactVersion } from './transcript';
import { ARTIFACT_HOSTS } from './ui/catalog';
import { mediaAddresses, pageDocument, policy, posterAddresses, shellDocument, type SmallPage } from './ui/sandbox';

/** A version of a page, built into the frame's documents. */
export interface BuiltPage {
  /** The version's event. */
  id: number;
  /** The page's document, or `null` where it could not be read. */
  page: string | null;
  /** The shell the page writes where no control plane serves one. */
  shell: string | null;
}

/**
 * The file a page is taken away as.
 *
 * @param artifact The page.
 * @returns Its file, named after it.
 */
export function pageFile(artifact: ArtifactData): Media {
  return { kind: 'file', url: artifact.url, name: `${artifact.name}.html` };
}

/**
 * Reads a version of a page, again for each version.
 *
 * @param version The version to show.
 * @param readSmall Says how the page is drawn small, asked as its document is written; left out for
 *   a page at its own size.
 * @returns The newest version read, which is an earlier one than asked for while that is on its way,
 *   or `null` before the first.
 */
export function usePublishedPage(version: ArtifactVersion, readSmall?: () => SmallPage): BuiltPage | null {
  const sign = useFreshAddress();
  const [built, setBuilt] = useState<BuiltPage | null>(null);
  const { id, artifact } = version;
  const reading = useRef({ artifact, readSmall });
  useEffect(() => {
    reading.current = { artifact, readSmall };
  });
  useEffect(() => {
    let current = true;
    const read = reading.current.artifact;
    void (async (): Promise<BuiltPage> => {
      try {
        const [address, files] = await Promise.all([
          sign(read.url),
          Promise.all(
            read.media.map(async (file) => {
              const url = await sign(file.url);
              return file.thumb_url === undefined ? { ...file, url } : { ...file, url, thumb_url: await sign(file.thumb_url) };
            }),
          ),
        ]);
        const response = await fetch(address);
        if (!response.ok) {
          return { id, page: null, shell: null };
        }
        const html = await response.text();
        const csp = policy(files, ARTIFACT_HOSTS);
        const small = reading.current.readSmall?.() ?? null;
        const page = pageDocument(html, mediaAddresses(files), csp, posterAddresses(files), small);
        return { id, page, shell: artifactFrameUrl === null ? shellDocument(page, csp, read.title) : null };
      } catch {
        return { id, page: null, shell: null };
      }
    })().then((done) => {
      if (current) {
        setBuilt(done);
      }
    });
    return () => {
      current = false;
    };
  }, [id, sign]);
  return built;
}
