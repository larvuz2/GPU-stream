/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The files of an app's own that the library keeps.
 *
 * An app asks for a file by its name and may ask again at any save. The same bytes are one entry
 * however often they are asked for; other bytes under the name are work done since, and get an
 * entry of their own, so what is given back at the next opening is the file as it last was.
 * @module
 */
import type { Asset } from '../lib/api';

/** A file as the library has it. */
interface Kept {
  /** What tells its bytes from others. */
  digest: string;
  /** Its entry. */
  asset: Asset;
}

/** A file's SHA-256. */
async function digestOf(bytes: Uint8Array<ArrayBuffer>): Promise<string> {
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), (byte) => byte.toString(16).padStart(2, '0')).join('');
}

/** The files the library keeps of one app, by their names in it. */
export class KeptFiles {
  private readonly kept = new Map<string, Promise<Kept>>();
  private readonly read: (name: string) => Promise<Uint8Array<ArrayBuffer>>;
  private readonly attach: (file: File) => Promise<Asset>;

  /**
   * @param read Reads a file of the app's by its name.
   * @param attach Puts a file in the library.
   */
  constructor(read: (name: string) => Promise<Uint8Array<ArrayBuffer>>, attach: (file: File) => Promise<Asset>) {
    this.read = read;
    this.attach = attach;
  }

  /**
   * Keeps a file as it is now. Askings of one name are answered in the order they came, so the last
   * answer is of the last bytes.
   *
   * @param name The file's name.
   * @returns Its entry: the one it has where its bytes are the same, else a fresh one.
   * @throws Error where the app has no such file, or the library does not take it.
   */
  async keep(name: string): Promise<Asset> {
    const before = this.kept.get(name);
    const next = (async (): Promise<Kept> => {
      const last = await before?.catch(() => undefined);
      const bytes = await this.read(name);
      const digest = await digestOf(bytes);
      return last?.digest === digest ? last : { digest, asset: await this.attach(new File([bytes], name)) };
    })();
    this.kept.set(name, next);
    try {
      return (await next).asset;
    } catch (failure) {
      if (this.kept.get(name) === next) {
        this.kept.delete(name);
      }
      throw failure;
    }
  }

  /**
   * Keeps a file where its entry left the library since.
   *
   * @param name The file's name.
   * @returns Its fresh entry.
   * @throws Error as {@link keep} does.
   */
  again(name: string): Promise<Asset> {
    this.kept.delete(name);
    return this.keep(name);
  }

  /** Forgets them all, as where the app is closed. */
  clear(): void {
    this.kept.clear();
  }
}
