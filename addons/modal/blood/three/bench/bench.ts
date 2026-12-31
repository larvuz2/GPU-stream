/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The same particle step written in plain TypeScript over typed arrays, and the timing of it against the Blood module:
 * gravity-free particles in a curl field with a pull to the center, drag, and a floor, alone or flocking through a
 * hash grid. It is the arithmetic of `sim/particles.blood`, `sim/noise.blood`, and `sim/grid.blood`, operation for
 * operation; both start from the positions the module opened with, and the run reports how far apart they end, which
 * is what says the two did the same work.
 * @module
 */

import { type Wasm, World } from '../parts/bridge.ts';

/** A measurement of one count. */
export interface Result {
    count: number;
    neighbors: boolean;
    /** Median milliseconds a step, buffer written. */
    blood: number;
    script: number;
    /** The largest difference of a position after the first ten steps. */
    drift: number;
}

const DT = 0.016666668;
const HEED = 24;

function mix(n: number): number {
    let x = (n + 0x9e3779b9) >>> 0;
    x = Math.imul(x ^ (x >>> 16), 0x85ebca6b) >>> 0;
    x = Math.imul(x ^ (x >>> 13), 0xc2b2ae35) >>> 0;
    return (x ^ (x >>> 16)) >>> 0;
}

function corner(x: number, y: number, z: number, seed: number): number {
    const key = mix((Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791) ^ seed) >>> 0);
    return (mix(key) >>> 8) / 16777216;
}

function lerp(a: number, b: number, t: number): number {
    return a + (b - a) * t;
}

function tiled(x: number, y: number, z: number, p: number, seed: number): number {
    const fx = Math.floor(x);
    const fy = Math.floor(y);
    const fz = Math.floor(z);
    const ix = fx % p;
    const iy = fy % p;
    const iz = fz % p;
    const jx = (ix + 1) % p;
    const jy = (iy + 1) % p;
    const jz = (iz + 1) % p;
    const tx = x - fx;
    const ty = y - fy;
    const tz = z - fz;
    const u = tx * tx * (3 - 2 * tx);
    const v = ty * ty * (3 - 2 * ty);
    const w = tz * tz * (3 - 2 * tz);
    const a = lerp(corner(ix, iy, iz, seed), corner(jx, iy, iz, seed), u);
    const b = lerp(corner(ix, jy, iz, seed), corner(jx, jy, iz, seed), u);
    const c = lerp(corner(ix, iy, jz, seed), corner(jx, iy, jz, seed), u);
    const d = lerp(corner(ix, jy, jz, seed), corner(jx, jy, jz, seed), u);
    return lerp(lerp(a, b, v), lerp(c, d, v), w) * 2 - 1;
}

function cell(i: number, j: number, k: number, c: number): number {
    return (((k % 32) * 32 + (j % 32)) * 32 + (i % 32)) * 3 + c;
}

function swirlField(seed: number): Float32Array {
    const pot = new Float32Array(32 * 32 * 32 * 3);
    const v = new Float32Array(32 * 32 * 32 * 3);
    for (let k = 0; k < 32; k++) for (let j = 0; j < 32; j++) for (let i = 0; i < 32; i++) for (let c = 0; c < 3; c++) {
        pot[cell(i, j, k, c)] = tiled(i * 0.1875, j * 0.1875, k * 0.1875, 6, seed + c * 101 + 1);
    }
    const p = (i: number, j: number, k: number, c: number): number => pot[cell(i, j, k, c)]!;
    for (let k = 0; k < 32; k++) for (let j = 0; j < 32; j++) for (let i = 0; i < 32; i++) {
        const o = cell(i, j, k, 0);
        v[o] = ((p(i, j + 1, k, 2) - p(i, j + 31, k, 2)) - (p(i, j, k + 1, 1) - p(i, j, k + 31, 1))) * 2;
        v[o + 1] = ((p(i, j, k + 1, 0) - p(i, j, k + 31, 0)) - (p(i + 1, j, k, 2) - p(i + 31, j, k, 2))) * 2;
        v[o + 2] = ((p(i + 1, j, k, 1) - p(i + 31, j, k, 1)) - (p(i, j + 1, k, 0) - p(i, j + 31, k, 0))) * 2;
    }
    return v;
}

/** The plain-script particles. */
class Script {
    readonly x; readonly y; readonly z; readonly ox; readonly oy; readonly oz;
    readonly vx; readonly vy; readonly vz; readonly ax; readonly ay; readonly az;
    readonly size; readonly tint; readonly out;
    private readonly field;
    private readonly start;
    private readonly items;
    private readonly key;
    private readonly mask: number;
    private readonly near = new Int32Array(27);
    private time = 0;
    private readonly n: number;
    private readonly reach: number;

    constructor(n: number, seed: number, reach: number, from: Float32Array) {
        this.n = n;
        this.reach = reach;
        const f = (): Float32Array => new Float32Array(n);
        this.x = f(); this.y = f(); this.z = f(); this.ox = f(); this.oy = f(); this.oz = f();
        this.vx = f(); this.vy = f(); this.vz = f(); this.ax = f(); this.ay = f(); this.az = f();
        this.size = f(); this.tint = f();
        this.out = new Float32Array(n * 8);
        this.field = swirlField(seed);
        let buckets = 64;
        while (buckets < n * 2) buckets *= 2;
        this.start = new Uint32Array(buckets + 1);
        this.items = new Uint32Array(n);
        this.key = new Uint32Array(n);
        this.mask = buckets - 1;
        for (let i = 0; i < n; i++) {
            this.x[i] = from[i * 8]!; this.y[i] = from[i * 8 + 1]!; this.z[i] = from[i * 8 + 2]!;
            this.size[i] = from[i * 8 + 3]!; this.tint[i] = from[i * 8 + 7]!;
        }
    }

    private hash(x: number, y: number, z: number): number {
        return (Math.imul(x, 92837111) ^ Math.imul(y, 689287499) ^ Math.imul(z, 283923481)) & this.mask;
    }

    step(): void {
        const { n, x, y, z, ox, oy, oz, vx, vy, vz, ax, ay, az, field } = this;
        this.time += DT;
        for (let i = 0; i < n; i++) { ox[i] = x[i]!; oy[i] = y[i]!; oz[i] = z[i]!; }
        const scale = 0.25 * 6;
        const drift = 0.3 * this.time;
        for (let i = 0; i < n; i++) {
            const px = x[i]!;
            const py = y[i]!;
            const pz = z[i]!;
            const sx = px * scale + drift;
            const sy = py * scale + drift * 0.6;
            const sz = pz * scale - drift * 0.8;
            const fx = Math.floor(sx);
            const fy = Math.floor(sy);
            const fz = Math.floor(sz);
            const tx = sx - fx;
            const ty = sy - fy;
            const tz = sz - fz;
            const i0 = fx & 31;
            const j0 = fy & 31;
            const k0 = fz & 31;
            const i1 = (i0 + 1) & 31;
            const j1 = (j0 + 1) & 31;
            const k1 = (k0 + 1) & 31;
            const c000 = ((k0 * 32 + j0) * 32 + i0) * 3;
            const c100 = ((k0 * 32 + j0) * 32 + i1) * 3;
            const c010 = ((k0 * 32 + j1) * 32 + i0) * 3;
            const c110 = ((k0 * 32 + j1) * 32 + i1) * 3;
            const c001 = ((k1 * 32 + j0) * 32 + i0) * 3;
            const c101 = ((k1 * 32 + j0) * 32 + i1) * 3;
            const c011 = ((k1 * 32 + j1) * 32 + i0) * 3;
            const c111 = ((k1 * 32 + j1) * 32 + i1) * 3;
            let wx = 0;
            let wy = 0;
            let wz = 0;
            for (let c = 0; c < 3; c++) {
                const a = lerp(field[c000 + c]!, field[c100 + c]!, tx);
                const b = lerp(field[c010 + c]!, field[c110 + c]!, tx);
                const d = lerp(field[c001 + c]!, field[c101 + c]!, tx);
                const e = lerp(field[c011 + c]!, field[c111 + c]!, tx);
                const value = lerp(lerp(a, b, ty), lerp(d, e, ty), tz);
                if (c === 0) wx = value; else if (c === 1) wy = value; else wz = value;
            }
            ax[i] = wx - px * 0.5;
            ay[i] = wy - py * 0.5;
            az[i] = wz - pz * 0.5;
        }
        if (this.reach > 0) {
            this.build();
            this.flock();
        }
        const keep = Math.exp(-0.5 * DT);
        for (let i = 0; i < n; i++) {
            const a = (vx[i]! + ax[i]! * DT) * keep;
            const b = (vy[i]! + ay[i]! * DT) * keep;
            const c = (vz[i]! + az[i]! * DT) * keep;
            vx[i] = a; vy[i] = b; vz[i] = c;
            x[i] = x[i]! + a * DT; y[i] = y[i]! + b * DT; z[i] = z[i]! + c * DT;
        }
        for (let i = 0; i < n; i++) {
            const s2 = vx[i]! * vx[i]! + vy[i]! * vy[i]! + vz[i]! * vz[i]!;
            if (s2 > 400) {
                const k = 20 / Math.sqrt(s2);
                const back = (1 - k) * DT;
                x[i] = x[i]! - vx[i]! * back; y[i] = y[i]! - vy[i]! * back; z[i] = z[i]! - vz[i]! * back;
                vx[i] = vx[i]! * k; vy[i] = vy[i]! * k; vz[i] = vz[i]! * k;
            }
        }
        for (let i = 0; i < n; i++) {
            const r = this.size[i]!;
            if (y[i]! < -2 + r) {
                y[i] = -2 + r;
                if (vy[i]! < 0) vy[i] = vy[i]! * -0.3;
                vx[i] = vx[i]! * 0.96;
                vz[i] = vz[i]! * 0.96;
            }
        }
        this.draw();
    }

    private build(): void {
        const { n, x, y, z, start, items, key } = this;
        const inv = 1 / this.reach;
        start.fill(0);
        for (let i = 0; i < n; i++) {
            const b = this.hash(Math.floor(x[i]! * inv), Math.floor(y[i]! * inv), Math.floor(z[i]! * inv));
            key[i] = b;
            start[b] = start[b]! + 1;
        }
        let sum = 0;
        for (let b = 0; b < start.length; b++) { sum += start[b]!; start[b] = sum; }
        for (let p = n - 1; p >= 0; p--) {
            const b = key[p]!;
            const at = start[b]! - 1;
            start[b] = at;
            items[at] = p;
        }
    }

    private flock(): void {
        const { n, x, y, z, vx, vy, vz, ax, ay, az, start, items, near, reach } = this;
        const inv = 1 / reach;
        for (let i = 0; i < n; i++) {
            const px = x[i]!;
            const py = y[i]!;
            const pz = z[i]!;
            const cx = Math.floor(px * inv);
            const cy = Math.floor(py * inv);
            const cz = Math.floor(pz * inv);
            let cells = 0;
            for (let dz = 0; dz < 3; dz++) for (let dy = 0; dy < 3; dy++) for (let dx = 0; dx < 3; dx++) {
                const b = this.hash(cx + dx - 1, cy + dy - 1, cz + dz - 1);
                let seen = false;
                for (let s = 0; s < cells; s++) if (near[s] === b) seen = true;
                if (!seen) near[cells++] = b;
            }
            let sx = 0, sy = 0, sz = 0, hx = 0, hy = 0, hz = 0, mx = 0, my = 0, mz = 0, count = 0;
            for (let c = 0; c < cells; c++) {
                const b = near[c]!;
                for (let k = start[b]!; k < start[b + 1]!; k++) {
                    if (count >= HEED) continue;
                    const j = items[k]!;
                    if (j === i) continue;
                    const dx = px - x[j]!;
                    const dy = py - y[j]!;
                    const dz = pz - z[j]!;
                    const l2 = dx * dx + dy * dy + dz * dz;
                    if (l2 >= reach * reach) continue;
                    count++;
                    const w = 1 / (l2 + 0.01);
                    sx += dx * w; sy += dy * w; sz += dz * w;
                    hx += vx[j]!; hy += vy[j]!; hz += vz[j]!;
                    mx += dx; my += dy; mz += dz;
                }
            }
            if (count > 0) {
                const k = 1 / count;
                ax[i] = ax[i]! + sx * 0.02 * k + (hx * k - vx[i]!) * 1 - mx * k * 0.5;
                ay[i] = ay[i]! + sy * 0.02 * k + (hy * k - vy[i]!) * 1 - my * k * 0.5;
                az[i] = az[i]! + sz * 0.02 * k + (hz * k - vz[i]!) * 1 - mz * k * 0.5;
            }
        }
    }

    private draw(): void {
        const { n, x, y, z, ox, out } = this;
        const alpha = 0;
        for (let i = 0; i < n; i++) {
            const o = i * 8;
            out[o] = lerp(ox[i]!, x[i]!, alpha);
            out[o + 1] = lerp(this.oy[i]!, y[i]!, alpha);
            out[o + 2] = lerp(this.oz[i]!, z[i]!, alpha);
            out[o + 3] = this.size[i]!;
            out[o + 4] = this.vx[i]!;
            out[o + 5] = this.vy[i]!;
            out[o + 6] = this.vz[i]!;
            out[o + 7] = this.tint[i]!;
        }
    }
}

function median(times: number[]): number {
    return times.sort((a, b) => a - b)[times.length >> 1] ?? 0;
}

function timed(steps: number, step: () => void): number {
    const times: number[] = [];
    for (let i = 0; i < steps; i++) {
        const before = performance.now();
        step();
        times.push(performance.now() - before);
    }
    return median(times);
}

/** Runs one count: ten steps compared, twenty more to warm both, then the timed steps. */
export function measure(wasm: Wasm, count: number, neighbors: boolean): Result {
    const world = new World(wasm, 7);
    // About a dozen neighbors within reach at the start, at every count.
    const reach = neighbors ? Math.cbrt(324 / count) : 0;
    const system = world.particles({
        count, size: 3, radius: [0.01, 0.02], drag: 0.5, pull: 0.5, swirl: { strength: 1, scale: 0.25, drift: 0.3 },
        floor: -2, bounce: 0.3,
        ...(neighbors ? { flock: { reach, separation: 0.02, alignment: 1, cohesion: 0.5 } } : {}),
    });
    const script = new Script(count, 7, reach, system.data().slice());
    const blood = (): void => { world.step(DT, {}); };
    for (let i = 0; i < 10; i++) { blood(); script.step(); }
    let drift = 0;
    const theirs = system.data();
    // The module's buffer is one step behind its state here, as the script's is.
    for (let i = 0; i < count * 8; i += 8) {
        for (let c = 0; c < 3; c++) drift = Math.max(drift, Math.abs((theirs[i + c] ?? 0) - (script.out[i + c] ?? 0)));
    }
    // A large crowd with neighbors takes so long a step that it is timed briefly, without more warming.
    const heavy = neighbors && count >= 100_000;
    for (let i = 0; i < (heavy ? 0 : 20); i++) { blood(); script.step(); }
    const steps = heavy ? 5 : count > 100_000 ? 30 : 60;
    const result = { count, neighbors, blood: timed(steps, blood), script: timed(steps, () => { script.step(); }), drift };
    world.close();
    return result;
}
