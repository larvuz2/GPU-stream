/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the stage runs in the page it shows, ahead of the page's own scripts: a camera, since
 * nothing outside a frame of another origin can read its picture, and word of the page's errors. It
 * says first that it is there, by which the stage tells a page that never ran from one that ran and
 * does not follow the music.
 *
 * The stage asks for a picture by a message (`moodyShot`). It is taken inside one of the browser's
 * frames, after the page has drawn its own, where a WebGL canvas still holds what it drew, and two
 * frames after the question, so that the moment the stage set just before is on screen.
 *
 * A page whose one canvas fills the window is pictured from that canvas. Any other is copied as
 * it stands, element by element with its computed styles and a still of each canvas and video
 * (`shot.ts`), and that copy is drawn as an image. Two things are missing from such a picture,
 * because this frame may not read them: images and fonts that came from another host.
 *
 * It also stands between the page and the browser's frames, so that the stage can have the page drawn
 * less often where the music would suffer for it (`moodyPace`, `pace.ts`).
 *
 * And it takes from the page's window the one way out that no policy closes, a connection between
 * browsers (`RTCPeerConnection`). A page that looks for another window to take it from still finds
 * one, so this keeps a page from telling by carelessness, and not by intent.
 *
 * The camera runs in a page that may be anyone's and can be rewritten by it, so what it answers is
 * the page's word and no more: the stage takes it as a file to write, and reads it as a PNG.
 *
 * The file is built by itself and handed to the page as text (`stagePage.ts`).
 * @module
 */
import { isNumber, isRecord } from '../../lib/narrow';
import { paced } from './pace';
import { copyOf } from './shot';
import type { CameraMessage } from './stagePage';

/** The widest and tallest a picture is, in pixels. */
const MOST = 3840;

/** The computed color of an element with no ground. */
const CLEAR = 'rgba(0, 0, 0, 0)';

/** The `@font-face` rules the page carries itself, which an image of it may use. */
function ownFaces(): string[] {
  return [...document.styleSheets].flatMap((sheet) => {
    try {
      return [...sheet.cssRules].filter((rule) => rule instanceof CSSFontFaceRule).map((rule) => rule.cssText);
    } catch {
      // A sheet of another host keeps its rules to itself.
      return [];
    }
  });
}

/** The page's canvas, where it has one that fills the window and shows nothing else. */
function onlyCanvas(): HTMLCanvasElement | null {
  const canvases = [...document.querySelectorAll('canvas')].filter((canvas) => canvas.getBoundingClientRect().width > 0);
  const [canvas] = canvases;
  if (canvas === undefined || canvases.length > 1 || document.body.innerText.trim() !== '' || document.querySelector('img, video, svg') !== null) {
    return null;
  }
  const box = canvas.getBoundingClientRect();
  return box.width >= window.innerWidth * 0.98 && box.height >= window.innerHeight * 0.98 ? canvas : null;
}

/** Takes the picture, `width` pixels wide. */
async function shoot(width: number): Promise<{ png: string; width: number; height: number }> {
  const scale = width / window.innerWidth;
  const onto = document.createElement('canvas');
  onto.width = Math.min(MOST, Math.round(width));
  onto.height = Math.min(MOST, Math.round(window.innerHeight * scale));
  const context = onto.getContext('2d');
  if (context === null) {
    throw new Error('This browser gives no picture of the page.');
  }
  // A page with no ground is pictured with none, so that it can be laid over the film.
  context.fillStyle = [document.body, document.documentElement].map((element) => getComputedStyle(element).backgroundColor).find((color) => color !== CLEAR) ?? CLEAR;
  context.fillRect(0, 0, onto.width, onto.height);
  const canvas = onlyCanvas();
  if (canvas !== null) {
    context.drawImage(canvas, 0, 0, onto.width, onto.height);
  } else {
    // All of the page is read here, before anything is waited for: a canvas is blank once its frame is over.
    const into = document.implementation.createHTMLDocument('');
    const sheet = ownFaces();
    const body = copyOf(document.body, into, sheet);
    if (body === null) {
      throw new Error('The page shows nothing.');
    }
    const styles = into.createElement('style');
    styles.textContent = sheet.join('\n');
    body.insertBefore(styles, body.firstChild);
    const markup = new XMLSerializer().serializeToString(body);
    const image = new Image();
    image.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${window.innerWidth} ${window.innerHeight}" width="${onto.width}" height="${onto.height}"><foreignObject width="100%" height="100%">${markup}</foreignObject></svg>`,
    )}`;
    await image.decode();
    context.drawImage(image, 0, 0);
  }
  return { png: onto.toDataURL('image/png'), width: onto.width, height: onto.height };
}

/** Takes from this window what the page's policy does not reach. */
function confine(): void {
  for (const name of ['RTCPeerConnection', 'webkitRTCPeerConnection']) {
    Object.defineProperty(window, name, { value: undefined, writable: false, configurable: false });
  }
}

/** Starts the camera. */
function start(): void {
  confine();
  // The stage is two windows up: the frame's parent is the shell that confines it.
  const stage = window.parent.parent;
  const ownFrame = window.requestAnimationFrame.bind(window);
  const frames = paced(ownFrame);
  window.requestAnimationFrame = frames.request;
  window.cancelAnimationFrame = frames.cancel;
  const say = (message: CameraMessage): void => {
    stage.postMessage(message, '*');
  };
  say({ moodyStage: 'here' });
  const words = (failure: unknown): string => (failure instanceof Error ? failure.message : String(failure)).slice(0, 300);
  window.addEventListener('error', (event) => {
    say({ moodyStage: 'error', error: `${event.message}${event.lineno > 0 ? ` (line ${event.lineno})` : ''}`.slice(0, 300) });
  });
  window.addEventListener('unhandledrejection', (event) => {
    say({ moodyStage: 'error', error: words(event.reason) });
  });
  window.addEventListener('securitypolicyviolation', (event) => {
    say({ moodyStage: 'error', error: `The stage let the page load nothing from ${event.blockedURI} (${event.effectiveDirective}).`.slice(0, 300) });
  });
  window.addEventListener('message', (event: MessageEvent<unknown>) => {
    const asked = event.data;
    if (event.source !== stage || !isRecord(asked)) {
      return;
    }
    if (isNumber(asked.moodyPace)) {
      frames.every(asked.moodyPace);
    }
    if (!isNumber(asked.moodyShot) || !isNumber(asked.width)) {
      return;
    }
    const { moodyShot: id, width } = asked;
    requestAnimationFrame(() =>
      requestAnimationFrame(() => {
        // Asked for within the frame, so it comes after what the page itself draws in the next one.
        requestAnimationFrame(() => {
          shoot(width).then(
            (shot) => {
              say({ moodyStage: 'shot', id, ...shot });
            },
            (failure: unknown) => {
              say({ moodyStage: 'shot', id, error: words(failure) });
            },
          );
        });
      }),
    );
  });
}

start();
