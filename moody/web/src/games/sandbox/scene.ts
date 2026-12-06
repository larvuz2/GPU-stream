/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The playground as three draws it: sky, light, the floor and its shapes, and the character's shadow.
 *
 * Every shape is drawn from the world's own data (`world.ts`), so what the player stands on is
 * what the player sees. Each column becomes one mesh whose faces carry world-space texture
 * coordinates, so one tiled texture (a light square with a faint grid, a meter to a cell) lays
 * the same grid on the floor and on every block whatever its size: the grid is what lets a player
 * judge speed and distance. The sky is a dome colored by height, and fog of the horizon's color
 * softens the floor's far edge into it.
 *
 * Light is soft and cheap on any screen: a hemisphere light for the ambient and one sun whose
 * shadow map is drawn once, since nothing in the world moves (`shadowMap.autoUpdate` is off and
 * the map is redrawn only on request). The character casts no shadow into that map; it has a
 * blob under its feet instead ({@link Stage.blob}), laid on the slope it stands over, which costs
 * one quad and reads more clearly while jumping than a cast shadow would.
 * @module
 */
import {
  BackSide,
  BufferGeometry,
  CanvasTexture,
  Color,
  DirectionalLight,
  Float32BufferAttribute,
  Fog,
  HemisphereLight,
  LinearMipmapLinearFilter,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  PlaneGeometry,
  RepeatWrapping,
  Scene,
  SphereGeometry,
  SRGBColorSpace,
  Vector3,
} from 'three';
import { supportHeight, type Block, type Ramp, type World } from './world';

/** The color the sky fades to at the horizon, which the fog shares. */
const HORIZON = 0xe4eef3;
/** The color at the top of the sky. */
const ZENITH = 0x7fb6e0;
/** How deep the floor's slab reaches below the ground, so its edge reads as a cliff. */
const FLOOR_DEPTH = 3;
/** How many meters one repeat of the grid texture covers. */
const GRID_METERS = 4;

/** The drawn playground. */
export interface Stage {
  /** The scene holding everything. */
  scene: Scene;
  /** The soft shadow under the character, placed each frame by {@link placeBlob}. */
  blob: Mesh<PlaneGeometry, MeshBasicMaterial>;
}

/**
 * Draws the grid every surface is dressed with: a white square of {@link GRID_METERS} cells a side,
 * with faint lines between cells and a firmer one at the edge, tinted by each material's color.
 *
 * @param anisotropy The texture's anisotropic filtering, which keeps the grid crisp at a glancing angle.
 * @returns The texture, repeating.
 */
function gridTexture(anisotropy: number): CanvasTexture {
  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext('2d');
  if (context !== null) {
    context.fillStyle = '#ffffff';
    context.fillRect(0, 0, size, size);
    const cell = size / GRID_METERS;
    context.fillStyle = 'rgba(60, 70, 80, 0.07)';
    for (let i = 1; i < GRID_METERS; i += 1) {
      context.fillRect(i * cell - 1, 0, 2, size);
      context.fillRect(0, i * cell - 1, size, 2);
    }
    context.fillStyle = 'rgba(60, 70, 80, 0.13)';
    context.fillRect(0, 0, 3, size);
    context.fillRect(0, 0, size, 3);
  }
  const texture = new CanvasTexture(canvas);
  texture.wrapS = RepeatWrapping;
  texture.wrapT = RepeatWrapping;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.anisotropy = anisotropy;
  texture.colorSpace = SRGBColorSpace;
  return texture;
}

/**
 * Builds the solid of a column: its top, whose four corners may stand at different heights, and
 * its four sides down to a bottom, each face with its own vertices so it shades flat.
 *
 * @param x0 The lower x.
 * @param x1 The upper x.
 * @param z0 The lower z.
 * @param z1 The upper z.
 * @param tops The top's height at the corners `(x0, z0)`, `(x1, z0)`, `(x1, z1)`, `(x0, z1)`.
 * @param bottom The height of the bottom.
 * @returns The geometry, in world space, with grid coordinates.
 */
function columnGeometry(
  x0: number,
  x1: number,
  z0: number,
  z1: number,
  tops: readonly [number, number, number, number],
  bottom: number,
): BufferGeometry {
  const [a, b, c, d] = tops;
  const positions: number[] = [];
  const quad = (p: readonly number[]): void => {
    // Two triangles, (p0 p1 p2) and (p0 p2 p3), wound counterclockwise seen from outside.
    positions.push(...p.slice(0, 9), ...p.slice(0, 3), ...p.slice(6, 12));
  };
  quad([x0, a, z0, x0, d, z1, x1, c, z1, x1, b, z0]);
  quad([x0, bottom, z1, x1, bottom, z1, x1, c, z1, x0, d, z1]);
  quad([x1, bottom, z0, x0, bottom, z0, x0, a, z0, x1, b, z0]);
  quad([x1, bottom, z1, x1, bottom, z0, x1, b, z0, x1, c, z1]);
  quad([x0, bottom, z0, x0, bottom, z1, x0, d, z1, x0, a, z0]);
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
  geometry.computeVertexNormals();
  geometry.setAttribute('uv', gridCoordinates(positions, geometry.getAttribute('normal').array));
  return geometry;
}

/**
 * Texture coordinates that lay the grid in world space: each face is projected along the axis
 * its normal leans on most, so a cell is a meter on every face.
 *
 * @param positions The vertices' positions, three numbers each.
 * @param normals Their normals, three numbers each.
 * @returns The coordinates attribute.
 */
function gridCoordinates(positions: readonly number[], normals: ArrayLike<number>): Float32BufferAttribute {
  const uv: number[] = [];
  for (let i = 0; i < positions.length; i += 3) {
    const x = positions[i] ?? 0;
    const y = positions[i + 1] ?? 0;
    const z = positions[i + 2] ?? 0;
    const nx = Math.abs(normals[i] ?? 0);
    const ny = Math.abs(normals[i + 1] ?? 0);
    const nz = Math.abs(normals[i + 2] ?? 0);
    if (ny >= nx && ny >= nz) {
      uv.push(x / GRID_METERS, z / GRID_METERS);
    } else if (nx >= nz) {
      uv.push(z / GRID_METERS, y / GRID_METERS);
    } else {
      uv.push(x / GRID_METERS, y / GRID_METERS);
    }
  }
  return new Float32BufferAttribute(uv, 2);
}

/**
 * The heights of a ramp's top at its corners.
 *
 * @param ramp The ramp.
 * @returns Its top at `(x0, z0)`, `(x1, z0)`, `(x1, z1)`, `(x0, z1)`.
 */
function rampCorners(ramp: Ramp): [number, number, number, number] {
  const { low, high } = ramp;
  switch (ramp.rises) {
    case '+x':
      return [low, high, high, low];
    case '-x':
      return [high, low, low, high];
    case '+z':
      return [low, low, high, high];
    case '-z':
      return [high, high, low, low];
  }
}

/**
 * Builds the sky: a dome shaded from the horizon's haze to a clear blue overhead, below the
 * horizon the haze again, so the void past the floor's edge reads as distance.
 *
 * @returns The dome, drawn behind everything and out of the fog.
 */
function skyDome(): Mesh {
  const geometry = new SphereGeometry(400, 32, 16);
  const horizon = new Color(HORIZON);
  const zenith = new Color(ZENITH);
  const color = new Color();
  const position = geometry.getAttribute('position');
  const colors: number[] = [];
  for (let i = 0; i < position.count; i += 1) {
    const up = Math.max(0, position.getY(i) / 400);
    color.copy(horizon).lerp(zenith, Math.pow(up, 0.55));
    colors.push(color.r, color.g, color.b);
  }
  geometry.setAttribute('color', new Float32BufferAttribute(colors, 3));
  const sky = new Mesh(geometry, new MeshBasicMaterial({ vertexColors: true, side: BackSide, fog: false, depthWrite: false }));
  sky.renderOrder = -1;
  return sky;
}

/**
 * Draws the soft round shadow the character stands in.
 *
 * @returns A quad lying flat, a radial fade from gray to clear.
 */
function blobShadow(): Mesh<PlaneGeometry, MeshBasicMaterial> {
  const size = 64;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext('2d');
  if (context !== null) {
    const gradient = context.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
    gradient.addColorStop(0, 'rgba(40, 50, 60, 0.6)');
    gradient.addColorStop(0.5, 'rgba(40, 50, 60, 0.42)');
    gradient.addColorStop(1, 'rgba(40, 50, 60, 0)');
    context.fillStyle = gradient;
    context.fillRect(0, 0, size, size);
  }
  const material = new MeshBasicMaterial({
    map: new CanvasTexture(canvas),
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
  });
  const geometry = new PlaneGeometry(1, 1);
  geometry.rotateX(-Math.PI / 2);
  return new Mesh(geometry, material);
}

/**
 * Builds the drawn playground.
 *
 * @param world The playground's layout.
 * @param lite Whether the screen is a phone's, which gets a smaller, harder shadow map.
 * @param anisotropy The grid texture's anisotropic filtering.
 * @returns The stage.
 */
export function buildStage(world: World, lite: boolean, anisotropy: number): Stage {
  const scene = new Scene();
  scene.background = new Color(HORIZON);
  scene.fog = new Fog(HORIZON, 45, 150);
  scene.add(skyDome());

  scene.add(new HemisphereLight(0xf4f8ff, 0xc9bfae, 1.9));
  const sun = new DirectionalLight(0xfff6e8, 1.7);
  sun.position.set(-14, 26, -10);
  sun.castShadow = true;
  sun.shadow.mapSize.set(lite ? 1024 : 2048, lite ? 1024 : 2048);
  const reach = 30;
  sun.shadow.camera.left = -reach;
  sun.shadow.camera.right = reach;
  sun.shadow.camera.top = reach;
  sun.shadow.camera.bottom = -reach;
  sun.shadow.camera.near = 1;
  sun.shadow.camera.far = 80;
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = 0.03;
  sun.shadow.radius = 3;
  scene.add(sun);
  scene.add(sun.target);

  const grid = gridTexture(anisotropy);
  const materials = new Map<number, MeshLambertMaterial>();
  const material = (color: number): MeshLambertMaterial => {
    let found = materials.get(color);
    if (found === undefined) {
      found = new MeshLambertMaterial({ color, map: grid });
      materials.set(color, found);
    }
    return found;
  };
  const addColumn = (geometry: BufferGeometry, color: number, casts: boolean): void => {
    const mesh = new Mesh(geometry, material(color));
    mesh.castShadow = casts;
    mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    scene.add(mesh);
  };
  const floor: Block = world.floor;
  addColumn(
    columnGeometry(floor.x0, floor.x1, floor.z0, floor.z1, [floor.top, floor.top, floor.top, floor.top], -FLOOR_DEPTH),
    floor.color,
    false,
  );
  for (const block of world.blocks) {
    const { top } = block;
    addColumn(columnGeometry(block.x0, block.x1, block.z0, block.z1, [top, top, top, top], floor.top), block.color, true);
  }
  for (const ramp of world.ramps) {
    addColumn(columnGeometry(ramp.x0, ramp.x1, ramp.z0, ramp.z1, rampCorners(ramp), floor.top), ramp.color, true);
  }

  const blob = blobShadow();
  scene.add(blob);
  return { scene, blob };
}

/** The ground's normal under the character, reused every frame. */
const normal = new Vector3();
/** Straight up, the blob's resting normal. */
const UP = new Vector3(0, 1, 0);

/**
 * Lays the blob shadow on the ground under the character, along the slope there, smaller and
 * fainter the higher the character is above it.
 *
 * @param stage The stage.
 * @param world The playground's layout.
 * @param x The character's x.
 * @param y The height of its feet.
 * @param z The character's z.
 * @param height The character's height, which sizes the shadow.
 */
export function placeBlob(stage: Stage, world: World, x: number, y: number, z: number, height: number): void {
  const ground = supportHeight(world, x, z, 0);
  const blob = stage.blob;
  if (ground === -Infinity || y - ground > 12) {
    blob.visible = false;
    return;
  }
  const probe = 0.15;
  const dx = supportHeight(world, x + probe, z, 0) - supportHeight(world, x - probe, z, 0);
  const dz = supportHeight(world, x, z + probe, 0) - supportHeight(world, x, z - probe, 0);
  // A step's edge under the probe is not a slope; only a gentle rise tilts the shadow.
  const tilt = Math.abs(dx) < 0.2 && Math.abs(dz) < 0.2;
  normal.set(tilt ? -dx : 0, 2 * probe, tilt ? -dz : 0).normalize();
  blob.quaternion.setFromUnitVectors(UP, normal);
  const above = Math.max(0, y - ground);
  const fade = 1 / (1 + above * 0.6);
  const size = Math.max(0.35, height * 0.42) * (0.6 + 0.4 * fade);
  blob.scale.set(size, 1, size);
  blob.position.set(x, ground + 0.02, z);
  blob.material.opacity = fade;
  blob.visible = true;
}
