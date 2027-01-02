/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the scene, of what it binds, and of the calming of flashes, drawn frame by frame under
 * Node with no page and no sound (`npm test -- soundmap`). A failure throws.
 * @module
 */
import { analyze } from './analyzer';
import { bands, bars, followLottie, followTimeline, liveUniforms, numbers, setUniforms, soundPixels } from './adapters';
import { calmMapping } from './calm';
import { silentClock } from './clock';
import { Control, CONTROL_FORMAT, type ControlTrack } from './control';
import { check, near } from './fixtures/check';
import { render } from './fixtures/recipe';
import { Scene, type SceneOptions } from './scene';

const drums = render('drums-128');
const track: ControlTrack = { ...analyze(drums.channels, drums.sampleRate), cues: [{ at: 4, name: 'drop' }] };

/**
 * A scene of the drums, drawn by hand.
 *
 * @param options What it is opened with.
 * @returns The scene.
 */
function scene(options: SceneOptions = {}): Scene {
  return new Scene({ clock: silentClock(track.seconds), control: new Control(track), stream: null, samples: null, sampleRate: 48000, hear: null, options });
}

// a frame is the same numbers in any order and every time
{
  const sm = scene();
  const mesh = { scale: 0, position: { y: 2 } };
  sm.bind(mesh, 'scale', { from: 'kick', to: [1, 1.5] });
  sm.bind(mesh, 'position.y', { from: 'bass', attack: 0.02, release: 0.3, to: [0, 3], blend: 'add' });
  const draw = (n: number): string => {
    sm.frame(n);
    return JSON.stringify(mesh);
  };
  const forward = Array.from({ length: 120 }, (_, n) => draw(n));
  const backward = Array.from({ length: 120 }, (_, n) => draw(119 - n)).reverse();
  check(forward.join() === backward.join(), 'frames drawn backward are those drawn forward');
  check(new Set(forward).size > 60, 'the frames differ from one another');
  check(mesh.position.y >= 2, 'a mapping that adds starts from what the target held');
}

// what is set on a vector's every part, by a unit, by text, and by a function arrives as each library wants it
{
  const sm = scene();
  const whole: number[] = [];
  const sprite = { scale: { x: 1, y: 1, set: (value: number) => whole.push(value) }, style: { opacity: '0.5', transform: '' } };
  const called: number[] = [];
  sm.bind(sprite, 'scale', { from: 'kick', to: [1, 2] });
  sm.bind(sprite, 'style.opacity', { from: 'time', high: 10 });
  sm.bind(sprite, 'style.transform', { from: 'time', high: 10, to: [0, 90] }, { format: (value) => `rotate(${value.toFixed(0)}deg)` });
  const stop = sm.bind((value: number) => called.push(value), '', 'beat');
  sm.draw(5);
  stop();
  sm.draw(6);
  check(whole.length === 2 && (whole[0] ?? 0) > 1, 'a scale is set as a whole');
  check(sprite.style.transform === 'rotate(54deg)' && Number(sprite.style.opacity) === 0.6, 'a style is written with its text');
  check(called.length === 1, 'a binding that is taken off is written no more');
  const refusal = (target: object, path: string): string => {
    try {
      sm.bind(target, path, 'kick');
      return '';
    } catch (error) {
      return error instanceof Error ? error.message : '';
    }
  };
  check(refusal(sprite, 'material.color').includes('There is no material'), 'a path that is not there is refused by its part');
  check(refusal(new Date(), 'scale').includes('There is no scale'), 'a field that a library object does not have is refused');
  check(refusal({}, 'scale') === '', 'a plain object is filled');
}

// every hit, beat, and cue is told once over a render, in the frame it falls in
{
  const sm = scene();
  const told = { kick: 0, beat: 0, drop: 0 };
  sm.onEvent('kick', (_, second) => {
    told.kick += 1;
    check(second <= sm.time && second > sm.time - 1 / 24 - 1e-9, 'a hit is told in its own frame');
  });
  sm.onBeat(() => {
    told.beat += 1;
  });
  sm.onCue('drop', () => {
    told.drop += 1;
  });
  for (let n = 0; n <= 24 * track.seconds; n += 1) {
    sm.frame(n, 24);
  }
  check(told.kick === track.events.kick?.length, `${told.kick} kicks are told`);
  check(told.beat === 33, `${told.beat} beats are told in 15 s at 128 BPM`);
  check(told.drop === 1, 'the cue is told once');
}

// a sound that loops tells every hit, beat, and cue of every round once, those at its very start and end too
{
  const events = { kick: [0, 0.5, 1, 1.5, 1.99].map((at) => [at, 1] as const) };
  const control = new Control({ format: CONTROL_FORMAT, title: '', seconds: 2, rate: 60, tempo: { bpm: 120, offset: 0, meter: 4, confidence: 1 }, beats: [], channels: {}, events, cues: [{ at: 0, name: 'one' }] });
  let at = -1;
  const clock = {
    ...silentClock(2),
    now: () => Math.max(0, at) % 2,
    get playing() {
      return at >= 0;
    },
    round: 2,
  };
  const sm = new Scene({ clock, control, stream: null, samples: null, sampleRate: 48000, hear: null, options: {} });
  const told = { kicks: [] as number[], beats: [] as number[], cues: 0 };
  sm.onEvent('kick', (_, second) => told.kicks.push(second));
  sm.onBeat((beat) => told.beats.push(beat));
  sm.onCue('one', () => (told.cues += 1));
  sm.update();
  for (let n = 0; n * 0.0167 < 6; n += 1) {
    at = n * 0.0167;
    sm.update();
  }
  check(told.kicks.join() === [0, 1, 2].map(() => '0,0.5,1,1.5,1.99').join(), `the kicks told are ${told.kicks.join()}`);
  check(told.beats.join() === '0,1,2,3,0,1,2,3,0,1,2,3' && told.cues === 3, `the beats told are ${told.beats.join()}, and ${told.cues} cues`);
}

// a picture drawn by hand before it plays follows the sound once it does; a page that draws for itself is left to it; a closed scene is still
{
  const wait = (ms: number): Promise<void> => new Promise((done) => setTimeout(done, ms));
  let asked = 0;
  Object.assign(globalThis, {
    requestAnimationFrame: (turn: () => void) => {
      asked += 1;
      return setTimeout(turn, 4);
    },
    cancelAnimationFrame: clearTimeout,
  });
  for (const first of ['draw', 'update', 'nothing'] as const) {
    const sm = scene();
    let drawn = 0;
    sm.onFrame(() => {
      drawn += 1;
    });
    if (first === 'draw') {
      sm.draw(1);
      drawn = 0;
      await wait(30);
      check(drawn === 0, 'after a picture drawn by hand the scene rests');
    } else if (first === 'update') {
      sm.update();
    }
    await sm.play();
    drawn = 0;
    await wait(60);
    check(drawn >= 3 && sm.playing && !sm.still, `after ${first} and play, ${drawn} frames are drawn`);
    drawn = 0;
    for (let n = 0; n < 10; n += 1) {
      sm.update();
      await wait(6);
    }
    check(drawn === 10, `a page that draws ten frames has ${drawn}`);
    sm.pause();
    drawn = 0;
    await wait(300);
    check(drawn === 0, 'a scene the page drew is not drawn again once it is stopped');
    sm.close();
    asked = 0;
    drawn = 0;
    await wait(30);
    check(asked === 0 && drawn === 0 && !sm.playing && !(await sm.play()), 'a closed scene draws nothing, and does not play');
  }
  Object.assign(globalThis, { requestAnimationFrame: undefined, cancelAnimationFrame: undefined });
}

// a clock with no sound starts over where it is to loop
{
  const clock = silentClock(0.04, true);
  await clock.play();
  await new Promise((done) => setTimeout(done, 60));
  check(clock.playing && clock.now() < 0.04 && clock.round === 0.04, `it stands at ${clock.now()}`);
}

// how an event rings is read at another second too
{
  const sm = scene();
  sm.draw(1);
  const then = sm.get('kick', 0.5);
  check(then !== sm.get('kick') && then === sm.draw(0.5).get('kick'), 'what it was half a second ago');
}

// a number by chance stays for its beat and is the same every time
{
  const sm = scene();
  const at = (second: number): number => sm.draw(second).dice(1, 3);
  const early = at(1.0);
  check(early === at(1.3) && early !== at(1.5) && early === scene().draw(1.2).dice(1, 3), 'a chance belongs to its beat');
  const mean = Array.from({ length: 400 }, (_, seed) => sm.dice(1, seed)).reduce((sum, value) => sum + value, 0) / 400;
  near(mean, 0.5, 0.05, 'the mean of many chances');
}

// a look is bound by what each of its lanes drives
{
  const sm = scene();
  const part = { size: 0, blur: 1 };
  const look = { lanes: [{ drives: 'scale', about: '', map: { from: 'kick', to: [1, 2] as const } }, { drives: 'glow', about: '', map: { from: 'hat' } }] };
  const undo = sm.look(look, { scale: [part, 'size'] });
  sm.draw(0.94);
  const bound = part.size;
  check(bound > 1.5, `the lane asked for is bound: ${bound}`);
  undo();
  sm.draw(0.5);
  check(part.size === bound, 'a look taken off writes nothing');
}

// a flash on a cue that comes five times within a second comes three times
{
  const cues = [1, 1.2, 1.4, 1.6, 1.8].map((at) => ({ at, name: 'cut' }));
  const count = (from: string, calm: boolean): number => {
    const sm = new Scene({ clock: silentClock(4), control: new Control({ ...track, cues }), stream: null, samples: null, sampleRate: 48000, hear: null, options: { calm } });
    const light = { on: 0 };
    sm.bind(light, 'on', { from, over: 0.1, release: 0.02 }, { flash: true });
    const values = Array.from({ length: 240 }, (_, n) => {
      sm.frame(n, 60);
      return light.on;
    });
    return values.filter((value, index) => value > 0.5 && (values[index - 1] ?? 0) <= 0.5).length;
  };
  check(count('until:cut', false) === 5 && count('until:cut', true) === 3, 'the way to a cue');
  check(count('hit:cut', false) === 5 && count('hit:cut', true) === 3, 'a strike on a cue');
}

// a flash on the beat slows to a third of a second or longer, one on a channel loses its edge, and one on a hit stays on it
{
  check(calmMapping({ from: 'beat', every: 0.25 }, 0.5, 4).every === 1, 'a sixteenth at 120 BPM becomes a beat');
  const channel = calmMapping({ from: 'level' }, 0.5, 4);
  check(channel.attack === 0.1 && channel.release === 0.35, 'a channel rises and falls slowly');
  const crowded = (calm: boolean): boolean => {
    const sm = scene({ calm });
    const light = { on: 0 };
    sm.bind(light, 'on', { from: 'hat', release: 0.02, curve: 'steps:2' }, { flash: true });
    const flashes: number[] = [];
    let last = 0;
    for (let n = 0; n < 600; n += 1) {
      sm.frame(n, 60);
      if (light.on > 0.5 && last <= 0.5) {
        flashes.push(n / 60);
      }
      last = light.on;
    }
    check(flashes.length > 10, `${flashes.length} flashes in 10 s`);
    return flashes.some((second, index) => (flashes[index + 3] ?? Infinity) - second < 1 - 1 / 60 - 1e-9);
  };
  check(crowded(false) && !crowded(true), 'a flash on the hats comes four times a second as played, and not once it is calmed');
}

// a shader is given every number, and only those it has
{
  const sm = scene();
  sm.draw(0.94);
  const all = numbers(sm);
  check(Object.keys(all).length === 19 && (all.uKick ?? 0) > 0.5, `${Object.keys(all).length} numbers are given`);
  const set: string[] = [];
  const gl = {
    getUniformLocation: (_: WebGLProgram, name: string) => (name === 'uGone' ? null : { name }),
    uniform1f: () => set.push('1f'),
    uniform2fv: () => set.push('2fv'),
    uniform3fv: () => set.push('3fv'),
    uniform4fv: () => set.push('4fv'),
  };
  setUniforms(gl, {}, { uGone: 1, uKick: 1, uSize: [1, 2], uColor: [1, 2, 3] });
  check(set.join() === '1f,2fv,3fv', `uniforms are set as ${set.join()}`);
  const live = liveUniforms(sm);
  sm.draw(2.1);
  check(live.uTime?.value === 2.1, 'the uniforms of Three.js are brought along');
}

// the sound texture has the loud low end of a kick on the left, silence at 128, and the waveform where the sound is at hand
{
  const sm = scene();
  sm.draw(0.02);
  const pixels = soundPixels(sm);
  check((pixels[4] ?? 0) > 150 && (pixels[4] ?? 0) > (pixels[200] ?? 255), 'the low end is louder in a kick');
  check(pixels.subarray(512).every((value) => value === 128), 'a track alone has no waveform');
  const sine = Float32Array.from({ length: 48000 }, (_, index) => Math.sin((2 * Math.PI * 1000 * index) / 48000));
  const heard = new Scene({ clock: silentClock(1), control: new Control(track), stream: null, samples: [sine], sampleRate: 48000, hear: null, options: {} });
  heard.draw(0.5);
  const wave = soundPixels(heard).subarray(512);
  check(Math.max(...wave) === 255 && Math.min(...wave) === 1, 'a full-scale sine fills the row');
}

// bands are as many as asked for, and bars follow them
{
  const sm = scene();
  sm.draw(0.02);
  check(bands(sm, 8).length === 8 && bands(sm, 100).length === 100, 'as many bands as bars');
  near(bands(sm, 8)[7]?.to ?? 0, 16000, 1, 'the last band ends at the top');
  const set = new Map<number, number>();
  const mesh = { count: 16, instanceMatrix: { needsUpdate: false }, setMatrixAt: (index: number, matrix: { value: number }) => set.set(index, matrix.value) };
  const dummy = { height: 0, matrix: { value: 0 }, updateMatrix: () => void (dummy.matrix.value = dummy.height) };
  bars(sm, mesh, dummy, (object, level) => {
    object.height = level;
  });
  sm.draw(0.02);
  check(set.size === 16 && mesh.instanceMatrix.needsUpdate && (set.get(0) ?? 0) > (set.get(6) ?? 1), 'every instance is placed by its band');
}

// a timeline and a Lottie animation stand where the sound does
{
  const sm = scene();
  const sought: number[] = [];
  followTimeline(sm, { pause: () => undefined, seek: (second) => sought.push(second) }, 1);
  const frames: number[] = [];
  const animation = { totalFrames: 60, frameRate: 30, goToAndStop: (frame: number) => frames.push(frame) };
  followLottie(sm, animation);
  followLottie(sm, animation, { from: 'time', high: 10 });
  sm.draw(0.5);
  sm.draw(5);
  check(sought.join() === '0,4', `the timeline is sought to ${sought.join()}`);
  check(frames.join() === '15,2.95,30,29.5', `the animation is shown at ${frames.join()}`);
}
