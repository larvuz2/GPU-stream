/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Which figure shows the character, and the swap from one to the next as the studio's `apply`
 * messages arrive.
 *
 * The best the files allow is shown: the model where there is one (`rigged` or `toy`), else the
 * picture, else the stand-in, which is there from the first frame and stays ready. A new figure is
 * built and readied completely (its materials compiled and its textures uploaded against the
 * scene's lights) before it replaces the old, so the swap costs no frame. A file that fails keeps
 * what is shown, except that a model failing while only the stand-in or a picture shows falls to
 * the picture, the best that is left. An `apply` whose files are the ones already shown (or that
 * already failed) reloads nothing: files arrive as fresh bytes every time, so they are known by
 * name, size, and a hash of their content.
 * @module
 */
import { Group, Material, type Camera, type Object3D, type Scene, type Vector3, type WebGLRenderer } from 'three';
import type { CharacterTier, GameCharacter, GameFile } from '../bridge';
import { isMesh, isTexture, type Figure, type Motion } from './figure';
import { loadModel } from './model';
import { cutOut, Picture } from './picture';
import { PersonFigure } from './people';
import { outfitLook, type PersonLook } from './things';

/** How an `apply` settled. */
export interface Settled {
  tier: CharacterTier;
  clips: string[];
  error: string | null;
}

/**
 * Names a file by its name, size, and content (FNV-1a over its bytes), so the same file sent again is known.
 *
 * @param file The file.
 * @returns The key.
 */
function fileKey(file: GameFile): string {
  const bytes = new Uint8Array(file.bytes);
  let hash = 0x811c9dc5;
  // Indexed, not `for...of`: an iterator over a model's megabytes takes several times as long, on every `apply`.
  let i = 0;
  while (i < bytes.length) {
    hash = Math.imul(hash ^ (bytes[i] ?? 0), 0x01000193);
    i += 1;
  }
  return `${file.name}:${bytes.length}:${(hash >>> 0).toString(16)}`;
}

/** How many failed files are remembered; the oldest is forgotten past it, and tried again if sent again. */
const FAILURES_KEPT = 16;

/** The character's figure in the scene. */
export class Cast {
  /** Placed, turned, and scaled by the loop each frame; the figure stands in it. */
  readonly body = new Group();
  /** The figure shown. */
  private figure: Figure;
  /** The figure every game starts with, kept for when a character is taken away. */
  private readonly standIn = new PersonFigure(outfitLook('explorer'));
  /** The key of the file the figure shows, or `null` for the stand-in. */
  private shown: string | null = null;
  /** Files that failed, by key, with what was said about them; the last {@link FAILURES_KEPT}. */
  private readonly failed = new Map<string, string>();
  /** The model's turn from its service (`character.facing`), in degrees. */
  private facing = 0;
  private readonly renderer: WebGLRenderer;
  private readonly scene: Scene;
  private readonly camera: Camera;
  private readonly lite: boolean;
  private readonly anisotropy: number;

  /**
   * Shows the stand-in.
   *
   * @param renderer The renderer, which readies a new figure before it shows.
   * @param scene The scene the figure stands in.
   * @param camera The camera it is drawn from.
   * @param lite Whether the screen is a phone's.
   * @param anisotropy Texture filtering for the figures' textures.
   */
  constructor(renderer: WebGLRenderer, scene: Scene, camera: Camera, lite: boolean, anisotropy: number) {
    this.renderer = renderer;
    this.scene = scene;
    this.camera = camera;
    this.lite = lite;
    this.anisotropy = anisotropy;
    this.figure = this.standIn;
    this.body.add(this.standIn.object);
    scene.add(this.body);
  }

  /** Which tier shows. */
  get tier(): CharacterTier {
    return this.figure.tier;
  }

  /** The clips the figure plays. */
  get clips(): string[] {
    return [...this.figure.clips];
  }

  /**
   * Dresses the figure every game starts with.
   *
   * @param look How it looks.
   * @returns Whether it changed.
   */
  dress(look: PersonLook): boolean {
    return this.standIn.dress(look);
  }

  /** Whether the figure shown takes things into its own hands. */
  get holds(): boolean {
    return this.figure === this.standIn;
  }

  /**
   * Keeps the hands on what is held.
   *
   * @param right Where the right hand holds, in the figure's coordinates, or `null`.
   * @param left Where the left hand holds, or `null`.
   */
  hold(right: Vector3 | null, left: Vector3 | null): void {
    this.standIn.hold(right, left);
  }

  /**
   * Animates the figure.
   *
   * @param motion What the character is doing.
   */
  update(motion: Motion): void {
    this.figure.update(motion);
  }

  /**
   * Turns a model by its service's facing plus the `facing` knob.
   *
   * @param knob The `facing` knob, in degrees.
   */
  face(knob: number): void {
    this.figure.face(((this.facing + knob) * Math.PI) / 180);
  }

  /**
   * Shows the character an `apply` asks for, as far as its files allow.
   *
   * @param character The character, or `null` for the stand-in.
   * @param knob The `facing` knob, in degrees.
   * @returns What shows now, and why it is not what was asked where it is not.
   */
  async apply(character: GameCharacter | null, knob: number): Promise<Settled> {
    this.facing = character?.facing ?? 0;
    let error: string | null = null;
    if (character !== null && character.model !== null) {
      const result = await this.tryFile(character.model, 'model', knob);
      if (result === null) {
        return this.settled(null);
      }
      error = result;
      if (this.figure.tier === 'rigged' || this.figure.tier === 'toy') {
        this.face(knob);
        return this.settled(error);
      }
    }
    if (character !== null && character.image !== null) {
      const result = await this.tryFile(character.image, 'picture', knob);
      if (result === null) {
        return this.settled(error);
      }
      error ??= result;
      this.face(knob);
      return this.settled(error);
    }
    if (error === null) {
      await this.show(this.standIn, null, knob);
    }
    return this.settled(error);
  }

  /**
   * Shows a file's figure unless it is already shown, or already failed.
   *
   * @param file The file.
   * @param kind Whether it is a model or a picture.
   * @param knob The `facing` knob, in degrees.
   * @returns `null` once the file's figure shows, or a sentence saying why it cannot.
   */
  private async tryFile(file: GameFile, kind: 'model' | 'picture', knob: number): Promise<string | null> {
    const key = `${kind}:${fileKey(file)}`;
    if (this.shown === key) {
      this.face(knob);
      return null;
    }
    const known = this.failed.get(key);
    if (known !== undefined) {
      return known;
    }
    let figure: Figure;
    try {
      figure =
        kind === 'model'
          ? await loadModel(file.bytes, this.lite, this.anisotropy)
          : new Picture(await cutOut(file.bytes), this.anisotropy);
    } catch {
      const reason = kind === 'model' ? `The model ${file.name} could not be read.` : `The picture ${file.name} could not be read.`;
      this.failed.set(key, reason);
      const oldest = this.failed.keys().next();
      if (this.failed.size > FAILURES_KEPT && oldest.done !== true) {
        this.failed.delete(oldest.value);
      }
      return reason;
    }
    await this.show(figure, key, knob);
    return null;
  }

  /**
   * Readies a figure and puts it in place of the one shown, which is freed unless it is the stand-in.
   * A figure that cannot be readied is freed and what is shown stays.
   *
   * @param figure The figure.
   * @param key The key of its file, or `null` for the stand-in.
   * @param knob The `facing` knob, in degrees.
   * @throws What readying the figure threw.
   */
  private async show(figure: Figure, key: string | null, knob: number): Promise<void> {
    if (figure === this.figure) {
      return;
    }
    figure.face(((this.facing + knob) * Math.PI) / 180);
    try {
      await this.ready(figure.object);
    } catch (error) {
      if (figure !== this.standIn) {
        figure.dispose();
      }
      throw error;
    }
    const old = this.figure;
    this.body.remove(old.object);
    if (old !== this.standIn) {
      old.dispose();
    }
    this.body.add(figure.object);
    this.figure = figure;
    this.shown = key;
  }

  /**
   * Compiles a figure's materials against the scene's lights and uploads its textures, so its first frame shows it at once.
   *
   * @param object The figure's object.
   */
  private async ready(object: Object3D): Promise<void> {
    await this.renderer.compileAsync(object, this.camera, this.scene);
    object.traverse((node) => {
      if (!isMesh(node)) {
        return;
      }
      const materials: unknown[] = Array.isArray(node.material) ? node.material : [node.material];
      for (const material of materials) {
        if (material instanceof Material) {
          const values: unknown[] = Object.values(material);
          for (const value of values) {
            if (isTexture(value)) {
              this.renderer.initTexture(value);
            }
          }
        }
      }
    });
  }

  /**
   * Says how an `apply` settled.
   *
   * @param error Why it is not what was asked, or `null`.
   * @returns The tier shown, its clips, and the error.
   */
  private settled(error: string | null): Settled {
    return { tier: this.figure.tier, clips: this.clips, error };
  }
}
