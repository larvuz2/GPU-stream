/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of what keeps a picture from costing the music its steadiness (`pace.ts`), run under Node
 * (`npm test -- scoreroom/pace`). A failure throws.
 * @module
 */
import { paced, Pacer } from './pace';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

/** Plays music that runs at a rate of the wall's clock, a frame every 20 ms. */
function play(pacer: Pacer, seconds: number, rate: number, from = { at: 0, now: 0 }): { at: number; now: number } {
  let { at, now } = from;
  for (let frame = 0; frame < seconds * 50; frame += 1) {
    pacer.frame(true, at, now);
    now += 20;
    at += 0.02 * rate;
  }
  return { at, now };
}

const steady = new Pacer();
play(steady, 30, 1);
check(steady.every === 1, 'a page has every frame while the music keeps time');

const held = new Pacer();
const reached = play(held, 3, 0.8);
check(held.every === 2, 'music that falls behind takes frames from the page');
const stepping = new Pacer();
for (let frame = 0; frame < 150; frame += 1) {
  stepping.frame(true, frame * 0.02 - (frame % 10) * 0.005 - Math.floor(frame / 10) * 0.06, frame * 20);
}
check(stepping.every === 2, 'also where its clock runs on and is set back');
const low = play(held, 20, 0.8, reached);
check(held.every === 4, 'it takes more while that does not help, to one in four');
const back = play(held, 20, 1, low);
check(held.every === 3, 'a page is given a step back once the music has kept time');
play(held, 60, 1, back);
check(held.every === 3, 'and that is tried once');

const jumped = new Pacer();
for (let now = 0; now < 20_000; now += 20) {
  jumped.frame(true, now % 1000 === 0 ? 0 : now / 1000, now);
}
jumped.frame(false, 0, 20_000);
jumped.frame(true, 0, 90_000);
check(jumped.every === 1, 'a seek, a pause, and a hidden page are no music lost');

let browser: ((now: number) => void)[] = [];
const frame = (now: number): void => {
  const due = browser;
  browser = [];
  for (const run of due) {
    run(now);
  }
};
const frames = paced((run) => browser.push(run));
const drawn: number[] = [];
const draw = (): void => {
  drawn.push(1);
  frames.request(draw);
};
frames.request(draw);
for (let now = 0; now < 8; now += 1) {
  frame(now);
}
check(drawn.length === 8, 'a page is drawn on every frame');
frames.every(4);
drawn.length = 0;
for (let now = 0; now < 8; now += 1) {
  frame(now);
}
check(drawn.length === 2, 'or on one in four');
frames.every(1);
let ran = '';
const later: number[] = [];
frames.request(() => {
  ran += 'a';
  frames.cancel(later[0] ?? 0);
});
later.push(
  frames.request(() => {
    ran += 'b';
  }),
);
frames.cancel(
  frames.request(() => {
    ran += 'c';
  }),
);
frame(9);
check(ran === 'a', 'a frame called off does not come, also from within the same one');
