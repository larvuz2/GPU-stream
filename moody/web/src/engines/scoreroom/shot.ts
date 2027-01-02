/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A picture of the page: the film strip and the program in its frame, as they stand.
 *
 * A browser gives a page no picture of itself, so each document is copied with its computed
 * styles written onto its elements, and drawn as an SVG `foreignObject`, which a canvas takes.
 * An SVG drawn as a picture runs nothing and loads nothing, so what would be loaded is put in as
 * data: canvases and the film's frame as PNGs, and the fonts in use as `data:` faces. What an
 * element draws before and after itself has no element to copy, so its styles go in a sheet of
 * the copy's own. The site's content policy allows `data:` pictures
 * and nothing this needs beyond them; a `data:` address, unlike a `blob:` one, leaves the canvas
 * readable.
 * @module
 */

/** The styles copied onto each element: what places and colors it. */
const STYLES = [
  'accent-color', 'appearance', 'clip-path', 'filter', 'mask-image', 'mask-size', 'align-content', 'align-items', 'align-self', 'aspect-ratio', 'background-color', 'background-image', 'background-position',
  'background-size', 'background-repeat', 'border-bottom-color', 'border-bottom-style', 'border-bottom-width', 'border-left-color',
  'border-left-style', 'border-left-width', 'border-right-color', 'border-right-style', 'border-right-width', 'border-top-color',
  'border-top-style', 'border-top-width', 'border-radius', 'bottom', 'box-shadow', 'box-sizing', 'color', 'column-gap', 'display',
  'fill', 'stroke-linecap', 'stroke-dasharray', 'stroke-dashoffset', 'flex-basis', 'flex-direction', 'flex-grow', 'flex-shrink', 'flex-wrap', 'font-family', 'font-size', 'font-style',
  'font-variant-numeric', 'font-weight', 'gap', 'grid-area', 'grid-auto-flow', 'grid-template-columns', 'grid-template-rows',
  'height', 'justify-content', 'justify-items', 'justify-self', 'left', 'letter-spacing', 'line-height', 'margin-bottom',
  'margin-left', 'margin-right', 'margin-top', 'max-height', 'max-width', 'min-height', 'min-width', 'object-fit', 'opacity',
  'outline', 'overflow', 'overflow-x', 'overflow-y', 'padding-bottom', 'padding-left', 'padding-right', 'padding-top', 'position',
  'right', 'row-gap', 'stroke', 'stroke-width', 'text-align', 'text-overflow', 'text-transform', 'top', 'transform',
  'transform-origin', 'vertical-align', 'visibility', 'white-space', 'width', 'z-index', 'translate', 'scale', 'rotate', 'transform-style',
  'perspective', 'perspective-origin', 'backface-visibility', 'mix-blend-mode', 'isolation', 'text-shadow', 'text-decoration-line',
  'background-clip', '-webkit-text-fill-color', '-webkit-text-stroke-color', '-webkit-text-stroke-width',
] as const;

/** A computed style as one declaration block. */
function declarations(computed: CSSStyleDeclaration): string {
  return STYLES.map((name) => `${name}:${computed.getPropertyValue(name)}`).join(';');
}

/**
 * Writes an element's computed styles onto its copy, and those of what it draws before and after
 * itself into the copy's sheet.
 *
 * @param source The element.
 * @param copy Its copy.
 * @param view The element's window.
 * @param sheet The rules of the copy's sheet.
 */
function dress(source: Element, copy: Element, view: Window, sheet: string[]): void {
  copy.setAttribute('style', declarations(view.getComputedStyle(source)));
  for (const pseudo of ['::before', '::after']) {
    const computed = view.getComputedStyle(source, pseudo);
    const content = computed.getPropertyValue('content');
    if (content !== 'none' && content !== 'normal' && content !== '') {
      const mark = copy.getAttribute('data-shot') ?? String(sheet.length);
      copy.setAttribute('data-shot', mark);
      sheet.push(`[data-shot="${mark}"]${pseudo}{content:${content};${declarations(computed)}}`);
    }
  }
}

/** The fonts already read, by their address. */
const fonts = new Map<string, Promise<string>>();

/** A font file as a `data:` address. */
function fontData(address: string): Promise<string> {
  let read = fonts.get(address);
  if (read === undefined) {
    read = fetch(address)
      .then((response) => response.blob())
      .then(
        (blob) =>
          new Promise<string>((resolve) => {
            const reader = new FileReader();
            reader.addEventListener('load', () => {
              resolve(typeof reader.result === 'string' ? reader.result : '');
            });
            reader.readAsDataURL(blob);
          }),
      );
    fonts.set(address, read);
  }
  return read;
}

/**
 * The faces a document has loaded, with their files put in them.
 *
 * @param of The document.
 * @returns The `@font-face` rules.
 */
async function faces(of: Document): Promise<string[]> {
  const bare = (family: string): string => family.replace(/["']/g, '');
  const loaded = new Set([...of.fonts].filter((face) => face.status === 'loaded').map((face) => `${bare(face.family)}|${face.weight}|${face.style}|${face.unicodeRange}`));
  const wanted: Promise<string>[] = [];
  for (const styles of of.styleSheets) {
    for (const rule of styles.cssRules) {
      const view = of.defaultView;
      if (view === null || !(rule instanceof view.CSSFontFaceRule)) {
        continue;
      }
      const value = (name: string, otherwise: string): string => rule.style.getPropertyValue(name) || otherwise;
      const key = `${bare(value('font-family', ''))}|${value('font-weight', 'normal')}|${value('font-style', 'normal')}|${value('unicode-range', 'U+0-10FFFF')}`;
      const url = /url\(["']?([^"')]+)["']?\)/.exec(value('src', ''))?.[1];
      if (url !== undefined && loaded.has(key)) {
        const address = new URL(url, styles.href ?? of.baseURI).href;
        wanted.push(
          fontData(address).then((data) => rule.cssText.replace(/src:[^;]+;/, `src: url("${data}");`)),
        );
      }
    }
  }
  return Promise.all(wanted);
}

/**
 * A still of what a canvas or a video shows.
 *
 * @param source The canvas or video.
 * @returns A PNG as a `data:` address, or `null` where it shows nothing.
 */
function still(source: HTMLCanvasElement | HTMLVideoElement): string | null {
  const width = 'videoWidth' in source ? source.videoWidth : source.width;
  const height = 'videoHeight' in source ? source.videoHeight : source.height;
  if (width === 0 || height === 0) {
    return null;
  }
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  canvas.getContext('2d')?.drawImage(source, 0, 0);
  return canvas.toDataURL('image/png');
}

/** What an element draws: its shadow tree where it has one, and a slot what was put into it. */
function drawnIn(source: Element, view: Window & typeof globalThis): Iterable<Node> {
  if (source.shadowRoot !== null) {
    return source.shadowRoot.childNodes;
  }
  const assigned = source instanceof view.HTMLSlotElement ? source.assignedNodes() : [];
  return assigned.length > 0 ? assigned : source.childNodes;
}

/**
 * Copies an element and what it holds, dressed as it stands, leaving out what is not drawn.
 *
 * @param source The element.
 * @param into The document the copy is made in.
 * @param sheet The rules of the copy's sheet.
 * @returns The copy, or `null` for an element that draws nothing.
 */
export function copyOf(source: Element, into: Document, sheet: string[]): Node | null {
  const view = source.ownerDocument.defaultView;
  const tag = source.localName;
  if (view === null || ['script', 'style', 'link', 'iframe', 'noscript', 'dialog'].includes(tag)) {
    return null;
  }
  if (view.getComputedStyle(source).display === 'none') {
    return null;
  }
  if (source instanceof view.HTMLCanvasElement || source instanceof view.HTMLVideoElement) {
    const shown = still(source);
    const image = into.createElement('img');
    dress(source, image, view, sheet);
    if (shown !== null) {
      image.setAttribute('src', shown);
    }
    return image;
  }
  const copy = into.importNode(source, false);
  dress(source, copy, view, sheet);
  if (source instanceof view.HTMLInputElement) {
    copy.setAttribute('value', source.value);
  }
  for (const child of drawnIn(source, view)) {
    if (child.nodeType === Node.TEXT_NODE) {
      copy.appendChild(into.createTextNode(child.textContent ?? ''));
    } else if (child instanceof view.Element) {
      const made = copyOf(child, into, sheet);
      if (made !== null) {
        copy.appendChild(made);
      }
    }
  }
  return copy;
}

/**
 * Draws one document at a place on a canvas.
 *
 * @param of The document.
 * @param onto The canvas's context.
 * @param x Where its left edge goes.
 * @param y Where its top edge goes.
 * @param width Its width.
 * @param height Its height.
 */
async function paint(of: Document, onto: CanvasRenderingContext2D, x: number, y: number, width: number, height: number): Promise<void> {
  const into = document.implementation.createHTMLDocument('');
  const sheet = await faces(of);
  const body = copyOf(of.body, into, sheet);
  if (body === null) {
    return;
  }
  const styles = into.createElement('style');
  styles.textContent = sheet.join('\n');
  body.insertBefore(styles, body.firstChild);
  const markup = new XMLSerializer().serializeToString(body);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}"><foreignObject width="100%" height="100%">${markup}</foreignObject></svg>`;
  const image = new Image();
  image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
  await image.decode();
  onto.drawImage(image, x, y);
}

/**
 * Takes a picture of the page.
 *
 * @param program The frame the program runs in.
 * @returns A PNG as base64, at one picture pixel for each page pixel.
 */
export async function pictureOfPage(program: HTMLIFrameElement): Promise<{ pngBase64: string; width: number; height: number }> {
  const canvas = document.createElement('canvas');
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
  const context = canvas.getContext('2d');
  if (context === null) {
    throw new Error('This browser gives no picture of the page.');
  }
  context.fillStyle = getComputedStyle(document.body).backgroundColor;
  context.fillRect(0, 0, canvas.width, canvas.height);
  await paint(document, context, 0, 0, canvas.width, canvas.height);
  const inner = program.contentDocument;
  if (inner !== null) {
    const place = program.getBoundingClientRect();
    context.save();
    context.beginPath();
    context.rect(place.x, place.y, place.width, place.height);
    context.clip();
    context.fillStyle = getComputedStyle(inner.body).backgroundColor;
    context.fillRect(place.x, place.y, place.width, place.height);
    await paint(inner, context, place.x, place.y, Math.round(place.width), Math.round(place.height));
    context.restore();
  }
  return { pngBase64: canvas.toDataURL('image/png').replace(/^data:image\/png;base64,/, ''), width: canvas.width, height: canvas.height };
}
