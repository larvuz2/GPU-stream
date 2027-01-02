/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The document a web creation runs as on the stage, the same creation written to one file that runs
 * anywhere.
 *
 * On the stage a page is shown in the two frames every page the agent makes is shown in
 * (`studio/ui/sandbox.ts`): a shell with no origin that may load no frame, and in it the page,
 * sandboxed with scripts and nothing else. Its policy allows inline scripts and styles, scripts,
 * style sheets, and fonts of the hosts the card catalog names, and pictures and sound from `data:`
 * and `blob:` alone, so unlike a published page it can fetch no picture either, and so has no way
 * to tell anyone what it heard. Files of the project are written into it (`moody-media://<name>`).
 *
 * The music kit (`soundmap/`) is put where the page loads it, by any address that ends in
 * `soundmap.js`, or ahead of everything where it loads none, so one file runs here and elsewhere.
 * On the stage the camera (`camera.ts`) goes in ahead of both; `scripts.ts` reads the two.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import { CATALOG } from '../../studio/ui/catalog';
import { pageDocument, policy } from '../../studio/ui/sandbox';

/** What the camera says to the stage. */
export type CameraMessage =
  | { moodyStage: 'here' }
  | { moodyStage: 'shot'; id: number; png: string; width: number; height: number }
  | { moodyStage: 'shot'; id: number; error: string }
  | { moodyStage: 'error'; error: string };

/** The longest an error of a page's is read. */
const ERROR_LENGTH = 300;

/**
 * Reads what the camera says. The page can say it too, so nothing of it is taken for true but that
 * the page said it.
 *
 * @param data What the message carries.
 * @returns It, or `null` for anything else.
 */
export function cameraMessage(data: unknown): CameraMessage | null {
  if (!isRecord(data)) {
    return null;
  }
  if (data.moodyStage === 'here') {
    return { moodyStage: 'here' };
  }
  if (data.moodyStage === 'error' && isString(data.error)) {
    return { moodyStage: 'error', error: data.error.slice(0, ERROR_LENGTH) };
  }
  if (data.moodyStage !== 'shot' || !isNumber(data.id)) {
    return null;
  }
  if (isString(data.error)) {
    return { moodyStage: 'shot', id: data.id, error: data.error.slice(0, ERROR_LENGTH) };
  }
  return isString(data.png) && data.png.startsWith('data:image/png;base64,') && isNumber(data.width) && isNumber(data.height)
    ? { moodyStage: 'shot', id: data.id, png: data.png, width: data.width, height: data.height }
    : null;
}

/** The scripts that go into a page. */
export interface Scripts {
  /** The music kit, which puts `SoundMap` on the page's window. */
  kit: string;
  /** What adds the looks and the mappings to it, for a page that loads `soundmap-maps.js`. */
  maps: string;
  /** The camera. */
  camera: string;
  /** What runs a page that left the stage (`outside.ts`). */
  outside: string;
}

/** A page's own loading of the kit. */
const KIT_TAG = /<script\b[^>]*\bsrc\s*=\s*["']?[^"'>]*soundmap(?:\.min)?\.js[^>]*>\s*<\/script\s*>/gi;

/** A page's own loading of the kit's looks and mappings. */
const MAPS_TAG = /<script\b[^>]*\bsrc\s*=\s*["']?[^"'>]*soundmap-maps\.js[^>]*>\s*<\/script\s*>/gi;

/** A script written into a page, which nothing in its text can end early. */
function inline(text: string): string {
  return `<script>${text.replace(/<\/(script)/gi, '<\\/$1').replaceAll('<!--', '<\\!--')}</script>`;
}

/** Data written into a page, for the kit to read. */
function data(id: string, value: unknown): string {
  return `<script type="application/json" id="${id}">${JSON.stringify(value).replaceAll('<', '\\u003c')}</script>`;
}

/**
 * Puts the kit into a page in place of its own loading of it, or ahead of the page where there is
 * none. The start of a whole document stays its start: what goes ahead goes into its head.
 *
 * @param html The page.
 * @param kit The kit.
 * @param more What goes in ahead of it.
 * @param after What goes in behind it.
 * @returns The page.
 */
export function withKit(html: string, kit: string, more = '', after = ''): string {
  const asked = html.split(KIT_TAG);
  if (asked.length > 1) {
    return `${asked[0] ?? ''}${more}${inline(kit)}${after}${asked.slice(1).join('')}`;
  }
  const head = /<head\b[^>]*>/i.exec(html) ?? /<html\b[^>]*>/i.exec(html) ?? /^\s*<!doctype[^>]*>/i.exec(html);
  const at = head === null ? 0 : head.index + head[0].length;
  return `${html.slice(0, at)}${more}${inline(kit)}${after}${html.slice(at)}`;
}

/** Words of a page that may be set from outside it. */
export interface PageWords {
  /** Its element's `id`. */
  id: string;
  /** What a person calls them. */
  label: string;
  text: string;
}

/** An element that holds text alone and says by `data-stage-words="<label>"`, after its `id`, that it may be set. */
const WORDS = /(<[a-z][\w-]*\b[^<>]*\bid="([\w-]+)"[^<>]*\bdata-stage-words="([^"]*)"[^<>]*>)([^<]*)(?=<\/)/gi;

/** The characters markup gives a meaning, as it writes them. */
const WRITTEN: Readonly<Record<string, string>> = { '&': '&amp;', '<': '&lt;', '>': '&gt;' };

/**
 * The words of a page that may be set.
 *
 * @param html The page.
 * @returns Them, in the page's order.
 */
export function wordsOfPage(html: string): PageWords[] {
  const read = (text: string): string => Object.entries(WRITTEN).reduceRight((left, [plain, written]) => left.replaceAll(written, plain), text);
  return [...html.matchAll(WORDS)].map(([, , id = '', label = '', text = '']) => ({ id, label: read(label) || id, text: read(text) }));
}

/**
 * Sets words of a page.
 *
 * @param html The page.
 * @param words The text, by the element's `id`; what the page has not is passed over.
 * @returns The page.
 */
export function withWords(html: string, words: Readonly<Record<string, string>>): string {
  return html.replace(WORDS, (whole: string, tag: string, id: string) => (Object.hasOwn(words, id) ? `${tag}${(words[id] ?? '').replace(/[&<>]/g, (one) => WRITTEN[one] ?? one)}` : whole));
}

/** A picture or a video a page names as a file beside itself: in quotes, in `url()`, or bare in an attribute. */
const BESIDE = /(["'(=])(?:\.\/)?(\w[\w .-]*\.(?:png|jpe?g|webp|gif|avif|svg|mp4|webm))(?=["')\s>])/gi;

/**
 * The files a page names as lying beside it.
 *
 * @param html The page.
 * @returns Their names, each once.
 */
export function namedBeside(html: string): string[] {
  return [...new Set([...html.matchAll(BESIDE)].flatMap((match) => match[2] ?? []))];
}

/**
 * Has a page name files beside it the way the stage gives it files.
 *
 * @param html The page.
 * @param media The name after `moody-media://` of each file there is, by the file's own name.
 * @returns The page.
 */
export function besideNamed(html: string, media: Readonly<Record<string, string>>): string {
  return html.replace(BESIDE, (whole: string, ahead: string, file: string) => (Object.hasOwn(media, file) ? `${ahead}moody-media://${media[file] ?? ''}` : whole));
}

/** Puts the looks and the mappings into a page where it loads them. */
function withMaps(html: string, maps: string): string {
  return html.replace(MAPS_TAG, () => inline(maps));
}

/**
 * Writes the document a page runs as on the stage.
 *
 * @param html The page.
 * @param files The project's files it shows, as `data:` addresses by name.
 * @param use The scripts.
 * @returns The document.
 */
export function stageDocument(html: string, files: Readonly<Record<string, string>>, use: Scripts): string {
  // A document of another color scheme than its frame is given an opaque ground, which would hide the film under it.
  return pageDocument(`<style>:root{color-scheme:dark}</style>${inline(use.camera)}${withKit(withMaps(html, use.maps), use.kit)}`, files, policy([], CATALOG.artifact ?? null));
}

/** What goes with a page that leaves the stage. */
export interface Packed {
  /** The control track. */
  track: unknown;
  /** What moves each knob. */
  bindings: Record<string, unknown>;
  /** Where the knobs rest. */
  values: Record<string, number>;
  /** The finished sound as a WAV in base64, where it goes too. */
  sound: string | null;
}

/**
 * Writes a page as one file that runs by itself: the kit, the control track, the mappings, and the
 * files it shows in it. The kit reads the track and the mappings where no stage speaks to it.
 *
 * @param html The page.
 * @param files The project's files it shows, as `data:` addresses by name.
 * @param use The scripts.
 * @param packed What goes with it.
 * @returns The file's text.
 */
export function packedPage(html: string, files: Readonly<Record<string, string>>, use: Scripts, packed: Packed): string {
  const shown = html.replace(/moody-media:\/\/([a-z0-9][a-z0-9_-]*)/g, (reference: string, name: string) => (Object.hasOwn(files, name) ? (files[name] ?? reference) : reference));
  const sound = packed.sound === null ? '' : `<script type="audio/wav" id="soundmap-sound">${packed.sound}</script>`;
  const kept = [data('soundmap-control', packed.track), data('soundmap-bindings', packed.bindings), data('soundmap-values', packed.values), sound].join('');
  return withKit(withMaps(shown, use.maps), use.kit, kept, inline(use.outside));
}
