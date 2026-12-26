/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The ad's media as the page reads it from `server.ts`: a manifest naming each clip's frame count
 * and the voice's word times, the clips' frames as JPEG files, and the card's pictures.
 *
 * Frames are decoded on demand and the newest are kept, since a render asks for them nearly in
 * order; {@link Media.frame} resolves only once the picture can be drawn, which is what a frame of
 * the ad waits on.
 * @module
 */
import { isRecord } from '../../../../web/src/lib/narrow.ts';
import { timingsOf, type Timings } from '../script.ts';
import { FRAME } from '../config.ts';

/** How many decoded frames are kept. */
const KEPT = 96;

/** The media of one ad. */
export class Media {
  /** The voice's word times, which the ad is built from. */
  readonly timings: Timings;
  readonly #frames: ReadonlyMap<string, number>;
  /** The clip each screen's candidates resolved to, by the candidates joined with spaces. */
  readonly names: ReadonlyMap<string, string>;
  readonly #kept = new Map<string, Promise<ImageBitmap>>();

  private constructor(frames: ReadonlyMap<string, number>, names: ReadonlyMap<string, string>, timings: Timings) {
    this.#frames = frames;
    this.names = names;
    this.timings = timings;
  }

  /**
   * Reads the manifest.
   *
   * @throws Where the server has no manifest.
   */
  static async load(): Promise<Media> {
    const manifest: unknown = await (await fetch('/m/manifest.json')).json();
    if (!isRecord(manifest) || !isRecord(manifest.clips)) {
      throw new Error('The media manifest is not readable.');
    }
    const frames = new Map<string, number>();
    for (const [name, count] of Object.entries(manifest.clips)) {
      frames.set(name, Number(count));
    }
    const names = isRecord(manifest.names) ? Object.entries(manifest.names).map(([key, name]) => [key, String(name)] as const) : [];
    return new Media(frames, new Map(names), timingsOf(manifest.words));
  }

  /** Decodes card pictures ahead of the first frame. */
  async decode(keys: readonly string[]): Promise<void> {
    await Promise.all(
      keys.map(async (name) => {
        const picture = new Image();
        picture.src = this.key(name);
        await picture.decode();
      }),
    );
  }

  /** How many seconds a clip lasts. */
  length(clip: string): number {
    return (this.#frames.get(clip) ?? 0) / FRAME.fps;
  }

  /** The address of a card picture. */
  key(name: string): string {
    return `/m/key/${encodeURIComponent(name)}`;
  }

  /** The address of a picture shown whole. */
  still(name: string): string {
    return `/m/still/${encodeURIComponent(name)}`;
  }

  /**
   * The frame of a clip at a time of the clip, holding the last one past its end.
   *
   * @throws Where the clip is not in the manifest.
   */
  frame(clip: string, seconds: number): Promise<ImageBitmap> {
    const count = this.#frames.get(clip);
    if (count === undefined || count === 0) {
      throw new Error(`No clip named ${clip}.`);
    }
    const index = Math.min(count - 1, Math.max(0, Math.floor(seconds * FRAME.fps + 0.001)));
    const url = `/m/clip/${encodeURIComponent(clip)}/${String(index + 1).padStart(4, '0')}.jpg`;
    const known = this.#kept.get(url);
    this.#kept.delete(url);
    const frame = known ?? fetch(url).then(async (answer) => createImageBitmap(await answer.blob()));
    this.#kept.set(url, frame);
    const oldest = this.#kept.keys().next().value;
    if (this.#kept.size > KEPT && oldest !== undefined) {
      this.#kept.delete(oldest);
    }
    return frame;
  }
}
