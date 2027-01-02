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
import { CanvasTexture, Scene } from 'three';
import game from '../../../../game.json' with { type: 'json' };
import type { GameProblem } from '../bridge';
import { canStand, rayBox } from './aim';
import { Life } from './life';
import { Nav, sees, walkable } from './nav';
import { Course, STYLES } from './path';
import { Props, type Entry } from './props';
import { nightFloor } from './scene';
import { Simulation, STEP } from './sim';
import {
  ACTIONS,
  AMBIENCES,
  BASE_WORLD,
  BEHAVIORS,
  changedFields,
  columnsOf,
  GOALS,
  keepOff,
  KINDS,
  LANGUAGES,
  nameOf,
  readPlay,
  readThing,
  readWorld,
  scatterOf,
  solidWorld,
  SPECIES,
  undrawnFields,
  VIEWS,
  type Thing,
} from './things';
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

check('the lists of choices the view tells apart are the ones game.json offers', () => {
  const same = (mine: readonly string[], offered: readonly string[], name: string): void => {
    expect(mine.join() === offered.join(), `${name}: ${mine.join()} against ${offered.join()}`);
  };
  same(SPECIES, game.world.thing.species.choices, 'species');
  same(BEHAVIORS, game.world.thing.behavior.choices, 'behavior');
  same(KINDS, game.world.thing.kind.choices, 'kind');
  same(ACTIONS, game.world.play.action.choices, 'action');
  same(VIEWS, game.world.play.view.choices, 'view');
  same(GOALS, game.world.play.goal.choices, 'goal');
  same(AMBIENCES, game.world.play.ambience.choices, 'ambience');
  expect(Object.keys(game.world.natural.species).join() === SPECIES.join(), 'every species has its natural measures');
  expect(Object.keys(game.world.natural.kind).join() === KINDS.join(), 'every kind has its natural measures');
  expect(ACTIONS.slice(1).every((action) => action in game.world.weapons), 'every action has its settings');
});

check('a play setting left out takes its action\'s own, and a wrong one is named', () => {
  const problems: GameProblem[] = [];
  const bow = readPlay({ action: 'bow', damage: 5, nonsense: 1 }, problems);
  expect(bow.damage === 5 && bow.speed === game.world.weapons.bow.speed && bow.ammo === 0 && bow.view === 'auto', JSON.stringify(bow));
  expect(problems.length === 1 && problems[0]?.where === 'nonsense', JSON.stringify(problems));
  expect(readPlay({}).action === 'none', 'a game with no play has no action');
});

check('the player is dressed by the action, the game\'s own settings over it, and words name no id', () => {
  expect(readPlay({}).person.hat === 'cap', 'a game with no action is an explorer');
  expect(readPlay({ action: 'rifle' }).person.hat === 'brim', 'a rifle brings a hunter');
  const own = readPlay({ action: 'rifle', outfit: 'robot', top: '#ff0000' }).person;
  expect(own.face === 'robot' && own.top === '#ff0000', JSON.stringify(own));
  expect(readPlay({ action: 'camera' }).words.scoreText === 'Photos' && readPlay({ scoreText: 'Abatidos' }).words.scoreText === 'Abatidos', 'words');
  const read = readWorld({ look: {}, things: [{ id: 'deer-2', shape: 'animal', species: 'deer' }, { id: 'x1', shape: 'animal', species: 'wolf', label: 'Lobo' }, { id: 'thing-9', shape: 'box', health: 1 }] });
  expect(read.things.map((thing) => nameOf(thing)).join() === 'Deer,Lobo,Target', read.things.map((thing) => nameOf(thing)).join());
});

check('a creature takes its species\' size, health, and pace, and is walked through', () => {
  const read = readWorld({ look: {}, things: [{ id: 'd', shape: 'animal', species: 'deer' }, { id: 'b', shape: 'animal', species: 'bear', health: 0 }] });
  const [deer, bear] = read.things;
  expect(deer?.health === 2 && deer.size[1] === 1.7 && deer.pace === 7 && !deer.solid && !deer.tinted, JSON.stringify(deer));
  expect(bear?.health === 0, 'an asked health of 0 stands');
});

check('scattered scenery stands in the same places each time, clear of the start, and only its trunks are solid', () => {
  const read = readWorld({ look: {}, things: [{ id: 'wood', shape: 'scenery', kind: 'tree', count: 50, spread: [40, 40] }] });
  const [wood] = read.things;
  expect(wood !== undefined, 'read');
  if (wood === undefined) {
    return;
  }
  const copies = scatterOf(wood, [0, 0]);
  expect(copies.length === 50 && JSON.stringify(copies) === JSON.stringify(scatterOf(wood, [0, 0])), 'the same each time');
  expect(copies.every((copy) => Math.hypot(copy.x, copy.z) >= 4.5), 'the start is clear');
  const columns = columnsOf(wood, wood.at, [0, 0]);
  expect(columns.length === 50 && columns.every((column) => column.x1 - column.x0 < 1.5), 'trunks');
  expect(columnsOf({ ...wood, kind: 'bush' }, wood.at, [0, 0]).length === 0, 'bushes are walked through');
});

check('a ray meets a turned box on the face it enters, and a creature goes around what stands in its way', () => {
  const met = rayBox([0, 1, 0], [0, 0, 1], [0, 0, 10], [4, 2, 2], Math.PI / 2, 100);
  expect(met !== null && Math.abs(met.distance - 8) < 1e-9 && met.normal[2] < -0.99, JSON.stringify(met));
  expect(rayBox([0, 1, 0], [0, 0, 1], [0, 0, 10], [4, 2, 2], 0, 5) === null, 'out of reach');
  expect(rayBox([0, 5, 0], [0, 0, 1], [0, 0, 10], [4, 2, 2], 0, 100) === null, 'over it');
  const walled = readWorld({ look: {}, things: [{ id: 'wall', shape: 'box', at: [0, 0, 5], size: [6, 3, 1] }] });
  const world = solidWorld(walled.look, walled.things);
  expect(!canStand(world, 0, 5, 0.3, 0) && canStand(world, 0, 2, 0.3, 0), 'the wall stops it');
});

/**
 * Things drawn on a stage with no page behind it.
 *
 * @returns No things yet.
 */
function drawnThings(): Props {
  const stage = {
    scene: new Scene(),
    materials: new Map(),
    grid: new CanvasTexture(),
    lines: null,
    environment: null,
    look: readWorld(null).look,
    shadowsDirty: false,
  };
  return new Props(stage, false, 1);
}

/**
 * What a new round has to bring back of the things, as one line.
 *
 * @param props The things.
 * @returns Each thing's state, in order.
 */
function stateOf(props: Props): string {
  const one = (entry: Entry): unknown => [
    entry.thing,
    entry.place,
    entry.root.position.toArray(),
    entry.root.visible,
    entry.root.parent !== null,
    entry.body !== null,
    entry.health,
    entry.down,
    entry.seen,
  ];
  return JSON.stringify([...props.entries.values()].map(one));
}

check('a new round puts the world back as the manifest gave it, whatever was done to its things', () => {
  const props = drawnThings();
  const life = new Life(props, new Nav());
  const read = readWorld({
    look: {},
    things: [
      { id: 'coin', shape: 'sphere', at: [3, 0, 3] },
      { id: 'gem', shape: 'box', at: [1, 0, 1] },
      { id: 'door', shape: 'box', at: [5, 0, 5] },
      { id: 'jar', shape: 'cylinder', health: 1 },
      { id: 'deer', shape: 'animal', species: 'deer', at: [0, 0, 8] },
    ],
  });
  // With no model or picture among them, every thing is drawn before the first await.
  void props.applyWorld(read.things);
  const fresh = stateOf(props);
  const [coin, gem, door, jar, deer] = read.things.map((thing) => props.entries.get(thing.id));
  expect(coin !== undefined && gem !== undefined && door !== undefined && jar !== undefined && deer !== undefined, 'drawn');
  if (coin === undefined || gem === undefined || door === undefined || jar === undefined || deer === undefined) {
    return;
  }
  props.remove(coin);
  props.hide(gem, true);
  props.move(door, 9, 2, 9, 0);
  props.change(door, { ...door.thing, color: '#ff0000', size: [3, 3, 3] });
  life.hurt(jar, 5, [0, 0]);
  life.hurt(deer, 50, [1, 1]);
  deer.seen = true;
  life.revive();
  expect(stateOf(props) === fresh, `${stateOf(props)}\nagainst\n${fresh}`);
  expect(props.takeProblems().length === 0, 'nothing is reported again');
});

check('a path runs smoothly through its points, measured along and either side, round again where closed', () => {
  const straight = new Course([[0, 0, 0], [0, 0, 20]], 4, false);
  expect(Math.abs(straight.length - 20) < 1e-6 && straight.at(10)[2] === 10, `${straight.length}`);
  // To the right of the way it runs, +z, is -x.
  expect(straight.at(10, 2)[0] === -2 && straight.locate([-3, 0, 10]).off === 3, 'right is -x');
  expect(straight.locate([1, 0, 5]).share === 0.25 && straight.at(99)[2] === 20, 'along and held at the end');
  const loop = new Course([[10, 0, 0], [0, 0, 10], [-10, 0, 0], [0, 0, -10]], 4, true);
  expect(loop.length > 4 * Math.hypot(10, 10) && loop.length < 2 * Math.PI * 11, `${loop.length}`);
  expect(Math.hypot(loop.at(loop.length + 1)[0] - loop.at(1)[0], loop.at(loop.length + 1)[2] - loop.at(1)[2]) < 1e-6, 'round again');
  expect(loop.locate([0, 0, 10]).share > 0.2 && loop.locate([0, 0, 10]).share < 0.3, 'a quarter round');
  const on = loop.onward([0, 0, 10], 0);
  expect(on.length === loop.samples.length && (on[0]?.[0] ?? 0) < 0, 'onward from where it stands, all the way round');
});

check('no side of a path folds back over itself where it bends tighter than it is wide', () => {
  const course = new Course([[0, 0, 0], [20, 0, 0], [20, 0, 2], [0, 0, 2]], 8, false);
  for (const side of [-4, 4]) {
    const line = course.line(side);
    line.slice(1).forEach((place, i) => {
      const before = line[i] ?? place;
      const [dx, dz] = course.heading(i + 1);
      expect((place[0] - before[0]) * dx + (place[2] - before[2]) * dz >= -1e-9, `folded at ${i + 1} of side ${side}`);
    });
  }
});

check('a path is walked over, stands at the world\'s middle whatever is asked, and needs two places at least', () => {
  const road = { id: 'road', shape: 'path', points: [[0, 0], [0, 1, 20]], width: 6, style: 'road', at: [5, 5, 5], turn: 90, solid: true };
  const problems: GameProblem[] = [];
  const thing = readThing(road, problems, new Set());
  expect(problems.length === 0 && thing !== null, JSON.stringify(problems));
  expect(JSON.stringify(thing?.points) === '[[0,0,0],[0,1,20]]' && thing?.at.join() === '0,0,0' && thing.turn === 0, JSON.stringify(thing));
  expect(withThings([road]).columns.length === BASE_WORLD.columns.length, 'nothing to stand on or bump into');
  for (const points of [undefined, [[1, 2]], 'north', [[0, 0], [1]]]) {
    const wrong: GameProblem[] = [];
    expect(readThing({ ...road, points }, wrong, new Set()) === null && wrong.length > 0, `${JSON.stringify(points)} is refused`);
  }
  expect(STYLES.join() === game.world.thing.style.choices.join(), 'the styles the table names');
});

check('every language says everything the kit says, and the game\'s own texts win over it', () => {
  expect(LANGUAGES.join() === game.world.play.language.choices.join() && LANGUAGES.join() === Object.keys(game.world.words).join(), 'the languages offered');
  const keys = (value: object): string => Object.keys(value).sort().join();
  const english = keys(game.world.words.en);
  const texts = ['downText', 'scoreText', 'winText', 'reloadText', 'fireText', 'jumpText', 'dashText', 'zoomText', 'cast', 'camera'];
  for (const language of LANGUAGES.slice(1)) {
    const tongue: object = game.world.words[language];
    expect(keys(tongue) === [...english.split(','), ...texts].sort().join(), `${language} says ${keys(tongue)}`);
  }
  const spanish = readPlay({ language: 'es', action: 'cast', jumpText: 'Brinca' });
  expect(spanish.words.fireText === 'Lanzar' && spanish.words.jumpText === 'Brinca' && spanish.kit.won === '¡Has ganado!', JSON.stringify(spanish.words));
  expect(readPlay({}).words.fireText === 'Fire' && readPlay({}).kit.playAgain === 'Play again', 'English as before');
});

check('a flat view\'s span is one number or what must be seen across and up', () => {
  expect(readPlay({ view: 'top', span: 9 }).span === 9, 'one number');
  expect(JSON.stringify(readPlay({ view: 'top', span: [12, 20] }).span) === '[12,20]', 'across and up');
  const problems: GameProblem[] = [];
  expect(JSON.stringify(readPlay({ span: [1] }, problems).span) === '16' && problems.length === 1, JSON.stringify(problems));
});

check('scattered scenery keeps off what else was placed, but not off the ground it was scattered on', () => {
  const read = readWorld({
    look: {},
    things: [
      { id: 'meadow', shape: 'scenery', kind: 'flowers', count: 200, spread: [30, 30] },
      { id: 'board', shape: 'box', size: [8, 0.4, 8], at: [8, 0, 8] },
      { id: 'lawn', shape: 'box', size: [40, 0.1, 40], at: [0, -0.1, 0] },
    ],
  });
  const [meadow] = read.things;
  if (meadow === undefined) {
    throw new Error('no meadow');
  }
  const before = scatterOf(meadow, [0, 0]);
  expect(keepOff(read.things).includes(meadow), 'the meadow changed');
  const after = scatterOf(meadow, [0, 0]);
  expect(after.length > 0 && after.length < before.length, `${before.length} then ${after.length}`);
  expect(after.every((copy) => Math.abs(copy.x - 8) >= 4 || Math.abs(copy.z - 8) >= 4), 'none on the board');
});

/** A level floor with a wall across the middle of it, open at its right end. */
function walled(): World {
  const column = (x0: number, x1: number, z0: number, z1: number, top: number): Column => ({ x0, x1, z0, z1, bottom: 0, top, rises: null, standing: true });
  return { floor: { x0: -10, x1: 10, z0: -10, z1: 10 }, floorTop: 0, killHeight: -20, columns: [column(-10, 4, -0.5, 0.5, 3)], spawn: [0, 5] };
}

check('a way goes round a wall, never through it, and sight stops at it', () => {
  const world = walled();
  const way = new Nav().path(world, [0, 0, 5], [0, 0, -5], 0.4);
  expect(way.length > 1, `${way.length} corners`);
  let here: [number, number, number] = [0, 0, 5];
  for (const corner of way) {
    expect(walkable(world, here, corner, 0.4), `walked from ${here.join()} to ${corner.join()}`);
    here = corner;
  }
  expect(Math.hypot(here[0], here[2] + 5) < 0.01, `ends at ${here.join()}`);
  expect(!sees(world, [0, 1.5, 5], [0, 1.5, -5]), 'the wall hides');
  expect(sees(world, [0, 4, 5], [0, 4, -5]) && sees(world, [7, 1.5, 5], [7, 1.5, -5]), 'over it and past its end');
});

check('a look darker than day keeps figures some of their own color, a day none', () => {
  const day = { sun: '#fff6e8', sunStrength: 1.7, ambient: '#f4f8ff', ambientStrength: 1.9 };
  expect(nightFloor({ ...readWorld(null).look, ...day }) === 0, 'day');
  const night = nightFloor({ ...readWorld(null).look, sun: '#8090ff', sunStrength: 0.4, ambient: '#404a80', ambientStrength: 0.6 });
  expect(night > 0.25 && night <= 0.4, `night ${night}`);
});

check('a thing tips about its own axes, a creature holds a pose, and a torch and a silent hint are play settings', () => {
  const problems: GameProblem[] = [];
  const thing = readThing({ id: 'kid', shape: 'animal', species: 'person', turn: 90, tilt: 30, lean: -20, pose: 'dive' }, problems, new Set());
  expect(problems.length === 0 && thing !== null, JSON.stringify(problems));
  const play = readPlay({ torch: true, hintText: '' });
  expect(play.torch && !play.hint, 'torch without a hint');
  expect(!readPlay({}).torch && readPlay({}).hint && readPlay({ hintText: 'Go' }).hint, 'left out');
});

check('a hunter walks round a wall to the player, and never bites through it', () => {
  const props = drawnThings();
  const life = new Life(props, new Nav());
  const read = readWorld({ look: {}, things: [{ id: 'wolf', shape: 'animal', species: 'wolf', behavior: 'chase', pace: 4, at: [0, 0, -5] }] });
  void props.applyWorld(read.things);
  const wolf = props.entries.get('wolf');
  if (wolf === undefined) {
    throw new Error('no wolf');
  }
  const world = walled();
  let bites = 0;
  let through = false;
  for (let frame = 0; frame < 900 && bites === 0; frame += 1) {
    life.update(1 / 60, frame / 60, { x: 0, y: 0, z: 5 }, world, () => {
      bites += 1;
    });
    through ||= Math.abs(wolf.place[2]) < 0.5 && wolf.place[0] < 4;
  }
  expect(bites > 0 && !through, `${bites} bites, at ${wolf.place.join()}, through ${through}`);
});

console.log(`${passed.length} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
