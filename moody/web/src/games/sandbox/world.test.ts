/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the world as data and of the simulation in it, which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: the base world read from
 * `moody/game.json` is the playground every game has always started in (its columns, block for
 * block); a floating platform is walked under, bumps a rising head, and holds up a player who
 * lands on it; a world changed under the player keeps its place, lifts it out of a solid that
 * appeared there, and lets it fall where its ground went; and a manifest's world is read
 * leniently, each refusal named. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/games/sandbox/world.test.ts --file /tmp/world-test.mjs --platform node
 * node /tmp/world-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import type { GameProblem } from '../bridge';
import { Simulation, STEP } from './sim';
import { BASE_WORLD, changedFields, readThing, readWorld, solidWorld, undrawnFields, type Thing } from './things';
import { DEFAULTS } from './tuning';
import type { Column, World } from './world';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check; it throws where the behavior does not hold.
 */
function check(name: string, body: () => void): void {
  body();
  passed.push(name);
}

/**
 * Fails a check unless a condition holds.
 *
 * @param condition The condition.
 * @param message What went wrong.
 */
function expect(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

/**
 * Advances a simulation.
 *
 * @param sim The simulation.
 * @param seconds How long.
 */
function run(sim: Simulation, seconds: number): void {
  for (let i = 0; i < Math.round(seconds / STEP); i += 1) {
    sim.step();
  }
}

/**
 * The base world with things added.
 *
 * @param extra The things to add.
 * @returns The simulation's world.
 */
function withThings(extra: Record<string, unknown>[]): World {
  const read = readWorld({ look: {}, things: [...readWorld(null).things.map((thing) => ({ ...thing })), ...extra] });
  return solidWorld(read.look, read.things);
}

check('the base world is the playground, column for column', () => {
  const steps = [0, 1, 2, 3, 4].map((i) => [-8, -5, 4 + i * 0.6, 4 + (i + 1) * 0.6, (i + 1) * 0.25]);
  const blocks = [
    ...steps,
    [-8, -5, 7, 10, 1.25],
    [4, 7.5, 10, 13.5, 1.5],
    [-1.6, 0.4, 11, 13, 0.6],
    [-2.2, -0.2, 14.6, 16.6, 1.2],
    [1.2, 3.2, 16.4, 18.4, 1.8],
    [4.6, 7, 16.8, 19.2, 2.4],
    [-14, -13.4, -8, 12, 2.4],
    [-14, -8, 12, 12.6, 2.4],
    [10, 11.6, -3, -1.4, 0.5],
    [11.2, 13.2, -0.6, 1.4, 0.9],
    [9, 10, 5, 6, 3],
    [-6, -3.6, -9, -6.6, 0.7],
  ];
  const columns = BASE_WORLD.columns;
  expect(columns.length === blocks.length + 1, `${columns.length} columns`);
  const near = (a: number, b: number): boolean => Math.abs(a - b) < 1e-12;
  blocks.forEach(([x0 = 0, x1 = 0, z0 = 0, z1 = 0, top = 0], i) => {
    const c: Column | undefined = columns[i];
    expect(
      c !== undefined && near(c.x0, x0) && near(c.x1, x1) && near(c.z0, z0) && near(c.z1, z1) && near(c.top, top) && c.bottom === 0 && c.standing && c.rises === null,
      `column ${i} is ${JSON.stringify(c)}`,
    );
  });
  const ramp = columns[blocks.length];
  expect(ramp?.rises === '+z' && ramp.x0 === 4 && ramp.x1 === 7.5 && ramp.z0 === 4 && ramp.z1 === 10 && ramp.top === 1.5, 'the ramp');
  const floor = BASE_WORLD.floor;
  expect(floor !== null && floor.x0 === -24 && floor.x1 === 24 && floor.z0 === -24 && floor.z1 === 24, 'the floor');
  expect(BASE_WORLD.spawn[0] === 0 && BASE_WORLD.spawn[1] === 0 && BASE_WORLD.killHeight === -12, 'the spawn and the fall');
});

check('every thing field the table names is one the program draws from', () => {
  expect(undrawnFields().length === 0, `undrawn: ${undrawnFields().join(', ')}`);
});

check('a floating platform is walked under, bumps a rising head, and holds up a player landing on it', () => {
  const world = withThings([{ id: 'platform', shape: 'box', at: [0, 2, 5], size: [3, 0.3, 3] }]);
  const sim = new Simulation(world, DEFAULTS);
  sim.setMove(0, 1);
  run(sim, 1.5);
  expect(sim.z > 6.5 && sim.y === 0, `walking under it ended at z ${sim.z}, y ${sim.y}`);
  sim.setMove(0, 0);
  sim.place(0, 0, 5);
  run(sim, 0.2);
  sim.pressJump();
  let highest = 0;
  for (let i = 0; i < 60; i += 1) {
    sim.step();
    highest = Math.max(highest, sim.y);
  }
  expect(Math.abs(highest - (2 - DEFAULTS.height)) < 1e-9, `the head rose to ${highest + DEFAULTS.height}`);
  sim.place(0.5, 4, 5);
  run(sim, 1.5);
  expect(Math.abs(sim.y - 2.3) < 1e-9 && sim.grounded, `landed at ${sim.y}`);
  sim.setMove(0, -1);
  run(sim, 1.5);
  expect(sim.y === 0 && sim.grounded, `walking off it ended at y ${sim.y}`);
});

check('a floating block at the body\'s height is a wall', () => {
  const world = withThings([{ id: 'beam', shape: 'box', at: [0, 1, 4], size: [4, 0.4, 1] }]);
  const sim = new Simulation(world, DEFAULTS);
  sim.setMove(0, 1);
  run(sim, 1.5);
  expect(sim.z < 3.5 && sim.z > 3, `stopped at z ${sim.z}`);
});

check('a world changed under the player keeps its place, lifts it out of a new solid, and drops it where its ground went', () => {
  const sim = new Simulation(BASE_WORLD, DEFAULTS);
  sim.place(-6.5, 1.25, 8.5);
  run(sim, 0.5);
  expect(sim.y === 1.25 && sim.grounded, `on the deck at ${sim.y}`);
  const read = readWorld(null);
  const without = read.things.filter((thing) => thing.id !== 'stairs-deck');
  sim.setWorld(solidWorld(read.look, without));
  expect(sim.x === -6.5 && sim.z === 8.5 && sim.y === 1.25, 'kept its place');
  run(sim, 1);
  expect(sim.y === 0 && sim.landings > 0, `fell to ${sim.y}`);
  const first = without[0];
  expect(first !== undefined, 'the base has things');
  const crate: Thing[] = first === undefined ? without : [...without, { ...first, id: 'crate', at: [-6.5, 0, 8.5], size: [2, 1, 2] }];
  sim.setWorld(solidWorld(read.look, crate));
  expect(sim.y === 1, `lifted onto the crate at ${sim.y}`);
});

check('a solid that appears across the body lifts the player only onto its own top, never onto one overhead', () => {
  const ball = { id: 'ball', shape: 'sphere', at: [0, 5, 0], size: [1.2, 1.2, 1.2] };
  const sim = new Simulation(withThings([ball]), DEFAULTS);
  run(sim, 0.5);
  expect(sim.y === 0, `spawned under the ball at ${sim.y}`);
  sim.setWorld(withThings([ball, { id: 'sign', shape: 'box', at: [0, 0.8, 0], size: [2, 0.3, 0.2] }]));
  expect(Math.abs(sim.y - 1.1) < 1e-9 && sim.grounded, `lifted to ${sim.y}`);
  run(sim, 1);
  expect(Math.abs(sim.y - 1.1) < 1e-9, `then stood at ${sim.y}`);
  const slid = new Simulation(withThings([ball]), DEFAULTS);
  run(slid, 0.5);
  for (let x = -4; x <= 0; x += 0.1) {
    slid.setWorld(withThings([ball, { id: 'slab', shape: 'box', at: [x, 0.6, 0], size: [2, 0.2, 2] }]));
    slid.step();
  }
  expect(Math.abs(slid.y - 0.8) < 1e-9, `a sliding slab left the player at ${slid.y}`);
  const low = new Simulation(withThings([{ id: 'roof', shape: 'box', at: [0, 2, 0], size: [4, 0.3, 4] }]), DEFAULTS);
  run(low, 0.5);
  low.setWorld(withThings([{ id: 'roof', shape: 'box', at: [0, 2, 0], size: [4, 0.3, 4] }, { id: 'sign', shape: 'box', at: [0, 0.8, 0], size: [2, 0.3, 0.2] }]));
  expect(low.y === 0, `under a low roof the player stayed at ${low.y}`);
});

check('a script\'s change re-reads a thing without naming fields its shape has no use for, unless the change gives them', () => {
  const read = (fields: Record<string, unknown>): { thing: Thing | null; problems: GameProblem[] } => {
    const problems: GameProblem[] = [];
    return { thing: readThing(fields, problems, new Set()), problems };
  };
  const box = read({ id: 'gate', shape: 'box', at: [0, 0, 3], size: [6, 2, 0.5] }).thing;
  const ball = read({ id: 'ball', shape: 'sphere', facets: true }).thing;
  expect(box !== null && ball !== null, 'the things read');
  if (box === null || ball === null) {
    return;
  }
  const moved = read(changedFields(box, { at: [0, 0, 40], color: '#ff0000' }));
  expect(moved.problems.length === 0 && moved.thing?.at[2] === 40 && moved.thing.color === '#ff0000', `moved: ${JSON.stringify(moved.problems)}`);
  const wrong = read(changedFields(box, { facets: true }));
  expect(wrong.problems.some((problem) => problem.message.includes('"facets"')), 'a field the change gives that does not apply is named');
  const reshaped = read(changedFields(ball, { shape: 'box' }));
  expect(reshaped.problems.length === 0 && reshaped.thing?.shape === 'box', `reshaped: ${JSON.stringify(reshaped.problems)}`);
  const sim = new Simulation(withThings([{ id: 'gate', shape: 'box', at: [0, 0, 3], size: [6, 2, 0.5] }]), DEFAULTS);
  sim.setMove(0, 1);
  run(sim, 1);
  expect(sim.z < 3, `the gate stopped the player at z ${sim.z}`);
  const read2 = readWorld(null);
  const gone = moved.thing;
  sim.setWorld(solidWorld(read2.look, gone === null ? read2.things : [...read2.things, gone]));
  run(sim, 1);
  expect(sim.z > 4, `with the gate moved the player walked on to z ${sim.z}`);
});

check('a manifest world is read leniently, each refusal named', () => {
  const problems = (world: Record<string, unknown>[], look: Record<string, unknown> = {}): GameProblem[] =>
    readWorld({ look, things: world }).problems;
  const read = readWorld({
    look: { sky: '#000010', fog: 5, nothing: 1 },
    things: [
      { id: 'a', shape: 'box', size: [1, 999, 1], color: 'red', wings: true },
      { id: 'a', shape: 'box' },
      { shape: 'box' },
      { id: 'b', shape: 'teapot' },
      { id: 'c', shape: 'sphere', grid: false, finished: null },
    ],
  });
  expect(read.look.sky === '#000010' && read.look.fog === 10, `look ${JSON.stringify(read.look)}`);
  expect(read.things.length === 2 && read.things[0]?.size[1] === 200 && read.things[0].color === '#d9d4ca', `things ${JSON.stringify(read.things)}`);
  const where = read.problems.map((problem) => problem.where);
  expect(['fog', 'nothing', 'a', 'world', 'b', 'c'].every((name) => where.includes(name)), `problems ${JSON.stringify(read.problems)}`);
  const many = Array.from({ length: 260 }, (_, i) => ({ id: `t${i}`, shape: 'light', light: 1 }));
  const limited = readWorld({ look: {}, things: many });
  expect(limited.things.length === 250 && limited.things.filter((thing) => thing.light > 0).length === 8, 'limits');
  expect(problems([], {}).length === 0, 'an empty world reads cleanly');
});

console.log(`${passed.length} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
