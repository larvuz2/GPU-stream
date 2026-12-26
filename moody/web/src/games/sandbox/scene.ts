/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The world as three draws it: sky, light, the floor, the grid that dresses it, and the
 * character's shadow; the things standing on it are drawn by `props.ts` with this module's
 * column geometry and grid.
 *
 * Every solid is drawn from the same numbers the simulation collides with (`things.ts`), so what
 * the player stands on is what the player sees. A box or a ramp becomes one mesh whose faces
 * carry world-space texture coordinates, so one tiled texture (a light square with a faint grid, a
 * meter to a cell) lays the same grid on the floor and on every block whatever its size: the grid
 * is what lets a player judge speed and distance. The sky is a dome colored by height, and fog of
 * the horizon's color softens the floor's far edge into it.
 *
 * Everything here follows the world's look settings (`moody/game.json`, `world.look`), and a new
 * look is applied in place ({@link applyLook}): the dome is recolored, the lights and the fog are
 * set, the grid is redrawn into the same texture, and the floor is rebuilt only when its size
 * changes, so nothing that did not change is rebuilt and no material is recompiled.
 *
 * Light is soft and cheap on any screen: a hemisphere light for the ambient and one sun whose
 * shadow map is drawn only when something it lights moved ({@link Stage.shadowsDirty}; the loop
 * asks for a redraw then, since `shadowMap.autoUpdate` is off). The character casts no shadow into
 * that map; it has a blob under its feet instead ({@link Stage.blob}), laid on the slope it stands
 * over, which costs one quad and reads more clearly while jumping than a cast shadow would; on a
 * floor that is not the default's it is black, since the light one would vanish on a dark floor.
 *
 * A look whose `ground` is not `grid` lays the floor with a mottled surface in the floor's color
 * instead (grass, dirt, sand, snow, stone), which is what makes an outdoor world read as one.
 *
 * A grid brighter than its floor, as on a night floor, glows: its lines are drawn again into an
 * emissive map, so they shine in the dark rather than only where the light falls. A metal thing
 * needs something to mirror, and a world has no surroundings but its sky, so {@link reflectSky}
 * renders the sky dome with a bright spot for the sun, one for each light, and a spiral of small
 * sparkles into an environment map (PMREM), with no file to download; it is rebuilt only when the
 * look or the lights change, and only while some thing is metal.
 * @module
 */
import { isMesh } from './figure';
import {
  BackSide,
  BufferGeometry,
  CanvasTexture,
  Color,
  DirectionalLight,
  Float32BufferAttribute,
  Fog,
  HemisphereLight,
  MeshStandardMaterial,
  ShaderChunk,
  type Object3D,
  LinearMipmapLinearFilter,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  PlaneGeometry,
  PMREMGenerator,
  Points,
  PointsMaterial,
  RepeatWrapping,
  Scene,
  SphereGeometry,
  SRGBColorSpace,
  Vector3,
  type Texture,
  type WebGLRenderer,
} from 'three';
import { defaultLook, seeded, type Look } from './things';
import { supportHeight, type Rise, type World } from './world';

/** How deep the floor's slab reaches below the ground, so its edge reads as a cliff. */
const FLOOR_DEPTH = 3;
/** How many meters one repeat of the grid texture covers. */
const GRID_METERS = 4;
/** The floor's color in the base world, on which the blob is gray rather than dark. */
const DEFAULT_FLOOR = defaultLook().floor;
/** The side of the grid texture, in pixels. */
const GRID_PIXELS = 512;
/** The sky dome's radius, inside the camera's far plane. */
const SKY_RADIUS = 400;
/** How far the sun stands from the world's middle, which its shadow camera's range is set for. */
const SUN_DISTANCE = Math.hypot(...defaultLook().sunDirection);

/** The drawn world. */
export interface Stage {
  /** The scene holding everything. */
  scene: Scene;
  /** The soft shadow under the character, placed each frame by {@link placeBlob}; added by {@link addBlob}. */
  blob: Mesh<PlaneGeometry, MeshBasicMaterial>;
  /** The sky dome, recolored by a new look. */
  sky: Mesh<SphereGeometry, MeshBasicMaterial>;
  /** The ambient light. */
  ambient: HemisphereLight;
  /** The sun, which casts the shadows. */
  sun: DirectionalLight;
  /** The grid every gridded surface wears, redrawn in place by a new look. */
  grid: CanvasTexture;
  /** The grid's lines alone, lit, which gridded surfaces glow with where the lines are brighter than the floor; else `null`. */
  lines: CanvasTexture | null;
  /** The floor, or `null` for none. */
  floor: Mesh<BufferGeometry, MeshLambertMaterial> | null;
  /** The plain gridded material of each color, shared by the floor and by every box and ramp of that color. */
  materials: Map<string, MeshLambertMaterial>;
  /** The look drawn now. */
  look: Look;
  /** Whether the sun's shadow map has to be drawn again, since something it lights changed. */
  shadowsDirty: boolean;
  /** The textures' anisotropic filtering. */
  anisotropy: number;
  /** What metal and polished things reflect: the sky, made by {@link reflectSky}; `null` until one is shown. */
  environment: Texture | null;
}

/** The most a lamp or a torch lights a surface it is right against, in the units its color times strength make. */
const NEAR_CAP = 3.5;
/** The light, sun and sky together in the dimmest channel, above which nothing needs help being seen. */
const BRIGHT_ENOUGH = 1.6;
/** The most of its own color a figure shows with no light at all. */
const NIGHT_MOST = 0.4;

/** How much of its own color whoever is played, and what is to be picked up, shows by itself. */
const NIGHT = { value: 0 };

/**
 * The share of its own color a figure needs to stay readable under a look: none in daylight, more
 * the darker it is, judged by the dimmest channel, since a blue night turns orange to brown.
 *
 * @param look The look.
 * @returns A share from 0 to {@link NIGHT_MOST}.
 */
export function nightFloor(look: Look): number {
  const sun = new Color(look.sun);
  const sky = new Color(look.ambient);
  const dimmest = Math.min(...(['r', 'g', 'b'] as const).map((channel) => sun[channel] * look.sunStrength + sky[channel] * look.ambientStrength));
  return NIGHT_MOST * Math.max(0, Math.min(1, 1 - dimmest / BRIGHT_ENOUGH));
}

/**
 * Has everything under an object show at least {@link nightFloor} of its own color, so it reads in
 * any light. It costs one multiply and add a fragment, and nothing where the floor is 0.
 *
 * @param object What to keep readable.
 */
export function readable(object: Object3D): void {
  object.traverse((child) => {
    if (!isMesh(child)) {
      return;
    }
    for (const material of [child.material].flat()) {
      if (material.userData.readable === true || !(material instanceof MeshStandardMaterial || material instanceof MeshLambertMaterial)) {
        continue;
      }
      material.userData.readable = true;
      material.onBeforeCompile = (shader) => {
        shader.uniforms.nightFloor = NIGHT;
        shader.fragmentShader = `uniform float nightFloor;\n${shader.fragmentShader.replace(
          '#include <emissivemap_fragment>',
          '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * nightFloor;',
        )}`;
      };
      material.customProgramCacheKey = () => 'readable';
      material.needsUpdate = true;
    }
  });
}

/** Whether the lights' shader has been given its cap. */
let softened = false;

/**
 * Caps what a lamp or a torch gives a surface right against it, so a wall beside one keeps its color
 * instead of washing out to white; further off the falloff is three's own.
 */
function softenNearLights(): void {
  if (softened) {
    return;
  }
  softened = true;
  const cap = `\n\t\tlight.color /= max( 1.0, max( light.color.r, max( light.color.g, light.color.b ) ) / ${NEAR_CAP.toFixed(1)} );`;
  ShaderChunk.lights_pars_begin = ShaderChunk.lights_pars_begin.replace(
    /light\.color \*= getDistanceAttenuation\( lightDistance, (pointLight|spotLight)\.distance, \1\.decay \);/g,
    (line) => `${line}${cap}`,
  );
}

/**
 * Draws the grid every surface is dressed with: a white square of {@link GRID_METERS} cells a side,
 * with faint lines between cells and a firmer one at the edge, tinted by each material's color.
 *
 * @param canvas The texture's canvas.
 * @param color The lines' color, `#rrggbb`.
 * @param strength How strong the lines are, 1 being the base world's.
 */
function drawGrid(canvas: HTMLCanvasElement, color: string, strength: number): void {
  const context = canvas.getContext('2d');
  if (context === null) {
    return;
  }
  const size = GRID_PIXELS;
  // The color's own sRGB channels, as a canvas reads them; three's `Color` holds linear ones.
  const channel = (at: number): number => Number.parseInt(color.slice(at, at + 2), 16);
  const rgb = `${channel(1)}, ${channel(3)}, ${channel(5)}`;
  context.clearRect(0, 0, size, size);
  context.fillStyle = '#ffffff';
  context.fillRect(0, 0, size, size);
  const cell = size / GRID_METERS;
  context.fillStyle = `rgba(${rgb}, ${Math.min(1, 0.07 * strength)})`;
  for (let i = 1; i < GRID_METERS; i += 1) {
    context.fillRect(i * cell - 1, 0, 2, size);
    context.fillRect(0, i * cell - 1, size, 2);
  }
  context.fillStyle = `rgba(${rgb}, ${Math.min(1, 0.13 * strength)})`;
  context.fillRect(0, 0, 3, size);
  context.fillRect(0, 0, size, 3);
}

/**
 * The relative luminance of a color, for telling light lines from a dark floor.
 *
 * @param color The color, `#rrggbb`.
 * @returns From 0 (black) to 1 (white).
 */
function luminance(color: string): number {
  const channel = (at: number): number => Number.parseInt(color.slice(at, at + 2), 16) / 255;
  return 0.2126 * channel(1) + 0.7152 * channel(3) + 0.0722 * channel(5);
}

/**
 * Whether the grid's lines glow: lines brighter than the floor cannot be drawn by darkening it,
 * which is all the grid texture does, so they light it instead, a neon grid on a night floor.
 *
 * @param look The look.
 * @returns `true` where the lines are the brighter.
 */
function linesGlow(look: Look): boolean {
  return look.gridStrength > 0 && luminance(look.grid) > luminance(look.floor);
}

/**
 * Draws the grid's lines alone, in their color on black, for a gridded surface to glow with.
 *
 * @param canvas The texture's canvas.
 * @param color The lines' color, `#rrggbb`.
 * @param strength How strong the lines are.
 */
function drawLines(canvas: HTMLCanvasElement, color: string, strength: number): void {
  const context = canvas.getContext('2d');
  if (context === null) {
    return;
  }
  const size = GRID_PIXELS;
  const cell = size / GRID_METERS;
  context.globalAlpha = 1;
  context.fillStyle = '#000000';
  context.fillRect(0, 0, size, size);
  context.fillStyle = color;
  context.globalAlpha = Math.min(1, 0.12 * strength);
  for (let i = 1; i < GRID_METERS; i += 1) {
    context.fillRect(i * cell - 1, 0, 2, size);
    context.fillRect(0, i * cell - 1, size, 2);
  }
  context.globalAlpha = Math.min(1, 0.22 * strength);
  context.fillRect(0, 0, 3, size);
  context.fillRect(0, 0, size, 3);
  context.globalAlpha = 1;
}

/**
 * Lights or darkens the grid's lines on every shared gridded material, as the look asks.
 *
 * @param stage The stage.
 */
function lightLines(stage: Stage): void {
  const look = stage.look;
  if (linesGlow(look)) {
    if (stage.lines === null) {
      const canvas = document.createElement('canvas');
      canvas.width = GRID_PIXELS;
      canvas.height = GRID_PIXELS;
      stage.lines = new CanvasTexture(canvas);
      stage.lines.wrapS = RepeatWrapping;
      stage.lines.wrapT = RepeatWrapping;
      stage.lines.minFilter = LinearMipmapLinearFilter;
      stage.lines.anisotropy = stage.anisotropy;
      stage.lines.colorSpace = SRGBColorSpace;
    }
    drawLines(stage.lines.image, look.grid, look.gridStrength);
    stage.lines.needsUpdate = true;
  } else if (stage.lines !== null) {
    stage.lines.dispose();
    stage.lines = null;
  }
  for (const material of stage.materials.values()) {
    glowLines(material, stage.lines);
  }
}

/**
 * Sets a gridded material's lit lines.
 *
 * @param material The material.
 * @param lines The lines texture, or `null` for none.
 */
function glowLines(material: MeshLambertMaterial, lines: CanvasTexture | null): void {
  if (material.emissiveMap === lines) {
    return;
  }
  material.emissiveMap = lines;
  material.emissive.set(lines === null ? 0x000000 : 0xffffff);
  material.needsUpdate = true;
}

/**
 * Makes the grid texture.
 *
 * @param look The look, whose `grid` and `gridStrength` it draws.
 * @param anisotropy The texture's anisotropic filtering, which keeps the grid crisp at a glancing angle.
 * @returns The texture, repeating.
 */
function gridTexture(look: Look, anisotropy: number): CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = GRID_PIXELS;
  canvas.height = GRID_PIXELS;
  drawGrid(canvas, look.grid, look.gridStrength);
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
export function columnGeometry(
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
 * @param rises The direction it rises toward.
 * @param low The height of its low end.
 * @param high The height of its high end.
 * @returns Its top at `(x0, z0)`, `(x1, z0)`, `(x1, z1)`, `(x0, z1)`.
 */
export function rampCorners(rises: Rise, low: number, high: number): [number, number, number, number] {
  switch (rises) {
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
 * Colors the sky dome: shaded from the horizon's haze to the sky's color overhead, below the
 * horizon the haze again, so the void past the floor's edge reads as distance.
 *
 * @param geometry The dome.
 * @param look The look, whose `horizon` and `sky` it takes.
 */
function colorSky(geometry: SphereGeometry, look: Look): void {
  const horizon = new Color(look.horizon);
  const zenith = new Color(look.sky);
  const color = new Color();
  const position = geometry.getAttribute('position');
  const colors: number[] = [];
  for (let i = 0; i < position.count; i += 1) {
    const up = Math.max(0, position.getY(i) / SKY_RADIUS);
    color.copy(horizon).lerp(zenith, Math.pow(up, 0.55));
    colors.push(color.r, color.g, color.b);
  }
  geometry.setAttribute('color', new Float32BufferAttribute(colors, 3));
}

/**
 * Builds the sky dome.
 *
 * @param look The look.
 * @returns The dome, drawn behind everything and out of the fog.
 */
function skyDome(look: Look): Mesh<SphereGeometry, MeshBasicMaterial> {
  const geometry = new SphereGeometry(SKY_RADIUS, 32, 16);
  colorSky(geometry, look);
  const sky = new Mesh(geometry, new MeshBasicMaterial({ vertexColors: true, side: BackSide, fog: false, depthWrite: false }));
  sky.renderOrder = -1;
  sky.add(starField(look.stars));
  return sky;
}

/** How many stars a sky full of them holds. */
const STARS = 1600;

/**
 * Draws the stars all round, below the horizon too, so a view looking down into space sees them.
 *
 * @param share How thick, from none to 1.
 * @returns The points, as children of the sky.
 */
function starField(share: number): Points {
  const next = seeded('stars');
  const places: number[] = [];
  for (let i = 0; i < Math.round(STARS * share); i += 1) {
    const height = next() * 2 - 1;
    const around = next() * Math.PI * 2;
    const flat = Math.sqrt(1 - height * height) * SKY_RADIUS * 0.96;
    places.push(Math.cos(around) * flat, height * SKY_RADIUS * 0.96, Math.sin(around) * flat);
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(places, 3));
  const stars = new Points(geometry, new PointsMaterial({ color: '#ffffff', size: 2.2, sizeAttenuation: false, fog: false, depthWrite: false }));
  stars.frustumCulled = false;
  return stars;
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
 * The plain gridded material of a color, made once and shared.
 *
 * @param stage The stage.
 * @param color The color, `#rrggbb`.
 * @returns The material.
 */
export function gridMaterial(stage: Pick<Stage, 'materials' | 'grid' | 'lines'>, color: string): MeshLambertMaterial {
  let found = stage.materials.get(color);
  if (found === undefined) {
    found = new MeshLambertMaterial({ color: new Color(color), map: stage.grid });
    if (stage.lines !== null) {
      glowLines(found, stage.lines);
    }
    stage.materials.set(color, found);
  }
  return found;
}

/** How each ground is mottled: how many patches and blades, how far their shade strays, and how long a blade is. */
const GROUNDS: Readonly<Record<string, { patches: number; blades: number; stray: number; blade: number }>> = {
  grass: { patches: 140, blades: 2600, stray: 0.2, blade: 7 },
  dirt: { patches: 180, blades: 1400, stray: 0.22, blade: 2 },
  sand: { patches: 90, blades: 2200, stray: 0.09, blade: 2 },
  snow: { patches: 80, blades: 500, stray: 0.07, blade: 2 },
  stone: { patches: 200, blades: 700, stray: 0.18, blade: 3 },
};

/**
 * Draws a ground's surface in a color, tiling.
 *
 * @param ground Which ground.
 * @param color Its color, `#rrggbb`.
 * @param anisotropy Texture filtering.
 * @returns The texture, repeating.
 */
function groundTexture(ground: string, color: string, anisotropy: number): CanvasTexture {
  const size = 512;
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext('2d');
  const kind = GROUNDS[ground] ?? { patches: 140, blades: 1000, stray: 0.15, blade: 3 };
  if (context !== null) {
    context.fillStyle = color;
    context.fillRect(0, 0, size, size);
    const next = seeded(ground);
    const shaded = (amount: number, alpha: number): string => {
      const channel = (at: number): number => Number.parseInt(color.slice(at, at + 2), 16);
      const mixed = (at: number): number => Math.round(amount > 0 ? channel(at) + (255 - channel(at)) * amount : channel(at) * (1 + amount));
      return `rgba(${mixed(1)}, ${mixed(3)}, ${mixed(5)}, ${alpha})`;
    };
    // Each mark is drawn again across the edges it crosses, so the tile repeats without a seam.
    const wrapped = (x: number, y: number, draw: (x: number, y: number) => void): void => {
      for (const dx of x < 48 ? [0, size] : x > size - 48 ? [0, -size] : [0]) {
        for (const dy of y < 48 ? [0, size] : y > size - 48 ? [0, -size] : [0]) {
          draw(x + dx, y + dy);
        }
      }
    };
    for (let i = 0; i < kind.patches; i += 1) {
      const radius = 10 + next() * 36;
      context.fillStyle = shaded((next() - 0.5) * 2 * kind.stray, 0.35);
      wrapped(next() * size, next() * size, (x, y) => {
        context.beginPath();
        context.ellipse(x, y, radius, radius * 0.7, i, 0, Math.PI * 2);
        context.fill();
      });
    }
    for (let i = 0; i < kind.blades; i += 1) {
      const lean = (next() - 0.5) * 3;
      context.strokeStyle = shaded((next() - 0.45) * 2.4 * kind.stray, 0.8);
      context.lineWidth = 2;
      wrapped(next() * size, next() * size, (x, y) => {
        context.beginPath();
        context.moveTo(x, y);
        context.lineTo(x + lean, y - kind.blade);
        context.stroke();
      });
    }
  }
  const texture = new CanvasTexture(canvas);
  texture.wrapS = RepeatWrapping;
  texture.wrapT = RepeatWrapping;
  // Two repeats of the grid's coordinates, 4 m each, make one tile of 8 m.
  texture.repeat.set(0.5, 0.5);
  texture.minFilter = LinearMipmapLinearFilter;
  texture.anisotropy = anisotropy;
  texture.colorSpace = SRGBColorSpace;
  return texture;
}

/**
 * Frees a floor, and its surface where the floor alone used it.
 *
 * @param stage The stage.
 */
function dropFloor(stage: Stage): void {
  const floor = stage.floor;
  if (floor !== null) {
    floor.geometry.dispose();
    floor.removeFromParent();
    if (![...stage.materials.values()].includes(floor.material)) {
      floor.material.map?.dispose();
      floor.material.dispose();
    }
    stage.floor = null;
  }
}

/**
 * Builds the floor: a slab of the look's size, its top at the ground's height.
 *
 * @param stage The stage, whose grid and materials it uses.
 * @param look The look.
 * @returns The floor, or `null` for a size of nothing.
 */
function buildFloor(stage: Pick<Stage, 'materials' | 'grid' | 'lines' | 'anisotropy'>, look: Look): Mesh<BufferGeometry, MeshLambertMaterial> | null {
  const [width = 0, depth = 0] = look.floorSize;
  // A floor of `none` is stood on and not drawn: space, or a board floating on nothing.
  if (!(width > 0 && depth > 0) || look.ground === 'none') {
    return null;
  }
  const x = width / 2;
  const z = depth / 2;
  const material =
    look.ground === 'grid' ? gridMaterial(stage, look.floor) : new MeshLambertMaterial({ map: groundTexture(look.ground, look.floor, stage.anisotropy) });
  const floor = new Mesh(columnGeometry(-x, x, -z, z, [0, 0, 0, 0], -FLOOR_DEPTH), material);
  floor.receiveShadow = true;
  floor.matrixAutoUpdate = false;
  return floor;
}

/**
 * Places the sun: shining from the look's direction at the distance its shadow camera covers.
 *
 * @param sun The sun.
 * @param look The look.
 */
function placeSun(sun: DirectionalLight, look: Look): void {
  const [x = 0, y = 1, z = 0] = look.sunDirection;
  const length = Math.hypot(x, y, z);
  if (length > 0) {
    sun.position.set((x * SUN_DISTANCE) / length, (y * SUN_DISTANCE) / length, (z * SUN_DISTANCE) / length);
  } else {
    sun.position.set(0, SUN_DISTANCE, 0);
  }
}

/**
 * Builds the drawn world without its things, which `props.ts` adds, and without the blob, which
 * {@link addBlob} adds after them.
 *
 * @param look The look.
 * @param lite Whether the screen is a phone's, which gets a smaller, harder shadow map.
 * @param anisotropy The grid texture's anisotropic filtering.
 * @returns The stage.
 */
export function buildStage(look: Look, lite: boolean, anisotropy: number): Stage {
  softenNearLights();
  NIGHT.value = nightFloor(look);
  const scene = new Scene();
  scene.background = new Color(look.horizon);
  scene.fog = new Fog(look.horizon, (look.fog * 3) / 10, look.fog);
  const sky = skyDome(look);
  scene.add(sky);

  const ambient = new HemisphereLight(look.ambient, look.ambientGround, look.ambientStrength);
  scene.add(ambient);
  const sun = new DirectionalLight(look.sun, look.sunStrength);
  placeSun(sun, look);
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

  const grid = gridTexture(look, anisotropy);
  const materials = new Map<string, MeshLambertMaterial>();
  const floor = buildFloor({ grid, materials, lines: null, anisotropy }, look);
  if (floor !== null) {
    scene.add(floor);
  }
  const stage: Stage = {
    scene,
    blob: blobShadow(),
    sky,
    ambient,
    sun,
    grid,
    floor,
    materials,
    look,
    shadowsDirty: true,
    environment: null,
    lines: null,
    anisotropy,
  };
  lightLines(stage);
  return stage;
}

/** A light a mirror shows: its color and where it is. */
export interface Glint {
  color: string;
  at: readonly [number, number, number];
}

/** How many soft sparkles the reflected sky carries besides its lights, so a mirror reads as one under any sky. */
const SPARKLES = 48;

/**
 * Makes what metal and polished things reflect: the sky dome as it is colored now, with the sun, every
 * light of the world, and a scatter of soft sparkles as bright spots in it, prefiltered for every
 * roughness. A mirror that reflected the sky alone would be a dull gray ball under a dark one; the
 * bright spots are what make a faceted ball read as a disco ball and chrome as chrome, and they cost
 * no file. It is made only once a thing asks for it and again when the look or the lights change,
 * since a world of matte things reflects nothing.
 *
 * @param stage The stage, whose `environment` it sets.
 * @param renderer The renderer that draws it.
 * @param glints The world's lights.
 */
export function reflectSky(stage: Stage, renderer: WebGLRenderer, glints: readonly Glint[]): void {
  const sky = new Scene();
  sky.add(new Mesh(stage.sky.geometry, stage.sky.material));
  const dot = new SphereGeometry(1, 8, 6);
  const spot = (color: Color, x: number, y: number, z: number, size: number): void => {
    const length = Math.hypot(x, y, z) || 1;
    const mesh = new Mesh(dot, new MeshBasicMaterial({ color, fog: false }));
    mesh.position.set((x / length) * 300, (y / length) * 300, (z / length) * 300);
    mesh.scale.setScalar(size);
    sky.add(mesh);
  };
  const look = stage.look;
  const [sx = 0, sy = 1, sz = 0] = look.sunDirection;
  spot(new Color(look.sun).multiplyScalar(2 + look.sunStrength * 2), sx, sy, sz, 18);
  for (const glint of glints) {
    // Seen from a little above the floor, where shiny things stand.
    spot(new Color(glint.color).multiplyScalar(6), glint.at[0], glint.at[1] - 1.5, glint.at[2], 26);
  }
  const sparkle = new Color(look.ambient).lerp(new Color(0xffffff), 0.5).multiplyScalar(1.5);
  for (let i = 0; i < SPARKLES; i += 1) {
    // A fixed golden-angle spiral over the upper sky, so the sparkles are the same on every load.
    const up = -0.3 + (1.25 * (i + 0.5)) / SPARKLES;
    const around = i * 2.399963;
    const flat = Math.sqrt(1 - up * up);
    spot(sparkle, Math.cos(around) * flat, up, Math.sin(around) * flat, 16);
  }
  const generator = new PMREMGenerator(renderer);
  const target = generator.fromScene(sky, 0, 0.1, SKY_RADIUS * 2);
  generator.dispose();
  dot.dispose();
  sky.traverse((node) => {
    if (node instanceof Mesh && node.material !== stage.sky.material && node.material instanceof MeshBasicMaterial) {
      node.material.dispose();
    }
  });
  stage.environment?.dispose();
  stage.environment = target.texture;
}

/**
 * Adds the character's blob shadow, after the things, so the scene's order is the one the base
 * world has always been drawn in.
 *
 * @param stage The stage.
 */
export function addBlob(stage: Stage): void {
  stage.scene.add(stage.blob);
}

/**
 * Applies a new look in place: only what changed is touched.
 *
 * @param stage The stage.
 * @param look The new look.
 */
export function applyLook(stage: Stage, look: Look): void {
  const was = stage.look;
  stage.look = look;
  NIGHT.value = nightFloor(look);
  if (was.sky !== look.sky || was.horizon !== look.horizon) {
    colorSky(stage.sky.geometry, look);
  }
  if (was.stars !== look.stars) {
    for (const old of [...stage.sky.children]) {
      stage.sky.remove(old);
      if (old instanceof Points && old.geometry instanceof BufferGeometry) {
        old.geometry.dispose();
      }
    }
    stage.sky.add(starField(look.stars));
  }
  if (stage.scene.background instanceof Color) {
    stage.scene.background.set(look.horizon);
  }
  if (stage.scene.fog instanceof Fog) {
    stage.scene.fog.color.set(look.horizon);
    stage.scene.fog.near = (look.fog * 3) / 10;
    stage.scene.fog.far = look.fog;
  }
  stage.ambient.color.set(look.ambient);
  stage.ambient.groundColor.set(look.ambientGround);
  stage.ambient.intensity = look.ambientStrength;
  stage.sun.color.set(look.sun);
  stage.sun.intensity = look.sunStrength;
  placeSun(stage.sun, look);
  if (was.grid !== look.grid || was.gridStrength !== look.gridStrength) {
    drawGrid(stage.grid.image, look.grid, look.gridStrength);
    stage.grid.needsUpdate = true;
  }
  if (was.grid !== look.grid || was.gridStrength !== look.gridStrength || was.floor !== look.floor) {
    lightLines(stage);
  }
  // The blob's gray suits the light base floor; on any other it darkens what it lies on instead.
  stage.blob.material.color.set(look.floor === DEFAULT_FLOOR ? 0xffffff : 0x000000);
  const sizeChanged = was.floorSize.some((value, index) => value !== look.floorSize[index]);
  if (sizeChanged || was.floor !== look.floor || was.ground !== look.ground) {
    dropFloor(stage);
    stage.floor = buildFloor(stage, look);
    if (stage.floor !== null) {
      // The floor stays first among the solids, as it is drawn in the base world.
      stage.scene.add(stage.floor);
    }
  }
  stage.shadowsDirty = true;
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
  // What is overhead is not under the character: only what its feet reach casts its shadow.
  const reach = y + 0.35;
  const ground = supportHeight(world, x, z, 0, reach);
  const blob = stage.blob;
  if (ground === -Infinity || y - ground > 12) {
    blob.visible = false;
    return;
  }
  const probe = 0.15;
  const dx = supportHeight(world, x + probe, z, 0, reach) - supportHeight(world, x - probe, z, 0, reach);
  const dz = supportHeight(world, x, z + probe, 0, reach) - supportHeight(world, x, z - probe, 0, reach);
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
