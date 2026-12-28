<!--
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at https://mozilla.org/MPL/2.0/.
-->

# The kit's files

The ten files of the walkable-worlds kit, each the one fenced block under a heading that is its
name. The workspace already holds them at `/opt/moody-worlds/kit`, and a world starts as a copy of
that folder ([starter.md](starter.md) has the command and everything after it). Read this page
only when you need the text of a file you keep as written, or when the workspace has no
`/opt/moody-worlds/kit` (one started before the kit was put there). Then write each file below
into `worlds/NAME/` with one quoted heredoc a file, the block's text exactly between the lines:

```sh
mkdir -p worlds/NAME
cat > worlds/NAME/plan.mjs <<'EOF'
(the block under `plan.mjs`)
EOF
```

Such a workspace lacks the build's packages too. Install them outside the project folder once
each time it starts, and put `NODE_PATH=/tmp/world-tools/node_modules` before every build
(`NODE_PATH=/tmp/world-tools/node_modules node worlds/NAME/build.cjs`). The first time it prints
a line such as `added 3 packages in 2s`, and nothing once they are there:

```sh
[ -d /tmp/world-tools/node_modules/three ] || npm install --prefix /tmp/world-tools --no-audit --no-fund three@0.180.0 esbuild@0.28.2
```

`plan.mjs`, `scene.mjs`, and `sound.mjs` are the example world, Mill on the Fen, which a world
rewrites; the other seven stay as written.

### `plan.mjs`

```js
// Mill on the Fen, in meters: Y up, X east, -Z ahead at yaw 0 (yaw turns left), floors and boxes by center and size.
export const plan = {
  seed: 1871,
  title: 'Mill on the Fen',
  place: 'A tower mill at the end of a causeway, an hour before dusk.',
  spawn: { x: 0, z: 15.5, yaw: 0 },
  body: { radius: 0.3, eye: 1.62 },
  floors: [
    { id: 'causeway', x: 0, z: 12, w: 3, d: 10 },
    { id: 'yard', x: 0, z: 2, w: 12, d: 10 },
    { id: 'green', x: 0, z: -12, w: 20, d: 18 },
  ],
  blockers: [
    { id: 'rail-west', x: -1.45, z: 12, w: 0.1, d: 10, h: 1.05 },
    { id: 'rail-east', x: 1.45, z: 12, w: 0.1, d: 10, h: 1.05 },
    { id: 'rail-end', x: 0, z: 16.95, w: 3, d: 0.1, h: 1.05 },
    { id: 'gatepost-west', x: -1.75, z: 7, w: 0.6, d: 0.6, h: 2.9 },
    { id: 'gatepost-east', x: 1.75, z: 7, w: 0.6, d: 0.6, h: 2.9 },
    { id: 'wall-south-west', x: -4.025, z: 7, w: 3.95, d: 0.4, h: 2.2 },
    { id: 'wall-south-east', x: 4.025, z: 7, w: 3.95, d: 0.4, h: 2.2 },
    { id: 'wall-west', x: -5.8, z: 2, w: 0.4, d: 10.4, h: 2.2 },
    { id: 'wall-east', x: 5.8, z: 2, w: 0.4, d: 10.4, h: 2.2 },
    { id: 'wall-north-west', x: -3.4, z: -3, w: 5.2, d: 0.4, h: 2.6 },
    { id: 'wall-north-east', x: 3.4, z: -3, w: 5.2, d: 0.4, h: 2.6 },
    { id: 'cart', x: -3.6, z: 3.2, w: 1.5, d: 2.6, h: 1.2 },
    { id: 'sacks', x: 4.3, z: -1.6, w: 1.6, d: 1.2, h: 0.9 },
    { id: 'basin', x: 4.6, z: 4.4, w: 0.8, d: 2, h: 0.7 },
    { id: 'tower', x: 0, z: -13, r: 2.8, h: 10 },
    { id: 'lever-post', x: 1.3, z: -5.7, w: 0.26, d: 0.26, h: 0.85 },
  ],
  route: [
    { label: 'arrival', x: 0, z: 15.5, yaw: 0, pitch: 0.06 },
    { label: 'gate', x: 0, z: 8.6, yaw: 0, pitch: 0.12 },
    { label: 'yard', x: 2.6, z: 4.6, yaw: 0.45, pitch: 0.02 },
    { label: 'through-the-door', x: -0.5, z: -4.2, yaw: 0.05, pitch: 0.26 },
    { label: 'tower-side', x: -8.6, z: -11.2, yaw: -1.25, pitch: 0.42 },
    { label: 'looking-back', x: 0.9, z: 0.2, yaw: 2.95, pitch: 0.08 },
  ],
  interactions: [
    {
      id: 'brake',
      x: 1.3,
      z: -5.7,
      reach: 2,
      facing: 0.7,
      stance: { x: 1.3, z: -3.9, yaw: 0, pitch: 0.22 },
      prompt: { off: 'Release the sail brake', on: 'Set the sail brake' },
      said: { off: 'The brake bites and the sails slow to a stop.', on: 'The brake lets go. The sails take the wind and turn.' },
    },
  ],
};
```

### `scene.mjs`

```js
// The example world drawn from the plan: rewrite this file for each world, keeping makeScene's shape.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { plan } from './plan.mjs';

const SUN = new THREE.Vector3(-0.5, 0.29, 0.82).normalize();
const HORIZON = [1.0, 0.56, 0.3];

function seeded(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), s | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** A repeating texture painted on a canvas, `meters` wide in the world. */
function painted(size, meters, paint) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  paint(canvas.getContext('2d'), size);
  const map = new THREE.CanvasTexture(canvas);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 4;
  map.repeat.set(1 / meters, 1 / meters);
  return map;
}

export function makeScene(canvas) {
  const random = seeded(plan.seed);
  const speckle = (g, size, colors, count, big) => {
    for (let i = 0; i < count; i += 1) {
      g.fillStyle = colors[Math.floor(random() * colors.length)];
      const r = 1 + random() * big;
      g.fillRect(random() * size, random() * size, r, r);
    }
  };
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(new THREE.Color().setRGB(...HORIZON.map((c) => c * 0.85)), 40, 320);
  const camera = new THREE.PerspectiveCamera(62, 1, 0.05, 600);
  camera.rotation.order = 'YXZ';

  const sky = new THREE.Mesh(
    new THREE.SphereGeometry(500, 32, 16),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      uniforms: { sun: { value: SUN }, horizon: { value: new THREE.Vector3(...HORIZON) } },
      vertexShader: 'varying vec3 vDir; void main(){ vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `varying vec3 vDir; uniform vec3 sun; uniform vec3 horizon;
        void main(){
          vec3 d = normalize(vDir);
          float s = max(dot(d, sun), 0.0);
          float h = clamp(d.y, 0.0, 1.0);
          vec3 c = mix(horizon, vec3(0.42, 0.46, 0.6), smoothstep(0.0, 0.16, h));
          c = mix(c, vec3(0.07, 0.17, 0.42), smoothstep(0.08, 0.65, h));
          c = mix(c, horizon * 0.85, smoothstep(0.02, -0.02, d.y));
          c += vec3(1.0, 0.5, 0.2) * (pow(s, 6.0) * 0.5 + pow(s, 120.0) * 1.2);
          c += vec3(1.0, 0.9, 0.7) * smoothstep(0.99988, 0.99994, s) * 12.0;
          gl_FragColor = vec4(c, 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    }),
  );
  scene.add(sky);
  const skyOnly = new THREE.Scene();
  skyOnly.add(sky.clone());
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(skyOnly, 0.03, 1, 1000).texture;
  scene.environmentIntensity = 0.6;
  pmrem.dispose();

  scene.add(new THREE.HemisphereLight(0xa9c4ea, 0x6a5840, 1.1));
  const sun = new THREE.DirectionalLight(0xffcf9e, 3.2);
  sun.position.copy(SUN).multiplyScalar(90).add(new THREE.Vector3(0, 0, -2));
  sun.target.position.set(0, 0, -2);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -28, right: 28, top: 28, bottom: -28, near: 30, far: 160 });
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.03;
  scene.add(sun, sun.target);

  const mat = (map, options) => new THREE.MeshStandardMaterial({ map, ...options });
  const stone = mat(
    painted(256, 2, (g, n) => {
      g.fillStyle = '#7d7466';
      g.fillRect(0, 0, n, n);
      for (let y = 0; y < n; y += 32) {
        for (let x = -random() * 60; x < n; x += 40 + random() * 50) {
          const v = 105 + random() * 50;
          g.fillStyle = `rgb(${v + 18},${v + 10},${v - 6})`;
          g.fillRect(x + 2, y + 2, 38 + random() * 20, 28);
        }
      }
      speckle(g, n, ['#5d554b', '#a69c8b', '#8c8573'], 900, 2);
    }),
    { roughness: 0.92 },
  );
  const timber = mat(
    painted(128, 1, (g, n) => {
      g.fillStyle = '#4a3a2c';
      g.fillRect(0, 0, n, n);
      for (let i = 0; i < 60; i += 1) {
        g.fillStyle = random() > 0.5 ? '#3a2d22' : '#5a4836';
        g.fillRect(0, random() * n, n, 1 + random() * 2);
      }
    }),
    { roughness: 0.8 },
  );
  const deck = mat(
    painted(256, 2, (g, n) => {
      for (let i = 0; i < 10; i += 1) {
        const v = 110 + random() * 40;
        g.fillStyle = `rgb(${v},${v * 0.8},${v * 0.6})`;
        g.fillRect(0, i * 25.6, n, 24);
        g.fillStyle = 'rgba(40,28,20,0.35)';
        for (let k = 0; k < 6; k += 1) g.fillRect(random() * n, i * 25.6 + random() * 24, 30 + random() * 60, 1);
      }
    }),
    { roughness: 0.85 },
  );
  const gravel = mat(
    painted(256, 2, (g, n) => {
      g.fillStyle = '#8f846f';
      g.fillRect(0, 0, n, n);
      speckle(g, n, ['#6f6553', '#a59a83', '#b8ad95', '#5c5444'], 5000, 3);
    }),
    { roughness: 1 },
  );
  const grass = mat(
    painted(256, 3, (g, n) => {
      g.fillStyle = '#56663a';
      g.fillRect(0, 0, n, n);
      speckle(g, n, ['#4a5a30', '#6b7a44', '#7d8650', '#3e4c2a'], 7000, 3);
    }),
    { roughness: 1 },
  );
  const whitewash = mat(
    painted(256, 2, (g, n) => {
      g.fillStyle = '#e4ddcf';
      g.fillRect(0, 0, n, n);
      g.fillStyle = 'rgba(120,110,95,0.18)';
      for (let y = 0; y < n; y += 16) g.fillRect(0, y, n, 2);
      speckle(g, n, ['#cfc6b5', '#f1ece2', '#bdb3a0'], 1500, 2);
    }),
    { roughness: 0.9 },
  );
  const tar = new THREE.MeshStandardMaterial({ color: 0x24201d, roughness: 0.55 });
  const paint = new THREE.MeshStandardMaterial({ color: 0x2f4a3c, roughness: 0.6 });
  const glass = new THREE.MeshStandardMaterial({ color: 0x15191d, roughness: 0.15, metalness: 0.2 });
  const bank = new THREE.MeshStandardMaterial({ color: 0x4d4130, roughness: 1 });
  const reed = new THREE.MeshStandardMaterial({ color: 0x9a8a55, roughness: 0.9 });
  const far = new THREE.MeshStandardMaterial({ color: 0x3a4630, roughness: 1, flatShading: true });
  const sack = new THREE.MeshStandardMaterial({ color: 0x8a7656, roughness: 1 });

  // Static parts are collected per material and merged into one mesh each, with UVs in meters.
  const parts = new Map();
  const spot = new THREE.Object3D();
  function put(material, geometry, x, y, z, ry = 0, rx = 0, rz = 0, scale = 1) {
    spot.position.set(x, y, z);
    spot.rotation.set(rx, ry, rz);
    spot.scale.setScalar(scale);
    spot.updateMatrix();
    const g = (geometry.index ? geometry.toNonIndexed() : geometry).applyMatrix4(spot.matrix);
    const p = g.attributes.position;
    const n = g.attributes.normal;
    const uv = g.attributes.uv;
    for (let i = 0; i < p.count; i += 1) {
      const ax = Math.abs(n.getX(i));
      const ay = Math.abs(n.getY(i));
      const az = Math.abs(n.getZ(i));
      if (ay >= ax && ay >= az) uv.setXY(i, p.getX(i), p.getZ(i));
      else if (ax >= az) uv.setXY(i, p.getZ(i), p.getY(i));
      else uv.setXY(i, p.getX(i), p.getY(i));
    }
    if (!parts.has(material)) parts.set(material, []);
    parts.get(material).push(g);
  }
  const box = (material, x, y, z, w, h, d, ry = 0) => put(material, new THREE.BoxGeometry(w, h, d), x, y + h / 2, z, ry);
  const block = (id) => plan.blockers.find((b) => b.id === id);

  // Ground: a plank deck on piles for the causeway, earth banks for the rest.
  const ground = { causeway: deck, yard: gravel, green: grass };
  for (const f of plan.floors) {
    if (f.id === 'causeway') {
      box(deck, f.x, -0.14, f.z, f.w, 0.14, f.d);
      for (let z = f.z - f.d / 2 + 0.5; z < f.z + f.d / 2; z += 2) {
        for (const x of [f.x - f.w / 2 + 0.15, f.x + f.w / 2 - 0.15]) put(timber, new THREE.CylinderGeometry(0.11, 0.13, 1.4, 8), x, -0.8, z);
      }
    } else {
      box(ground[f.id] ?? grass, f.x, -0.9, f.z, f.w, 0.9, f.d);
      box(bank, f.x, -1.2, f.z, f.w + 0.7, 1.12, f.d + 0.7);
    }
  }

  // Causeway rails: posts every two meters under a top and a middle rail, all from the plan's rail boxes.
  for (const id of ['rail-west', 'rail-east', 'rail-end']) {
    const r = block(id);
    const along = r.d > r.w;
    const length = along ? r.d : r.w;
    for (let t = -length / 2 + 0.06; t <= length / 2; t += 2) {
      box(timber, r.x + (along ? 0 : t), 0, r.z + (along ? t : 0), 0.13, r.h, 0.13);
    }
    for (const [y, size] of [[r.h - 0.1, 0.11], [0.5, 0.07]]) box(timber, r.x, y, r.z, along ? size : length, size, along ? length : size);
  }

  // Yard walls with coping, gate piers with caps, and a doorway with a timber lintel and a stone step.
  for (const b of plan.blockers.filter((x) => x.id.startsWith('wall-'))) {
    box(stone, b.x, 0, b.z, b.w, b.h, b.d);
    box(stone, b.x, b.h, b.z, b.w + 0.12, 0.1, b.d + 0.12);
  }
  for (const id of ['gatepost-west', 'gatepost-east']) {
    const b = block(id);
    box(stone, b.x, 0, b.z, b.w, b.h, b.d);
    box(stone, b.x, b.h, b.z, b.w + 0.16, 0.12, b.d + 0.16);
    put(stone, new THREE.SphereGeometry(0.22, 12, 8), b.x, b.h + 0.34, b.z);
  }
  const doorWest = block('wall-north-west');
  const doorEast = block('wall-north-east');
  const doorLeft = doorWest.x + doorWest.w / 2;
  const doorRight = doorEast.x - doorEast.w / 2;
  box(timber, (doorLeft + doorRight) / 2, 2.1, doorWest.z, doorRight - doorLeft + 0.5, 0.22, doorWest.d + 0.04);
  box(stone, (doorLeft + doorRight) / 2, 2.32, doorWest.z, doorRight - doorLeft, doorWest.h - 2.32, doorWest.d);
  box(stone, (doorLeft + doorRight) / 2, 0, doorWest.z, doorRight - doorLeft + 0.3, 0.05, doorWest.d + 0.5);

  // Yard things: a cart, a pile of sacks, a stone basin.
  const cart = block('cart');
  box(timber, cart.x, 0.62, cart.z, cart.w - 0.1, 0.1, cart.d);
  for (const s of [-1, 1]) {
    box(timber, cart.x + s * (cart.w / 2 - 0.08), 0.72, cart.z, 0.06, 0.35, cart.d);
    put(timber, new THREE.CylinderGeometry(0.58, 0.58, 0.08, 18), cart.x + s * (cart.w / 2 + 0.02), 0.58, cart.z + 0.3, 0, 0, Math.PI / 2);
    put(timber, new THREE.BoxGeometry(0.06, 0.06, 2.2), cart.x + s * 0.45, 0.35, cart.z - cart.d / 2 - 0.9, 0, -0.28);
  }
  box(timber, cart.x, 0.72, cart.z - cart.d / 2 + 0.03, cart.w - 0.1, 0.35, 0.06);
  const sacks = block('sacks');
  for (let i = 0; i < 6; i += 1) {
    const g = new THREE.SphereGeometry(0.34, 12, 8).scale(1, 0.62, 0.75);
    put(sack, g, sacks.x - 0.45 + (i % 3) * 0.45, i < 3 ? 0.2 : 0.55, sacks.z + (i < 3 ? 0 : -0.1) + (random() - 0.5) * 0.3, random() * 3);
  }
  const basin = block('basin');
  box(stone, basin.x, 0, basin.z, basin.w, basin.h, basin.d);
  box(glass, basin.x, basin.h - 0.08, basin.z, basin.w - 0.16, 0.06, basin.d - 0.16);

  // The tower: whitewashed and tapering, a tarred ogee cap, a door and windows to the south, a fantail behind.
  const tower = block('tower');
  const top = tower.r * 0.78;
  put(whitewash, new THREE.CylinderGeometry(top, tower.r, tower.h, 32), tower.x, tower.h / 2, tower.z);
  put(whitewash, new THREE.CylinderGeometry(top + 0.12, top + 0.12, 0.22, 32), tower.x, tower.h, tower.z);
  const cap = [[top + 0.05, 0], [top + 0.2, 0.3], [top + 0.1, 0.9], [top - 0.4, 1.7], [top - 1.1, 2.4], [0.5, 2.9], [0.1, 3.2], [0.1, 3.6], [0, 3.62]];
  put(tar, new THREE.LatheGeometry(cap.map(([r, y]) => new THREE.Vector2(r, y)), 32), tower.x, tower.h + 0.1, tower.z);
  const face = (y) => tower.r - (tower.r - top) * (y / tower.h);
  box(paint, tower.x, 0, tower.z + face(1) + 0.02, 1.05, 2.05, 0.16);
  box(whitewash, tower.x, 2.05, tower.z + face(2) + 0.04, 1.35, 0.14, 0.24);
  const lean = Math.atan((tower.r - top) / tower.h);
  for (const [y, side] of [[4.1, 0], [7.2, 0], [5.6, -Math.PI / 2]]) {
    const pane = new THREE.BoxGeometry(0.55, 0.8, 0.1).rotateX(-lean).rotateY(side);
    put(glass, pane, tower.x + Math.sin(side) * face(y), y, tower.z + Math.cos(side) * face(y));
    put(whitewash, new THREE.BoxGeometry(0.75, 0.08, 0.2).rotateY(side), tower.x + Math.sin(side) * face(y - 0.44), y - 0.44, tower.z + Math.cos(side) * face(y - 0.44));
  }
  const fanZ = tower.z - top - 1.6;
  const fanY = tower.h + 1.3;
  put(tar, new THREE.BoxGeometry(0.12, 0.12, 2.2), tower.x, fanY - 0.3, fanZ + 0.9, 0, -0.25);
  for (let i = 0; i < 8; i += 1) put(timber, new THREE.BoxGeometry(0.06, 0.75, 0.22), tower.x, fanY, fanZ, 0, (i * Math.PI) / 4);

  // Water to the horizon, reeds along every bank, and low land with trees and a second mill across the fen.
  const ripples = painted(256, 6, (g, n) => {
    g.fillStyle = 'rgb(128,128,255)';
    g.fillRect(0, 0, n, n);
    for (let i = 0; i < 700; i += 1) {
      g.fillStyle = `rgb(${100 + random() * 56},${100 + random() * 56},245)`;
      g.beginPath();
      g.ellipse(random() * n, random() * n, 4 + random() * 10, 1.5 + random() * 2, 0, 0, Math.PI * 2);
      g.fill();
    }
  });
  ripples.colorSpace = THREE.NoColorSpace;
  const waterMaterial = new THREE.MeshStandardMaterial({ color: 0x17262a, roughness: 0.08, normalMap: ripples, normalScale: new THREE.Vector2(0.35, 0.35) });
  const water = new THREE.Mesh(new THREE.PlaneGeometry(1200, 1200).rotateX(-Math.PI / 2), waterMaterial);
  water.position.y = -0.35;
  water.receiveShadow = true;
  scene.add(water);
  const nearFloor = (x, z, margin) => plan.floors.some((f) => Math.abs(x - f.x) < f.w / 2 + margin && Math.abs(z - f.z) < f.d / 2 + margin);
  for (let clump = 0; clump < 260; clump += 1) {
    const cx = -16 + random() * 32;
    const cz = -28 + random() * 50;
    if (nearFloor(cx, cz, 0.5) || !nearFloor(cx, cz, 4)) continue;
    for (let k = 0; k < 9; k += 1) {
      const h = 0.9 + random() * 1.1;
      put(reed, new THREE.ConeGeometry(0.03, h, 4), cx + (random() - 0.5) * 0.8, h / 2 - 0.35, cz + (random() - 0.5) * 0.8, 0, (random() - 0.5) * 0.3, (random() - 0.5) * 0.3);
    }
  }
  for (let i = 0; i < 26; i += 1) {
    const a = (i / 26) * Math.PI * 2 + random() * 0.2;
    const d = 110 + random() * 60;
    box(far, Math.sin(a) * d, -0.4, Math.cos(a) * d, 30 + random() * 40, 0.7, 12, a);
    for (let t = 0; t < 4; t += 1) {
      const r = 2.5 + random() * 3;
      put(far, new THREE.IcosahedronGeometry(r, 1).scale(1.3, 0.8, 1.3), Math.sin(a + t * 0.03) * d, r * 0.5, Math.cos(a + t * 0.03) * d);
    }
  }
  const twin = { x: 70, z: -140 };
  put(whitewash, new THREE.CylinderGeometry(1.4, 1.9, 8, 12), twin.x, 4, twin.z);
  put(tar, new THREE.ConeGeometry(1.7, 2, 12), twin.x, 9, twin.z);
  for (let i = 0; i < 4; i += 1) put(whitewash, new THREE.BoxGeometry(0.5, 10, 0.1), twin.x, 8.5, twin.z + 2, 0, 0, i * (Math.PI / 2) + 0.3);

  for (const [material, list] of parts) {
    const mesh = new THREE.Mesh(mergeGeometries(list), material);
    mesh.castShadow = material !== far;
    mesh.receiveShadow = true;
    scene.add(mesh);
  }

  // Moving parts, kept out of the static shadow: the sails and the brake lever.
  const sails = new THREE.Group();
  sails.position.set(tower.x, tower.h + 0.75, tower.z + top + 0.75);
  const arms = [];
  const lattice = [];
  const cloth = new THREE.MeshStandardMaterial({
    map: painted(128, 1, (g, n) => {
      g.clearRect(0, 0, n, n);
      g.fillStyle = '#efe8da';
      for (let i = 0; i <= 4; i += 1) g.fillRect(0, (i * (n - 6)) / 4, n, 6);
      for (let i = 0; i <= 3; i += 1) g.fillRect((i * (n - 5)) / 3, 0, 5, n);
    }),
    transparent: false,
    alphaTest: 0.5,
    side: THREE.DoubleSide,
    roughness: 0.8,
  });
  cloth.map.repeat.set(1, 1);
  for (let i = 0; i < 4; i += 1) {
    const turn = new THREE.Matrix4().makeRotationZ((i * Math.PI) / 2);
    arms.push(new THREE.BoxGeometry(0.2, 6.9, 0.2).translate(0, 3.55, 0).applyMatrix4(turn));
    const panel = new THREE.PlaneGeometry(1.7, 5.2, 1, 1).translate(0.95, 4.2, -0.05);
    panel.attributes.uv.array.set([0, 4, 3, 4, 0, 0, 3, 0]);
    lattice.push(panel.applyMatrix4(turn));
  }
  arms.push(new THREE.CylinderGeometry(0.28, 0.32, 1.4, 12).rotateX(Math.PI / 2).translate(0, 0, -0.7));
  sails.add(new THREE.Mesh(mergeGeometries(arms), whitewash), new THREE.Mesh(mergeGeometries(lattice), cloth));
  scene.add(sails);
  cloth.map.wrapS = cloth.map.wrapT = THREE.RepeatWrapping;

  const brake = plan.interactions.find((i) => i.id === 'brake');
  const post = block('lever-post');
  const lever = new THREE.Group();
  lever.position.set(brake.x, post.h, brake.z);
  lever.add(new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.7, 0.06).translate(0, 0.35, 0), timber));
  lever.add(new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.16, 10).translate(0, 0.74, 0), new THREE.MeshStandardMaterial({ color: 0x8c2f22, roughness: 0.5 })));
  scene.add(lever);
  const leverPost = new THREE.Mesh(new THREE.BoxGeometry(post.w - 0.08, post.h, post.d - 0.08).translate(0, post.h / 2, 0), timber);
  leverPost.position.set(post.x, 0, post.z);
  leverPost.castShadow = leverPost.receiveShadow = true;
  scene.add(leverPost);

  let angle = 0;
  let speed = 0;
  let pull = 0;
  let width = 0;
  let height = 0;
  let ratio = 0;

  function fit() {
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    const r = Math.min(window.devicePixelRatio || 1, 1.5);
    if (w === width && h === height && r === ratio) return;
    width = w;
    height = h;
    ratio = r;
    renderer.setPixelRatio(r);
    renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(1, h);
    camera.updateProjectionMatrix();
  }

  function reset() {
    angle = Math.PI / 4;
    speed = 0;
    pull = 0;
  }
  reset();

  /** Draws one frame: state is the eye { x, y, z, yaw, pitch } and `on`, each interaction's state by id. */
  function draw(state, dt) {
    fit();
    const released = state.on.brake;
    speed += ((released ? 1.1 : 0) - speed) * (1 - Math.exp(-(released ? 0.5 : 0.9) * dt));
    angle += speed * dt;
    pull += ((released ? 1 : 0) - pull) * (1 - Math.exp(-10 * dt));
    sails.rotation.z = angle;
    lever.rotation.x = -0.55 + pull * 1.1;
    camera.position.set(state.x, state.y, state.z);
    camera.rotation.set(state.pitch, state.yaw, 0);
    renderer.render(scene, camera);
  }

  return { draw, reset };
}
```

### `sound.mjs`

```js
// The example world's sound, synthesized: wind and water always, the sails while they turn, a knock for the brake.
// Rewrite for each world, keeping the methods main.mjs calls: pause, mute, set, cue. A world with sounds placed in
// space, or footsteps, adds hear(state), which main.mjs calls on every frame of the walk with what the scene draws from.

export function makeSound() {
  const Context = window.AudioContext || window.webkitAudioContext;
  if (!Context) return { pause() {}, mute() {}, set() {}, cue() {} };
  const ctx = new Context();
  const master = ctx.createGain();
  master.gain.value = 0;
  master.connect(ctx.destination);

  const noise = ctx.createBuffer(1, ctx.sampleRate * 3, ctx.sampleRate);
  const samples = noise.getChannelData(0);
  let seed = 7;
  let brown = 0;
  for (let i = 0; i < samples.length; i += 1) {
    seed = (seed * 16807) % 2147483647;
    brown = (brown + 0.04 * ((seed / 2147483647) * 2 - 1)) / 1.02;
    samples[i] = brown * 3;
  }
  const bed = (type, frequency, q, level) => {
    const source = ctx.createBufferSource();
    source.buffer = noise;
    source.loop = true;
    const filter = ctx.createBiquadFilter();
    filter.type = type;
    filter.frequency.value = frequency;
    filter.Q.value = q;
    const gain = ctx.createGain();
    gain.gain.value = level;
    source.connect(filter).connect(gain).connect(master);
    source.start(0, Math.random() * 2);
    return { filter, gain };
  };
  const slow = (frequency, depth, param) => {
    const lfo = ctx.createOscillator();
    lfo.frequency.value = frequency;
    const amount = ctx.createGain();
    amount.gain.value = depth;
    lfo.connect(amount).connect(param);
    lfo.start();
    return amount;
  };

  const wind = bed('lowpass', 380, 0.6, 0.55);
  slow(0.06, 160, wind.filter.frequency);
  slow(0.11, 0.18, wind.gain.gain);
  const water = bed('bandpass', 1100, 1.5, 0.05);
  slow(0.4, 0.03, water.gain.gain);
  const sweep = bed('bandpass', 240, 1.1, 0);
  const swish = slow(0.35, 0, sweep.gain.gain);

  let paused = true;
  let muted = false;
  function level() {
    const audible = !paused && !muted;
    if (audible && ctx.state !== 'running') ctx.resume();
    master.gain.setTargetAtTime(audible ? 0.8 : 0, ctx.currentTime, 0.12);
    if (muted) setTimeout(() => muted && ctx.suspend(), 600);
  }

  return {
    pause(value) {
      paused = value;
      level();
    },
    mute(value) {
      muted = value;
      level();
    },
    /** Follows an interaction's state: the sails' swish fades in as they turn and out as they stop. */
    set(id, on) {
      if (id !== 'brake') return;
      const t = ctx.currentTime;
      sweep.gain.gain.setTargetAtTime(on ? 0.35 : 0, t, on ? 1.2 : 0.8);
      swish.gain.setTargetAtTime(on ? 0.33 : 0, t, on ? 1.2 : 0.8);
    },
    /** A wooden knock when the brake moves. */
    cue() {
      const t = ctx.currentTime;
      const knock = ctx.createOscillator();
      knock.frequency.setValueAtTime(150, t);
      knock.frequency.exponentialRampToValueAtTime(70, t + 0.25);
      const gain = ctx.createGain();
      gain.gain.setValueAtTime(0.0001, t);
      gain.gain.exponentialRampToValueAtTime(0.7, t + 0.005);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.3);
      knock.connect(gain).connect(master);
      knock.start(t);
      knock.stop(t + 0.32);
    },
  };
}
```

### `walk.mjs`

```js
// Movement and reach over a plan, with no DOM and no Three.js, so Node tests the code the page runs.
// A blocker is a box { x, z, w, d } or a disk { x, z, r }; the body is a disk of plan.body.radius.

const EDGE = 1e-9;

/** Meters from (x, z) to the nearest point of a blocker, 0 inside it. */
function gap(b, x, z) {
  if (b.r !== undefined) return Math.max(0, Math.hypot(x - b.x, z - b.z) - b.r);
  return Math.hypot(Math.max(0, Math.abs(x - b.x) - b.w / 2), Math.max(0, Math.abs(z - b.z) - b.d / 2));
}

/** Whether the segment from a to c passes through a blocker. */
function crosses(b, a, c) {
  const dx = c.x - a.x;
  const dz = c.z - a.z;
  if (b.r !== undefined) {
    const t = Math.max(0, Math.min(1, ((b.x - a.x) * dx + (b.z - a.z) * dz) / (dx * dx + dz * dz || 1)));
    return Math.hypot(a.x + dx * t - b.x, a.z + dz * t - b.z) < b.r;
  }
  let lo = 0;
  let hi = 1;
  for (const [p, d, center, half] of [[a.x, dx, b.x, b.w / 2], [a.z, dz, b.z, b.d / 2]]) {
    if (Math.abs(d) < EDGE) {
      if (Math.abs(p - center) >= half) return false;
      continue;
    }
    const t1 = (center - half - p) / d;
    const t2 = (center + half - p) / d;
    lo = Math.max(lo, Math.min(t1, t2));
    hi = Math.min(hi, Math.max(t1, t2));
    if (lo >= hi) return false;
  }
  return true;
}

export function onFloor(plan, x, z) {
  return plan.floors.some((f) => Math.abs(x - f.x) <= f.w / 2 + EDGE && Math.abs(z - f.z) <= f.d / 2 + EDGE);
}

/** Whether the body fits at (x, z): its center and four rim points on a floor, and no blocker nearer than its radius. */
export function isClear(plan, x, z) {
  const r = plan.body.radius;
  const rim = [[0, 0], [r, 0], [-r, 0], [0, r], [0, -r]];
  if (!rim.every(([a, b]) => onFloor(plan, x + a, z + b))) return false;
  return plan.blockers.every((b) => gap(b, x, z) >= r);
}

/** Where the body ends up after trying to move by (dx, dz): sub-steps of half its radius, sliding along what stops it. */
export function move(plan, from, dx, dz) {
  const steps = Math.max(1, Math.ceil(Math.hypot(dx, dz) / (plan.body.radius * 0.5)));
  const sx = dx / steps;
  const sz = dz / steps;
  let { x, z } = from;
  for (let i = 0; i < steps; i += 1) {
    if (isClear(plan, x + sx, z + sz)) {
      x += sx;
      z += sz;
    } else if (isClear(plan, x + sx, z)) x += sx;
    else if (isClear(plan, x, z + sz)) z += sz;
  }
  return { x, z };
}

export function forward(yaw) {
  return { x: -Math.sin(yaw), z: -Math.cos(yaw) };
}

/**
 * Whether the body at `at` facing `yaw` can use an interaction: within its reach, facing it within its
 * threshold (the cosine of the largest angle off center), and no blocker on the line between, other than
 * the one the interaction stands on.
 */
export function canUse(plan, at, yaw, item) {
  const dx = item.x - at.x;
  const dz = item.z - at.z;
  const distance = Math.hypot(dx, dz);
  if (distance > item.reach) return false;
  const f = forward(yaw);
  if (distance > 1e-6 && (f.x * dx + f.z * dz) / distance < item.facing) return false;
  return plan.blockers.every((b) => gap(b, item.x, item.z) === 0 || !crosses(b, at, item));
}

/** The nearest interaction the body can use, or null. */
export function usable(plan, at, yaw) {
  let best = null;
  let bestDistance = Infinity;
  for (const item of plan.interactions) {
    const distance = Math.hypot(item.x - at.x, item.z - at.z);
    if (distance < bestDistance && canUse(plan, at, yaw, item)) {
      best = item;
      bestDistance = distance;
    }
  }
  return best;
}
```

### `route.test.mjs`

```js
// Walks the plan with the page's own movement code: node worlds/NAME/route.test.mjs (no dependencies).
import { plan } from './plan.mjs';
import { canUse, isClear, move } from './walk.mjs';

const problems = [];
const at = (p) => `(${p.x.toFixed(2)}, ${p.z.toFixed(2)})`;
const lands = (from, to) => {
  const end = move(plan, from, to.x - from.x, to.z - from.z);
  return Math.hypot(end.x - to.x, end.z - to.z) < 1e-6;
};

if (!isClear(plan, plan.spawn.x, plan.spawn.z)) {
  problems.push(`spawn ${at(plan.spawn)} is not clear: it must be on a floor and ${plan.body.radius} m from every blocker`);
}

// Flood the walkable area from the spawn on a grid much finer than any passage, each edge a real move.
const spacing = Math.min(0.1, plan.body.radius / 3);
const reached = new Map();
const point = (i, j) => ({ x: plan.spawn.x + i * spacing, z: plan.spawn.z + j * spacing });
if (problems.length === 0) {
  const queue = [[0, 0]];
  reached.set('0,0', point(0, 0));
  while (queue.length > 0 && reached.size < 4e6) {
    const [i, j] = queue.pop();
    for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const key = `${i + a},${j + b}`;
      if (reached.has(key)) continue;
      const next = point(i + a, j + b);
      if (isClear(plan, next.x, next.z) && lands(point(i, j), next)) {
        reached.set(key, next);
        queue.push([i + a, j + b]);
      }
    }
  }
}

/** Whether a point is reachable: clear, and one move from a flooded grid point beside it. */
function reachable(target, name) {
  if (!isClear(plan, target.x, target.z)) {
    problems.push(`${name} ${at(target)} is not clear: inside a blocker, nearer than ${plan.body.radius} m to one, or off the floors`);
    return false;
  }
  const i0 = Math.round((target.x - plan.spawn.x) / spacing);
  const j0 = Math.round((target.z - plan.spawn.z) / spacing);
  for (let i = i0 - 1; i <= i0 + 1; i += 1) {
    for (let j = j0 - 1; j <= j0 + 1; j += 1) {
      const from = reached.get(`${i},${j}`);
      if (from && lands(from, target)) return true;
    }
  }
  let nearest = null;
  for (const p of reached.values()) {
    if (!nearest || Math.hypot(p.x - target.x, p.z - target.z) < Math.hypot(nearest.x - target.x, nearest.z - target.z)) nearest = p;
  }
  const where = nearest ? `; the nearest reachable point is ${at(nearest)}, ${Math.hypot(nearest.x - target.x, nearest.z - target.z).toFixed(2)} m away` : '';
  problems.push(`${name} ${at(target)} cannot be reached from the spawn${where}`);
  return false;
}

for (const w of plan.route) reachable(w, `waypoint '${w.label}'`);

for (const item of plan.interactions) {
  const s = item.stance;
  const name = `interaction '${item.id}'`;
  if (!reachable(s, `${name}'s stance`)) continue;
  if (!canUse(plan, s, s.yaw, item)) {
    problems.push(`${name} cannot be used from its stance ${at(s)} at yaw ${s.yaw}: expected it within ${item.reach} m, faced, and in sight`);
  }
  if (canUse(plan, s, s.yaw + Math.PI, item)) {
    problems.push(`${name} can be used from ${at(s)} facing away (yaw ${(s.yaw + Math.PI).toFixed(2)}): expected refused`);
  }
  const middle = { x: (s.x + item.x) / 2, z: (s.z + item.z) / 2 };
  const walled = { ...plan, blockers: [...plan.blockers, { x: middle.x, z: middle.z, w: 0.1, d: 0.1 }] };
  if (canUse(walled, s, s.yaw, item)) {
    problems.push(`${name} can be used from ${at(s)} through a blocker at ${at(middle)}: expected refused`);
  }
  const d = Math.hypot(item.x - s.x, item.z - s.z) || 1;
  const far = { x: item.x - ((item.x - s.x) / d) * (item.reach + 0.5), z: item.z - ((item.z - s.z) / d) * (item.reach + 0.5) };
  if (canUse(plan, far, s.yaw, item)) {
    problems.push(`${name} can be used from ${at(far)}, beyond its reach of ${item.reach} m: expected refused`);
  }
}

// One very fast step at the thinnest box with walkable ground on both sides must stop at it, not pass through.
function tunnelCase() {
  const boxes = plan.blockers.filter((b) => b.r === undefined).sort((a, b) => Math.min(a.w, a.d) - Math.min(b.w, b.d));
  for (const b of boxes) {
    const acrossX = b.w <= b.d;
    const half = (acrossX ? b.w : b.d) / 2 + plan.body.radius + 0.02;
    const length = acrossX ? b.d : b.w;
    for (let t = -length / 2; t <= length / 2; t += 0.25) {
      const near = acrossX ? { x: b.x - half, z: b.z + t } : { x: b.x + t, z: b.z - half };
      const far = acrossX ? { x: b.x + half, z: b.z + t } : { x: b.x + t, z: b.z + half };
      if (isClear(plan, near.x, near.z) && isClear(plan, far.x, far.z)) return { b, near, acrossX };
    }
  }
  return null;
}
const tunnel = tunnelCase();
let tunnelLine = 'no box has walkable ground on both sides to test tunneling at';
if (tunnel) {
  const { b, near, acrossX } = tunnel;
  const jump = 6;
  const end = move(plan, near, acrossX ? jump : 0, acrossX ? 0 : jump);
  const side = acrossX ? Math.sign(end.x - b.x) : Math.sign(end.z - b.z);
  if (side !== -1) {
    problems.push(`a ${jump} m step from ${at(near)} passed through '${b.id}' to ${at(end)}: expected it to stop at the blocker`);
  }
  tunnelLine = `a ${jump} m step stops at '${b.id}' (${Math.min(b.w, b.d)} m thick)`;
}

if (problems.length > 0) {
  for (const p of problems) console.error(`FAIL ${p}`);
  console.error(`route FAILED: ${problems.length} problem${problems.length === 1 ? '' : 's'}`);
  process.exit(1);
}
console.log(
  `route ok: spawn clear; ${reached.size} points reachable at ${spacing.toFixed(2)} m; all ${plan.route.length} waypoints reached; ` +
    `interactions (${plan.interactions.length}) work from their stances and are refused facing away, through a blocker, and out of reach; ${tunnelLine}`,
);
```

### `main.mjs`

```js
// The loop and input, the same for every world: labels and interactions come from the plan.
import { plan } from './plan.mjs';
import { makeScene } from './scene.mjs';
import { makeSound } from './sound.mjs';
import { move, usable } from './walk.mjs';

const WALK = 2.1;
const RUN = 4;
const TURN = 1.8;
const LOOK = 0.0042;
const SWIPE = 0.007;
const STICK = 48;
const KEYS = {
  forward: ['KeyW', 'ArrowUp'],
  back: ['KeyS', 'ArrowDown'],
  left: ['KeyA'],
  right: ['KeyD'],
  turnLeft: ['ArrowLeft'],
  turnRight: ['ArrowRight'],
  run: ['ShiftLeft', 'ShiftRight'],
};
const MOVE_KEYS = new Set(Object.values(KEYS).flat());
// A refused pointer lock is a console error, and a frame with an opaque origin (Moody's) always refuses it.
const CAN_LOCK = window.top === window || self.origin !== 'null';

const $ = (id) => document.getElementById(id);
const canvas = $('view');
const menu = $('menu');
const go = $('go');
const restartButton = $('restart');
const soundBox = $('sound');
const calmBox = $('calm');
const promptButton = $('prompt');
const said = $('said');
const stickBase = $('stick');
const knob = $('knob');

document.title = plan.title;
$('title').textContent = plan.title;
$('place').textContent = plan.place;
calmBox.checked = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

const body = { x: 0, z: 0, yaw: 0, pitch: 0 };
const on = {};
const held = new Set();
const stick = { id: null, x: 0, y: 0, ox: 0, oy: 0 };
const look = { id: null, x: 0, y: 0 };
let drag = null;
let mode = 'intro';
let sound = null;
let step = 0;
let sway = 0;
let last = performance.now();
let dirty = true;
let saidTimer = 0;

function spawn() {
  Object.assign(body, { x: plan.spawn.x, z: plan.spawn.z, yaw: plan.spawn.yaw, pitch: 0 });
  for (const item of plan.interactions) on[item.id] = false;
  step = 0;
  sway = 0;
  dirty = true;
}
spawn();

let scene = null;
try {
  scene = makeScene(canvas);
  canvas.addEventListener('webglcontextlost', () => fail('The graphics stopped working. Reload the page to come back.'));
} catch {
  fail('This place needs WebGL, which this browser could not start. Turn on hardware acceleration, or open it in another browser.');
}

function fail(text) {
  mode = 'failed';
  menu.hidden = true;
  $('fail').textContent = text;
  $('fail').hidden = false;
}

function turn(dx, dy) {
  body.yaw -= dx;
  body.pitch = Math.max(-1.35, Math.min(1.35, body.pitch - dy));
}

function letGo() {
  held.clear();
  drag = null;
  look.id = null;
  stick.id = null;
  stick.x = stick.y = 0;
  stickBase.hidden = true;
}

function showMenu() {
  if (mode !== 'play') return;
  mode = 'paused';
  letGo();
  if (document.pointerLockElement) document.exitPointerLock();
  menu.dataset.kind = 'pause';
  $('status').hidden = false;
  go.textContent = 'Resume';
  restartButton.hidden = false;
  menu.hidden = false;
  go.focus();
  sound?.pause(true);
}

function play() {
  if (mode !== 'intro' && mode !== 'paused') return;
  mode = 'play';
  menu.hidden = true;
  last = performance.now();
  if (!sound) sound = makeSound();
  sound.mute(!soundBox.checked);
  sound.pause(false);
  canvas.focus();
}

function restart() {
  spawn();
  scene.reset();
  for (const item of plan.interactions) sound?.set(item.id, false);
  say('');
  play();
}

function say(text) {
  said.textContent = text;
  said.classList.toggle('shown', text !== '');
  clearTimeout(saidTimer);
  if (text) saidTimer = setTimeout(() => said.classList.remove('shown'), 5000);
}

function use() {
  const item = usable(plan, body, body.yaw);
  if (!item) return;
  on[item.id] = !on[item.id];
  say(item.said[on[item.id] ? 'on' : 'off']);
  sound?.set(item.id, on[item.id]);
  sound?.cue(item.id, on[item.id]);
}

const pressed = (name) => KEYS[name].some((code) => held.has(code));

function walk(dt) {
  const ahead = (pressed('forward') ? 1 : 0) - (pressed('back') ? 1 : 0) - stick.y;
  const side = (pressed('right') ? 1 : 0) - (pressed('left') ? 1 : 0) + stick.x;
  body.yaw += ((pressed('turnLeft') ? 1 : 0) - (pressed('turnRight') ? 1 : 0)) * TURN * dt;
  const length = Math.hypot(ahead, side);
  const scale = ((pressed('run') ? RUN : WALK) * dt) / Math.max(1, length);
  const s = Math.sin(body.yaw);
  const c = Math.cos(body.yaw);
  const next = move(plan, body, (-s * ahead + c * side) * scale, (-c * ahead - s * side) * scale);
  const moved = Math.hypot(next.x - body.x, next.z - body.z);
  body.x = next.x;
  body.z = next.z;
  step += (moved * Math.PI * 2) / 1.5;
  const target = !calmBox.checked && moved > 0.15 * dt ? 1 : 0;
  sway += (target - sway) * (1 - Math.exp(-8 * dt));
}

function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (mode === 'failed') return;
  if (mode === 'play') {
    walk(dt);
    const item = usable(plan, body, body.yaw);
    promptButton.hidden = !item;
    if (item) promptButton.textContent = item.prompt[on[item.id] ? 'on' : 'off'];
  } else if (!dirty) {
    return;
  }
  dirty = false;
  const bob = calmBox.checked ? 0 : Math.sin(step * 2) * 0.025 * sway;
  const eye = { x: body.x, y: plan.body.eye + bob, z: body.z, yaw: body.yaw, pitch: body.pitch, on };
  scene.draw(eye, mode === 'play' ? dt : 0);
  if (mode === 'play') sound?.hear?.(eye);
}
if (scene) requestAnimationFrame(frame);

addEventListener('keydown', (e) => {
  if (mode === 'failed') return;
  if (mode !== 'play') {
    if (e.code === 'Enter' && !(e.target instanceof HTMLButtonElement)) {
      e.preventDefault();
      play();
    } else if (e.code === 'KeyP' && mode === 'paused') play();
    return;
  }
  if (e.code === 'Escape' || e.code === 'KeyP') {
    e.preventDefault();
    showMenu();
  } else if (e.code === 'KeyE') {
    if (!e.repeat) use();
  } else if (MOVE_KEYS.has(e.code)) {
    e.preventDefault();
    held.add(e.code);
  }
});
addEventListener('keyup', (e) => held.delete(e.code));
addEventListener('blur', showMenu);
document.addEventListener('visibilitychange', () => document.hidden && showMenu());
document.addEventListener('pointerlockchange', () => document.pointerLockElement || showMenu());
addEventListener('resize', () => (dirty = true));

canvas.addEventListener('pointerdown', (e) => {
  if (mode !== 'play') return;
  canvas.setPointerCapture(e.pointerId);
  if (e.pointerType !== 'touch') {
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY };
    if (CAN_LOCK && !document.pointerLockElement) {
      try {
        Promise.resolve(canvas.requestPointerLock()).catch(() => {});
      } catch {
        // Drag look carries on where the lock is refused.
      }
    }
  } else if (e.clientX < innerWidth / 2 && stick.id === null) {
    Object.assign(stick, { id: e.pointerId, ox: e.clientX, oy: e.clientY, x: 0, y: 0 });
    stickBase.style.left = `${e.clientX}px`;
    stickBase.style.top = `${e.clientY}px`;
    knob.style.transform = '';
    stickBase.hidden = false;
  } else if (look.id === null) {
    Object.assign(look, { id: e.pointerId, x: e.clientX, y: e.clientY });
  }
});
canvas.addEventListener('pointermove', (e) => {
  if (mode !== 'play') return;
  if (document.pointerLockElement === canvas) {
    turn(e.movementX * LOOK, e.movementY * LOOK);
  } else if (drag && e.pointerId === drag.id) {
    turn((e.clientX - drag.x) * LOOK, (e.clientY - drag.y) * LOOK);
    drag.x = e.clientX;
    drag.y = e.clientY;
  } else if (e.pointerId === stick.id) {
    const dx = e.clientX - stick.ox;
    const dy = e.clientY - stick.oy;
    const k = Math.min(1, STICK / Math.max(1, Math.hypot(dx, dy)));
    stick.x = (dx * k) / STICK;
    stick.y = (dy * k) / STICK;
    knob.style.transform = `translate(${dx * k}px, ${dy * k}px)`;
  } else if (e.pointerId === look.id) {
    turn((e.clientX - look.x) * SWIPE, (e.clientY - look.y) * SWIPE);
    look.x = e.clientX;
    look.y = e.clientY;
  }
});
const lift = (e) => {
  if (drag && e.pointerId === drag.id) drag = null;
  if (e.pointerId === look.id) look.id = null;
  if (e.pointerId === stick.id) {
    stick.id = null;
    stick.x = stick.y = 0;
    stickBase.hidden = true;
  }
};
for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) canvas.addEventListener(type, lift);

go.addEventListener('click', play);
restartButton.addEventListener('click', restart);
$('pause').addEventListener('click', showMenu);
promptButton.addEventListener('click', () => {
  use();
  canvas.focus();
});
soundBox.addEventListener('change', () => sound?.mute(!soundBox.checked));

// The browser check places the eye with this event: dispatchEvent(new CustomEvent('world:pose', { detail: { x, z, yaw, pitch } })).
addEventListener('world:pose', (e) => {
  const p = e.detail ?? {};
  if (![p.x, p.z, p.yaw].every(Number.isFinite)) return;
  Object.assign(body, { x: p.x, z: p.z, yaw: p.yaw, pitch: 0 });
  turn(0, -(Number.isFinite(p.pitch) ? p.pitch : 0));
  step = 0;
  sway = 0;
  dirty = true;
});
```

### `shell.html`

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>World</title>
<style>/*STYLE*/</style>
</head>
<body>
<canvas id="view" tabindex="-1" aria-label="The place, seen in first person"></canvas>
<div id="stick" hidden><div id="knob"></div></div>
<button id="pause" type="button" aria-label="Pause">Pause</button>
<button id="prompt" type="button" hidden></button>
<p id="said" role="status" aria-live="polite"></p>
<section id="menu" data-kind="intro" role="dialog" aria-labelledby="title">
  <h1 id="title"></h1>
  <p id="place"></p>
  <p id="status" hidden>Paused</p>
  <p class="controls">Walk with WASD or the arrow keys, Shift to go faster. Drag to look. E uses what is in front of you. Esc or P pauses. On a touch screen, hold the left side to walk, swipe the right side to look, and tap the prompt to use.</p>
  <div class="toggles">
    <label><input id="sound" type="checkbox" checked> Sound</label>
    <label><input id="calm" type="checkbox"> Reduce motion</label>
  </div>
  <div class="actions">
    <button id="go" type="button">Enter</button>
    <button id="restart" type="button" hidden>Restart</button>
  </div>
</section>
<p id="fail" role="alert" hidden></p>
<script>/*SCRIPT*/</script>
</body>
</html>
```

### `style.css`

```css
:root { color-scheme: dark; font: 16px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; }
html, body { margin: 0; height: 100%; overflow: hidden; background: #1b1d1f; color: #f3ede3; }
#view { position: fixed; inset: 0; width: 100%; height: 100%; display: block; touch-action: none; outline: none; }
[hidden] { display: none !important; }
button { font: inherit; color: inherit; background: rgba(20, 22, 24, 0.72); border: 1px solid rgba(243, 237, 227, 0.45); border-radius: 8px; padding: 0.55em 1.1em; cursor: pointer; }
button:focus-visible, input:focus-visible { outline: 2px solid #ffd79a; outline-offset: 2px; }
#menu { position: fixed; left: max(1.5rem, env(safe-area-inset-left)); bottom: max(1.5rem, env(safe-area-inset-bottom)); max-width: 26rem; padding: 1.4rem 1.6rem; background: rgba(18, 20, 22, 0.8); border-radius: 12px; box-shadow: 0 10px 40px rgba(0, 0, 0, 0.35); }
#menu h1 { margin: 0 0 0.2rem; font-size: 1.7rem; font-weight: 600; letter-spacing: 0.01em; }
#menu p { margin: 0 0 0.8rem; }
#place { color: #e6d3b8; }
#status { font-weight: 600; color: #ffd79a; }
.controls { font-size: 0.88rem; color: #cfc8bd; }
.toggles { display: flex; gap: 1.4rem; margin-bottom: 1rem; }
.toggles input { width: 1.1rem; height: 1.1rem; vertical-align: -0.15rem; accent-color: #e0a85c; }
.actions { display: flex; gap: 0.8rem; }
#go { background: #e0a85c; color: #1b1d1f; border-color: #e0a85c; font-weight: 600; }
#pause { position: fixed; top: max(0.8rem, env(safe-area-inset-top)); right: max(0.8rem, env(safe-area-inset-right)); padding: 0.4em 0.9em; font-size: 0.9rem; }
#prompt { position: fixed; left: 50%; bottom: 30%; transform: translateX(-50%); font-size: 1.05rem; }
#prompt::before { content: "E"; display: inline-block; margin-right: 0.6em; padding: 0 0.45em; border: 1px solid currentColor; border-radius: 4px; font-size: 0.85em; }
#said { position: fixed; left: 50%; bottom: 10%; transform: translateX(-50%); margin: 0; max-width: 90vw; padding: 0.45em 1em; text-align: center; background: rgba(18, 20, 22, 0.7); border-radius: 8px; opacity: 0; transition: opacity 0.4s; pointer-events: none; }
#said.shown { opacity: 1; }
#stick { position: fixed; width: 96px; height: 96px; margin: -48px 0 0 -48px; border: 2px solid rgba(243, 237, 227, 0.5); border-radius: 50%; pointer-events: none; }
#knob { position: absolute; left: 30px; top: 30px; width: 36px; height: 36px; border-radius: 50%; background: rgba(243, 237, 227, 0.7); }
#fail { position: fixed; inset: 0; margin: auto; height: fit-content; max-width: 30rem; padding: 1.5rem; text-align: center; background: #26292c; border-radius: 12px; }
@media (max-width: 600px) { #menu { left: 1rem; right: 1rem; max-width: none; } }
@media (prefers-reduced-motion: reduce) { #said { transition: none; } }
```

### `build.cjs`

```js
// Builds the world beside this file into one page, dist/index.html: Three.js bundled, the script and style inline.
// Run from the project folder: node worlds/NAME/build.cjs, with esbuild and three on NODE_PATH, as the workspace has them.
const fs = require('node:fs');
const path = require('node:path');

const LIMIT = 1048576;
const here = __dirname;
const shown = path.relative(process.cwd(), path.join(here, 'dist', 'index.html'));

let esbuild;
let three;
try {
  esbuild = require('esbuild');
  three = path.resolve(path.dirname(require.resolve('three')), '..');
} catch {
  console.error('build FAILED: esbuild and three are not on NODE_PATH. Where the workspace lacks them, install them into /tmp/world-tools and run with NODE_PATH=/tmp/world-tools/node_modules');
  process.exit(1);
}

const result = esbuild.buildSync({
  entryPoints: [path.join(here, 'main.mjs')],
  bundle: true,
  format: 'iife',
  minify: true,
  target: 'es2020',
  legalComments: 'none',
  nodePaths: (process.env.NODE_PATH || '').split(path.delimiter).filter(Boolean),
  write: false,
  logLevel: 'error',
});
// An inline script ends at the first `</script`, even inside a string.
const script = result.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');
const style = fs.readFileSync(path.join(here, 'style.css'), 'utf8');
const license = fs.readFileSync(path.join(three, 'LICENSE'), 'utf8').replace(/--/g, '- -');
const page = fs
  .readFileSync(path.join(here, 'shell.html'), 'utf8')
  .replace('/*STYLE*/', () => style)
  .replace('/*SCRIPT*/', () => script)
  .concat(`<!--\nThree.js, bundled into this page:\n${license}-->\n`);

const bytes = Buffer.byteLength(page);
if (bytes > LIMIT) {
  console.error(`build FAILED: the page would be ${bytes} bytes, over the ${LIMIT} a published page may be. Nothing was written.`);
  process.exit(1);
}
fs.mkdirSync(path.join(here, 'dist'), { recursive: true });
fs.writeFileSync(path.join(here, 'dist', 'index.html'), page);
console.log(`built ${shown}: ${bytes} bytes, ${Math.round((bytes / LIMIT) * 100)}% of the ${LIMIT}-byte limit`);
```

### `check.py`

```python
"""Checks a built world in Chrome the way Moody's frame shows it, and writes screenshots of the way through.

python3 worlds/NAME/check.py worlds/NAME/dist/index.html previews/NAME

The page goes into an `<iframe sandbox="allow-scripts">` by `srcdoc`, inside an outer document served
from a made-up origin under the artifact frame's content security policy; nothing else is served, and
any other request, page error, console error, or policy violation fails the check. The outer document
carries the viewport tag Moody's own pages do: without it a phone lays the frame out 980 px wide and
zooms out, and the narrow layout is never drawn. The phone pass emulates a screen scale of 1: the frame
is a process of its own that an emulated scale never reaches (its `devicePixelRatio` stays 1), and after
a screenshot Chrome divides the touches sent into it by that scale, so at 2 a tap lands at half its
coordinates, beside its button. The plan is read
from the world's `plan.mjs` with Node. A view "changed" when more than 3% of a downscaled screenshot
moved by more than 20 levels, and is "the same" under 1%; the browser decodes the screenshots.
"""

import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

FRAME_POLICY = (
    "default-src 'none'; "
    "script-src 'unsafe-inline' 'wasm-unsafe-eval' https://cdnjs.cloudflare.com https://cdn.jsdelivr.net https://unpkg.com "
    "https://cdn.tailwindcss.com https://code.jquery.com; "
    "style-src 'unsafe-inline' https://cdnjs.cloudflare.com https://cdn.jsdelivr.net https://unpkg.com "
    "https://cdn.tailwindcss.com https://code.jquery.com https://fonts.googleapis.com; "
    "img-src data: blob: https: http:; "
    "media-src data: blob: https: http:; "
    "font-src data: https://fonts.gstatic.com https://cdnjs.cloudflare.com https://cdn.jsdelivr.net; "
    "frame-src 'none'; form-action 'none'; base-uri 'none'"
)
CHROME = os.environ.get("CHROME", "/opt/hyperframes/chrome/chrome")
FLAGS = ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
OUTER = "https://frame.test/"
VIEWPORT = "width=device-width, initial-scale=1"
OUTER_PAGE = (
    f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='{VIEWPORT}'>"
    "<style>html,body{margin:0;height:100%;background:#000}"
    "iframe{display:block;width:100%;height:100%;border:0}</style></head>"
    "<body><iframe sandbox='allow-scripts' title='page'></iframe></body></html>"
)
WATCH = "addEventListener('securitypolicyviolation', (e) => console.error('policy violation: ' + e.violatedDirective + ' ' + e.blockedURI));"
FRAMES = "() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(done))))"
DIFF = """async ([a, b]) => {
  const load = (s) => new Promise((done, fail) => { const i = new Image(); i.onload = () => done(i); i.onerror = fail; i.src = 'data:image/png;base64,' + s; });
  const [x, y] = await Promise.all([load(a), load(b)]);
  const w = 200, h = Math.round(200 * x.height / x.width);
  const read = (img) => { const c = new OffscreenCanvas(w, h).getContext('2d'); c.drawImage(img, 0, 0, w, h); return c.getImageData(0, 0, w, h).data; };
  const p = read(x), q = read(y);
  let n = 0;
  for (let i = 0; i < p.length; i += 4) if (Math.max(Math.abs(p[i] - q[i]), Math.abs(p[i + 1] - q[i + 1]), Math.abs(p[i + 2] - q[i + 2])) > 20) n += 1;
  return n / (w * h);
}"""
CHANGED = 0.03
SAME = 0.01


def read_plan(html: Path) -> dict:
    """The world's plan as JSON, from the `plan.mjs` beside `dist/`."""
    source = (html.resolve().parent.parent / "plan.mjs").as_uri()
    code = "const { plan } = await import(process.argv[1]); console.log(JSON.stringify(plan));"
    out = subprocess.run(["node", "--input-type=module", "-e", code, source], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


class Run:
    """One pass's page, its frame, and the report lines and problems it collects."""

    def __init__(self, browser, page_html: str, out: Path, report: list, **context) -> None:
        self.out = out
        self.report = report
        self.problems: list[str] = []
        self.context = browser.new_context(**context)
        self.context.add_init_script(WATCH)
        self.page = self.context.new_page()
        self.page.on("pageerror", lambda e: self.problem(f"page error: {e}"))
        self.page.on("console", lambda m: m.type == "error" and self.problem(f"console error: {m.text}"))
        self.page.on("request", self.request)
        self.page.route("**/*", self.serve)
        self.page.goto(OUTER)
        self.page.evaluate("(html) => { document.querySelector('iframe').srcdoc = html; }", page_html)
        self.frame = None
        for _ in range(100):
            children = self.page.main_frame.child_frames
            if children and children[0].url == "about:srcdoc":
                self.frame = children[0]
                break
            self.page.wait_for_timeout(100)
        if self.frame is None:
            raise RuntimeError("the page's frame never loaded")
        self.frame.wait_for_selector("#go", state="visible", timeout=30000)

    def serve(self, route) -> None:
        if route.request.url == OUTER:
            route.fulfill(status=200, headers={"Content-Type": "text/html", "Content-Security-Policy": FRAME_POLICY}, body=OUTER_PAGE)
        else:
            route.abort()

    def request(self, request) -> None:
        if request.url != OUTER and not request.url.startswith(("data:", "blob:", "about:")):
            self.problem(f"request to {request.url}")

    def problem(self, text: str) -> None:
        self.problems.append(text)
        self.report.append(f"  FAIL  {text}")

    def settle(self) -> None:
        self.frame.evaluate(FRAMES)

    def shot(self, name: str = "") -> bytes:
        self.settle()
        return self.page.screenshot(path=str(self.out / name) if name else None)

    def bare(self) -> bytes:
        """A screenshot of the view alone, the prompt, text line, and pause button hidden for it."""
        hide = "(v) => { for (const id of ['prompt', 'said', 'pause']) document.getElementById(id).style.visibility = v; }"
        self.frame.evaluate(hide, "hidden")
        shot = self.shot()
        self.frame.evaluate(hide, "")
        return shot

    def pose(self, x: float, z: float, yaw: float, pitch: float = 0.0) -> None:
        detail = {"x": x, "z": z, "yaw": yaw, "pitch": pitch}
        self.frame.evaluate("(d) => dispatchEvent(new CustomEvent('world:pose', { detail: d }))", detail)

    def menu(self) -> str:
        """'hidden' while playing, else the menu's kind: 'intro' or 'pause'."""
        return self.frame.evaluate("() => { const m = document.getElementById('menu'); return m.hidden ? 'hidden' : m.dataset.kind; }")

    def text(self, selector: str) -> str:
        return self.frame.evaluate("(s) => { const e = document.querySelector(s); return e.hidden ? '' : e.textContent; }", selector)


def step(run: Run, name: str, action) -> bool:
    """Runs one step; a step passes when it returns without raising and its result is not False."""
    started = len(run.problems)
    try:
        result = action()
        ok = result is not False and len(run.problems) == started
        detail = result if isinstance(result, str) else ""
    except Exception as e:
        ok = False
        detail = str(e).splitlines()[0]
        run.problems.append(f"{name}: {detail}")
    run.report.append(f"  {'ok  ' if ok else 'FAIL'}  {name}{'  ' + detail if detail else ''}")
    return ok


def landscape(browser, html: str, plan: dict, out: Path, report: list, diff) -> list:
    report.append("landscape 1280x720, keyboard and mouse")
    run = Run(browser, html, out, report, viewport={"width": 1280, "height": 720}, device_scale_factor=1)
    step(run, "opening", lambda: run.shot("00-opening.png") and "00-opening.png")

    def enter():
        run.frame.focus("#go")
        run.page.keyboard.press("Enter")
        run.settle()
        assert run.menu() == "hidden", "Enter did not start"

    step(run, "Enter starts", enter)
    for number, w in enumerate(plan["route"], start=1):
        name = f"{number:02d}-{w['label']}.png"
        step(run, f"waypoint {w['label']}", lambda w=w, name=name: (run.pose(w["x"], w["z"], w["yaw"], w.get("pitch", 0)), run.shot(name))[1] and name)

    spawn = plan["spawn"]
    shots = {}

    def walk():
        run.pose(spawn["x"], spawn["z"], spawn["yaw"])
        shots["spawn"] = before = run.shot()
        run.page.keyboard.down("KeyW")
        run.page.wait_for_timeout(1200)
        run.page.keyboard.up("KeyW")
        moved = diff(before, run.shot())
        assert moved > CHANGED, f"holding W changed {moved:.1%} of the view"
        return f"{moved:.0%} of the view changed"

    def look():
        before = run.shot()
        run.page.mouse.move(640, 300)
        run.page.mouse.down()
        run.page.mouse.move(900, 330, steps=12)
        run.page.mouse.up()
        turned = diff(before, run.shot())
        assert turned > CHANGED, f"dragging changed {turned:.1%} of the view"
        return f"{turned:.0%} of the view changed, without pointer lock"

    step(run, "holding W walks", walk)
    step(run, "dragging the view turns it", look)

    for item in plan["interactions"]:
        s = item["stance"]
        base = f"{len(plan['route']) + 1:02d}-{item['id']}"

        def use(item=item, s=s, base=base):
            run.pose(s["x"], s["z"], s["yaw"], s.get("pitch", 0))
            run.settle()
            prompt = run.text("#prompt")
            assert prompt == item["prompt"]["off"], f"prompt was {prompt!r}, expected {item['prompt']['off']!r}"
            before = run.bare()
            run.shot(f"{base}-before.png")
            run.page.keyboard.press("KeyE")
            said = run.text("#said")
            assert said == item["said"]["on"], f"after E the text line said {said!r}, expected {item['said']['on']!r}"
            run.page.wait_for_timeout(2500)
            run.shot(f"{base}-after.png")
            changed = diff(before, run.bare())
            assert changed > CHANGED, f"using it changed {changed:.1%} of the view, not counting the prompt and text line"
            run.page.keyboard.press("KeyE")
            said = run.text("#said")
            assert said == item["said"]["off"], f"undoing it said {said!r}, expected {item['said']['off']!r}"
            return f"{changed:.0%} of the view changed; {base}-before.png, {base}-after.png"

        def refused(item=item, s=s):
            run.pose(s["x"], s["z"], s["yaw"] + 3.14159, 0)
            run.settle()
            prompt = run.text("#prompt")
            assert prompt == "", f"facing away still prompts {prompt!r}"

        step(run, f"use {item['id']} from its stance, and undo it", use)
        step(run, f"{item['id']} is refused facing away", refused)

    def pause():
        run.page.keyboard.press("Escape")
        run.settle()
        assert run.menu() == "pause", f"after Esc the menu is {run.menu()}"
        run.shot("90-paused.png")
        run.page.keyboard.press("Enter")
        run.settle()
        assert run.menu() == "hidden", "Enter did not resume"

    def restart():
        run.page.keyboard.press("KeyP")
        run.settle()
        assert run.menu() == "pause", f"after P the menu is {run.menu()}"
        run.frame.click("#restart")
        run.settle()
        assert run.menu() == "hidden", "Restart did not return to the walk"
        off = diff(shots["spawn"], run.shot())
        assert off < SAME, f"after Restart {off:.1%} of the view differs from the spawn's"
        return f"{off:.1%} of the view differs from the spawn's"

    step(run, "Esc pauses, Enter resumes", pause)
    step(run, "Restart returns to the spawn", restart)
    run.context.close()
    return run.problems


def portrait(browser, html: str, plan: dict, out: Path, report: list, diff) -> list:
    report.append("portrait 390x844, touch")
    run = Run(browser, html, out, report, viewport={"width": 390, "height": 844}, device_scale_factor=1, has_touch=True, is_mobile=True)
    shots = {}

    def opening():
        wide = run.frame.evaluate("() => innerWidth")
        assert wide == 390, f"the page is laid out {wide} px wide, not the phone's 390"
        run.shot("91-portrait-opening.png")
        return "91-portrait-opening.png"

    def enter():
        run.frame.tap("#go")
        run.settle()
        assert run.menu() == "hidden", "tapping Enter did not start"
        shots["spawn"] = run.shot("92-portrait-spawn.png")

    def walk():
        cdp = run.context.new_cdp_session(run.page)

        def touch(kind: str, y: int) -> None:
            points = [] if kind == "touchEnd" else [{"x": 90, "y": y, "id": 1}]
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})

        touch("touchStart", 700)
        for y in range(690, 630, -10):
            touch("touchMove", y)
        for _ in range(12):
            run.page.wait_for_timeout(100)
            touch("touchMove", 630)
        touch("touchEnd", 630)
        moved = diff(shots["spawn"], run.shot("93-portrait-walked.png"))
        assert moved > CHANGED, f"the stick changed {moved:.1%} of the view"
        return f"{moved:.0%} of the view changed"

    def pause():
        run.frame.tap("#pause")
        run.settle()
        assert run.menu() == "pause", f"after the pause button the menu is {run.menu()}"
        run.shot("94-portrait-paused.png")

    def restart():
        run.frame.tap("#restart")
        run.settle()
        assert run.menu() == "hidden", "Restart did not return to the walk"
        off = diff(shots["spawn"], run.shot())
        assert off < SAME, f"after Restart {off:.1%} of the view differs from the spawn's"
        return f"{off:.1%} of the view differs from the spawn's"

    step(run, "opening", opening)
    step(run, "tapping Enter starts", enter)
    step(run, "the stick walks", walk)
    step(run, "the pause button pauses", pause)
    step(run, "Restart returns to the spawn", restart)
    run.context.close()
    return run.problems


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: python3 worlds/NAME/check.py worlds/NAME/dist/index.html previews/NAME", file=sys.stderr)
        return 2
    html_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    started = time.monotonic()
    html = html_path.read_text()
    plan = read_plan(html_path)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    report = [f"check {html_path}: {len(html.encode())} bytes"]
    problems = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=FLAGS)
        helper = browser.new_page()

        def diff(a: bytes, b: bytes) -> float:
            return helper.evaluate(DIFF, [base64.b64encode(a).decode(), base64.b64encode(b).decode()])

        for one in (landscape, portrait):
            try:
                problems += one(browser, html, plan, out, report, diff)
            except Exception as e:
                problems.append(str(e).splitlines()[0])
                report.append(f"  FAIL  {str(e).splitlines()[0]}")
        browser.close()
    shots = len(list(out.glob("*.png")))
    report.append(f"{shots} screenshots in {out}/ in {time.monotonic() - started:.0f} s")
    report.append(f"check FAILED: {len(problems)} problem{'' if len(problems) == 1 else 's'}" if problems else "check ok")
    print("\n".join(report))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
```
