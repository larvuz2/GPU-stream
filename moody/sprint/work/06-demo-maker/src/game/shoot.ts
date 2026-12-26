/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Records V42's film: the studio's own game program (`build.ts`) played frame by frame on a stopped
 * clock. `node shoot.ts <program.js> <frames folder> <seconds>`, with `NODE_PATH` on the global
 * Playwright.
 *
 * The page is the program alone, sent the same `apply` messages the studio sends: a coin script
 * written to `moody/skills/games/references/game-scripts.md`, the neon night the demo studio's agent
 * restyles a game to (`studio/demoOpenings.ts`), and a `jumpHeight` knob. A lamp script lights the figure at night. The player is a stand-in
 * gamepad steered toward one place after another from the game's own `state` answers. The page's
 * styles move the score inside the safe area, enlarge it, and hide the controls' hint.
 * @module
 */
import { mkdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { BEATS, LANDS } from '../ads/v42.beats.ts';

const { chromium } = createRequire(import.meta.url)('playwright');
const [program = '', folder = '', seconds = '19'] = process.argv.slice(2);
mkdirSync(folder, { recursive: true });

const game: { world: { base: Record<string, unknown>[] } } = JSON.parse(
  readFileSync(new URL('../../../../../game.json', import.meta.url), 'utf8'),
);
const night = {
  look: {
    sky: '#07061a', horizon: '#24124a', fog: 70, sun: '#8f7dff', sunStrength: 0.7, ambient: '#4a3a8a',
    ambientGround: '#3a2060', ambientStrength: 1.5, floor: '#15131f', grid: '#ff3fb4', gridStrength: 2.5, glow: true,
  },
  things: [
    // The pieces on the way up glow, so the path reads in the dark.
    ...game.world.base.map((thing) => {
      const lit = { 'stone-1': '#ff3fb4', 'stone-2': '#7a5cff', 'stone-3': '#2fd8ff', 'stone-4': '#ff3fb4' }[String(thing.id)];
      return lit === undefined ? { ...thing, color: '#3a3468' } : { ...thing, color: lit, glow: 0.45 };
    }),
    { id: 'disco-ball', shape: 'sphere', at: [-1.5, 3.4, 21], size: [2.2, 2.2, 2.2], color: '#e8e8f4', glow: 0.3, metal: 1, rough: 0.15, facets: true, spin: 90, solid: false, light: 6, range: 14 },
    { id: 'neon-pink', shape: 'box', at: [-4.2, 0, 17], size: [0.25, 5, 0.25], color: '#ff3fb4', glow: 3, solid: false },
    { id: 'neon-cyan', shape: 'box', at: [7.5, 0, 22], size: [0.25, 5, 0.25], color: '#3ff2ff', glow: 3, solid: false },
  ],
};

/** Where the coins stand: a path around the start, then up the stepping stones. */
const COINS: [number, number, number][] = [
  [-1.6, 0.3, 2.6], [-0.4, 0.3, 4], [1.4, 0.3, 4.4], [2.2, 0.3, 6], [0.8, 0.3, 7.4],
  [-0.4, 0.3, 9], [-0.6, 0.9, 12], [-1.2, 1.5, 15.6],
];
const coinScript = `
const places = ${JSON.stringify(COINS)};
const total = places.length + 1;
let score = 0;
places.forEach((at, i) => game.add({ id: 'coin-' + (i + 1), shape: 'torus', at, size: [0.8, 0.8, 0.18],
  color: '#ffc83d', glow: 0.5, metal: 0.6, rough: 0.3, spin: 160, bob: 0.15, solid: false }));
game.add({ id: 'coin-star', shape: 'torus', at: [2.2, 5.4, 17.4], size: [1.7, 1.7, 0.35],
  color: '#ffd54a', glow: 1.6, metal: 0.6, rough: 0.25, spin: 90, bob: 0.2, solid: false });
game.hud('Coins 0 / ' + total);
game.onTouch((thing) => {
  if (!thing.id.startsWith('coin-')) return;
  thing.remove();
  score += 1;
  game.hud(score === total ? 'All ' + total + ' coins!' : 'Coins ' + score + ' / ' + total);
});
`;

/** Where to head, in order: `x`, `z`, how hard the stick is pushed, and whether to jump on the way. */
interface Leg {
  at: [number, number];
  push: number;
  jump?: boolean;
  /** Not set off for before this second. */
  after?: number;
}
const LEGS: Leg[] = [
  { at: [2.2, 1.4], push: 0.75 },
  { at: [-1.6, 2.6], push: 0.75 },
  { at: [-0.4, 4], push: 0.36, after: BEATS.coins.sent + LANDS },
  { at: [1.4, 4.4], push: 0.34 },
  { at: [2.2, 6], push: 0.34 },
  { at: [0.8, 7.4], push: 0.36 },
  { at: [-0.4, 9], push: 0.4 },
  { at: [-0.6, 12], push: 0.55, jump: true, after: BEATS.night.sent + LANDS },
  { at: [-1.2, 15.6], push: 0.55, jump: true },
  { at: [2.2, 17.4], push: 0.55, jump: true },
];

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 540, height: 540 }, deviceScaleFactor: Number(process.env.DSF ?? 2) });
await page.clock.install({ time: 0 });
await page.addInitScript(() => {
  const pad = { connected: true, axes: [0, 0, 0, 0], buttons: [{ pressed: false }, { pressed: false }, { pressed: false }] };
  const seen: unknown[] = [];
  Object.assign(window, { pad, seen });
  navigator.getGamepads = () => [pad as unknown as Gamepad];
  window.addEventListener('message', (event) => seen.push(event.data));
});
await page.route('http://game.local/', (route: { fulfill: (answer: object) => Promise<void> }) =>
  route.fulfill({ contentType: 'text/html', body: '<!doctype html><meta charset="utf-8"><body></body>' }),
);
await page.goto('http://game.local/');
await page.addScriptTag({ content: readFileSync(program, 'utf8') });
await page.addStyleTag({ content: '.hud { top: 132px !important; right: 74px !important; font-size: 24px !important; } .hint { display: none !important; }' });
await page.clock.runFor(200);

let rev = 0;
/** Sends the game as a whole, as the studio does. */
async function apply(world: unknown, tuning: Record<string, number>, scripts: { name: string; code: string }[]): Promise<void> {
  rev += 1;
  const message = { moodyGame: 'apply', rev, character: null, tuning, world, scripts, files: [] };
  await page.evaluate((sent: object) => window.postMessage(sent, '*'), message);
}

// The game reads a gamepad only once the browser has said one is there.
await page.evaluate(() => window.dispatchEvent(new Event('gamepadconnected')));
await apply(null, { cameraDistance: 7.5, cameraHeight: 2.4 }, []);
await page.clock.runFor(500);

// A light that goes with the player at night, so the figure still reads.
const lampScript = `
const lamp = game.add({ id: 'lamp', shape: 'light', at: [0, 2, 0], light: 2, range: 5, color: '#fff2e0' });
game.onFrame(() => {
  const [x, y, z] = game.player.at;
  lamp.at = [x, y + 2, z - 1.4];
});
`;
const coins = [{ name: 'coins', code: coinScript }];
let leg = 0;
let shown = 0;
const frames = Math.round(Number(seconds) * 30);
for (let n = 0; n < frames; n += 1) {
  const t = n / 30;
  const stage = t >= BEATS.jump.sent + LANDS ? 3 : t >= BEATS.night.sent + LANDS ? 2 : t >= BEATS.coins.sent + LANDS ? 1 : 0;
  if (stage !== shown) {
    shown = stage;
    const camera = { cameraDistance: 7.5, cameraHeight: 2.4 };
    await apply(stage >= 2 ? night : null, stage === 3 ? { ...camera, jumpHeight: 3.6, gravity: 18 } : camera, stage >= 2 ? [...coins, { name: 'lamp', code: lampScript }] : coins);
  }
  await page.evaluate(() => window.postMessage({ moodyGame: 'state', id: 'at' }, '*'));
  await page.clock.runFor(n % 3 === 2 ? 34 : 33);
  const state: { position: [number, number, number]; grounded: boolean; problems?: unknown[] } | undefined =
    await page.evaluate(() => {
      const { seen } = window as unknown as { seen: { moodyGame?: string; state?: never }[] };
      const answer = seen.filter((m) => m.moodyGame === 'state').pop();
      seen.length = 0;
      return (answer as { state?: never } | undefined)?.state ?? (answer as never);
    });
  if (n % 15 === 0 && state === undefined) console.log("no state at", t);
  if (state !== undefined) {
    const [x, y, z] = state.position;
    let next = LEGS[leg];
    if (next !== undefined && Math.hypot(next.at[0] - x, next.at[1] - z) < 0.45 && state.grounded) {
      leg += 1;
      next = LEGS[leg];
    }
    const go = next !== undefined && t >= (next.after ?? 0);
    const dx = go && next !== undefined ? next.at[0] - x : 0;
    const dz = go && next !== undefined ? next.at[1] - z : 0;
    const far = Math.hypot(dx, dz);
    const push = go && next !== undefined ? next.push * Math.min(1, far / 0.8 + 0.35) : 0;
    // A press counts on its way down, so the button is let go between tries.
    // Under the star, the player keeps jumping for it: short of it first, then over it.
    // Two hops open the film.
    const jump =
      t < 1.6 ? n % 24 >= 3 && n % 24 < 15
      : next === undefined ? n % 36 < 24
      : go && next.jump === true && far < 3 && far > 0.7 && n % 12 < 8;
    // The camera looks along +z, so the stick's right is -x and its up, a negative axis, is +z.
    await page.evaluate(
      ([ax, ay, hop]: [number, number, boolean]) => {
        const { pad } = window as unknown as { pad: { axes: number[]; buttons: { pressed: boolean }[] } };
        pad.axes[0] = ax;
        pad.axes[1] = ay;
        const button = pad.buttons[0];
        if (button !== undefined) button.pressed = hop;
      },
      [far > 0 ? (-dx / far) * push : 0, far > 0 ? (-dz / far) * push : 0, jump] as [number, number, boolean],
    );
    if (n % 15 === 0) console.log(t.toFixed(1), x.toFixed(1), y.toFixed(1), z.toFixed(1), 'leg', leg);
  }
  await page.screenshot({ path: join(folder, `f${String(n).padStart(4, '0')}.png`) });
}
await browser.close();
