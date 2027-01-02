/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The world's things as three draws them, kept in step with the manifest and the scripts.
 *
 * Each thing is an {@link Entry}: a root placed at the thing's place and turned by its turn, the
 * drawn body under it, and, where asked, a light and a glow halo. A manifest's world is applied
 * as a difference ({@link Props.applyWorld}): a thing whose fields are all as they were is not
 * touched; one that only moved or changed its motion is moved; one whose look changed has only its
 * body, light, or halo rebuilt, whichever changed; a model whose file is the same keeps its loaded
 * model and is only fitted again. Things a script added (`scripts.ts`) live in the same list,
 * owned by the script, and a manifest never touches them. A new round puts the world back as the
 * last manifest gave it ({@link Props.restore}): a thing a script removed is added again, and what a
 * script or the game changed of one is undone. The parsed models and cut-out pictures the manifest
 * names stay cached while nothing shows them, and a cached one is drawn as soon as its thing is, so
 * a thing comes back without loading again and without a frame where it is missing.
 *
 * A box or a ramp is drawn with the stage's column geometry and grid (`scene.ts`), exactly as the
 * base world has always been drawn: its geometry is built in world space at its place when its
 * body is built (its anchor), under a root at that same place, so the root moves and turns it
 * about its middle without rebuilding it, and an unmoved one is drawn from the very numbers it was
 * always drawn from. A plain box or ramp (no glow, metal, polish, or transparency) shares its
 * color's gridded material with the floor and every other, as the base world does. The round
 * shapes are unit shapes scaled to the thing's size. A model (`.glb`) is parsed once per file
 * however many things show it, fitted inside the thing's size standing on its bottom, and casts
 * shadows; a thing with a picture and no model shows the picture cut out of its background
 * (`picture.ts`), standing and turned to the camera.
 *
 * An `animal` is a creature the game builds (`creatures.ts`), posed by {@link Props.pose} and
 * moved by `life.ts`; with a `model` the file takes the body's place and moves as the creature
 * does. `scenery` is the game's own geometry (`scenery.ts`), one instanced mesh however many
 * copies a `count` scatters.
 *
 * Spin and bob are motion that needs no script, advanced by {@link Props.animate}, which also says
 * whether a solid thing moved so the loop rebuilds the simulation's world and redraws the
 * shadows; a world where nothing moves rebuilds and redraws nothing.
 * @module
 */
import {
  AdditiveBlending,
  Box3,
  CanvasTexture,
  Color,
  ConeGeometry,
  CylinderGeometry,
  DoubleSide,
  Group,
  InstancedMesh,
  LinearMipmapLinearFilter,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  MeshStandardMaterial,
  PlaneGeometry,
  PointLight,
  Quaternion,
  SphereGeometry,
  Sprite,
  SpriteMaterial,
  SRGBColorSpace,
  TorusGeometry,
  Vector3,
  type BufferGeometry,
  type Material,
  type Object3D,
  type Texture,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { clone as cloneModel } from 'three/examples/jsm/utils/SkeletonUtils.js';
import type { GameProblem } from '../bridge';
import { Creature } from './creatures';
import { disposeTree, isMesh } from './figure';
import { prepareMeshes } from './model';
import { cutOut } from './picture';
import { driftWater, flipTile, pathBody, signBody, tileBody, waterBody } from './tiles';
import { columnGeometry, gridMaterial, rampCorners, readable, type Stage } from './scene';
import { sceneryGeometry } from './scenery';
import { keepOff, sameThing, scatterOf, type Thing } from './things';
import game from '../../../../game.json' with { type: 'json' };

/** Seconds of one bob, up and back down. */
const BOB_PERIOD = 2;
/** How much a thing's `light` is multiplied by for three's point light, so 1 is a lamp at a few meters. */
const LIGHT_SCALE = 10;
/** How far beyond a thing's largest side its glow halo reaches. */
const HALO_SPREAD = 2.4;

/** What the things need of the stage, which a stage with no page behind it can give. */
export type PropStage = Pick<Stage, 'scene' | 'materials' | 'grid' | 'lines' | 'environment' | 'look' | 'shadowsDirty'>;

/** A thing as drawn. */
export interface Entry {
  /** The thing as drawn now, a script's changes included. */
  thing: Thing;
  /** The thing as the last manifest gave it, or `null` for one a script added. */
  given: Thing | null;
  /** The script that added it, or `null` for one of the manifest's. */
  owner: string | null;
  /** Placed at the thing's place and turned by its turn and spin. */
  root: Group;
  /** The drawn part, or `null` for a light alone or a model still loading. */
  body: Object3D | null;
  /** The key of what {@link Entry.body} was built from. */
  bodyKey: string;
  /** The cache key of the parsed model its body shows, which holds a use of it. */
  modelKey: string | null;
  /** The model under its body, once loaded, refitted when its size changes. */
  model: Object3D | null;
  /** The part of a picture that turns to the camera. */
  card: Group | null;
  /** Its light, if it gives off one. */
  light: PointLight | null;
  /** Its glow halo, if the look draws halos and it glows. */
  halo: Sprite | null;
  /** The halo's key. */
  haloKey: string;
  /** Where its bottom's middle is now, its bob included. */
  place: [number, number, number];
  /** Whether a script hid it. */
  hidden: boolean;
  /** Whether it was taken out of the world, so a script's handle to it knows. */
  removed: boolean;
  /** The creature drawn for an `animal` without a model of its own. */
  creature: Creature | null;
  /** The damage it can still take. */
  health: number;
  /** Whether its health ran out. */
  down: boolean;
  /** Whether the camera action has photographed it. */
  seen: boolean;
  /** Radians about y a creature faces, or `null` for the thing's own turn. */
  heading: number | null;
}

/** A parsed model shared by every thing that shows its file. */
interface ParsedModel {
  scene: Promise<Object3D>;
  /** The parsed scene once it is there, to be shown without waiting a task. */
  ready: Object3D | null;
  /** How many things show it. */
  uses: number;
}

/** A picture being cut out of its background, shared by every thing that shows it. */
interface Picture {
  cut: Promise<HTMLCanvasElement>;
  /** The cut-out once it is there, to be shown without waiting a task. */
  ready: HTMLCanvasElement | null;
}

/**
 * The cache key of a file's parsed form; the size tells a new file of the same name.
 *
 * @param name The file's name.
 * @param bytes Its bytes.
 * @returns The key.
 */
function cacheKey(name: string, bytes: ArrayBuffer): string {
  return `${name}:${bytes.byteLength}`;
}

/**
 * Where a look starts the player.
 *
 * @param look The look.
 * @returns `[x, z]`.
 */
function spawnOf(look: PropStage['look']): [number, number] {
  const [x = 0, z = 0] = look.spawn;
  return [x, z];
}

/**
 * The key of what a thing's body is built from: the fields that change how it looks, not where it is.
 *
 * @param thing The thing.
 * @param files The game's files, whose size tells a new file of the same name.
 * @returns The key.
 */
function bodyKey(thing: Thing, files: ReadonlyMap<string, ArrayBuffer>): string {
  const { shape, color, glow, metal, rough, opacity, grid, facets, model, image, species, outfit, kind, count, spread, tinted } = thing;
  const fileSize = (name: string | null): number => (name === null ? -1 : (files.get(name)?.byteLength ?? -1));
  const drawn = shape === 'model' || shape === 'picture' ? {} : { color, glow, metal, rough, opacity, grid, facets };
  // A card is cut to the size it is built at, so scaling it to a new size would distort it.
  const shaped = shape === 'box' || shape === 'ramp' || shape === 'picture' || (shape === 'model' && model === null) ? thing.size : null;
  const made =
    shape === 'animal' ? [species, species === 'person' ? outfit : null, tinted ? color : null] : shape === 'scenery' ? [kind, tinted ? color : null, count, spread, thing.turn] : null;
  // A tile's drawing and slab are built at its size; turning it over is animated, never rebuilt.
  const tile = shape === 'tile' || shape === 'water' || shape === 'sign' ? [thing.size, thing.icon, thing.ink, thing.back, thing.text, thing.tinted] : null;
  const ribbon = shape === 'path' ? [thing.points, thing.width, thing.closed, thing.style, thing.ink, thing.tinted] : null;
  return JSON.stringify([shape, made ?? drawn, shaped, tile, ribbon, model, fileSize(model), image, fileSize(image)]);
}

/**
 * Whether a thing is drawn with its color's shared gridded material, as the base world's blocks are.
 *
 * @param thing The thing.
 * @returns `true` for a plain box or ramp.
 */
function isPlain(thing: Thing): boolean {
  return thing.grid && thing.glow === 0 && thing.metal === 0 && thing.rough === 1 && thing.opacity === 1;
}

/**
 * Makes the material of a thing that does not share one.
 *
 * @param thing The thing.
 * @param stage The stage, whose grid a gridded thing wears.
 * @returns A material of its own: Lambert where it is matte paint, else standard, so metal and polish show.
 */
function ownMaterial(thing: Thing, stage: PropStage): Material {
  const gridded = (thing.shape === 'box' || thing.shape === 'ramp') && thing.grid;
  const color = new Color(thing.color);
  const common = {
    color,
    map: gridded ? stage.grid : null,
    // A mirror that glows in a flat color stops reading as a mirror, so on metal a glow mostly
    // brightens what it reflects instead (`envMapIntensity` below).
    emissive: color.clone().multiplyScalar(Math.min(1, thing.glow) * (1 - 0.85 * thing.metal)),
    emissiveIntensity: Math.max(1, thing.glow),
    transparent: thing.opacity < 1,
    opacity: thing.opacity,
    depthWrite: thing.opacity >= 1,
    // A faceted sphere carries its tiles' normals itself (`tiledSphere`).
    flatShading: thing.facets && thing.shape !== 'sphere',
  };
  if (thing.metal === 0 && thing.rough === 1) {
    return new MeshLambertMaterial(common);
  }
  return new MeshStandardMaterial({
    ...common,
    metalness: thing.metal,
    roughness: thing.rough,
    envMap: stage.environment,
    envMapIntensity: 1 + thing.glow * thing.metal * 2,
  });
}

/**
 * Builds a sphere of flat tiles, each tilted a little its own way, as the mirrors of a disco ball
 * are: perfectly flat facets in rows would show the sky in smooth bands, where tiles that each
 * catch a slightly different direction sparkle. The tilt comes from a hash of the tile's index, so
 * the ball is the same on every load.
 *
 * @returns The geometry, its bottom at 0 and filling a 1 m cube.
 */
function tiledSphere(): BufferGeometry {
  const geometry = new SphereGeometry(0.5, 24, 16).toNonIndexed().translate(0, 0.5, 0);
  geometry.computeVertexNormals();
  const normals = geometry.getAttribute('normal');
  const tilt = new Vector3();
  const normal = new Vector3();
  // Each tile of the sphere's grid is two triangles, six corners, in order.
  for (let first = 0; first < normals.count; first += 6) {
    const tile = first / 6;
    const hash = (seed: number): number => {
      const x = Math.sin(tile * 12.9898 + seed * 78.233) * 43758.5453;
      return (x - Math.floor(x)) * 2 - 1;
    };
    tilt.set(hash(1), hash(2), hash(3)).multiplyScalar(0.18);
    for (let corner = first; corner < Math.min(first + 6, normals.count); corner += 1) {
      normal.fromBufferAttribute(normals, first).add(tilt).normalize();
      normals.setXYZ(corner, normal.x, normal.y, normal.z);
    }
  }
  return geometry;
}

/**
 * Builds a round shape's unit geometry, its bottom at 0 and filling a 1 m cube, to be scaled to a size.
 *
 * @param thing The thing.
 * @returns The geometry.
 */
function roundGeometry(thing: Thing): BufferGeometry {
  const coarse = thing.facets;
  switch (thing.shape) {
    case 'sphere':
      return coarse ? tiledSphere() : new SphereGeometry(0.5, 32, 20).translate(0, 0.5, 0);
    case 'cylinder':
      return new CylinderGeometry(0.5, 0.5, 1, coarse ? 10 : 32).translate(0, 0.5, 0);
    case 'cone':
      return new ConeGeometry(0.5, 1, coarse ? 10 : 32).translate(0, 0.5, 0);
    default:
      // A torus of these radii fills 1 m across and 0.3 m deep; its depth is scaled from that.
      return new TorusGeometry(0.35, 0.15, coarse ? 8 : 16, coarse ? 16 : 48).scale(1, 1, 1 / 0.3).translate(0, 0.5, 0);
  }
}

/**
 * Fits a loaded model inside a size: scaled evenly to the largest that fits, its bottom on 0 and centered.
 *
 * @param model The model, as parsed.
 * @param size The width, height, and depth to fit in.
 * @returns A group holding it, fitted.
 * @throws An `Error` where the model has nothing to show.
 */
function fitModel(model: Object3D, size: readonly [number, number, number]): Group {
  model.updateMatrixWorld(true);
  const box = new Box3().setFromObject(model);
  const extent = box.getSize(new Vector3());
  if (box.isEmpty() || !(Math.max(extent.x, extent.y, extent.z) > 1e-6)) {
    throw new Error('The model has nothing to show.');
  }
  const scale = Math.min(...[size[0] / extent.x, size[1] / extent.y, size[2] / extent.z].filter(Number.isFinite));
  const center = box.getCenter(new Vector3());
  const fit = new Group();
  fit.scale.setScalar(scale);
  fit.position.set(-center.x * scale, -box.min.y * scale, -center.z * scale);
  fit.add(model);
  return fit;
}

/**
 * Draws the soft round halo of a glowing thing.
 *
 * @returns A radial fade from white to clear, tinted by each halo's material.
 */
function haloTexture(): CanvasTexture {
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext('2d');
  if (context !== null) {
    const gradient = context.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
    gradient.addColorStop(0, 'rgba(255, 255, 255, 0.55)');
    gradient.addColorStop(0.35, 'rgba(255, 255, 255, 0.2)');
    gradient.addColorStop(1, 'rgba(255, 255, 255, 0)');
    context.fillStyle = gradient;
    context.fillRect(0, 0, size, size);
  }
  return new CanvasTexture(canvas);
}

/**
 * Frees a body this module built, leaving the shared materials and the grid alone.
 *
 * @param body The body.
 * @param shared The materials shared between things.
 */
function disposeBody(body: Object3D, shared: ReadonlySet<Material>): void {
  body.traverse((node) => {
    // A sprite's geometry is every sprite's, and its drawing is shared, so only its material goes.
    if (node instanceof Sprite) {
      node.material.dispose();
      return;
    }
    if (!isMesh(node)) {
      return;
    }
    node.geometry.dispose();
    if (node instanceof InstancedMesh) {
      node.dispose();
    }
    const materials: unknown[] = Array.isArray(node.material) ? node.material : [node.material];
    for (const material of materials) {
      if (material instanceof MeshBasicMaterial && material.map !== null) {
        material.map.dispose();
      }
      if (material instanceof MeshLambertMaterial || material instanceof MeshStandardMaterial || material instanceof MeshBasicMaterial) {
        if (!shared.has(material)) {
          material.dispose();
        }
      }
    }
  });
}

/** The world's things in the scene. */
export class Props {
  /** Every thing drawn, by id, in the order it was added. */
  readonly entries = new Map<string, Entry>();
  /** Whether a solid thing moved since the loop last asked. */
  solidMoved = false;
  private readonly stage: PropStage;
  private readonly lite: boolean;
  private readonly anisotropy: number;
  /** The game's files by name, as the last `apply` handed them over. */
  private files: ReadonlyMap<string, ArrayBuffer> = new Map();
  /** The things of the last manifest, which a new round puts back. */
  private manifest: readonly Thing[] = [];
  /** Parsed models by {@link cacheKey}. */
  private readonly models = new Map<string, ParsedModel>();
  /** Cut-out pictures by {@link cacheKey}. */
  private readonly pictures = new Map<string, Picture>();
  /** The halo's texture, made when the first halo is. */
  private haloMap: Texture | null = null;
  /** Things that move with no script: they spin or bob. */
  private readonly moving = new Set<Entry>();
  /** Tiles turning over. */
  private readonly flipping = new Set<Entry>();
  /** Things a picture stands for, which turn to the camera. */
  private readonly cards = new Set<Entry>();
  /** What the world's loads ran into since the last {@link Props.takeProblems}. */
  private problems: GameProblem[] = [];
  /** Loads under way, which an `apply` waits for. */
  private readonly loads = new Set<Promise<void>>();

  /**
   * Starts with no things.
   *
   * @param stage The stage the things stand in.
   * @param lite Whether the screen is a phone's.
   * @param anisotropy Texture filtering for models and pictures.
   */
  constructor(stage: PropStage, lite: boolean, anisotropy: number) {
    this.stage = stage;
    this.lite = lite;
    this.anisotropy = anisotropy;
  }

  /**
   * Takes a new set of files: the ones an `apply` handed over.
   *
   * @param files The files by name.
   */
  setFiles(files: ReadonlyMap<string, ArrayBuffer>): void {
    this.files = files;
  }

  /**
   * The bytes of a game file.
   *
   * @param name The file's name.
   * @returns Its bytes, or `null` where the game has no such file.
   */
  file(name: string): ArrayBuffer | null {
    return this.files.get(name) ?? null;
  }

  /**
   * Applies a manifest's things: the difference from what is drawn, script-added things untouched.
   *
   * @param things The things, as read.
   * @returns What could not be drawn as given, once every model and picture has loaded or failed.
   */
  async applyWorld(things: readonly Thing[]): Promise<GameProblem[]> {
    this.manifest = things;
    const wanted = new Set(things.map((thing) => thing.id));
    for (const entry of [...this.entries.values()]) {
      if (entry.owner === null && !wanted.has(entry.thing.id)) {
        this.remove(entry);
      }
    }
    for (const thing of things) {
      const entry = this.entries.get(thing.id);
      if (entry === undefined) {
        this.add(thing, null);
      } else if (entry.owner !== null) {
        this.problems.push({ where: thing.id, message: `A script's thing already has the id "${thing.id}"; left out.` });
      } else if (entry.given === null || !sameThing(entry.given, thing) || entry.bodyKey !== bodyKey(thing, this.files)) {
        entry.given = thing;
        this.change(entry, thing);
      }
    }
    await this.settle();
    this.pruneModels();
    this.prunePictures();
    return this.takeProblems();
  }

  /**
   * Puts the manifest's things back as it gave them, as a new round starts: one that was removed is
   * added again, and one that was hurt, hidden, moved, or changed is made whole and itself. The
   * things keep the manifest's order, which scripts see. What this finds wrong with a thing was said
   * when the manifest was applied, so it is not reported again.
   */
  restore(): void {
    const reported = this.problems.length;
    for (const thing of this.manifest) {
      let entry = this.entries.get(thing.id);
      if (entry === undefined) {
        entry = this.add(thing, null);
      } else if (entry.owner === null) {
        this.reset(entry, thing);
      }
      this.entries.delete(thing.id);
      this.entries.set(thing.id, entry);
    }
    this.problems.length = reported;
  }

  /**
   * The cache keys of the files the manifest and the things name in one field.
   *
   * @param field `model` or `image`.
   * @returns The keys.
   */
  private named(field: 'model' | 'image'): Set<string> {
    const keys = new Set<string>();
    for (const thing of [...this.manifest, ...[...this.entries.values()].map((entry) => entry.thing)]) {
      const name = thing[field];
      const bytes = name === null ? undefined : this.files.get(name);
      if (name !== null && bytes !== undefined) {
        keys.add(cacheKey(name, bytes));
      }
    }
    return keys;
  }

  /** Frees the parsed models that no thing shows and the manifest no longer names. */
  private pruneModels(): void {
    const used = this.named('model');
    for (const [key, parsed] of this.models) {
      if (parsed.uses <= 0 && !used.has(key)) {
        this.models.delete(key);
        parsed.scene.then(disposeTree, () => undefined);
      }
    }
  }

  /** Forgets the cut-out pictures no thing or manifest names any more, so their canvases can be freed. */
  private prunePictures(): void {
    const used = this.named('image');
    for (const key of [...this.pictures.keys()]) {
      if (!used.has(key)) {
        this.pictures.delete(key);
      }
    }
  }

  /** Waits for every load under way, those a load starts included. */
  async settle(): Promise<void> {
    while (this.loads.size > 0) {
      await Promise.all([...this.loads]);
    }
  }

  /**
   * Takes what the loads ran into.
   *
   * @returns The problems, forgotten here.
   */
  takeProblems(): GameProblem[] {
    const problems = this.problems;
    this.problems = [];
    return problems;
  }

  /**
   * Adds a thing.
   *
   * @param thing The thing.
   * @param owner The script that adds it, or `null` for the manifest.
   * @returns Its entry.
   */
  add(thing: Thing, owner: string | null): Entry {
    const root = new Group();
    const entry: Entry = {
      thing,
      given: owner === null ? thing : null,
      owner,
      root,
      body: null,
      bodyKey: '',
      modelKey: null,
      model: null,
      card: null,
      light: null,
      halo: null,
      haloKey: '',
      place: [...thing.at],
      hidden: false,
      removed: false,
      creature: null,
      health: thing.health,
      down: false,
      seen: false,
      heading: null,
    };
    this.entries.set(thing.id, entry);
    this.stage.scene.add(root);
    this.build(entry);
    if (thing.solid) {
      this.solidMoved = true;
    }
    return entry;
  }

  /**
   * Changes a thing to new fields, rebuilding only the parts whose fields changed.
   *
   * @param entry The thing's entry.
   * @param thing Its new fields.
   */
  change(entry: Entry, thing: Thing): void {
    const before = entry.thing;
    entry.thing = thing;
    if (thing.health !== before.health) {
      entry.health = thing.health;
      entry.down = false;
    }
    if (thing.turn !== before.turn) {
      entry.heading = null;
    }
    const moved = before.at.some((value, index) => value !== thing.at[index]);
    if (moved) {
      entry.place = [...thing.at];
    }
    this.build(entry);
    if (
      thing.solid !== before.solid ||
      (thing.solid && moved) ||
      thing.size.some((value, index) => value !== before.size[index]) ||
      thing.turn !== before.turn ||
      thing.shape !== before.shape
    ) {
      this.solidMoved = true;
    }
  }

  /**
   * Takes a thing out of the world, freeing what it alone used.
   *
   * @param entry The thing's entry.
   */
  remove(entry: Entry): void {
    this.dropBody(entry);
    entry.light?.dispose();
    entry.light = null;
    this.dropHalo(entry);
    entry.root.removeFromParent();
    this.entries.delete(entry.thing.id);
    this.moving.delete(entry);
    this.cards.delete(entry);
    this.flipping.delete(entry);
    entry.removed = true;
    this.solidMoved = true;
    this.stage.shadowsDirty = true;
    if (entry.thing.image !== null) {
      this.prunePictures();
    }
  }

  /**
   * Builds or brings up to date a thing's parts: its place, body, light, and halo.
   *
   * @param entry The thing's entry.
   */
  private build(entry: Entry): void {
    const { thing } = entry;
    this.placeRoot(entry, 0);
    entry.root.visible = !entry.hidden;
    const key = bodyKey(thing, this.files);
    if (key !== entry.bodyKey) {
      this.dropBody(entry);
      entry.bodyKey = key;
      this.buildBody(entry);
    } else if (entry.model !== null) {
      this.refit(entry);
    } else if (entry.creature !== null) {
      this.scaleCreature(entry);
    } else if (entry.body !== null && thing.shape === 'scenery') {
      this.scatter(entry, entry.body);
    } else if (entry.body !== null && thing.shape === 'tile') {
      this.flipping.add(entry);
    } else if (entry.body !== null && entry.card === null && thing.shape !== 'box' && thing.shape !== 'ramp' && thing.shape !== 'picture' && thing.shape !== 'water' && thing.shape !== 'path') {
      entry.body.scale.set(thing.size[0], thing.size[1], thing.size[2]);
    }
    // What spins or bobs is there to be picked up, so it stays readable in the dark; a shared
    // material is left as it is.
    if (entry.body !== null && entry.creature === null && !((thing.shape === 'box' || thing.shape === 'ramp') && thing.grid) && (thing.spin !== 0 || thing.bob !== 0)) {
      readable(entry.body);
    }
    this.buildLight(entry);
    this.buildHalo(entry);
    if (thing.spin !== 0 || thing.bob !== 0) {
      this.moving.add(entry);
    } else {
      this.moving.delete(entry);
    }
    this.stage.shadowsDirty = true;
  }

  /**
   * Clears scattered scenery from under what else stands ({@link keepOff}), drawing anew what changed.
   *
   * @returns Whether anything did, for the simulation's world to be made again.
   */
  clearScatter(): boolean {
    const entries = [...this.entries.values()].filter((entry) => !entry.hidden);
    const places = new Map(entries.map((entry) => [entry.thing, entry.thing.shape === 'scenery' && entry.thing.count > 1 ? entry.thing : { ...entry.thing, at: entry.place }]));
    const changed = new Set(keepOff([...places.values()]));
    for (const entry of entries) {
      const copies = entry.body instanceof InstancedMesh ? entry.body.count : null;
      if (changed.has(entry.thing) || (copies !== null && copies !== scatterOf(entry.thing, spawnOf(this.stage.look)).length)) {
        this.dropBody(entry);
        this.buildBody(entry);
      }
    }
    return changed.size > 0;
  }

  /**
   * Places a thing's root at its place and turns it, its motion at a time included.
   *
   * @param entry The thing's entry.
   * @param time Seconds of game time, for spin and bob.
   */
  private placeRoot(entry: Entry, time: number): void {
    const { thing, root } = entry;
    const lift = thing.bob === 0 ? 0 : (thing.bob * (1 - Math.cos((2 * Math.PI * time) / BOB_PERIOD))) / 2;
    root.position.set(entry.place[0], entry.place[1] + lift, entry.place[2]);
    // Scattered copies are turned one by one, so that they stay where their columns are.
    const turned = thing.shape === 'scenery' && thing.count > 1 ? 0 : thing.turn;
    // Turned first, then tipped about its own axes, around the middle of its bottom.
    root.rotation.set((thing.tilt * Math.PI) / 180, entry.heading ?? ((turned + thing.spin * time) * Math.PI) / 180, (-thing.lean * Math.PI) / 180, 'YXZ');
    if (entry.creature !== null) {
      entry.creature.stance = thing.pose;
    }
  }

  /**
   * Turns and tips a thing where it stands, as a slide does.
   *
   * @param entry The thing's entry.
   * @param angles Its new `turn`, `tilt`, and `lean` in degrees.
   * @param time Seconds of game time.
   */
  orient(entry: Entry, angles: { turn: number; tilt: number; lean: number }, time: number): void {
    if (angles.turn !== entry.thing.turn) {
      entry.heading = null;
    }
    entry.thing = { ...entry.thing, ...angles };
    this.placeRoot(entry, time);
    this.stage.shadowsDirty = true;
  }

  /**
   * Builds a thing's drawn part for its shape.
   *
   * @param entry The thing's entry.
   */
  private buildBody(entry: Entry): void {
    const { thing } = entry;
    switch (thing.shape) {
      case 'light':
        return;
      case 'box':
      case 'ramp':
        this.showBody(entry, this.columnMesh(entry));
        return;
      case 'tile':
        this.showBody(entry, tileBody(thing));
        return;
      case 'water':
        this.showBody(entry, waterBody(thing));
        return;
      case 'path':
        this.showBody(entry, pathBody(thing));
        return;
      case 'sign':
        this.showBody(entry, signBody(thing));
        return;
      case 'animal':
        if (thing.model !== null) {
          this.loadModel(entry, thing.model);
        } else {
          entry.creature = new Creature(thing.species, thing.tinted ? thing.color : null, thing.outfit);
          this.scaleCreature(entry);
          this.showBody(entry, entry.creature.object);
        }
        return;
      case 'scenery': {
        const material = new MeshLambertMaterial({ vertexColors: true, flatShading: true });
        const copies = scatterOf(thing, spawnOf(this.stage.look)).length;
        const mesh = new InstancedMesh(sceneryGeometry(thing.kind, thing.tinted ? thing.color : null), material, copies);
        mesh.castShadow = thing.kind !== 'grass' && thing.kind !== 'flowers';
        mesh.receiveShadow = true;
        this.scatter(entry, mesh);
        this.showBody(entry, mesh);
        return;
      }
      case 'model':
        if (thing.model !== null) {
          this.loadModel(entry, thing.model);
          return;
        }
        if (thing.image !== null) {
          this.loadPicture(entry, thing.image);
        }
        return;
      case 'picture':
        if (thing.image !== null) {
          this.loadPicture(entry, thing.image);
        } else {
          this.problems.push({ where: thing.id, message: 'A picture needs an image file; nothing is shown.' });
        }
        return;
      default: {
        const mesh = new Mesh(roundGeometry(thing), ownMaterial(thing, this.stage));
        mesh.scale.set(thing.size[0], thing.size[1], thing.size[2]);
        mesh.castShadow = thing.opacity >= 1;
        mesh.receiveShadow = true;
        this.showBody(entry, mesh);
      }
    }
  }

  /**
   * Scales a creature from its species' natural size to its thing's.
   *
   * @param entry The creature's entry.
   */
  private scaleCreature(entry: Entry): void {
    const [width = 1, height = 1, depth = 1] = game.world.natural.species[entry.thing.species].size;
    const size = entry.thing.size;
    entry.creature?.object.scale.set(size[0] / width, size[1] / height, size[2] / depth);
  }

  /**
   * Places the copies of a piece of scenery.
   *
   * @param entry The thing's entry.
   * @param mesh Its instanced mesh.
   */
  private scatter(entry: Entry, mesh: Object3D): void {
    if (!(mesh instanceof InstancedMesh)) {
      return;
    }
    const { thing } = entry;
    const [width = 1, height = 1, depth = 1] = game.world.natural.kind[thing.kind].size;
    const scale = new Vector3(thing.size[0] / width, thing.size[1] / height, thing.size[2] / depth);
    const matrix = new Matrix4();
    const turn = new Quaternion();
    const up = new Vector3(0, 1, 0);
    const at = new Vector3();
    const grown = new Vector3();
    scatterOf(thing, spawnOf(this.stage.look)).forEach((copy, index) => {
      turn.setFromAxisAngle(up, copy.turn + (thing.count > 1 ? (thing.turn * Math.PI) / 180 : 0));
      matrix.compose(at.set(copy.x, 0, copy.z), turn, grown.copy(scale).multiplyScalar(copy.scale));
      mesh.setMatrixAt(index, matrix);
    });
    mesh.instanceMatrix.needsUpdate = true;
    mesh.computeBoundingSphere();
  }

  /**
   * Moves a creature's joints for a frame, or topples the model that stands for one.
   *
   * @param entry The creature's entry.
   * @param dt Seconds since the last frame.
   * @param speed Its ground speed.
   * @param time Seconds of game time.
   * @returns Whether it moved.
   */
  pose(entry: Entry, dt: number, speed: number, time: number): boolean {
    if (entry.creature !== null) {
      return entry.creature.update(dt, speed, entry.thing.pace, time, entry.down);
    }
    const body = entry.body;
    const lean = entry.down ? Math.PI / 2 : 0;
    if (body === null || Math.abs(body.rotation.z - lean) < 1e-3) {
      return false;
    }
    body.rotation.z += (lean - body.rotation.z) * Math.min(1, dt * 7);
    return true;
  }

  /**
   * Makes a thing whole again, as it was given, as a new round starts.
   *
   * @param entry The thing's entry.
   * @param given The thing as the manifest gives it.
   */
  private reset(entry: Entry, given: Thing): void {
    entry.health = given.health;
    entry.down = false;
    entry.seen = false;
    entry.heading = null;
    if (entry.hidden) {
      this.hide(entry, false);
    }
    this.change(entry, given);
    entry.place = [...given.at];
    this.placeRoot(entry, 0);
    if (entry.creature !== null) {
      entry.creature.update(0, 0, 1, 0, false);
    } else if (entry.body !== null && given.shape === 'animal') {
      entry.body.rotation.z = 0;
    }
  }

  /**
   * Builds a box's or a ramp's mesh: the column geometry in world space at the thing's place,
   * offset back under its root so the root turns it about its middle.
   *
   * @param entry The thing's entry.
   * @returns The mesh.
   */
  private columnMesh(entry: Entry): Mesh {
    const { thing } = entry;
    const [x, y, z] = entry.place;
    const [width, height, depth] = thing.size;
    const x0 = x - width / 2;
    const x1 = x + width / 2;
    const z0 = z - depth / 2;
    const z1 = z + depth / 2;
    const top = y + height;
    const tops: [number, number, number, number] = thing.shape === 'ramp' ? rampCorners('+z', y, top) : [top, top, top, top];
    const material = isPlain(thing) ? gridMaterial(this.stage, thing.color) : ownMaterial(thing, this.stage);
    const mesh = new Mesh(columnGeometry(x0, x1, z0, z1, tops, y), material);
    mesh.position.set(-x, -y, -z);
    mesh.castShadow = thing.opacity >= 1;
    mesh.receiveShadow = true;
    return mesh;
  }

  /**
   * Puts a built body under a thing's root.
   *
   * @param entry The thing's entry.
   * @param body The body.
   */
  private showBody(entry: Entry, body: Object3D): void {
    entry.body = body;
    entry.root.add(body);
    this.stage.shadowsDirty = true;
  }

  /**
   * Takes a thing's body away and frees it.
   *
   * @param entry The thing's entry.
   */
  private dropBody(entry: Entry): void {
    if (entry.creature !== null) {
      entry.body?.removeFromParent();
      entry.creature.dispose();
      entry.creature = null;
      entry.body = null;
    }
    if (entry.body !== null) {
      entry.body.removeFromParent();
      if (entry.modelKey === null) {
        disposeBody(entry.body, new Set(this.stage.materials.values()));
      }
      entry.body = null;
    }
    if (entry.modelKey !== null) {
      this.releaseModel(entry.modelKey);
      entry.modelKey = null;
    }
    entry.model = null;
    entry.card = null;
    this.cards.delete(entry);
  }

  /**
   * Starts loading a thing's model, its picture standing in where it has one, and shows it when parsed.
   *
   * @param entry The thing's entry.
   * @param name The model file's name.
   */
  private loadModel(entry: Entry, name: string): void {
    const bytes = this.files.get(name);
    if (bytes === undefined) {
      this.problems.push({ where: entry.thing.id, message: `Its model "${name}" is not among the game's files.` });
      if (entry.thing.image !== null) {
        this.loadPicture(entry, entry.thing.image);
      }
      return;
    }
    const cached = cacheKey(name, bytes);
    let parsed = this.models.get(cached);
    if (parsed === undefined) {
      const loading = new GLTFLoader().parseAsync(bytes.slice(0), '').then((gltf) => {
        prepareMeshes(gltf.scene, this.lite, this.anisotropy);
        gltf.scene.traverse((node) => {
          if (isMesh(node)) {
            node.castShadow = true;
            node.receiveShadow = true;
          }
        });
        return gltf.scene;
      });
      parsed = { scene: loading, ready: null, uses: 0 };
      this.models.set(cached, parsed);
    }
    const model = parsed;
    model.uses += 1;
    entry.modelKey = cached;
    if (model.ready !== null) {
      this.showModel(entry, model.ready);
      return;
    }
    const key = entry.bodyKey;
    this.track(
      model.scene.then(
        (scene) => {
          model.ready = scene;
          if (!entry.removed && entry.bodyKey === key) {
            this.showModel(entry, scene);
          }
        },
        (error: unknown) => {
          this.models.delete(cached);
          if (entry.removed || entry.bodyKey !== key) {
            return;
          }
          entry.modelKey = null;
          this.problems.push({ where: entry.thing.id, message: `Its model "${name}" could not be read: ${describe(error)}` });
          if (entry.thing.image !== null) {
            this.loadPicture(entry, entry.thing.image);
          }
        },
      ),
    );
  }

  /**
   * Stands a copy of a parsed model up as a thing's body.
   *
   * @param entry The thing's entry.
   * @param scene The parsed model.
   */
  private showModel(entry: Entry, scene: Object3D): void {
    // A skinned model's copy needs its own skeleton, which a plain clone would share with the original.
    entry.model = cloneModel(scene);
    entry.body = new Group();
    this.refit(entry);
    this.showBody(entry, entry.body);
  }

  /**
   * Fits a loaded model to its thing's size again.
   *
   * @param entry The thing's entry, whose body holds the model.
   */
  private refit(entry: Entry): void {
    const { body, model } = entry;
    if (body === null || model === null) {
      return;
    }
    // The model leaves its old fit first, so its box is measured without that fit's scale.
    model.removeFromParent();
    body.clear();
    try {
      body.add(fitModel(model, entry.thing.size));
    } catch (error) {
      this.problems.push({ where: entry.thing.id, message: describe(error) });
    }
    this.stage.shadowsDirty = true;
  }

  /**
   * Gives up a thing's use of a parsed model, freeing the model when no thing shows it and the
   * manifest does not name it.
   *
   * @param key The model's cache key.
   */
  private releaseModel(key: string): void {
    const parsed = this.models.get(key);
    if (parsed !== undefined) {
      parsed.uses -= 1;
      this.pruneModels();
    }
  }

  /**
   * Starts cutting a thing's picture out and stands it up when done.
   *
   * @param entry The thing's entry.
   * @param name The picture file's name.
   */
  private loadPicture(entry: Entry, name: string): void {
    const bytes = this.files.get(name);
    if (bytes === undefined) {
      this.problems.push({ where: entry.thing.id, message: `Its picture "${name}" is not among the game's files.` });
      return;
    }
    const cached = cacheKey(name, bytes);
    let picture = this.pictures.get(cached);
    if (picture === undefined) {
      picture = { cut: cutOut(bytes.slice(0)), ready: null };
      this.pictures.set(cached, picture);
    }
    const shared = picture;
    if (shared.ready !== null) {
      this.showPicture(entry, shared.ready);
      return;
    }
    const key = entry.bodyKey;
    this.track(
      shared.cut.then(
        (canvas) => {
          shared.ready = canvas;
          if (!entry.removed && entry.bodyKey === key && entry.body === null) {
            this.showPicture(entry, canvas);
          }
        },
        (error: unknown) => {
          this.pictures.delete(cached);
          if (!entry.removed) {
            this.problems.push({ where: entry.thing.id, message: `Its picture "${name}" could not be read: ${describe(error)}` });
          }
        },
      ),
    );
  }

  /**
   * Stands a cut-out picture up as a thing's body, sized to fit the thing.
   *
   * @param entry The thing's entry.
   * @param canvas The cut-out.
   */
  private showPicture(entry: Entry, canvas: HTMLCanvasElement): void {
    const texture = new CanvasTexture(canvas);
    texture.colorSpace = SRGBColorSpace;
    texture.minFilter = LinearMipmapLinearFilter;
    texture.anisotropy = this.anisotropy;
    const aspect = canvas.width / canvas.height;
    const [width, height, depth] = entry.thing.size;
    const tall = Math.min(height, Math.max(width, depth) / aspect);
    const geometry = new PlaneGeometry(aspect * tall, tall);
    geometry.translate(0, tall / 2, 0);
    const quad = new Mesh(geometry, new MeshBasicMaterial({ map: texture, alphaTest: 0.5, side: DoubleSide }));
    quad.castShadow = true;
    const card = new Group();
    card.add(quad);
    entry.card = card;
    this.cards.add(entry);
    this.showBody(entry, card);
  }

  /**
   * Keeps a load in {@link Props.loads} until it ends.
   *
   * @param load The load.
   */
  private track(load: Promise<void>): void {
    this.loads.add(load);
    void load.finally(() => {
      this.loads.delete(load);
    });
  }

  /**
   * Gives a thing the light it asks for, changing the one it has in place.
   *
   * @param entry The thing's entry.
   */
  private buildLight(entry: Entry): void {
    const { thing } = entry;
    if (thing.light <= 0) {
      if (entry.light !== null) {
        entry.light.removeFromParent();
        entry.light.dispose();
        entry.light = null;
      }
      return;
    }
    entry.light ??= new PointLight();
    entry.light.color.set(thing.color);
    entry.light.intensity = thing.light * LIGHT_SCALE;
    entry.light.distance = thing.range;
    entry.light.decay = 2;
    entry.light.position.set(0, thing.shape === 'light' ? 0 : thing.size[1] / 2, 0);
    if (entry.light.parent !== entry.root) {
      entry.root.add(entry.light);
    }
  }

  /**
   * Gives a glowing thing its halo where the look draws halos, and takes it away where not.
   *
   * @param entry The thing's entry.
   */
  private buildHalo(entry: Entry): void {
    const { thing } = entry;
    const wanted = this.stage.look.glow && thing.glow > 0 && thing.shape !== 'light';
    const key = wanted ? JSON.stringify([thing.color, thing.glow, thing.size, thing.opacity]) : '';
    if (key === entry.haloKey) {
      return;
    }
    this.dropHalo(entry);
    entry.haloKey = key;
    if (!wanted) {
      return;
    }
    this.haloMap ??= haloTexture();
    const material = new SpriteMaterial({
      map: this.haloMap,
      color: new Color(thing.color),
      blending: AdditiveBlending,
      transparent: true,
      depthWrite: false,
      opacity: Math.min(1, 0.35 + thing.glow * 0.25) * thing.opacity,
    });
    const halo = new Sprite(material);
    const [width, height, depth] = thing.size;
    halo.scale.setScalar(Math.max(width, height, depth) * HALO_SPREAD);
    halo.position.set(0, height / 2, 0);
    entry.halo = halo;
    entry.root.add(halo);
  }

  /**
   * Takes a thing's halo away.
   *
   * @param entry The thing's entry.
   */
  private dropHalo(entry: Entry): void {
    if (entry.halo !== null) {
      entry.halo.removeFromParent();
      entry.halo.material.dispose();
      entry.halo = null;
    }
    entry.haloKey = '';
  }

  /**
   * Applies a new look to the things: halos come or go with the look's `glow`, and the mirrors
   * reflect the new sky.
   */
  applyLook(): void {
    for (const entry of this.entries.values()) {
      this.buildHalo(entry);
      entry.root.traverse((node) => {
        if (isMesh(node) && node.material instanceof MeshStandardMaterial && entry.modelKey === null) {
          node.material.envMap = this.stage.environment;
          node.material.needsUpdate = true;
        }
      });
    }
  }

  /**
   * Moves a thing to a place, as a script does.
   *
   * @param entry The thing's entry.
   * @param x The new x.
   * @param y The new height of its bottom.
   * @param z The new z.
   * @param time Seconds of game time, for its motion.
   */
  move(entry: Entry, x: number, y: number, z: number, time: number): void {
    entry.place = [x, y, z];
    entry.thing = { ...entry.thing, at: [x, y, z] };
    this.placeRoot(entry, time);
    if (entry.thing.solid) {
      this.solidMoved = true;
    }
    this.stage.shadowsDirty = true;
  }

  /**
   * Hides or shows a thing, as a script does.
   *
   * @param entry The thing's entry.
   * @param hidden Whether to hide it.
   */
  hide(entry: Entry, hidden: boolean): void {
    entry.hidden = hidden;
    entry.root.visible = !hidden;
    this.stage.shadowsDirty = true;
    this.solidMoved = true;
  }

  /**
   * Advances spin and bob.
   *
   * @param time Seconds of game time.
   */
  animate(time: number, dt = 0): void {
    driftWater(time);
    for (const entry of this.flipping) {
      if (entry.body === null || !flipTile(entry.body, entry.thing.down, dt)) {
        this.flipping.delete(entry);
      }
      this.stage.shadowsDirty = true;
    }
    for (const entry of this.moving) {
      this.placeRoot(entry, time);
      if (entry.thing.bob !== 0 && entry.thing.solid && !entry.hidden) {
        this.solidMoved = true;
      }
      this.stage.shadowsDirty = true;
    }
  }

  /**
   * Turns the pictures to the camera.
   *
   * @param cameraX The camera's x.
   * @param cameraZ The camera's z.
   */
  faceCamera(cameraX: number, cameraZ: number): void {
    for (const entry of this.cards) {
      const card = entry.card;
      if (card !== null) {
        const { x, z } = entry.root.position;
        card.rotation.y = Math.atan2(cameraX - x, cameraZ - z) - entry.root.rotation.y;
      }
    }
  }

  /**
   * Where a thing's bottom stands now, its bob included.
   *
   * @param entry The thing's entry.
   * @returns `[x, y, z]`.
   */
  placeOf(entry: Entry): [number, number, number] {
    return [entry.root.position.x, entry.root.position.y, entry.root.position.z];
  }

  /** Frees every thing a script owns, by its owner. */
  removeOwned(owner: string): void {
    for (const entry of [...this.entries.values()]) {
      if (entry.owner === owner) {
        this.remove(entry);
      }
    }
  }
}

/**
 * Says what an unknown failure was, in a sentence.
 *
 * @param error What was thrown.
 * @returns Its message.
 */
function describe(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}
