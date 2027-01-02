/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The frame on the page that a web creation is shown in, and the one window it is spoken with.
 *
 * The shell is the control plane's document for a published page (`artifactFrameUrl`), which runs
 * under its own policy; the site's policy would stop the page's scripts in any document this page
 * wrote itself. With no control plane, as in development, the shell is written here. Either way
 * the creation is the shell's only child frame, and that window is the only one messages are taken from
 * or sent to. It has no origin, so what is sent is addressed to the window alone.
 * @module
 */
import { artifactFrameUrl } from '../../lib/env';
import { CATALOG } from '../../studio/ui/catalog';
import { handShell, policy, shellDocument } from '../../studio/ui/sandbox';
import type { EaselPort } from './stage';

/** The frame. */
export class Easel implements EaselPort {
  private shell: HTMLIFrameElement | null = null;
  private document = '';
  private title = '';
  private hear: (data: unknown) => void = () => undefined;
  private readonly place: HTMLElement;
  readonly from = artifactFrameUrl === null ? null : new URL(artifactFrameUrl).host;

  /** @param place What the frame is put into. */
  constructor(place: HTMLElement) {
    this.place = place;
    window.addEventListener('message', (event: MessageEvent<unknown>) => {
      if (this.shell === null || handShell(event, this.shell, this.document, this.title)) {
        this.shell?.style.removeProperty('visibility');
        return;
      }
      const page = this.window();
      if (page !== null && event.source === page) {
        this.hear(event.data);
      }
    });
  }

  /** The creation's own window, once the shell holds it. */
  private window(): Window | null {
    const shell = this.shell?.contentWindow ?? null;
    return shell === null || shell.length === 0 ? null : (shell[0] ?? null);
  }

  show(document: string, title: string, hear: (data: unknown) => void): void {
    this.clear();
    this.document = document;
    this.title = title;
    this.hear = hear;
    const shell = window.document.createElement('iframe');
    shell.className = 'easel';
    shell.title = title;
    shell.setAttribute('sandbox', 'allow-scripts');
    if (artifactFrameUrl === null) {
      shell.srcdoc = shellDocument(document, policy([], CATALOG.artifact ?? null), title);
    } else {
      // Out of sight until it speaks: one that does not load shows the browser's own word for it, over the film.
      shell.style.visibility = 'hidden';
      shell.src = artifactFrameUrl;
    }
    this.shell = shell;
    this.place.append(shell);
  }

  say(message: unknown): void {
    this.window()?.postMessage(message, '*');
  }

  size(width: number | null): void {
    const { shell } = this;
    if (shell === null) {
      return;
    }
    const box = this.place.getBoundingClientRect();
    const shape = box.width > 0 && box.height > 0 ? box.height / box.width : 9 / 16;
    // Of an even height, as a video has to be.
    const [wide, tall, scale] = width === null ? ['', '', ''] : [`${width}px`, `${2 * Math.round((width * shape) / 2)}px`, `scale(${box.width / width})`];
    Object.assign(shell.style, { width: wide, height: tall, transform: scale, transformOrigin: '0 0' });
  }

  async join(page: string, film: Blob | null): Promise<Blob> {
    const over = new Image();
    over.src = page;
    await over.decode();
    const canvas = document.createElement('canvas');
    canvas.width = over.naturalWidth;
    canvas.height = over.naturalHeight;
    const context = canvas.getContext('2d');
    if (context === null) {
      throw new Error('This browser gives no picture of the page.');
    }
    context.fillStyle = '#080808';
    context.fillRect(0, 0, canvas.width, canvas.height);
    if (film !== null) {
      const under = await createImageBitmap(film);
      const scale = Math.min(canvas.width / under.width, canvas.height / under.height);
      const [width, height] = [under.width * scale, under.height * scale];
      context.drawImage(under, (canvas.width - width) / 2, (canvas.height - height) / 2, width, height);
      under.close();
    }
    context.drawImage(over, 0, 0);
    return new Promise((resolve, reject) => {
      canvas.toBlob((blob) => {
        if (blob === null) {
          reject(new Error('This browser gives no picture of the page.'));
        } else {
          resolve(blob);
        }
      }, 'image/png');
    });
  }

  clear(): void {
    this.shell?.remove();
    this.shell = null;
    this.hear = () => undefined;
  }
}
