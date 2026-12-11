/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The catalog's thumbnail renderer and load check: three's `GLTFLoader` in headless Chromium.
 *
 * `ingest.py` runs it with Node, which strips the types, as
 * `node render.ts <jobs.json> <three folder>`. The jobs file holds a mode and a
 * list of items, each a staged GLB and, to render, the PNG to write. Every model
 * is loaded by `GLTFLoader` with no Draco, meshopt, or KTX2 decoder attached, so
 * a model that would need one fails here as it would in the game frame. One
 * result line of JSON per item goes to standard output: the item's index, and
 * either its mesh and triangle counts or the loader's error.
 *
 * The page is served from a name that never resolves (`catalog.invalid`), every
 * request answered by `page.route`: three's modules from the three folder given,
 * each GLB from its job's path, and nothing else. A render frames every model
 * the same way, so the shelf reads as one set: an orthographic camera looking
 * down 30 degrees from the front-right diagonal, the model's box filling 88% of
 * the larger side, a soft room environment with a hemisphere fill and one
 * gentle key light, on a transparent background.
 *
 * @module
 */

import { createRequire } from "node:module";
import { readFileSync, writeFileSync } from "node:fs";
import { join, normalize } from "node:path";

/** One model to load, and the PNG its render is written to when rendering. */
interface Job {
  glb: string;
  png?: string;
}

/** The jobs file `ingest.py` writes. */
interface Jobs {
  mode: "render" | "load";
  size: number;
  items: Job[];
}

/** What the page reports for one model. */
interface Outcome {
  ok: boolean;
  error?: string;
  png?: string;
  meshes?: number;
  triangles?: number;
}

/** The part of a Playwright route this script answers with. */
interface Route {
  request(): { url(): string };
  fulfill(response: { status: number; contentType?: string; body?: Buffer | string }): Promise<void>;
}

/** The part of a Playwright page this script drives. */
interface Page {
  route(pattern: string, handler: (route: Route) => Promise<void>): Promise<void>;
  goto(url: string): Promise<unknown>;
  waitForFunction(expression: string): Promise<unknown>;
  evaluate(expression: string): Promise<Outcome>;
}

/** The part of Playwright's Chromium launcher this script uses. */
interface Chromium {
  launch(options: { args: string[] }): Promise<{ newPage(): Promise<Page>; close(): Promise<void> }>;
}

const ORIGIN = "http://catalog.invalid";

const TYPES: Record<string, string> = { ".js": "text/javascript", ".html": "text/html", ".glb": "model/gltf-binary" };

/**
 * Playwright's Chromium launcher, from the copy installed for Node on this machine.
 *
 * Playwright is installed globally rather than in the repository, so it is
 * reached through `require` and `NODE_PATH`; its types are not installed, so
 * nothing can check the module's shape, and this is the one place that says
 * it is the launcher `Chromium` describes.
 */
function chromium(): Chromium {
  const load = createRequire(import.meta.url);
  const playwright: { chromium: Chromium } = load("playwright");
  return playwright.chromium;
}

/**
 * The page's module script: three set up once, and `renderModel` and `loadModel` on `window`.
 *
 * @param size - The square render's side in pixels.
 * @returns The script's source, which runs in the page and not in Node.
 */
function pageScript(size: number): string {
  return `
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(${size}, ${size});
renderer.setClearColor(0x000000, 0);
renderer.toneMapping = THREE.NeutralToneMapping;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.7;
scene.add(new THREE.HemisphereLight(0xffffff, 0x9098a0, 1.1));
const key = new THREE.DirectionalLight(0xffffff, 1.4);
key.position.set(2, 6, 4);
scene.add(key);

const azimuth = THREE.MathUtils.degToRad(45);
const elevation = THREE.MathUtils.degToRad(30);
const view = new THREE.Vector3(Math.sin(azimuth) * Math.cos(elevation), Math.sin(elevation), Math.cos(azimuth) * Math.cos(elevation));
const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 100);

function counts(root) {
  let meshes = 0, triangles = 0;
  root.traverse((node) => {
    if (!node.isMesh) return;
    meshes += 1;
    const g = node.geometry;
    triangles += Math.floor((g.index ? g.index.count : g.attributes.position.count) / 3);
  });
  return { meshes, triangles };
}

function dispose(root) {
  root.traverse((node) => {
    if (!node.isMesh) return;
    node.geometry.dispose();
    for (const material of [].concat(node.material)) {
      for (const value of Object.values(material)) if (value && value.isTexture) value.dispose();
      material.dispose();
    }
  });
}

async function parse(url) {
  const data = await (await fetch(url)).arrayBuffer();
  return (await new GLTFLoader().parseAsync(data, "")).scene;
}

window.loadModel = async (url) => {
  try {
    const root = await parse(url);
    const result = counts(root);
    dispose(root);
    return { ok: result.meshes > 0, error: result.meshes > 0 ? undefined : "no mesh", ...result };
  } catch (error) {
    return { ok: false, error: String(error && error.message || error) };
  }
};

window.renderModel = async (url) => {
  let root;
  try {
    root = await parse(url);
    scene.add(root);
    root.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(root, true);
    const center = box.getCenter(new THREE.Vector3());
    const radius = Math.max(box.getSize(new THREE.Vector3()).length() / 2, 1e-4);
    camera.position.copy(center).addScaledVector(view, radius * 4);
    camera.up.set(0, 1, 0);
    camera.lookAt(center);
    camera.updateMatrixWorld(true);
    const inverse = camera.matrixWorldInverse;
    const low = new THREE.Vector2(Infinity, Infinity), high = new THREE.Vector2(-Infinity, -Infinity);
    for (let i = 0; i < 8; i++) {
      const corner = new THREE.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z);
      corner.applyMatrix4(inverse);
      low.min(new THREE.Vector2(corner.x, corner.y));
      high.max(new THREE.Vector2(corner.x, corner.y));
    }
    const half = Math.max(high.x - low.x, high.y - low.y, 1e-4) / 2 / 0.88;
    const mid = low.clone().add(high).multiplyScalar(0.5);
    camera.left = mid.x - half; camera.right = mid.x + half;
    camera.bottom = mid.y - half; camera.top = mid.y + half;
    camera.near = radius * 0.5; camera.far = radius * 8;
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
    return { ok: true, png: renderer.domElement.toDataURL("image/png"), ...counts(root) };
  } catch (error) {
    return { ok: false, error: String(error && error.message || error) };
  } finally {
    if (root) { scene.remove(root); dispose(root); }
  }
};
window.catalogReady = true;
`;
}

/**
 * The page's HTML: an import map for three and the module script.
 *
 * @param size - The square render's side in pixels.
 * @returns The document's source.
 */
function pageHtml(size: number): string {
  const imports = { three: `${ORIGIN}/three/build/three.module.js`, "three/addons/": `${ORIGIN}/three/examples/jsm/` };
  return `<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0;background:transparent}</style>
<script type="importmap">${JSON.stringify({ imports })}</script></head>
<body><script type="module">${pageScript(size)}</script></body></html>`;
}

/**
 * Answer one request of the page: the page, a file of three, a job's GLB, or a 404.
 *
 * @param route - The intercepted request.
 * @param three - The three package's folder.
 * @param jobs - The jobs, whose GLBs are served as `/glb/<index>`.
 * @param html - The page's source.
 */
async function answer(route: Route, three: string, jobs: Jobs, html: string): Promise<void> {
  const path = new URL(route.request().url()).pathname;
  if (path === "/") {
    await route.fulfill({ status: 200, contentType: TYPES[".html"], body: html });
    return;
  }
  const glb = /^\/glb\/(\d+)$/.exec(path);
  const item = glb ? jobs.items[Number(glb[1])] : undefined;
  if (item) {
    await route.fulfill({ status: 200, contentType: TYPES[".glb"], body: readFileSync(item.glb) });
    return;
  }
  if (path.startsWith("/three/")) {
    const file = normalize(join(three, path.slice("/three/".length)));
    if (file.startsWith(normalize(three) + "/") && file.endsWith(".js")) {
      await route.fulfill({ status: 200, contentType: TYPES[".js"], body: readFileSync(file) });
      return;
    }
  }
  await route.fulfill({ status: 404, body: "" });
}

/** Load or render every job in order and print one result line for each. */
async function main(): Promise<void> {
  const [jobsPath, three] = process.argv.slice(2);
  const parsed: unknown = JSON.parse(readFileSync(jobsPath, "utf-8"));
  const jobs = asJobs(parsed);
  const browser = await chromium().launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  try {
    const page = await browser.newPage();
    const html = pageHtml(jobs.size);
    await page.route("**/*", (route) => answer(route, three, jobs, html));
    await page.goto(`${ORIGIN}/`);
    await page.waitForFunction("window.catalogReady === true");
    for (const [index, item] of jobs.items.entries()) {
      const call = jobs.mode === "render" ? "renderModel" : "loadModel";
      const outcome = await page.evaluate(`window.${call}(${JSON.stringify(`${ORIGIN}/glb/${index}`)})`);
      if (outcome.ok && outcome.png && item.png) {
        writeFileSync(item.png, Buffer.from(outcome.png.slice(outcome.png.indexOf(",") + 1), "base64"));
      }
      const { png: _png, ...reported } = outcome;
      process.stdout.write(`${JSON.stringify({ index, ...reported })}\n`);
    }
  } finally {
    await browser.close();
  }
}

/**
 * The jobs file checked into the shape `ingest.py` writes.
 *
 * @param value - The parsed JSON.
 * @returns The jobs.
 * @throws Error when a field is missing or of the wrong kind.
 */
function asJobs(value: unknown): Jobs {
  if (typeof value !== "object" || value === null) throw new Error("jobs: not an object");
  const mode: unknown = Reflect.get(value, "mode");
  const size: unknown = Reflect.get(value, "size");
  const items: unknown = Reflect.get(value, "items");
  if ((mode !== "render" && mode !== "load") || typeof size !== "number" || !Array.isArray(items)) {
    throw new Error("jobs: mode, size, or items missing");
  }
  const checked: Job[] = items.map((item: unknown) => {
    if (typeof item !== "object" || item === null) throw new Error("jobs: an item is not an object");
    const glb: unknown = Reflect.get(item, "glb");
    const png: unknown = Reflect.get(item, "png");
    if (typeof glb !== "string" || (png !== undefined && typeof png !== "string")) throw new Error("jobs: an item lacks its glb");
    return png === undefined ? { glb } : { glb, png };
  });
  return { mode, size, items: checked };
}

await main();
