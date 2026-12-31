/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The frame an `html` card runs in: the two documents it is made of, and the policy that confines it.
 *
 * A card's document is code the agent wrote, and what an agent writes can be steered by what it
 * read, so the document is given nothing to lose and no way to send anything anywhere:
 *
 * - **No origin.** The frame is sandboxed with scripts allowed and nothing else, so it has an
 *   origin of its own: it cannot read the page, its cookies, or its storage, open a window, or
 *   navigate the tab.
 * - **No network.** A content security policy allows inline script and style, and pictures and
 *   sound from `data:`, `blob:`, and the exact addresses of the card's own files. Nothing else
 *   loads: no fetch, no socket, no beacon, no remote image, script, style, font, or frame.
 * - **No way out by leaving.** A sandboxed frame may still navigate itself, and a navigation
 *   carries whatever its address says. So the card's document is not the frame the page embeds:
 *   it is a frame inside that one. The outer frame is a shell whose policy allows no frame to
 *   load anything (`frame-src 'none'`), and a navigation of the inner frame is checked against
 *   the policy of the document that embeds it. The card's document is the shell's `srcdoc`,
 *   which that policy does not stop, and anywhere it tries to go is refused before a request is
 *   made. Both documents inherit the policy, so the card can embed nothing either.
 *
 * Where the shell comes from decides whether a card runs at all. A document a page writes into
 * a frame (`srcdoc`) also runs under the page's own policy, and a site that keeps its pages to
 * scripts from its own files, as the deployed site does (`netlify.toml`), thereby stops the
 * card's script; allowing inline script on the page to let cards through would undo that
 * protection for the page itself. So with a control plane connected, the shell is a document it
 * serves (`cardFrameUrl`, the control plane's `genui.CARD_FRAME`): it arrives with headers of its
 * own, answers to those and not to the page, and its policy is the one above. It holds nothing.
 * The page hands it the card's document by a message once it says it is ready ({@link handShell}),
 * and it takes one document, from the window that frames it alone. With no control plane (the demo in
 * development), the page writes the shell itself ({@link shellDocument}), which runs wherever
 * the page has no policy to pass down.
 *
 * What the card may do instead goes through the bridge (`bridge.ts`), whose source is written into
 * the document ahead of the agent's own, with the card's value and files. The page reaches the
 * card's window as the shell's only child frame, and takes messages from that window alone.
 *
 * A page the agent publishes for the project (`ArtifactViewer.tsx`, and `page/main.ts` for one made
 * public) runs in the same two documents
 * under a policy of its own, {@link policy} given the hosts the catalog lets such a page load
 * scripts, style sheets, and fonts from ({@link ArtifactHosts}) and letting it compile WebAssembly
 * it carries (`genui.artifact_frame_policy` says why that reaches nothing new), and its shell, where the
 * control plane serves it, is that policy's (`artifactFrameUrl`). Its document is the page as a browser
 * would show it ({@link pageDocument}): no theme, no font, and no bridge, white until it styles
 * itself, with each of its files' references (`moody-media://<name>`) written as the file's address.
 * The same page drawn small on the Screen (`WorkPage.tsx`) runs one script more ahead of its own,
 * {@link beSmall}, which has it draw fewer and smaller frames and make no sound.
 *
 * In both documents a video of one of the files is given the file's small picture as its poster,
 * and goes back to it when it ends, where the agent wrote it with none (`givePosters`): a film's
 * first or last frame may be black, and a frame of either is never left showing black. The policy
 * lets the pictures load as pictures, and nothing else.
 *
 * One thing of the person's a frame is given, a page's and a card's alike: Web MIDI
 * ({@link PAGE_ALLOW}), so a page the agent makes can be played from their keyboard. It reaches the
 * person's instruments, so the browser asks them, once for the site whose tab it is, and the frame
 * still has no network, so what is played goes nowhere. Permission is delegated one frame at a
 * time, so both layers must name it: the page on the shell, and the shell on the card's frame.
 *
 * The frame is made to look like the conversation: the site's design tokens are read from the
 * page as it is styled now and given to the document as `--moody-*` variables
 * ({@link THEME}), over a small sheet that sets the page's type and gives buttons, fields, and
 * sliders the conversation's look, and the page's own font file is handed in as a `data:`
 * address, since the frame could not fetch it. The document's background is left clear, so the
 * card's own surface shows through and the frame has no edge.
 * @module
 */
import { isRecord } from '../../lib/narrow';
import { bridge, type BridgeInit } from './bridge';
import type { ArtifactHosts } from './catalog';
import type { UiMedia } from './tree';

/** The variables a card's document is given, each from one of the site's tokens (`styles.css`). */
export const THEME: Readonly<Record<string, string>> = {
  '--moody-bg': '--color-ink-950',
  '--moody-surface': '--color-ink-800',
  '--moody-raised': '--color-ink-700',
  '--moody-line': '--color-line',
  '--moody-line-strong': '--color-line-strong',
  '--moody-fg': '--color-fg',
  '--moody-soft': '--color-soft',
  '--moody-muted': '--color-muted',
  '--moody-faint': '--color-faint',
  '--moody-lime': '--color-lime',
  '--moody-lavender': '--color-lavender',
  '--moody-ok': '--color-ok',
  '--moody-warn': '--color-warn',
  '--moody-bad': '--color-bad',
  '--moody-info': '--color-info',
  '--moody-link': '--color-link',
  '--moody-link-hover': '--color-link-hover',
  '--moody-font': '--font-sans',
  '--moody-mono': '--font-mono',
};

/** The `allow` of each frame between the page and a card's or a published page's document. */
export const PAGE_ALLOW = 'midi';

/**
 * The clear band around a card's document, in pixels: room for a focus ring on a control that
 * sits at the document's edge, which the frame would otherwise cut off. The page widens the frame
 * by as much on every side (`HtmlCard.tsx`), so the document still lines up with the card.
 */
export const FRAME_GUTTER = 4;

/** The sheet under a card's own styles: the conversation's type, and its look for native controls. */
const BASE_STYLE = `
:root{color-scheme:dark}
*,*::before,*::after{box-sizing:border-box}
html{background:transparent;color:var(--moody-fg);font-family:var(--moody-font);font-size:14px;line-height:1.5;-webkit-font-smoothing:antialiased;overflow-x:hidden}
body{margin:0;padding:${FRAME_GUTTER}px}
canvas,img,svg,video{max-width:100%}
button{min-height:2.1rem;padding:0 .8rem;border:1px solid var(--moody-line-strong);border-radius:.5rem;background:var(--moody-raised);color:var(--moody-fg);font:inherit;font-weight:600;cursor:pointer}
button:hover{border-color:var(--moody-muted)}
button:disabled{opacity:.5;cursor:default}
input:not([type]),input[type=text],input[type=number],select,textarea{min-height:2.1rem;padding:0 .6rem;border:1px solid var(--moody-line-strong);border-radius:.5rem;background:var(--moody-surface);color:var(--moody-fg);font:inherit}
textarea{padding:.5rem .6rem}
label{color:var(--moody-soft);font-size:.8125rem}
a{color:var(--moody-link);text-decoration:none}
a:hover{color:var(--moody-link-hover)}
a:focus-visible{outline:2px solid var(--moody-link);outline-offset:2px}
input[type=checkbox],input[type=radio]{accent-color:var(--moody-lime)}
input[type=range]{width:100%;height:1.25rem;margin:0;background:transparent;cursor:pointer;-webkit-appearance:none;appearance:none}
input[type=range]::-webkit-slider-runnable-track{height:.25rem;background:linear-gradient(to right,var(--moody-lime) var(--moody-fill,0%),var(--moody-line-strong) var(--moody-fill,0%))}
input[type=range]::-moz-range-track{height:.25rem;background:linear-gradient(to right,var(--moody-lime) var(--moody-fill,0%),var(--moody-line-strong) var(--moody-fill,0%))}
input[type=range]::-webkit-slider-thumb{width:.9rem;height:.9rem;margin-top:-.325rem;border:2px solid var(--moody-bg);border-radius:.15rem;background:var(--moody-fg);box-shadow:0 0 0 1px var(--moody-line-strong);-webkit-appearance:none;appearance:none}
input[type=range]::-moz-range-thumb{width:.65rem;height:.65rem;border:2px solid var(--moody-bg);border-radius:.15rem;background:var(--moody-fg);box-shadow:0 0 0 1px var(--moody-line-strong)}
:focus-visible{outline:2px solid var(--moody-lime);outline-offset:2px}
::selection{background:var(--moody-lime);color:var(--moody-bg)}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important}}
`;

/** The shell's own sheet: its one frame fills it. */
const SHELL_STYLE = ':root{color-scheme:dark}html,body{height:100%;margin:0;background:transparent}iframe{display:block;width:100%;height:100%;border:0}';

/** What a font file handed to the frame is: the family it is, and its `data:` address. */
export interface FrameFont {
  family: string;
  address: string;
}

/**
 * Writes a string as the value of a double-quoted HTML attribute.
 *
 * @param value The string.
 * @returns The string with the two characters that would end or alter the attribute escaped.
 */
function attribute(value: string): string {
  return value.replaceAll('&', '&amp;').replaceAll('"', '&quot;');
}

/**
 * Writes one of a card's files as a source the policy allows.
 *
 * A policy's source is an address without its query, and `;` and `,` would end it, so the query
 * is dropped (a path that ends without a slash matches that one file, whatever its query) and
 * those two are encoded.
 *
 * @param url The file's address.
 * @returns The source, or `null` for an address that is not `http` or `https`.
 */
function source(url: string): string | null {
  try {
    const parsed = new URL(url, window.location.href);
    if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
      return null;
    }
    return `${parsed.origin}${parsed.pathname}`.replaceAll(';', '%3B').replaceAll(',', '%2C');
  } catch {
    return null;
  }
}

/** A host name as a policy may carry it: nothing that could end or widen a source. */
const HOST = /^[a-z0-9.-]+$/i;

/**
 * Writes hosts as sources of a policy, each over HTTPS.
 *
 * @param hosts The bare host names.
 * @returns The sources, each after a space, or the empty string for none.
 */
function hostSources(hosts: readonly string[]): string {
  return hosts
    .filter((host) => HOST.test(host))
    .map((host) => ` https://${host}`)
    .join('');
}

/**
 * Writes the policy a card's frame, or a published page's, runs under.
 *
 * @param media The files, the only addresses pictures and sound may load from, and their small
 *   pictures, which a video is given as its poster (`givePosters`).
 * @param hosts For a published page, where it may also load scripts, style sheets, and fonts, and
 *   with them `'wasm-unsafe-eval'`, so WebAssembly it carries compiles; `null` for a card, which
 *   loads none and compiles none.
 * @returns The content security policy.
 */
export function policy(media: readonly UiMedia[], hosts: ArtifactHosts | null = null): string {
  const files = [...new Set(media.map((file) => source(file.url)).filter((one) => one !== null))].join(' ');
  const pictures = [
    ...new Set(media.flatMap((file) => [source(file.url), file.thumb_url === undefined ? null : source(file.thumb_url)])),
  ]
    .filter((one) => one !== null)
    .join(' ');
  return [
    "default-src 'none'",
    `script-src 'unsafe-inline'${hosts === null ? '' : ` 'wasm-unsafe-eval'`}${hostSources(hosts?.scripts ?? [])}`,
    `style-src 'unsafe-inline'${hostSources(hosts?.styles ?? [])}`,
    `img-src data: blob: ${pictures}`.trim(),
    `media-src data: blob: ${files}`.trim(),
    `font-src data:${hostSources(hosts?.fonts ?? [])}`,
    "frame-src 'none'",
    "form-action 'none'",
    "base-uri 'none'",
  ].join('; ');
}

/**
 * Reads the site's tokens as the variables a card's document is given.
 *
 * @returns The declarations of `:root`, one per variable of {@link THEME} the page defines.
 */
export function themeDeclarations(): string {
  const styles = window.getComputedStyle(document.documentElement);
  return Object.entries(THEME)
    .map(([name, token]) => [name, styles.getPropertyValue(token).trim()])
    .filter(([, value]) => value !== '')
    .map(([name, value]) => `${name}:${value}`)
    .join(';');
}

/**
 * Gives each of a card's files the address the frame loads it from.
 *
 * @param media The card's files.
 * @returns The addresses by name, each absolute, since the frame has no address of its own to resolve against.
 */
export function mediaAddresses(media: readonly UiMedia[]): Record<string, string> {
  return Object.fromEntries(
    media.map((file): [string, string] => {
      try {
        return [file.name, new URL(file.url, window.location.href).href];
      } catch {
        return [file.name, file.url];
      }
    }),
  );
}

/**
 * Gives the small picture of each of a card's or a page's videos by the address the frame loads the video from.
 *
 * @param media The files.
 * @returns The pictures' addresses, absolute, by their videos' addresses as {@link mediaAddresses} writes them.
 */
export function posterAddresses(media: readonly UiMedia[]): Record<string, string> {
  const addresses = mediaAddresses(media);
  return Object.fromEntries(
    media.flatMap((file): [string, string][] => {
      const address = addresses[file.name];
      if (file.kind !== 'video' || file.thumb_url === undefined || address === undefined) {
        return [];
      }
      try {
        return [[address, new URL(file.thumb_url, window.location.href).href]];
      } catch {
        return [];
      }
    }),
  );
}

/**
 * What a card's or a published page's document runs before the agent's own: each video of one of
 * its files gets that file's picture as its poster, and goes back to it when it ends.
 *
 * The agent writes the video element, and one it writes without a poster shows nothing, or the
 * film's first frame, which may be black, before it plays, and rests on its last frame, which may
 * be black too, once it ends. So a video whose address (its own `src`, or its first `source`'s) is
 * one of the files' is given the file's picture where the agent gave it none, as it is parsed or
 * whenever a script adds it or sets its address (a mutation observer, which sees the parser's
 * insertions as well as a script's), and one given its picture here is loaded again when it ends
 * without looping, which shows the picture again. A poster the agent wrote is left as it is, and
 * so is any other video.
 *
 * @param posters The pictures by their videos' addresses ({@link posterAddresses}).
 */
function givePosters(posters: Readonly<Record<string, string>>): void {
  const marked = 'data-moody-poster';
  const fit = (video: HTMLVideoElement): void => {
    if (video.hasAttribute('poster') && !video.hasAttribute(marked)) {
      return;
    }
    const address = video.getAttribute('src') ?? video.querySelector('source[src]')?.getAttribute('src') ?? '';
    const poster = Object.hasOwn(posters, address) ? posters[address] : undefined;
    if (poster === undefined) {
      return;
    }
    video.setAttribute(marked, '');
    if (video.getAttribute('poster') !== poster) {
      video.setAttribute('poster', poster);
    }
  };
  const sweep = (node: Node): void => {
    if (node instanceof HTMLVideoElement) {
      fit(node);
    } else if (node instanceof HTMLSourceElement && node.parentElement instanceof HTMLVideoElement) {
      fit(node.parentElement);
    }
    if (node instanceof Element) {
      node.querySelectorAll('video').forEach(fit);
    }
  };
  new MutationObserver((changes) => {
    for (const change of changes) {
      sweep(change.target);
      change.addedNodes.forEach(sweep);
    }
  }).observe(document, { childList: true, subtree: true, attributes: true, attributeFilter: ['src'] });
  document.addEventListener(
    'ended',
    (event) => {
      const video = event.target;
      if (video instanceof HTMLVideoElement && !video.loop && video.hasAttribute(marked)) {
        video.load();
      }
    },
    true,
  );
}

/**
 * Writes the script that runs {@link givePosters} in a document, or nothing where no file has a picture.
 *
 * @param posters The pictures by their videos' addresses.
 * @returns The script element, or the empty string.
 */
function postersScript(posters: Readonly<Record<string, string>>): string {
  if (Object.keys(posters).length === 0) {
    return '';
  }
  // The addresses sit in a script, where `<` could end it early: written as an escape, it cannot.
  return `<script>(${givePosters.toString()})(${JSON.stringify(posters).replaceAll('<', '\\u003c')});</script>`;
}

/**
 * Writes the document a card's code runs in.
 *
 * @param html The document the agent wrote, whole or a fragment.
 * @param init What the bridge starts with.
 * @param csp The frame's policy.
 * @param theme The declarations of the theme's variables.
 * @param font The page's font, where it could be read.
 * @param posters The pictures of the card's videos, by the videos' addresses ({@link posterAddresses}).
 * @returns The document: the policy, the theme, the bridge, and the posters, then the agent's own.
 */
export function cardDocument(
  html: string,
  init: BridgeInit,
  csp: string,
  theme: string,
  font: FrameFont | null,
  posters: Readonly<Record<string, string>> = {},
): string {
  const face =
    font === null
      ? ''
      : `@font-face{font-family:${JSON.stringify(font.family)};font-style:normal;font-weight:100 900;src:url("${font.address}")}`;
  // The card's value sits in a script, where `<` could end it early: written as an escape, it cannot.
  const start = JSON.stringify(init).replaceAll('<', '\\u003c');
  return [
    '<!doctype html><html lang="en"><head><meta charset="utf-8">',
    `<meta http-equiv="Content-Security-Policy" content="${attribute(csp)}">`,
    '<meta name="color-scheme" content="dark">',
    `<style>${face}:root{${theme}}${BASE_STYLE}</style>`,
    `<script>(${bridge.toString()})(${start});</script>`,
    postersScript(posters),
    '</head><body>',
    html,
    '</body></html>',
  ].join('');
}

/** How a published page refers to one of its files: `moody-media://` and the file's name. */
const MEDIA_REFERENCE = /moody-media:\/\/([a-z0-9][a-z0-9_-]*)/g;

/**
 * What a published page's document runs before the page's own: a link is answered here, never followed.
 *
 * The frame may go nowhere (the shell's policy refuses every address), and a page whose link was
 * followed is lost to the refusal's blank. That holds for a link to a place in the page itself
 * too: the document has no address of its own, so `#pricing` resolves against the shell's and is a
 * navigation like any other. So every click on a link is stopped before the browser acts on it,
 * and one to a place in the page (`#pricing`, or `#` and `#top` for its top) is scrolled to here.
 * A link that runs the page's own script (`javascript:`) is left to it, and the page's own handlers
 * still see every click.
 */
function stayOnPage(): void {
  window.addEventListener(
    'click',
    (event) => {
      const link = event.target instanceof Element ? event.target.closest('a[href], area[href]') : null;
      const href = link?.getAttribute('href')?.trim() ?? '';
      if (link === null || /^javascript:/i.test(href)) {
        return;
      }
      event.preventDefault();
      if (href.startsWith('#')) {
        const place = href.slice(1);
        const target =
          place === '' || place === 'top'
            ? document.documentElement
            : (document.getElementById(place) ?? document.getElementsByName(place)[0]);
        target?.scrollIntoView();
      }
    },
    true,
  );
}

/** How a published page is drawn small, which its document is told as it is written ({@link beSmall}). */
export interface SmallPage {
  /** How many of the screen's pixels one of the page's own takes, at the size it is shown. */
  ratio: number;
  /** Whether the page holds still after its opening, for a person who asked for less motion. */
  still: boolean;
}

/**
 * What a published page drawn small runs before its own scripts, so it costs little beside the
 * conversation, is never heard, and never takes the keyboard from it.
 *
 * - **Frames.** `requestAnimationFrame` lets the page draw 24 times a second at most. What the page
 *   asks for is kept here and run together on one of the browser's frames, as the browser runs its
 *   own: with that frame's time, what is asked for meanwhile waiting for the next, and what is
 *   canceled meanwhile not run. In between a timer sleeps, rather than the browser waking the page
 *   for every frame of the screen, and a frame is due a step after the last one was due, not after
 *   it ran, so a screen of any rate comes to 24. A page whose frames take long, in its own script or
 *   in what the browser draws of them, rests as long as each took, so the conversation it shares the
 *   thread and the graphics card with keeps at least half of both.
 * - **Pixels.** `devicePixelRatio` is the ratio at the size the page is shown, so a canvas sized by
 *   it has as many pixels as are seen. When that size changes the studio says so (`moodyRatio`), and
 *   the page hears `resize`, where one that follows the ratio reads it again.
 * - **Sound.** Every media element is muted and stays so, nothing reaches an audio context's
 *   output, and speech is not spoken. A browser refuses a page nobody pressed most of this already,
 *   but one may count a press on the studio around it.
 * - **Focus.** `focus()` does nothing, on an element and on the window. A frame that takes no pointer
 *   and no key (`inert`) can still take the focus from script, as a page does that waits for its keys,
 *   and what the person is typing in the studio would then go to the page.
 * - **Less motion.** Where the person asked for it, the page draws for two seconds once it has
 *   loaded, so it is seen as it opens, and then holds: no further frame, its animations and videos
 *   paused. A page resized after that gets one frame more, since a canvas given a new size is blank
 *   until it is drawn again.
 *
 * Once the page has loaded and has had a frame to draw in, it says so (`moodyPage`), and the studio
 * shows it.
 *
 * @param small How the page is drawn.
 */
export function beSmall(small: SmallPage): void {
  const step = 1000 / 24;
  const early = 6;
  const longest = 1000;
  const opening = 2000;
  // The studio is two windows up: the frame's parent is the shell that confines it.
  const studio = window.parent.parent;
  const clock = window.performance;
  const nextFrame = window.requestAnimationFrame.bind(window);
  const later = window.setTimeout.bind(window);

  const waiting = new Map<number, FrameRequestCallback>();
  let given = 0;
  let asked = false;
  let askedAt = 0;
  let due = 0;
  let opened: number | null = null;
  let held = false;
  const ask = (): void => {
    if (asked || held || waiting.size === 0) {
      return;
    }
    asked = true;
    const rest = due - early - clock.now();
    if (rest > 1) {
      later(next, rest);
    } else {
      next();
    }
  };
  const next = (): void => {
    askedAt = clock.now();
    nextFrame(draw);
  };
  const draw = (now: number): void => {
    due = (due + step < now ? now : due) + step;
    if (small.still && document.readyState === 'complete') {
      opened ??= now;
      held = now - opened >= opening;
    }
    const started = clock.now();
    for (const id of [...waiting.keys()]) {
      const callback = waiting.get(id);
      waiting.delete(id);
      try {
        callback?.(now);
      } catch (error) {
        window.reportError(error);
      }
    }
    const ended = clock.now();
    // A frame asked for comes at the screen's next one, unless the last is still being drawn.
    const took = Math.max(ended - started, started - askedAt - step);
    due = Math.max(due, ended + Math.min(longest, took));
    asked = false;
    ask();
  };
  window.requestAnimationFrame = (callback) => {
    given += 1;
    waiting.set(given, callback);
    ask();
    return given;
  };
  window.cancelAnimationFrame = (id) => {
    waiting.delete(id);
  };

  let { ratio } = small;
  Object.defineProperty(window, 'devicePixelRatio', { configurable: true, get: () => ratio });
  window.addEventListener('resize', () => {
    held = false;
    ask();
  });
  window.addEventListener('message', (event: MessageEvent<unknown>) => {
    const { data } = event;
    if (event.source !== studio || typeof data !== 'object' || data === null || !('moodyRatio' in data)) {
      return;
    }
    event.stopImmediatePropagation();
    if (typeof data.moodyRatio === 'number' && data.moodyRatio !== ratio) {
      ratio = data.moodyRatio;
      window.dispatchEvent(new Event('resize'));
    }
  });

  const wrap = (owner: object, name: string, around: (call: () => unknown, self: unknown, to: unknown) => unknown): void => {
    const native: unknown = Object.getOwnPropertyDescriptor(owner, name)?.value;
    if (typeof native === 'function') {
      const value = new Proxy(native, {
        apply: (target, self: unknown, args: unknown[]) =>
          around((): unknown => Reflect.apply(target, self, args), self, args[0]),
      });
      Object.defineProperty(owner, name, { configurable: true, writable: true, value });
    }
  };
  const muted = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'muted');
  const mute = (element: unknown): void => {
    muted?.set?.call(element, true);
  };
  Object.defineProperty(HTMLMediaElement.prototype, 'muted', { configurable: true, get: () => true, set: () => undefined });
  wrap(HTMLMediaElement.prototype, 'play', (call, element) => {
    mute(element);
    return call();
  });
  // One that plays by itself is never told to, but starts to load before it does.
  document.addEventListener(
    'loadstart',
    (event) => {
      if (event.target instanceof HTMLMediaElement) {
        mute(event.target);
      }
    },
    true,
  );
  wrap(AudioNode.prototype, 'connect', (call, _node, to) =>
    to instanceof AudioDestinationNode && !(to.context instanceof OfflineAudioContext) ? to : call(),
  );
  if ('speechSynthesis' in window) {
    wrap(SpeechSynthesis.prototype, 'speak', () => undefined);
  }

  for (const owner of [window, HTMLElement.prototype, SVGElement.prototype]) {
    wrap(owner, 'focus', () => undefined);
  }

  window.addEventListener('load', () => {
    nextFrame(() =>
      nextFrame(() => {
        studio.postMessage({ moodyPage: 'drawn' }, '*');
      }),
    );
    if (small.still) {
      later(() => {
        document.getAnimations().forEach((animation) => {
          animation.pause();
        });
        document.querySelectorAll('video').forEach((video) => {
          video.pause();
        });
      }, opening);
    }
  });
}

/**
 * Writes the document a published page runs as: the page as a browser would show it.
 *
 * Nothing of the studio's look goes in: no theme, no font, and no bridge, and the document is
 * light, so it starts white with the browser's own type until the page styles itself. What is
 * written ahead of the page keeps it in its frame ({@link stayOnPage}) and, for a page drawn small,
 * keeps it light and silent ({@link beSmall}). A whole document is written into the body as it is,
 * where the browser's parser keeps its head's styles, scripts, and title and merges its `html` and
 * `body` attributes into the ones here, as it does for a card's.
 *
 * @param html The page, whole or a fragment.
 * @param media The addresses of the page's files by name ({@link mediaAddresses}); a reference to a
 *   name the page does not carry is left as it is, which loads nothing.
 * @param csp The frame's policy.
 * @param posters The pictures of the page's videos, by the videos' addresses ({@link posterAddresses}).
 * @param small How the page is drawn small, or `null` for a page at its own size.
 * @returns The document.
 */
export function pageDocument(
  html: string,
  media: Readonly<Record<string, string>>,
  csp: string,
  posters: Readonly<Record<string, string>> = {},
  small: SmallPage | null = null,
): string {
  const page = html.replace(MEDIA_REFERENCE, (reference: string, name: string) =>
    Object.hasOwn(media, name) ? (media[name] ?? reference) : reference,
  );
  return [
    '<!doctype html><html><head><meta charset="utf-8">',
    `<meta http-equiv="Content-Security-Policy" content="${attribute(csp)}">`,
    '<meta name="color-scheme" content="light">',
    `<script>(${stayOnPage.toString()})();</script>`,
    small === null ? '' : `<script>(${beSmall.toString()})(${JSON.stringify(small)});</script>`,
    postersScript(posters),
    '</head><body>',
    page,
    '</body></html>',
  ].join('');
}

/**
 * Writes the shell that confines a card's document: one frame, under the policy that lets it go nowhere.
 *
 * @param card The card's document.
 * @param csp The frame's policy.
 * @param title What the card is, for the frame's accessible name.
 * @returns The shell's document.
 */
export function shellDocument(card: string, csp: string, title: string): string {
  return [
    '<!doctype html><html lang="en"><head><meta charset="utf-8">',
    `<meta http-equiv="Content-Security-Policy" content="${attribute(csp)}">`,
    '<meta name="color-scheme" content="dark">',
    `<style>${SHELL_STYLE}</style>`,
    '</head><body>',
    `<iframe sandbox="allow-scripts" allow="${PAGE_ALLOW}" title="${attribute(title)}" srcdoc="${attribute(card)}"></iframe>`,
    '</body></html>',
  ].join('');
}

/**
 * Hands a shell the control plane serves its document when the shell's own window says it is ready,
 * and at no other window's word.
 *
 * The shell has no origin to name, so the document goes to whatever stands in the frame, which
 * only the page and the shell itself could have changed.
 *
 * @param event A message the page received.
 * @param shell The shell's frame element.
 * @param page The document, or `null` while it is not built.
 * @param title What the document is, for the inner frame's accessible name.
 * @returns Whether the message was the shell's word that it is ready, which asks nothing more.
 */
export function handShell(event: MessageEvent<unknown>, shell: HTMLIFrameElement | null, page: string | null, title: string): boolean {
  const message = event.data;
  const frame = shell?.contentWindow ?? null;
  if (!isRecord(message) || message.moodyFrame !== 'ready' || frame === null || event.source !== frame) {
    return false;
  }
  if (page !== null) {
    frame.postMessage({ moodyFrame: 'open', document: page, title }, '*');
  }
  return true;
}

/** The page's font as the frame takes it, read once. */
let pageFont: Promise<FrameFont | null> | null = null;

/**
 * Reads the page's own font file as a `data:` address, for a frame that cannot fetch it.
 *
 * The file is the face of the page's first font family that covers basic Latin, found among the
 * page's style sheets, which the browser already holds, so reading it costs no download.
 *
 * @returns The font, or `null` where the page declares no such face or it cannot be read.
 */
export function readPageFont(): Promise<FrameFont | null> {
  pageFont ??= (async (): Promise<FrameFont | null> => {
    const wanted = window
      .getComputedStyle(document.documentElement)
      .getPropertyValue('--font-sans')
      .split(',')[0]
      ?.trim()
      .replace(/^["']|["']$/g, '');
    if (wanted === undefined || wanted === '') {
      return null;
    }
    for (const sheet of document.styleSheets) {
      let rules: CSSRuleList;
      try {
        rules = sheet.cssRules;
      } catch {
        // A sheet from another origin keeps its rules to itself.
        continue;
      }
      for (const rule of rules) {
        if (!(rule instanceof CSSFontFaceRule)) {
          continue;
        }
        const family = rule.style.getPropertyValue('font-family').trim().replace(/^["']|["']$/g, '');
        const covers = rule.style.getPropertyValue('unicode-range');
        const address = /url\(["']?([^"')]+)["']?\)/.exec(rule.style.getPropertyValue('src'))?.[1];
        if (family !== wanted || address === undefined || !(covers === '' || /U\+0{1,4}-0{0,2}FF/i.test(covers))) {
          continue;
        }
        try {
          const file = await (await fetch(new URL(address, sheet.href ?? window.location.href))).blob();
          const read = new FileReader();
          const loaded = new Promise<string | null>((resolve) => {
            read.onload = () => {
              resolve(typeof read.result === 'string' ? read.result : null);
            };
            read.onerror = () => {
              resolve(null);
            };
          });
          read.readAsDataURL(file);
          const data = await loaded;
          return data === null ? null : { family, address: data };
        } catch {
          return null;
        }
      }
    }
    return null;
  })();
  return pageFont;
}
