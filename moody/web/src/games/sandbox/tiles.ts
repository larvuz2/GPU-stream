/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The flat looks a game draws by code: `tile` things (cards, board squares, pieces, notes, pads)
 * with an icon or words on them, `sign` things that stand up facing the viewer, `water`, and the
 * ribbon of a `path` (`path.ts` has its curve).
 *
 * A tile is a rounded square slab whose top and front faces carry one canvas drawing, so it reads
 * from a camera above, from the side, or from behind the player with no downloaded art. Face down it
 * shows a patterned back, and `props.ts` turns it over when `down` changes. Water is a translucent
 * plane with a drawn ripple texture that drifts, cheap enough for a phone.
 * @module
 */
import {
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  DoubleSide,
  ExtrudeGeometry,
  Group,
  Mesh,
  MeshLambertMaterial,
  PlaneGeometry,
  RepeatWrapping,
  Shape,
  Sprite,
  SpriteMaterial,
  SRGBColorSpace,
  type Object3D,
} from 'three';
import { courseOf, type Place } from './path';
import type { Icon, Thing } from './things';
import { seeded } from './things';

/** The side of a tile's drawing, in pixels. */
const PIXELS = 256;
/** How round a tile's corners are, as a share of its narrower side. */
const CORNER = 0.16;

/** Each icon's own color, used where the tile names no `ink`. */
const INK: Readonly<Record<Icon, string>> = {
  none: '#2b2f3a', circle: '#e5484d', square: '#3b82f6', triangle: '#22c55e', diamond: '#a855f7', star: '#f5b301', heart: '#ef4466', drop: '#2f9bf0',
  leaf: '#38a852', moon: '#8b7cf6', sun: '#f59f00', bolt: '#f2a900', fish: '#1f9ec4', apple: '#e03e3e', carrot: '#f76b15', crown: '#e2a400',
  skull: '#3b3f4a', coin: '#e8a800', flower: '#e64fa5', arrow: '#2b6cb0', cross: '#d6336c', check: '#2f9e44', bomb: '#343a40', bell: '#e8a800',
  cloud: '#5fa8e8', gem: '#14b8a6', shield: '#4c6ef5', sword: '#64748b', music: '#7048e8', paw: '#8b5a2b',
};

/** Drawings already made, by what they show: a board of many like tiles costs one canvas each. */
const drawn = new Map<string, CanvasTexture>();

/**
 * Draws an icon centered in a square of the given side.
 *
 * @param ctx The canvas.
 * @param icon The picture.
 * @param ink Its color.
 * @param side The square's side.
 */
function drawIcon(ctx: CanvasRenderingContext2D, icon: Icon, ink: string, side: number): void {
  const r = side / 2;
  ctx.save();
  ctx.translate(r, r);
  ctx.scale(r / 100, r / 100);
  ctx.fillStyle = ink;
  ctx.strokeStyle = ink;
  ctx.lineWidth = 16;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  const poly = (points: readonly number[]): void => {
    ctx.beginPath();
    for (let i = 0; i < points.length; i += 2) {
      ctx.lineTo(points[i] ?? 0, points[i + 1] ?? 0);
    }
    ctx.closePath();
    ctx.fill();
  };
  const disc = (x: number, y: number, radius: number, color = ink): void => {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = ink;
  };
  const path = (d: string): void => {
    ctx.fill(new Path2D(d));
  };
  switch (icon) {
    case 'circle':
      disc(0, 0, 68);
      break;
    case 'square':
      path('M-58-62H58Q62-62 62-58V58Q62 62 58 62H-58Q-62 62-62 58V-58Q-62-62-58-62Z');
      break;
    case 'triangle':
      poly([0, -70, 72, 56, -72, 56]);
      break;
    case 'diamond':
      poly([0, -76, 58, 0, 0, 76, -58, 0]);
      break;
    case 'star': {
      const points: number[] = [];
      for (let i = 0; i < 10; i += 1) {
        const at = (i / 10) * Math.PI * 2 - Math.PI / 2;
        const far = i % 2 === 0 ? 76 : 32;
        points.push(Math.cos(at) * far, Math.sin(at) * far);
      }
      poly(points);
      break;
    }
    case 'heart':
      path('M0 68C-90 8-78-62-36-62C-14-62 0-44 0-34C0-44 14-62 36-62C78-62 90 8 0 68Z');
      break;
    case 'drop':
      path('M0-76C22-40 54-6 54 24A54 54 0 1 1-54 24C-54-6-22-40 0-76Z');
      break;
    case 'leaf':
      path('M-62 60C-70-20-10-72 70-68C70 14 20 66-48 56Z');
      ctx.strokeStyle = '#ffffff99';
      ctx.lineWidth = 7;
      ctx.stroke(new Path2D('M-70 70C-30 30 10-10 46-42'));
      break;
    case 'moon':
      path('M18-72A72 72 0 1 0 72 34A58 58 0 0 1 18-72Z');
      break;
    case 'sun':
      disc(0, 0, 36);
      for (let i = 0; i < 8; i += 1) {
        const at = (i / 8) * Math.PI * 2;
        ctx.beginPath();
        ctx.moveTo(Math.cos(at) * 52, Math.sin(at) * 52);
        ctx.lineTo(Math.cos(at) * 72, Math.sin(at) * 72);
        ctx.stroke();
      }
      break;
    case 'bolt':
      poly([16, -80, -46, 10, -6, 10, -16, 80, 48, -14, 6, -14]);
      break;
    case 'fish':
      path('M-72 0C-44-48 20-48 44-4L74-34V34L44 4C20 48-44 48-72 0Z');
      disc(-42, -10, 8, '#ffffff');
      break;
    case 'apple':
      path('M0-36C30-58 68-36 64 8C60 50 30 76 0 62C-30 76-60 50-64 8C-68-36-30-58 0-36Z');
      ctx.fillStyle = '#38a852';
      path('M2-42C4-68 24-80 44-74C40-52 22-42 2-42Z');
      break;
    case 'carrot':
      path('M-60 68L-10-32C6-52 46-34 34-10Z');
      ctx.fillStyle = '#38a852';
      path('M10-36L30-78L36-44L70-58L44-26L76-16L34-12Z');
      break;
    case 'crown':
      poly([-70, 46, -74, -40, -34, -6, 0, -60, 34, -6, 74, -40, 70, 46]);
      break;
    case 'skull':
      disc(0, -12, 56);
      path('M-32 28H32V66H-32Z');
      disc(-22, -10, 15, '#ffffff');
      disc(22, -10, 15, '#ffffff');
      break;
    case 'coin':
      disc(0, 0, 70);
      disc(0, 0, 52, '#ffe066');
      path('M-7-34H7V34H-7Z');
      break;
    case 'flower':
      for (let i = 0; i < 6; i += 1) {
        const at = (i / 6) * Math.PI * 2;
        disc(Math.cos(at) * 40, Math.sin(at) * 40, 30);
      }
      disc(0, 0, 24, '#ffd43b');
      break;
    case 'arrow':
      poly([-20, 70, -20, -4, -60, -4, 0, -74, 60, -4, 20, -4, 20, 70]);
      break;
    case 'cross':
      ctx.lineWidth = 28;
      ctx.stroke(new Path2D('M-46-46L46 46M46-46L-46 46'));
      break;
    case 'check':
      ctx.lineWidth = 28;
      ctx.stroke(new Path2D('M-52 4L-14 42L54-36'));
      break;
    case 'bomb':
      disc(-8, 14, 54);
      ctx.lineWidth = 10;
      ctx.stroke(new Path2D('M26-26C36-50 50-60 66-54'));
      disc(68, -58, 12, '#ff922b');
      break;
    case 'bell':
      path('M-60 38C-36 14-52-62 0-62C52-62 36 14 60 38Z');
      disc(0, 54, 17);
      break;
    case 'cloud':
      disc(-32, 14, 34);
      disc(8, -12, 46);
      disc(44, 18, 30);
      path('M-34 14H46V48H-34Z');
      break;
    case 'gem':
      poly([-44, -52, 44, -52, 74, -12, 0, 68, -74, -12]);
      ctx.fillStyle = '#ffffff66';
      poly([-44, -52, 0, -52, -18, -12, -74, -12]);
      break;
    case 'shield':
      path('M0-74L62-50V6C62 44 30 66 0 78C-30 66-62 44-62 6V-50Z');
      break;
    case 'sword':
      poly([-9, -78, 9, -78, 12, 26, -12, 26]);
      path('M-42 26H42V42H-42ZM-9 42H9V74H-9Z');
      break;
    case 'music':
      disc(-34, 46, 26);
      disc(42, 30, 26);
      path('M-20 46V-52L68-72V30H54V-52L-6-38V46Z');
      break;
    case 'paw':
      path('M0 0C30 0 52 30 44 52C36 70 14 56 0 56C-14 56-36 70-44 52C-52 30-30 0 0 0Z');
      for (const [x, y] of [[-48, -16], [-20, -48], [20, -48], [48, -16]] as const) {
        disc(x, y, 19);
      }
      break;
    case 'none':
      break;
  }
  ctx.restore();
}

/**
 * The drawing on a tile's faces, or on its back.
 *
 * @param icon The picture.
 * @param ink The color of the picture and the words.
 * @param text The words.
 * @param color The tile's color.
 * @param back Whether it is the back.
 * @returns The texture, shared by every tile that shows the same.
 */
function face(icon: Icon, ink: string, text: string, color: string, back: boolean): CanvasTexture {
  const key = JSON.stringify([icon, ink, text, color, back]);
  const made = drawn.get(key);
  if (made !== undefined) {
    return made;
  }
  const canvas = document.createElement('canvas');
  canvas.width = PIXELS;
  canvas.height = PIXELS;
  const ctx = canvas.getContext('2d');
  if (ctx !== null) {
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, PIXELS, PIXELS);
    ctx.strokeStyle = '#ffffff55';
    ctx.lineWidth = PIXELS * 0.05;
    ctx.strokeRect(PIXELS * 0.07, PIXELS * 0.07, PIXELS * 0.86, PIXELS * 0.86);
    if (back) {
      ctx.strokeStyle = '#ffffff38';
      ctx.lineWidth = PIXELS * 0.025;
      for (let i = -PIXELS; i < PIXELS * 2; i += PIXELS / 8) {
        ctx.beginPath();
        ctx.moveTo(i, 0);
        ctx.lineTo(i + PIXELS, PIXELS);
        ctx.moveTo(i + PIXELS, 0);
        ctx.lineTo(i, PIXELS);
        ctx.stroke();
      }
    } else {
      if (icon !== 'none') {
        ctx.save();
        const side = text === '' ? PIXELS * 0.78 : PIXELS * 0.56;
        ctx.translate((PIXELS - side) / 2, text === '' ? (PIXELS - side) / 2 : PIXELS * 0.08);
        drawIcon(ctx, icon, ink, side);
        ctx.restore();
      }
      if (text !== '') {
        const size = Math.min(icon === 'none' ? 150 : 60, (PIXELS * 1.5) / Math.max(1, text.length));
        ctx.font = `800 ${size}px system-ui, -apple-system, 'Segoe UI', sans-serif`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillStyle = ink;
        ctx.fillText(text, PIXELS / 2, icon === 'none' ? PIXELS / 2 : PIXELS * 0.8, PIXELS * 0.86);
      }
    }
  }
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 4;
  drawn.set(key, texture);
  return texture;
}

/** The height of a sign's drawing in pixels, its width by the sign's shape. */
const SIGN_PIXELS = 160;

/**
 * The drawing on a sign: its words, a line each, as large as fits on a rounded plate.
 *
 * @param text The words.
 * @param plate The plate's color.
 * @param ink The words' color.
 * @param width The drawing's width in pixels.
 * @returns The texture, shared by every sign that shows the same.
 */
function plate(text: string, plate: string, ink: string, width: number): CanvasTexture {
  const key = JSON.stringify(['sign', text, plate, ink, width]);
  const made = drawn.get(key);
  if (made !== undefined) {
    return made;
  }
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = SIGN_PIXELS;
  const ctx = canvas.getContext('2d');
  if (ctx !== null) {
    ctx.fillStyle = plate;
    ctx.beginPath();
    ctx.roundRect(0, 0, width, SIGN_PIXELS, SIGN_PIXELS * 0.24);
    ctx.fill();
    const lines = text.split('\n');
    const size = (SIGN_PIXELS * 0.72) / lines.length;
    ctx.font = `800 ${size}px system-ui, -apple-system, 'Segoe UI', sans-serif`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = ink;
    lines.forEach((line, index) => {
      ctx.fillText(line, width / 2, SIGN_PIXELS * 0.53 + (index - (lines.length - 1) / 2) * size * 1.05, width * 0.9);
    });
  }
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 4;
  drawn.set(key, texture);
  return texture;
}

/**
 * Builds a sign: a plate with words standing on y 0 that turns to face the viewer, from any view.
 *
 * @param thing The sign.
 * @returns A sprite as wide and as high as the thing.
 */
export function signBody(thing: Thing): Sprite {
  const [width, height] = thing.size;
  const pixels = Math.round(Math.min(1024, Math.max(SIGN_PIXELS, (SIGN_PIXELS * width) / Math.max(1e-3, height))));
  const map = plate(thing.text, thing.tinted ? thing.color : '#fffaf0', thing.ink ?? '#221c10', pixels);
  const sprite = new Sprite(new SpriteMaterial({ map, transparent: true, opacity: thing.opacity, fog: false }));
  // Turned about its middle, so that facing a camera above leans it back half as far.
  sprite.position.y = height / 2;
  // Drawn as if it stood a little nearer, so what it hangs on or in front of never cuts into it.
  const nearer = (Math.hypot(width, height) / 2 + 0.3).toFixed(2);
  sprite.material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader.replace(
      'gl_Position = projectionMatrix * mvPosition;',
      `gl_Position = projectionMatrix * mvPosition;
      vec4 before = projectionMatrix * vec4(mvPosition.xy, mvPosition.z + ${nearer}, 1.0);
      gl_Position.z = before.z / before.w * gl_Position.w;`,
    );
  };
  sprite.material.customProgramCacheKey = () => `sign ${nearer}`;
  sprite.scale.set(width, height, 1);
  return sprite;
}

/**
 * A rounded rectangle in the plane, centered.
 *
 * @param width Its width.
 * @param depth Its height in the plane.
 * @returns The shape.
 */
function rounded(width: number, depth: number): Shape {
  const r = Math.min(width, depth) * CORNER;
  const x = width / 2;
  const y = depth / 2;
  const shape = new Shape();
  shape.moveTo(-x + r, -y);
  shape.lineTo(x - r, -y);
  shape.quadraticCurveTo(x, -y, x, -y + r);
  shape.lineTo(x, y - r);
  shape.quadraticCurveTo(x, y, x - r, y);
  shape.lineTo(-x + r, y);
  shape.quadraticCurveTo(-x, y, -x, y - r);
  shape.lineTo(-x, -y + r);
  shape.quadraticCurveTo(-x, -y, -x + r, -y);
  return shape;
}

/**
 * Builds a tile: a slab standing on y 0 at its thing's size, its drawing on top and front.
 *
 * A front face as tall as the tile (a side view's sign or platform) wears the drawing too.
 *
 * @param thing The tile.
 * @returns A group whose `userData.flip` is the part turned over when `down` changes.
 */
export function tileBody(thing: Thing): Group {
  const [width, height, depth] = thing.size;
  const geometry = new ExtrudeGeometry(rounded(width, depth), { depth: height, bevelEnabled: false, curveSegments: 3 });
  geometry.rotateX(-Math.PI / 2);
  const glow = Math.min(1, thing.glow);
  const side = new MeshLambertMaterial({ color: thing.color, emissive: thing.color, emissiveIntensity: glow * 0.6, transparent: thing.opacity < 1, opacity: thing.opacity });
  const slab = new Mesh(geometry, side);
  slab.castShadow = thing.opacity >= 1;
  slab.receiveShadow = true;
  const ink = thing.ink ?? INK[thing.icon];
  const faceMaterial = (back: boolean): MeshLambertMaterial => {
    const map = face(thing.icon, ink, thing.text, back ? (thing.back ?? thing.color) : thing.color, back);
    return new MeshLambertMaterial({ map, emissive: '#ffffff', emissiveMap: map, emissiveIntensity: 0.25 + glow * 0.5, transparent: thing.opacity < 1, opacity: thing.opacity });
  };
  const top = new Mesh(new PlaneGeometry(width * 0.96, depth * 0.96), faceMaterial(false));
  top.rotation.x = -Math.PI / 2;
  top.position.y = height + 0.004;
  const bottom = new Mesh(new PlaneGeometry(width * 0.96, depth * 0.96), faceMaterial(true));
  bottom.rotation.x = Math.PI / 2;
  bottom.position.y = -0.004;
  const parts = new Group();
  parts.add(slab, top, bottom);
  if (height >= depth) {
    const front = new Mesh(new PlaneGeometry(width * 0.92, height * 0.92), faceMaterial(false));
    front.position.set(0, height / 2, depth / 2 + 0.004);
    parts.add(front);
  }
  // Turned about its middle, so a flip stays where the tile is.
  parts.position.y = -height / 2;
  const flip = new Group();
  flip.position.y = height / 2;
  flip.add(parts);
  flip.rotation.z = thing.down ? Math.PI : 0;
  flip.userData.rest = height / 2;
  const body = new Group();
  body.add(flip);
  body.userData.flip = flip;
  return body;
}

/**
 * Turns a tile toward its face or its back, a frame at a time.
 *
 * @param body The tile's body.
 * @param down Whether its back shows.
 * @param dt Seconds since the last frame.
 * @returns Whether it is still turning.
 */
export function flipTile(body: Object3D, down: boolean, dt: number): boolean {
  const flip: unknown = body.userData.flip;
  if (!(flip instanceof Group)) {
    return false;
  }
  const want = down ? Math.PI : 0;
  const left = want - flip.rotation.z;
  flip.rotation.z = Math.abs(left) < 0.02 ? want : flip.rotation.z + Math.sign(left) * Math.min(Math.abs(left), dt * 12);
  // Lifted while it turns, so it does not cut through the board it lies on.
  const rest = typeof flip.userData.rest === 'number' ? flip.userData.rest : 0;
  flip.position.y = rest + Math.max(0, Math.sin(flip.rotation.z)) * 0.35;
  return flip.rotation.z !== want;
}

/** The ripple drawing, made once. */
let ripple: CanvasTexture | null = null;

/**
 * Draws water's ripples: soft light arcs over white, tinted by the material's color.
 *
 * @returns The texture.
 */
function ripples(): CanvasTexture {
  if (ripple !== null) {
    return ripple;
  }
  const canvas = document.createElement('canvas');
  canvas.width = PIXELS;
  canvas.height = PIXELS;
  const ctx = canvas.getContext('2d');
  if (ctx !== null) {
    ctx.fillStyle = '#b9d4e8';
    ctx.fillRect(0, 0, PIXELS, PIXELS);
    const next = seeded('water');
    ctx.lineCap = 'round';
    for (let i = 0; i < 46; i += 1) {
      const x = next() * PIXELS;
      const y = next() * PIXELS;
      const long = 10 + next() * 26;
      ctx.strokeStyle = next() > 0.35 ? '#ffffff' : '#8fb4d2';
      ctx.lineWidth = 2 + next() * 3;
      for (const [dx, dy] of [[0, 0], [PIXELS, 0], [-PIXELS, 0], [0, PIXELS], [0, -PIXELS]] as const) {
        ctx.beginPath();
        ctx.moveTo(x + dx - long / 2, y + dy);
        ctx.quadraticCurveTo(x + dx, y + dy - 7, x + dx + long / 2, y + dy);
        ctx.stroke();
      }
    }
  }
  ripple = new CanvasTexture(canvas);
  ripple.colorSpace = SRGBColorSpace;
  ripple.wrapS = RepeatWrapping;
  ripple.wrapT = RepeatWrapping;
  return ripple;
}

/**
 * Builds a pool of water at its thing's width and depth, just above the floor.
 *
 * @param thing The water; its `color` tints it, blue where none is given.
 * @returns The plane.
 */
export function waterBody(thing: Thing): Mesh {
  const [width, , depth] = thing.size;
  const geometry = new PlaneGeometry(width, depth);
  const uv = geometry.getAttribute('uv');
  for (let i = 0; i < uv.count; i += 1) {
    uv.setXY(i, (uv.getX(i) * width) / 5, (uv.getY(i) * depth) / 5);
  }
  geometry.rotateX(-Math.PI / 2);
  const mesh = new Mesh(
    geometry,
    new MeshLambertMaterial({ map: ripples(), color: thing.tinted ? thing.color : '#3f93c8', transparent: true, opacity: Math.min(thing.opacity, 0.92), side: DoubleSide }),
  );
  mesh.position.y = 0.04;
  mesh.receiveShadow = true;
  return mesh;
}

/** A path's own color by its look, where none is given: a dirt trail, a road, and a river. */
const PATH_COLORS = { plain: '#b98d5c', road: '#565b66', water: '#3f93c8' } as const;

/**
 * Adds the flat strip between two lines, facing up, to a geometry's arrays.
 *
 * @param into Positions and texture places so far.
 * @param left The left line.
 * @param right The right line, as many places.
 * @param lift Meters above the lines' own heights.
 */
function strip(into: { positions: number[]; uvs: number[] }, left: readonly Place[], right: readonly Place[], lift: number): void {
  let along = 0;
  for (let i = 1; i < left.length; i += 1) {
    const [a, b, c, d] = [left[i - 1], right[i - 1], left[i], right[i]];
    if (a === undefined || b === undefined || c === undefined || d === undefined) {
      continue;
    }
    const next = along + Math.hypot((c[0] + d[0] - a[0] - b[0]) / 2, (c[2] + d[2] - a[2] - b[2]) / 2);
    for (const [place, u, v] of [[a, along, 0], [b, along, 1], [c, next, 0], [b, along, 1], [d, next, 1], [c, next, 0]] as const) {
      into.positions.push(place[0], place[1] + lift, place[2]);
      into.uvs.push(u / 5, v);
    }
    along = next;
  }
}

/**
 * A mesh of strips, lying flat over what is under it.
 *
 * @param of The strips' arrays.
 * @param material Its material, drawn ahead of the floor by `above`.
 * @param above How far ahead in depth, so coplanar surfaces do not fight.
 * @returns The mesh.
 */
function flat(of: { positions: number[]; uvs: number[] }, material: MeshLambertMaterial, above: number): Mesh {
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(of.positions), 3));
  geometry.setAttribute('uv', new BufferAttribute(new Float32Array(of.uvs), 2));
  geometry.setAttribute('normal', new BufferAttribute(new Float32Array(of.positions.map((_, i) => (i % 3 === 1 ? 1 : 0))), 3));
  material.polygonOffset = true;
  material.polygonOffsetFactor = -above;
  material.polygonOffsetUnits = -4 * above;
  const mesh = new Mesh(geometry, material);
  mesh.receiveShadow = true;
  return mesh;
}

/**
 * Builds a path: its ribbon, and a road's edge lines and dashed middle line.
 *
 * @param thing The path; its `color` paints the ribbon and its `ink` a road's lines.
 * @returns The meshes, in world meters from the thing's place.
 */
export function pathBody(thing: Thing): Group {
  const { width, style, glow, opacity } = thing;
  const course = courseOf(thing);
  const color = thing.tinted ? thing.color : PATH_COLORS[style];
  const wet = style === 'water';
  const surface = new MeshLambertMaterial({
    color,
    map: wet ? ripples() : null,
    emissive: color,
    emissiveIntensity: Math.min(1, glow),
    transparent: wet || opacity < 1,
    opacity: wet ? Math.min(opacity, 0.92) : opacity,
  });
  const ribbon = { positions: [], uvs: [] };
  strip(ribbon, course.line(-width / 2), course.line(width / 2), 0.03);
  const body = new Group().add(flat(ribbon, surface, 1));
  if (style !== 'road') {
    return body;
  }
  const paint = { positions: [], uvs: [] };
  const line = Math.max(0.08, Math.min(0.35, width * 0.03));
  for (const side of [-1, 1]) {
    const middle = side * (width / 2 - line * 1.5);
    strip(paint, course.line(middle - line / 2), course.line(middle + line / 2), 0.04);
  }
  const dash = Math.max(0.6, Math.min(3, width * 0.25));
  // A loop takes a whole number of dashes, so none is cut where it closes.
  const dashes = Math.max(1, Math.floor(course.length / (dash * 2)));
  const every = course.closed ? course.length / dashes : dash * 2;
  for (let from = every / 4; from + dash <= course.length; from += every) {
    const pieces = Math.ceil(dash / 0.5);
    const edge = (side: number): Place[] => Array.from({ length: pieces + 1 }, (_, i) => course.at(from + (dash * i) / pieces, side));
    strip(paint, edge(-line / 2), edge(line / 2), 0.04);
  }
  const ink = thing.ink ?? '#f4f1e6';
  body.add(flat(paint, new MeshLambertMaterial({ color: ink, emissive: ink, emissiveIntensity: 0.15 }), 2));
  return body;
}

/**
 * Drifts the ripples of every pool.
 *
 * @param time Seconds of game time.
 */
export function driftWater(time: number): void {
  ripple?.offset.set((time * 0.025) % 1, (Math.sin(time * 0.4) * 0.03 + time * 0.012) % 1);
}
