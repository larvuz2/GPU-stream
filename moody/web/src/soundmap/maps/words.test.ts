/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the two lists an agent reads, `mappings.json` and `presets.json`: each entry whole, each
 * function it names there, each example run on a scene, and each look bound and drawn
 * (`npm test -- soundmap`). A failure throws.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import { analyze } from '../analyzer';
import { bands } from '../adapters';
import { silentClock } from '../clock';
import { CHANNEL_NAMES, Control, EVENT_NAMES, type ControlTrack } from '../control';
import { check, near } from '../fixtures/check';
import { render } from '../fixtures/recipe';
import mappings from '../mappings.json';
import { Scene } from '../scene';
import { glsl, LOOKS, lookOf, maps } from './index';

const drums = render('drums-128');
const track: ControlTrack = {
  ...analyze(drums.channels, drums.sampleRate),
  cues: [
    { at: 8, name: 'drop' },
    { at: 8, name: 'next' },
  ],
};

/**
 * A scene of the drums, drawn by hand.
 *
 * @returns The scene.
 */
function scene(): Scene {
  return new Scene({ clock: silentClock(track.seconds), control: new Control(track), stream: null, samples: null, sampleRate: 48000, hear: null, options: {} });
}

/**
 * Runs an example as the body of a function, in a module of its own.
 *
 * @param body The body.
 * @param given What it finds by name.
 * @returns What it returns.
 */
async function run(body: string, given: Readonly<Record<string, unknown>>): Promise<unknown> {
  const source = `export default ({ ${Object.keys(given).join(', ')} }) => { ${body} };`;
  const made: unknown = await import(`data:text/javascript,${encodeURIComponent(source)}`);
  const example: unknown = isRecord(made) ? made.default : undefined;
  return typeof example === 'function' ? Reflect.apply(example, undefined, [given]) : undefined;
}

// there are 78 mappings in 13 families of six, each told whole, and the kinds of match are counted as the atlas counts them
{
  check(mappings.mappings.map(({ id }) => id).join() === Array.from({ length: 78 }, (_, index) => index + 1).join(), 'the numbers run from 1 to 78');
  check(new Set(mappings.mappings.map(({ slug }) => slug)).size === 78, 'no slug is there twice');
  const count = (match: string): number => mappings.mappings.filter((row) => row.match === match).length;
  check(count('same') === 44 && count('model') === 24 && count('role') === 10, 'the kinds');
  for (const { slug, first, last } of mappings.families) {
    check(last - first === 5 && mappings.mappings.filter((row) => row.family === slug).every(({ id }) => id >= first && id <= last), `the family ${slug}`);
  }
  for (const row of mappings.mappings) {
    const texts = [row.sound, row.picture, row.soundDoes, row.pictureDoes, row.formula, row.when, row.breaks, row.use.js];
    check(texts.every((text) => text.length > 3) && row.knobs.length > 0, `${row.slug} is told whole`);
    check(['space', 'time', 'motion', 'control', 'value', 'frequency', 'channels', 'structure'].includes(row.axis), `${row.slug} has an axis`);
    for (const name of row.fn.split(' ')) {
      check(Object.hasOwn(maps, name), `${row.slug} names ${name}, which is there`);
    }
  }
}

// every function of a family is named by a mapping, and every snippet by one of the 78
{
  const named = new Set(mappings.mappings.flatMap(({ fn }) => fn.split(' ')));
  const shared = new Set(['each', 'picture', 'alongRows', 'alongColumns', 'alongTime', 'noise', 'read']);
  const left = Object.keys(maps).filter((name) => !named.has(name) && !shared.has(name) && typeof Object.entries(maps).find(([key]) => key === name)?.[1] === 'function');
  check(left.length === 0, `no mapping names ${left.join(', ')}`);
  check(Object.values(glsl).every(({ ids }) => ids.every((id) => id >= 1 && id <= 78)), 'the snippets have numbers');
}

// every example runs as it stands, and leaves numbers
{
  for (const { slug, use } of mappings.mappings) {
    const sm = scene();
    sm.draw(5.3);
    const names = [...use.js.matchAll(/(?:const|let) (\w+|[[{][\w, ]+[\]}]) =/gu)].flatMap(([, name = '']) => name.replace(/[[\]{}]/gu, '').trim().split(', '));
    const given = {
      sm,
      maps,
      SoundMap: { bands },
      sound: Float32Array.from({ length: 2048 }, (_, index) => Math.cos((2 * Math.PI * index) / 48)),
      row: Float64Array.from({ length: 256 }, (_, index) => 0.5 + 0.5 * Math.cos(index / 9)),
      image: maps.picture(16, 9, 1, (x, y) => (x + y) / 24),
    };
    const made = await run(`${use.js}; return { ${names.join(', ')} };`, given);
    sm.draw(5.5);
    check(isRecord(made) && names.length > 0, `${slug} makes something`);
    for (const [name, value] of Object.entries(isRecord(made) ? made : {})) {
      const list: unknown[] = typeof value === 'object' && value !== null ? Object.values(value) : [value];
      const numbers = list.filter(isNumber);
      check(value !== undefined && numbers.every((one) => Number.isFinite(one)), `${slug}: ${name} is ${String(value)}`);
      check(name !== 'taps' || numbers.every((one, k) => one === 0.5 ** (k + 1) * sm.draw(5.3 - 0.25 * k).get('kick')), `${slug}: each tap is what was struck then`);
    }
  }
}

// there are 24 looks or more; each binds whole, moves, stays a number, and marks what lights, darkens, or inverts the whole picture on a hit
{
  const struck = new Set<string>(EVENT_NAMES);
  const sources = new Set<string>([...CHANNEL_NAMES, ...EVENT_NAMES, 'beat', 'bar', 'lfo', 'time']);
  check(LOOKS.length >= 24 && new Set(LOOKS.map(({ name }) => name)).size === LOOKS.length, `${LOOKS.length} looks`);
  for (const look of LOOKS) {
    const sm = scene();
    const values: Record<string, number> = {};
    sm.look(look, Object.fromEntries(look.lanes.map(({ drives }) => [drives, [values, drives]])));
    const seen = Object.fromEntries(look.lanes.map(({ drives }) => [drives, new Set<string>()]));
    for (let n = 0; n < 12 * 30; n += 1) {
      sm.frame(n);
      for (const [drives, value] of Object.entries(values)) {
        check(Number.isFinite(value), `${look.name} ${drives} is ${value}`);
        seen[drives]?.add(value.toFixed(6));
      }
    }
    for (const { drives, flash } of look.lanes) {
      const source = look.lanes.find((lane) => lane.drives === drives)?.map.from ?? '';
      check((seen[drives]?.size ?? 0) > 1 || source === 'width', `${look.name} moves ${drives}`);
      check(sources.has(source) || /^(?:until|since|hit|cue):(?:drop|next)$/u.test(source), `${look.name} reads ${source}`);
      const whole = drives === 'flash' || drives === 'invert' || ((drives === 'exposure' || drives === 'dim') && struck.has(source));
      check(flash === whole, `${look.name} marks ${drives}`);
    }
  }
}

// a riser grows until its cue and is gone at it, and a burst is nothing before its cue and dies away after
{
  const at = (name: string, second: number): Record<string, number> => {
    const sm = scene();
    const values: Record<string, number> = {};
    const look = lookOf(name);
    sm.look(look, Object.fromEntries(look.lanes.map(({ drives }) => [drives, [values, drives]])));
    sm.draw(second);
    return values;
  };
  near(at('riser-to-white', 7.999).flash ?? 0, 1, 0.01, 'white just before the cue');
  near(at('riser-to-white', 7.999).scale ?? 0, 1.4, 0.01, 'and grown');
  near(at('riser-to-white', 8).flash ?? 1, 0, 1e-9, 'gone at the cue');
  near(at('riser-to-white', 8.01).scale ?? 0, 1, 1e-6, 'and as it was');
  check(at('drop-shockwave', 7.9).flash === 0 && (at('drop-shockwave', 8.01).flash ?? 0) > 0.6 && (at('drop-shockwave', 10).flash ?? 1) < 0.01, 'one flash');
  check(isString(lookOf('kick-punch').title), 'a look is found by its name');
}
