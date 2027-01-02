/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the blocks a game of any genre is made from, which run under Node with no page: the
 * gauge a cast or a timed press works, the motions a script sends a thing on and what meets what,
 * and each way of moving the player. Run as `world.test.ts` is:
 *
 * ```sh
 * node_modules/.bin/rolldown src/games/sandbox/blocks.test.ts --file /tmp/blocks-test.mjs --platform node
 * node /tmp/blocks-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { CanvasTexture, Scene } from 'three';
import { Meter, type MeterKind } from './meter';
import { meet, Motions } from './motion';
import { Props, type Entry } from './props';
import { Simulation, STEP, type Motive } from './sim';
import { readThing, readWorld, solidWorld } from './things';
import { DEFAULTS } from './tuning';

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
 * Works a gauge for up to 30 s.
 *
 * @param kind The kind.
 * @param button What the button does at each step.
 * @returns Whether it ended in the sweet spot, or `null` where it never ended.
 */
function worked(kind: MeterKind, button: (meter: Meter, step: number) => { held: boolean; pressed: boolean }): boolean | null {
  const meter = new Meter({ kind, zone: [0.6, 0.85], speed: 1, seconds: 2 });
  for (let step = 0; step < 1800; step += 1) {
    const { held, pressed } = button(meter, step);
    const result = meter.step(1 / 60, held, pressed);
    if (result !== null) {
      return result.good;
    }
  }
  return null;
}

check('a good player ends every kind of gauge well', () => {
  for (const kind of ['charge', 'sweep', 'tug'] as const) {
    expect(worked(kind, (meter) => meter.ideal()) === true, `${kind} was not landed`);
  }
});

check('letting go of a charge early and holding a tug without easing off both fail', () => {
  expect(worked('charge', (_, step) => ({ held: step < 6, pressed: step === 0 })) === false, 'an early release was good');
  expect(worked('tug', () => ({ held: true, pressed: false })) === false, 'a line held tight did not break');
});

check('things that share space meet, and ones that only touch edges do not', () => {
  const box = { x: 0, y: 0, z: 0, halfX: 1, halfY: 1, halfZ: 1 };
  expect(meet(box, { ...box, x: 1.5 }), 'overlapping boxes did not meet');
  expect(!meet(box, { ...box, x: 2 }), 'boxes side by side met');
});

/** Things standing as drawn, with no page. */
function emptyProps(): Props {
  const stage = { scene: new Scene(), materials: new Map(), grid: new CanvasTexture(), lines: null, environment: null, look: readWorld(null).look, shadowsDirty: false };
  return new Props(stage, false, 1);
}

/**
 * A script's thing, standing at the origin.
 *
 * @param props The things.
 * @param id Its id.
 * @returns Its entry.
 */
function added(props: Props, id: string): Entry {
  const thing = readThing({ id, shape: 'box', at: [0, 0, 0] }, [], new Set());
  if (thing === null) {
    throw new Error('the tile was refused');
  }
  return props.add(thing, 'rules');
}

check('a slide arrives, a path is walked to its end, and a flung thing is taken away', () => {
  const props = emptyProps();
  const motions = new Motions(props, () => 0);
  const [slid, walked, flung] = [added(props, 'a'), added(props, 'b'), added(props, 'c')];
  const done: string[] = [];
  motions.slide('rules', slid, [2, 0, 0], 0.5, 0, () => done.push('slid'));
  motions.follow('rules', walked, [[1, 0, 0], [1, 0, 1]], 4, false, () => done.push('walked'));
  motions.fling('rules', flung, [0, 0, 5], 0.4, 0, null);
  for (let i = 0; i < 60; i += 1) {
    motions.step(1 / 60, (_, finish) => {
      finish();
    });
  }
  expect(done.includes('slid') && done.includes('walked'), `finished ${done.join(', ')}`);
  expect(slid.place[0] === 2, `the slide stopped at ${slid.place[0]}`);
  expect(Math.abs(walked.place[0] - 1) < 1e-9 && Math.abs(walked.place[2] - 1) < 1e-9, `the walk ended at ${walked.place.join(' ')}`);
  expect(flung.removed, 'the flung thing stayed');
});

check('a rolled ball slows, bounces off a wall, knocks a resting ball, and drops into a place', () => {
  const props = emptyProps();
  const motions = new Motions(props, () => 0);
  const make = (fields: Record<string, unknown>): Entry => {
    const thing = readThing({ shape: 'sphere', size: [0.4, 0.4, 0.4], ...fields }, [], new Set());
    if (thing === null) {
      throw new Error('the ball was refused');
    }
    return props.add(thing, 'rules');
  };
  const rolled = make({ id: 'ball', at: [0, 0, 0] });
  const resting = make({ id: 'other', at: [0, 0, 2] });
  make({ id: 'wall', shape: 'box', size: [0.2, 1, 4], at: [2, 0, -3] });
  const rest = { velocity: [0, 0] as const, friction: 2, bounce: 1, into: [], done: null, hit: null };
  let rested: number | null | undefined;
  let struck = '';
  const run = (): void => {
    for (let i = 0; i < 600; i += 1) {
      motions.step(1 / 60, (_, finish) => {
        finish();
      });
    }
  };
  motions.roll('rules', resting, rest);
  motions.roll('rules', rolled, {
    ...rest,
    velocity: [0, 4],
    done: (into) => {
      rested = into;
    },
  });
  run();
  expect(rested === null && resting.place[2] > 3, `the other ball went to ${resting.place.join(' ')}`);
  motions.roll('rules', rolled, { ...rest, velocity: [5, 0], hit: (thing) => { struck = thing.thing.id; } });
  rolled.place = [0, 0, -3];
  run();
  expect(struck === 'wall' && rolled.place[0] < 1, `off the wall to ${rolled.place.join(' ')}`);
  rolled.place = [0, 0, -8];
  motions.roll('rules', rolled, {
    ...rest,
    velocity: [-30, 0],
    into: [() => ({ x: -3, z: -8, radius: 0.3 })],
    done: (into) => {
      rested = into;
    },
  });
  run();
  expect(rested === 0 && rolled.place[0] === -3 && !motions.busy(rolled), `into ${rested} at ${rolled.place.join(' ')}`);
});

/**
 * A player on an empty floor moving one way.
 *
 * @param motive What differs from standing still.
 * @returns The simulation.
 */
function mover(motive: Partial<Motive> & Pick<Motive, 'mode'>): Simulation {
  const sim = new Simulation(solidWorld(readWorld(null).look, []), DEFAULTS);
  sim.setMotion({ pace: 0, lanes: 3, cell: 2, bounds: [0, 0], side: false, ahead: 1, ...motive });
  return sim;
}

/**
 * Holds the stick for a while.
 *
 * @param sim The simulation.
 * @param x Sideways.
 * @param z Forward.
 * @param seconds How long.
 */
function push(sim: Simulation, x: number, z: number, seconds: number): void {
  sim.setMove(x, z);
  for (let i = 0; i < Math.round(seconds / STEP); i += 1) {
    sim.step();
  }
}

check('a vehicle gathers speed and turns only while it rolls', () => {
  const sim = mover({ mode: 'drive' });
  push(sim, 1, 0, 1);
  expect(Math.abs(sim.yaw) < 1e-6, 'a standing car turned');
  push(sim, 0, 1, 1);
  expect(sim.speed > 5, `${sim.speed} m/s after a second`);
  push(sim, 1, 1, 1);
  expect(Math.abs(sim.yaw) > 0.3, 'a rolling car did not steer');
});

check('a grid step is a whole cell', () => {
  const sim = mover({ mode: 'grid' });
  push(sim, 0, 1, STEP);
  push(sim, 0, 0, 1);
  expect(Math.abs(sim.z - 2) < 1e-6 && Math.abs(sim.x) < 1e-6, `stepped to ${sim.x} ${sim.z}`);
});

check('a lane runner runs forward and changes one lane a push', () => {
  const sim = mover({ mode: 'lanes' });
  push(sim, -1, 0, 1);
  expect(Math.abs(Math.abs(sim.x) - 2) < 0.05, `in lane at ${sim.x}`);
  expect(sim.z > 5, `ran ${sim.z} m`);
});

check('a flyer is held within its bounds and a player that does not move stays', () => {
  const flyer = mover({ mode: 'fly', bounds: [6, 4] });
  push(flyer, 1, 1, 3);
  expect(Math.abs(flyer.x) <= 3 + 1e-6 && Math.abs(flyer.z) <= 2 + 1e-6, `flew to ${flyer.x} ${flyer.z}`);
  const still = mover({ mode: 'none' });
  push(still, 1, 1, 1);
  expect(still.x === 0 && still.z === 0, `moved to ${still.x} ${still.z}`);
});

console.log(`${passed.length} checks passed:\n${passed.map((name) => `  ${name}`).join('\n')}`);
