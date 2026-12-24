/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A page the agent published for the project, open beside the conversation: the card the
 * conversation shows for it, and the viewer it opens.
 *
 * The viewer takes the right column's place (`studio.css`, `.artifact-view`), sliding in from the
 * right, while the conversation stays where it is; on a narrow screen, and expanded, it fills the
 * window. The workspace keeps the right column mounted under it, inert, so a stream there goes on.
 * Its header is the app's, the same for every page: the title, that the page is private, and
 * Download, Open in a new tab, Expand, and Close. Escape closes it too, and focus goes back where
 * it was before it opened. The new tab is the studio's own, on this project with this page named in
 * its address (`artifactTab.ts`), so it is a link, which a middle click follows; the tab the
 * address opened shows no such link, since it would open the same thing.
 *
 * The page is read afresh each time a version opens: its address and its files' are signed again
 * at that moment (`useFreshAddress`), since what the log returned expires, and the page's HTML is
 * fetched as text and run in the sandbox an `html` card runs in (`ui/sandbox.ts`), under the
 * policy of a published page and as a browser would show it ({@link pageDocument}). It fills the
 * viewer and scrolls inside its frame. While it is read the viewer's body is empty, and a page
 * that cannot be read is said so in a line.
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import { AppWindow, Download, ExternalLink, Lock, Maximize2, Minimize2, X } from 'lucide-react';
import type { ArtifactData, Media } from '../lib/api';
import { artifactFrameUrl } from '../lib/env';
import { FileLink } from './FileLink';
import { useFreshAddress } from './freshAddress';
import type { ArtifactVersion } from './transcript';
import { ARTIFACT_HOSTS } from './ui/catalog';
import { useShellHandoff } from './ui/frame';
import { mediaAddresses, PAGE_ALLOW, pageDocument, policy, posterAddresses, shellDocument } from './ui/sandbox';

/** Props of {@link ArtifactCard}. */
interface ArtifactCardProps {
  /** The page as this event published it. */
  artifact: ArtifactData;
  /** Opens the newest version of the page. */
  onOpen: (name: string) => void;
}

/**
 * Renders the card a published page has in the conversation: a button that opens it.
 *
 * @param props The component's props.
 * @returns The card.
 */
export function ArtifactCard({ artifact, onOpen }: ArtifactCardProps) {
  return (
    <button
      type="button"
      className="artifact-card"
      onClick={() => {
        onOpen(artifact.name);
      }}
    >
      <span className="icon-tile size-9 flex-none rounded-lg">
        <AppWindow className="size-4.5" aria-hidden="true" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="artifact-card-title">{artifact.title}</span>
        <span className="block text-xs text-faint">Page · Opens beside the chat</span>
      </span>
    </button>
  );
}

/** A version of the page, built into the frame's documents. */
interface Built {
  /** The version's event. */
  id: number;
  /** The page's document, or `null` where it could not be read. */
  page: string | null;
  /** The shell the page writes where no control plane serves one. */
  shell: string | null;
}

/** Props of {@link ArtifactViewer}. */
interface ArtifactViewerProps {
  /** The version shown: the newest of the page. */
  version: ArtifactVersion;
  /** Whether it fills the window. */
  expanded: boolean;
  /** The studio's address that opens this page in a tab of its own, or `null` where this tab is that one. */
  tabAddress: string | null;
  /** Fills the window with it, or gives the window back. */
  onExpand: (expanded: boolean) => void;
  /** Whether the viewer takes the focus as it opens: the person opened it, rather than the agent. */
  takeFocus: boolean;
  /** Whether it is sliding away, which the workspace keeps, so a publish meanwhile can keep it open. */
  leaving: boolean;
  /** Starts it sliding away. */
  onLeave: () => void;
  /** Called once it has slid away. */
  onClose: () => void;
}

/** Whether the person asked for less motion. */
function reducedMotion(): boolean {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * Renders the viewer of a published page.
 *
 * @param props The component's props.
 * @returns The viewer.
 */
export function ArtifactViewer({ version, expanded, tabAddress, onExpand, takeFocus, leaving, onLeave, onClose }: ArtifactViewerProps) {
  const { artifact } = version;
  const root = useRef<HTMLElement>(null);
  const frame = useRef<HTMLIFrameElement>(null);
  const sign = useFreshAddress();
  const [built, setBuilt] = useState<Built | null>(null);
  // What had the focus as the viewer opened, which has it again once it closes.
  const [opener] = useState(() => (document.activeElement instanceof HTMLElement ? document.activeElement : null));
  const shown = built?.id === version.id ? built : null;
  useShellHandoff(frame, shown?.page ?? null, artifact.title);

  const reading = useRef(artifact);
  useEffect(() => {
    reading.current = artifact;
  });
  const { id } = version;
  useEffect(() => {
    let current = true;
    const read = reading.current;
    void (async (): Promise<Built> => {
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
        const csp = policy(files, ARTIFACT_HOSTS);
        const page = pageDocument(await response.text(), mediaAddresses(files), csp, posterAddresses(files));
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

  useEffect(() => {
    if (takeFocus) {
      root.current?.focus();
    }
  }, [takeFocus]);

  const closing = useRef<() => void>(() => undefined);
  /** Ends the viewer: the focus goes back where it was, and the parent takes it away. */
  const finish = (): void => {
    if (root.current?.contains(document.activeElement) === true && opener?.isConnected === true) {
      opener.focus();
    }
    onClose();
  };
  /** Slides the viewer away, or ends it at once for a person who asked for less motion. */
  const close = (): void => {
    if (reducedMotion()) {
      finish();
    } else {
      onLeave();
    }
  };
  useEffect(() => {
    closing.current = close;
  });
  useEffect(() => {
    const onKey = (event: KeyboardEvent): void => {
      if (event.key === 'Escape' && !event.defaultPrevented && document.querySelector('dialog[open]') === null) {
        event.preventDefault();
        closing.current();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('keydown', onKey);
    };
  }, []);

  const download: Media = { kind: 'file', url: artifact.url, name: `${artifact.name}.html` };
  return (
    <section
      ref={root}
      className="artifact-view"
      aria-label={artifact.title}
      tabIndex={-1}
      data-expanded={expanded}
      data-leaving={leaving}
      onAnimationEnd={(event) => {
        if (leaving && event.target === event.currentTarget) {
          finish();
        }
      }}
    >
      <header className="flex min-h-14 flex-none items-center gap-2 border-b border-[var(--studio-line)] py-2 pr-2 pl-4">
        <AppWindow className="size-4 flex-none text-muted" aria-hidden="true" />
        <h2 className="min-w-0 flex-1 truncate text-[0.9375rem] font-semibold tracking-tight">{artifact.title}</h2>
        <span className="artifact-private" title="Only you can open this" aria-label="Private: only you can open this">
          <Lock className="size-3.5" aria-hidden="true" />
          <span aria-hidden="true">Private</span>
        </span>
        <FileLink download={download} className="icon-btn" aria-label="Download" title="Download">
          <Download aria-hidden="true" />
        </FileLink>
        {tabAddress === null ? null : (
          <a
            href={tabAddress}
            target="_blank"
            rel="noopener"
            className="icon-btn"
            aria-label="Open in a new tab"
            title="Open in a new tab"
          >
            <ExternalLink aria-hidden="true" />
          </a>
        )}
        <button
          type="button"
          className="icon-btn"
          aria-label="Expand"
          title={expanded ? 'Back beside the chat' : 'Expand'}
          aria-pressed={expanded}
          onClick={() => {
            onExpand(!expanded);
          }}
        >
          {expanded ? <Minimize2 aria-hidden="true" /> : <Maximize2 aria-hidden="true" />}
        </button>
        <button type="button" className="icon-btn" aria-label="Close" title="Close" onClick={close}>
          <X aria-hidden="true" />
        </button>
      </header>
      <div className="relative min-h-0 flex-1">
        {shown === null ? null : shown.page === null ? (
          <p className="px-4 py-3 text-sm text-muted" role="status">
            This page could not be loaded.
          </p>
        ) : (
          <iframe
            key={shown.id}
            ref={frame}
            title={artifact.title}
            className="artifact-frame"
            sandbox="allow-scripts"
            allow={PAGE_ALLOW}
            src={shown.shell === null ? (artifactFrameUrl ?? undefined) : undefined}
            srcDoc={shown.shell ?? undefined}
          />
        )}
      </div>
    </section>
  );
}
