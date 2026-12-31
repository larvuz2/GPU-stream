/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The public page a shared link opens (`/page/<id>`): a page the agent published, filling the
 * window, for anyone, with no account.
 *
 * The script reads the page once, as it loads, from the route of the control plane that serves it
 * to anyone who holds the link (`GET /v1/page/{share}`, `readSharedPage`), fetches its HTML from the
 * address that answer signs, and writes the same document under the same policy the studio's viewer
 * does (`studio/pageDocuments.ts`). It runs it in the same frame too: the control plane's shell for
 * a published page, sandboxed with scripts alone, which asks for its document once it is ready
 * (`handShell`), so a page is for its visitor what it is for its owner. It carries none of the
 * studio and no sign-in: no framework, drawn with the DOM the HTML already holds.
 *
 * The tab is named after the page, and a slim strip under the frame links to the site: under it,
 * not over it, since any corner of the page may hold something of its own. While the page is read
 * the window is empty. A link that is unknown or no longer shared says so, a read refused for
 * coming too often says to wait a minute (the link is not dead), and a page that could not be read
 * or reached offers to try again.
 *
 * The page frames the control plane's origin alone and connects to nothing but the site, the
 * control plane, and the storage the page's file is signed at: its own policy, filled in at build
 * time (`page/index.html`, `vite.config.ts`), narrows the site's, so a page whose script navigates
 * its frame elsewhere is refused there.
 * @module
 */
import './page.css';
import { ApiError, readSharedPage, TOO_MANY_REQUESTS, type SharedPage } from '../lib/api';
import { apiUrl, artifactFrameUrl } from '../lib/env';
import { publishedDocument } from '../studio/pageDocuments';
import { handShell, PAGE_ALLOW } from '../studio/ui/sandbox';
import { publicPageShare } from './pageLink';

/** What a link that opens nothing says. */
const GONE = 'This page is no longer shared.';

/** What a visitor refused for reading too many links at once is told. */
const BUSY = 'Too many pages were opened from here at once. Try again in a minute.';

/** What a page that could not be read says. */
const UNREAD = 'The page could not be loaded.';

/** How long the page's file may take to arrive. */
const FILE_TIMEOUT_MS = 45_000;

/** What the HTML holds for the script to fill: every element is in `page/index.html`. */
interface PageParts {
  /** Where the page's frame goes. */
  view: HTMLElement;
  /** The strip under it. */
  strip: HTMLElement;
  /** What stands in the page's place when there is none to show. */
  message: HTMLElement;
  /** Its sentence. */
  words: HTMLElement;
  /** Try again. */
  action: HTMLButtonElement;
}

/**
 * Finds the parts of the page.
 *
 * @returns The parts, or `null` where the HTML lacks one.
 */
function findParts(): PageParts | null {
  const root = document.getElementById('page');
  const view = root?.querySelector<HTMLElement>('.page-view');
  const strip = root?.querySelector<HTMLElement>('.page-strip');
  const message = root?.querySelector<HTMLElement>('.page-message');
  const words = root?.querySelector<HTMLElement>('.page-words');
  const action = root?.querySelector<HTMLButtonElement>('.page-action');
  return view && strip && message && words && action ? { view, strip, message, words, action } : null;
}

/**
 * Says something in the page's place.
 *
 * @param parts The page's parts.
 * @param words What to say.
 * @param again What Try again does, or `null` where there is nothing to try.
 */
function say(parts: PageParts, words: string, again: (() => void) | null): void {
  parts.words.textContent = words;
  parts.action.hidden = again === null;
  parts.action.onclick = again;
  parts.message.hidden = false;
}

/**
 * Fetches the page's HTML from the address its link's read signed.
 *
 * @param url The address.
 * @returns The HTML.
 * @throws {Error} Where the storage could not be reached or did not give the file.
 */
async function readFile(url: string): Promise<string> {
  const response = await fetch(url, { signal: AbortSignal.timeout(FILE_TIMEOUT_MS) });
  if (!response.ok) {
    throw new Error(`The page's file answered ${response.status}.`);
  }
  return response.text();
}

/**
 * Shows a page in a frame filling the window above the strip.
 *
 * @param parts The page's parts.
 * @param frameUrl The address of the shell a published page runs in.
 * @param shared The page as its link answered.
 * @param html Its HTML.
 */
function show(parts: PageParts, frameUrl: string, shared: SharedPage, html: string): void {
  const { page } = publishedDocument(html, shared.media);
  const frame = document.createElement('iframe');
  frame.className = 'page-frame';
  frame.title = shared.title;
  frame.sandbox.add('allow-scripts');
  frame.allow = PAGE_ALLOW;
  // Listening before the frame is in the document, so the shell's word that it is ready is heard.
  window.addEventListener('message', (event: MessageEvent<unknown>) => {
    handShell(event, frame, page, shared.title);
  });
  frame.src = frameUrl;
  document.title = shared.title;
  parts.view.replaceChildren(frame);
  parts.strip.hidden = false;
}

/**
 * Reads the page the address names and shows it.
 *
 * @param parts The page's parts.
 */
async function open(parts: PageParts): Promise<void> {
  parts.message.hidden = true;
  const share = publicPageShare(window.location.pathname);
  if (share === null || apiUrl === null || artifactFrameUrl === null) {
    say(parts, GONE, null);
    return;
  }
  const again = (): void => {
    void open(parts);
  };
  try {
    const shared = await readSharedPage(apiUrl, share);
    if (shared === null) {
      say(parts, GONE, null);
      return;
    }
    show(parts, artifactFrameUrl, shared, await readFile(shared.url));
  } catch (failure) {
    // Too many links read from one address in a short while: the link is fine, the visitor waits.
    say(parts, failure instanceof ApiError && failure.status === TOO_MANY_REQUESTS ? BUSY : UNREAD, again);
  }
}

const parts = findParts();
if (parts !== null) {
  void open(parts);
}
