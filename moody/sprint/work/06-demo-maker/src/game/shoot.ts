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
 * gamepad: pressed for the jumps, and while the coins are collected steered toward one place after
 * another from the game's own `state` answers. The film is cut together in the recording itself: it
 * opens on the neon night with the player under the big coin and jumping short of it, goes back to the
 * plain world, and ends under the coin again with the higher jump, the player placed there by a script. The page's
 * styles move the score inside the safe area, enlarge it, and hide the controls' hint.
 * @module
 */
import { mkdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { join } from 'node:path';
import { BEATS, BIG, LANDS } from '../ads/v42.beats.ts';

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
/** The coin script with the first `had` small coins already collected, so a change keeps the score. */
const coinScript = (had: number): string => `
const places = ${JSON.stringify(COINS)};
const total = places.length + 1;
let score = ${had};
places.slice(${had}).forEach((at, i) => game.add({ id: 'coin-' + (i + ${had} + 1), shape: 'torus', at, size: [0.8, 0.8, 0.18],
  color: '#ffc83d', glow: 0.5, metal: 0.6, rough: 0.3, spin: 160, bob: 0.15, solid: false }));
game.add({ id: 'coin-big', shape: 'torus', at: [2.2, 5.4, 17.4], size: [1.7, 1.7, 0.35],
  color: '#ffd54a', glow: 1.6, metal: 0.6, rough: 0.25, spin: 90, bob: 0.2, solid: false });
game.hud('Coins ' + score + ' / ' + total);
game.onTouch((thing) => {
  if (!thing.id.startsWith('coin-')) return;
  thing.remove();
  score += 1;
  game.hud(score === total ? 'All ' + total + ' coins!' : 'Coins ' + score + ' / ' + total);
});
`;

/** Where the player heads while the coins are collected, in order: `x`, `z`, and how hard the stick is pushed. */
const LEGS: [number, number, number][] = [
  [-1.6, 2.6, 0.8], [-0.4, 4, 0.65], [1.4, 4.4, 0.65], [2.2, 6, 0.65], [0.8, 7.4, 0.65], [-0.4, 9, 0.65], [-0.6, 12, 0.7], [-1.2, 15.6, 0.7],
];

const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 540, height: 540 }, deviceScaleFactor: Number(process.env.DSF ?? 2) });
await page.clock.install({ time: 0 });
// Installed alone, the clock keeps running through each slow screenshot and the game races; paused, only runFor moves it.
await page.clock.pauseAt(1000);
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
/** Stands the player on the block under the big coin. */
const underScript = `game.player.place(2.2, 1.8, 17.4);`;
const camera = { cameraDistance: 8.5, cameraHeight: 2.2 };
const high = { ...camera, jumpHeight: 3.6, gravity: 18 };
const coinsAt = BEATS.coins.sent + LANDS;
const nightAt = BEATS.night.sent + LANDS;
const jumpAt = BEATS.jump.sent + LANDS;
/** How long the film stays on its opening, the jump that falls short, in seconds. */
const OPENING = 2.4;
/** The frames at which the jump button goes down, each held long enough to rise the whole way. */
const JUMPS = [4, 40, ...[BIG, BIG + 1.45].map((at) => Math.round(at * 30))];
const HELD = 22;

// The opening stands before the first frame, so the camera is already at the player.
await apply(night, camera, [{ name: 'coins', code: coinScript(COINS.length) }, { name: 'lamp', code: lampScript }, { name: 'under', code: underScript }]);
await page.clock.runFor(2000);

let leg = 0;
let shown = 0;
let had = 0;
const frames = Math.round(Number(seconds) * 30);
for (let n = 0; n < frames; n += 1) {
  const t = n / 30;
  const stage = t < OPENING ? 0 : t < coinsAt ? 1 : t < nightAt ? 2 : t < jumpAt ? 3 : 4;
  if (stage !== shown) {
    shown = stage;
    const lamp = { name: 'lamp', code: lampScript };
    const under = { name: 'under', code: underScript };
    if (stage === 1) {
      await apply(null, camera, [{ name: 'start', code: 'game.player.place(0, 0, 0);' }]);
    } else if (stage === 2) {
      await apply(null, camera, [{ name: 'coins', code: coinScript(0) }]);
    } else if (stage === 3) {
      await apply(night, camera, [{ name: 'coins', code: coinScript(had) }, lamp]);
    } else {
      await apply(night, high, [{ name: 'coins', code: coinScript(COINS.length) }, lamp, under]);
    }
  }
  await page.evaluate(() => window.postMessage({ moodyGame: 'state', id: 'at' }, '*'));
  await page.clock.runFor(n % 3 === 2 ? 34 : 33);
  const state: { position: [number, number, number] } | undefined = await page.evaluate(() => {
    const { seen } = window as unknown as { seen: { moodyGame?: string; state?: never }[] };
    const answer = seen.filter((m) => m.moodyGame === 'state').pop();
    seen.length = 0;
    return (answer as { state?: never } | undefined)?.state ?? (answer as never);
  });
  let stick: [number, number] = [0, 0];
  if (state !== undefined && (stage === 2 || stage === 3)) {
    const [x, y, z] = state.position;
    const next = LEGS[leg];
    if (next !== undefined) {
      const far = Math.hypot(next[0] - x, next[1] - z);
      // The camera looks along +z, so the stick's right is -x and its up, a negative axis, is +z.
      stick = [(-(next[0] - x) / far) * next[2], (-(next[1] - z) / far) * next[2]];
      if (far < 0.45) {
        leg += 1;
        had = Math.min(COINS.length, Math.max(had, leg));
      }
    }
    if (n % 15 === 0) console.log(t.toFixed(1), x.toFixed(1), y.toFixed(1), z.toFixed(1), 'leg', leg);
  }
  // The stones are a step up, hopped onto on the way; a press counts on its way down.
  const hop = stage === 1 ? n % 30 < 14 : stage === 2 || stage === 3 ? leg >= 6 && n % 24 < 14 : JUMPS.some((from) => n >= from && n < from + HELD);
  await page.evaluate(
    ([ax, ay, pressed]: [number, number, boolean]) => {
      const { pad } = window as unknown as { pad: { axes: number[]; buttons: { pressed: boolean }[] } };
      pad.axes[0] = ax;
      pad.axes[1] = ay;
      const button = pad.buttons[0];
      if (button !== undefined) button.pressed = pressed;
    },
    [stick[0], stick[1], hop] as [number, number, boolean],
  );
  await page.screenshot({ path: join(folder, `f${String(n).padStart(4, '0')}.png`) });
}
await browser.close();
