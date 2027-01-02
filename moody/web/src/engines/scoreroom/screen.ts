/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The film's element: putting a film on, its sound's level, a picture of one of its frames, and
 * carrying out what the sync rule (`sync.ts`) says on each frame drawn.
 *
 * Where the browser refuses to start the film's sound without a press on the page, the film runs
 * muted rather than standing still, and its sound comes back with the next press on Play.
 * @module
 */
import type { FilmInfo, Screening } from './room';
import { follow, learnLead, type Music } from './sync';

/** How long after a seek the film's place is taken to say what the seek cost. */
const SETTLED_MS = 250;

/** The widest a picture of a frame is, in pixels. */
const FRAME_WIDTH = 1280;

/**
 * Waits for one of an element's events, or its error.
 *
 * @param video The element.
 * @param name The event.
 * @returns A promise of the event.
 */
function next(video: HTMLVideoElement, name: string): Promise<void> {
  return new Promise((resolve, reject) => {
    const done = (): void => {
      video.removeEventListener(name, done);
      video.removeEventListener('error', failed);
      resolve();
    };
    const failed = (): void => {
      video.removeEventListener(name, done);
      video.removeEventListener('error', failed);
      reject(new Error('This browser cannot play that video.'));
    };
    video.addEventListener(name, done);
    video.addEventListener('error', failed);
  });
}

/**
 * Draws what a video shows to a canvas.
 *
 * @param video The element.
 * @returns The canvas.
 */
function drawn(video: HTMLVideoElement): HTMLCanvasElement {
  const scale = Math.min(1, FRAME_WIDTH / video.videoWidth);
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(video.videoWidth * scale);
  canvas.height = Math.round(video.videoHeight * scale);
  canvas.getContext('2d')?.drawImage(video, 0, 0, canvas.width, canvas.height);
  return canvas;
}

/** The film's player. */
export class Projector implements Screening {
  private address: string | null = null;
  private correcting = false;
  /** How far ahead a running film is sought, and when the last such seek was, to learn it from. */
  private lead = 0.1;
  private soughtAt: number | null = null;
  /** Whether a muted start stands in for one the browser refused. */
  private hushed = false;
  private level = 1;

  private readonly video: HTMLVideoElement;

  /** @param video The element the film plays in. */
  constructor(video: HTMLVideoElement) {
    this.video = video;
  }

  async load(file: Blob): Promise<FilmInfo> {
    // An object URL has nothing to encode; encoded, whatever file it stands for is an address and no markup.
    const address = encodeURI(URL.createObjectURL(file));
    const probe = document.createElement('video');
    probe.preload = 'auto';
    probe.muted = true;
    const ready = next(probe, 'loadedmetadata');
    probe.src = address;
    try {
      await ready;
      // A recording without a written length says so only once it is sought past its end.
      if (!Number.isFinite(probe.duration)) {
        const sized = next(probe, 'durationchange');
        probe.currentTime = 1e101;
        await sized;
      }
      if (probe.videoWidth === 0 || !(probe.duration > 0)) {
        throw new Error('That file has no picture.');
      }
    } catch (failure) {
      URL.revokeObjectURL(address);
      throw failure;
    }
    const info = { seconds: probe.duration, width: probe.videoWidth, height: probe.videoHeight };
    this.clear();
    this.address = address;
    const shown = next(this.video, 'loadeddata');
    this.video.src = address;
    this.setLevel(this.level);
    await shown;
    return info;
  }

  clear(): void {
    this.video.pause();
    this.video.removeAttribute('src');
    this.video.load();
    if (this.address !== null) {
      URL.revokeObjectURL(this.address);
      this.address = null;
    }
  }

  setLevel(level: number): void {
    this.level = level;
    this.video.volume = level;
    this.video.muted = this.hushed || level === 0;
  }

  /** Lifts the mute a refused start left, on a press of the person's. */
  unhush(): void {
    this.hushed = false;
    this.setLevel(this.level);
  }

  async frame(atSec: number): Promise<{ png: Uint8Array<ArrayBuffer>; width: number; height: number }> {
    if (this.address === null) {
      throw new Error('There is no film on screen.');
    }
    const probe = document.createElement('video');
    probe.preload = 'auto';
    probe.muted = true;
    const loaded = next(probe, 'loadeddata');
    probe.src = this.address;
    await loaded;
    // The very end has no frame of its own.
    const sought = next(probe, 'seeked');
    probe.currentTime = Math.min(atSec, Math.max(0, probe.duration - 0.05));
    await sought;
    const canvas = drawn(probe);
    const blob = await new Promise<Blob | null>((resolve) => {
      canvas.toBlob(resolve, 'image/png');
    });
    probe.removeAttribute('src');
    probe.load();
    if (blob === null) {
      throw new Error('The frame could not be drawn.');
    }
    return { png: new Uint8Array(await blob.arrayBuffer()), width: canvas.width, height: canvas.height };
  }

  async cuts(durationSec: number, signal: AbortSignal): Promise<number[]> {
    const { address } = this;
    if (address === null) {
      throw new Error('There is no film on screen.');
    }
    return (await import('./cuts')).filmCuts(address, durationSec, signal);
  }

  /**
   * Brings the film to where the music is.
   *
   * @param music The master.
   */
  keep(music: Music): void {
    if (this.address === null || this.video.readyState < HTMLMediaElement.HAVE_METADATA) {
      return;
    }
    const step = follow(
      music,
      { timeSec: this.video.currentTime, durationSec: this.video.duration, paused: this.video.paused, seeking: this.video.seeking },
      this.correcting,
      this.lead,
    );
    this.correcting = step.correcting;
    if (step.seekSec !== null) {
      this.video.currentTime = step.seekSec;
      this.soughtAt = step.run ? performance.now() : null;
    } else if (this.soughtAt !== null && !this.video.seeking && !this.video.paused && performance.now() - this.soughtAt > SETTLED_MS) {
      this.soughtAt = null;
      this.lead = learnLead(this.lead, this.video.currentTime - music.positionSec);
    }
    if (this.video.playbackRate !== step.rate) {
      this.video.playbackRate = step.rate;
    }
    if (step.run && this.video.paused) {
      this.video.play().catch((failure: unknown) => {
        if (failure instanceof DOMException && failure.name === 'NotAllowedError') {
          this.hushed = true;
          this.video.muted = true;
          void this.video.play().catch(() => {
            // Tried again on the next frame drawn.
          });
        }
      });
    } else if (!step.run && !this.video.paused) {
      this.video.pause();
    }
  }
}
