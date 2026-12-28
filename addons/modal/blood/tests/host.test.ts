/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the host and the page builder hold without a browser: both sides of the wire name the same numbers and the
 * runner answers every command, the page's decompressor reads what the build compresses, the page's size limit
 * holds, the built-in loop is the same every run, and the quality policy, fed simulated frame times, settles.
 * @module
 */

import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { deflateRawSync } from 'node:zlib';
import { hostScript } from '../cli/bundle.ts';
import { page } from '../cli/page.ts';
import { inflate } from '../host/inflate.ts';
import { type Meter, guess, ladder, measure, meter } from '../host/quality.ts';
import { loop, signal } from '../host/signal.ts';
import { WIRE } from '../host/wire.ts';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');

test('the encoder and the runner name the same numbers', () => {
    const source = readFileSync(join(ROOT, 'kit', 'moody', 'gl.blood'), 'utf8');
    const encoder = Object.fromEntries(
        [...source.matchAll(/^pub const (\w+): u32 = (\d+)$/gm)].map((match) => [match[1], Number(match[2])]),
    );
    assert.deepEqual(encoder, { ...WIRE });
});

test('the runner answers every command and the encoder writes every command', () => {
    const runner = readFileSync(join(ROOT, 'host', 'wire.ts'), 'utf8');
    const encoder = readFileSync(join(ROOT, 'kit', 'moody', 'gl.blood'), 'utf8');
    for (const name of Object.keys(WIRE).filter((key) => key.startsWith('OP_'))) {
        assert.match(runner, new RegExp(`case WIRE\\.${name}:`), name);
        assert.match(encoder, new RegExp(`(head|begin)\\(${name}[,)]`), name);
    }
});

test('the page decompresses what the build compresses', () => {
    const text = Buffer.from(readFileSync(join(ROOT, 'host', 'wire.ts')));
    const mixed = Buffer.concat([text, randomBytes(70000), Buffer.alloc(100000, 7), text, text]);
    for (const data of [Buffer.alloc(0), Buffer.from('a'), text, mixed]) {
        for (const level of [0, 1, 9]) {
            assert.ok(Buffer.from(inflate(deflateRawSync(data, { level }), data.length)).equals(data), `level ${level}`);
        }
    }
    assert.throws(() => inflate(deflateRawSync(text), text.length + 1));
});

test('a page over the limit is refused', () => {
    const script = hostScript(ROOT);
    assert.ok(page(ROOT, { title: 'a </script> <b>' }, { script, wasm: new Uint8Array(1000) }).includes('a &lt;/script&gt;'));
    assert.throws(() => page(ROOT, {}, { script, wasm: randomBytes(900 * 1024) }), /over the limit/);
    assert.throws(() => page(ROOT, { background: 'red;}body{' }, { script, wasm: new Uint8Array(1) }), /background/);
});

test('the built-in loop is the same every run and stays in range', () => {
    const first = loop(48000);
    assert.deepEqual(loop(48000), first);
    assert.ok(first.every((sample) => Math.abs(sample) <= 0.9));
    assert.ok(Math.abs((first[first.length - 1] ?? 1) - (first[0] ?? 0)) < 0.2, 'the loop has a seam');
    assert.ok(signal('quiet', 48000).every((sample) => sample === 0));
    assert.ok(signal('sweep', 48000).some((sample) => sample > 0.5));
});

/** Frames on a 60 Hz display whose cost at the current rung is `cost(rung)` milliseconds; returns the changes. */
function run(m: Meter, frames: number, cost: (tier: number, scale: number) => number, refresh = 1000 / 60): number {
    let changes = 0;
    for (let i = 0; i < frames; i += 1) {
        const rung = m.rungs[m.at];
        assert.ok(rung !== undefined);
        const interval = Math.ceil(cost(rung.tier, rung.scale) / refresh - 0.001) * refresh;
        if (measure(m, Math.max(refresh, interval))) changes += 1;
    }
    return changes;
}

const DESKTOP = { coarse: false, side: 1080, cores: 8, renderer: 'Apple GPU' };

test('a phone starts no higher than medium and a software renderer starts low', () => {
    const phone = guess({ coarse: true, side: 390, cores: 6, renderer: 'Apple GPU' });
    assert.deepEqual(phone, { tier: 1, most: 2, ratio: 2 });
    assert.equal(guess({ coarse: true, side: 390, cores: 8, renderer: 'Mali-G57' }).most, 1);
    assert.equal(guess({ ...DESKTOP, renderer: 'ANGLE (SwiftShader Device)' }).tier, 0);
    assert.equal(guess(DESKTOP).tier, 2);
    assert.equal(guess({ ...DESKTOP, renderer: 'NVIDIA GeForce RTX 4080' }).tier, 3);
});

test('scale gives way before tier', () => {
    const rungs = ladder(3);
    assert.deepEqual(rungs.slice(0, 4).map((rung) => rung.tier), [3, 3, 3, 2]);
    assert.ok((rungs[rungs.length - 1]?.scale ?? 1) >= 0.5);
});

test('a fast device climbs to the best rung and stays', () => {
    const m = meter(guess(DESKTOP));
    run(m, 6000, () => 8);
    assert.equal(m.at, 0);
    assert.equal(run(m, 6000, () => 8), 0);
});

test('a strong phone earns high, and one that cannot hold it goes back to medium once', () => {
    const strong = meter(guess({ coarse: true, side: 390, cores: 6, renderer: 'Apple GPU' }));
    run(strong, 6000, () => 9);
    assert.equal(strong.rungs[strong.at]?.tier, 2);
    const weaker = meter(guess({ coarse: true, side: 390, cores: 6, renderer: 'Apple GPU' }));
    assert.equal(run(weaker, 30000, (tier) => (tier > 1 ? 40 : 10)), 2);
    assert.equal(weaker.rungs[weaker.at]?.tier, 1);
});

test('a slow device settles on a rung it can hold and does not pump', () => {
    const m = meter(guess(DESKTOP));
    const cost = (tier: number, scale: number): number => 9 * (tier + 1) * scale * scale;
    run(m, 8000, cost);
    const settled = m.rungs[m.at];
    assert.ok(settled !== undefined && cost(settled.tier, settled.scale) <= 1000 / 60);
    assert.equal(run(m, 20000, cost), 0);
});

test('a climb that proves too slow is taken back once and not tried again', () => {
    const m = meter(guess(DESKTOP));
    const cost = (tier: number): number => (tier > 2 ? 40 : 10);
    assert.equal(run(m, 30000, cost), 2);
    assert.equal(m.rungs[m.at]?.tier, 2);
});

test('a capped frame rate is not taken for a slow device', () => {
    const m = meter(guess(DESKTOP));
    const before = m.at;
    run(m, 3000, () => 1000 / 30);
    assert.ok(m.at <= before, `left at rung ${m.at}`);
});

test('a stall or a hidden tab moves nothing', () => {
    const m = meter(guess(DESKTOP));
    for (let i = 0; i < 2000; i += 1) assert.equal(measure(m, 900), false);
});
